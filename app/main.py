import logging
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from app.core import constants
from app.core.database import engine
from app.core.exceptions import APIError
from app.core.logging import configure_logging, request_id
from app.schemas.common import ErrorResponse
from app.views import auth, chillers, health, sites, users
from app.views.ingestion import chiller_readings, controller_events, fault_verifications, human_actions, weather_readings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    configure_logging()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(constants.HTTP_TIMEOUT_SECONDS, connect=constants.HTTP_CONNECT_TIMEOUT_SECONDS)) as client:
            app.state.http = client
            yield
    finally:
        await engine.dispose()


app = FastAPI(title="Chiller AI", version="1.0.0", lifespan=lifespan, responses={
    401: {"model": ErrorResponse}, 403: {"model": ErrorResponse},
    404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse},
})


def error_response(status, code, message, *, headers=None):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}}, headers=headers)


@app.middleware("http")
async def log_request(request: Request, call_next):
    identifier = uuid4().hex
    context = request_id.set(identifier)
    started = perf_counter()
    try:
        try:
            response = await call_next(request)
        except Exception as exc:
            logger.error("request_failed type=%s", type(exc).__name__)
            response = error_response(500, constants.ERROR_INTERNAL_ERROR, "An unexpected error occurred.")
        response.headers[constants.REQUEST_ID_HEADER] = identifier
        route = request.scope.get("route")
        logger.info("request method=%s route=%s status=%d duration_ms=%.2f", request.method,
                    getattr(route, "path", None), response.status_code, (perf_counter() - started) * 1000)
        return response
    finally:
        request_id.reset(context)


@app.exception_handler(APIError)
async def handle_api_error(request, exc):
    return error_response(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def handle_validation(request, exc):
    return error_response(422, constants.ERROR_INVALID_PAYLOAD, "One or more request fields are invalid.")


@app.exception_handler(HTTPException)
async def handle_http_error(request, exc):
    return error_response(exc.status_code, f"HTTP_{exc.status_code}", str(exc.detail), headers=exc.headers)


@app.exception_handler(IntegrityError)
async def handle_constraint(request, exc):
    logger.warning("database_constraint_error sqlstate=%s", getattr(exc.orig, "sqlstate", None))
    return error_response(409, constants.ERROR_DATABASE_CONFLICT, "The operation conflicts with a database constraint.")


@app.exception_handler(SQLAlchemyError)
async def handle_database_error(request, exc):
    logger.error("database_error type=%s", type(exc).__name__)
    return error_response(503, constants.ERROR_DATABASE_ERROR, "The database operation could not be completed.")


for module in (
    auth, users, sites, chillers, chiller_readings, weather_readings, controller_events,
    human_actions, fault_verifications, health,
):
    app.include_router(module.router, prefix=constants.API_PREFIX)
