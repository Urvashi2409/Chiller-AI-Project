"""Create the application schema and seven time-partitioned hypertables."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

HYPERTABLES = ('weather_readings', 'chiller_readings', 'configuration_events', 'controller_events', 'data_quality_events', 'fault_verification_events', 'human_action_events')


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table(
        'manufacturer_alarm_codes',
        sa.Column('alarm_id', sa.Uuid(), nullable=False),
        sa.Column('manufacturer', sa.String(length=255), nullable=False),
        sa.Column('model', sa.String(length=255), nullable=False),
        sa.Column('controller_version', sa.String(length=255), nullable=False),
        sa.Column('alarm_code', sa.String(length=255), nullable=False),
        sa.Column('alarm_name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('trigger_condition', sa.Text(), nullable=True),
        sa.Column('controller_response', sa.Text(), nullable=True),
        sa.Column('severity', sa.String(length=255), nullable=True),
        sa.Column('possible_causes', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('reset_condition', sa.Text(), nullable=True),
        sa.Column('manual_reference', sa.String(length=255), nullable=True),
        sa.Column('manual_page', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('alarm_id'),
        sa.UniqueConstraint('manufacturer', 'model', 'controller_version', 'alarm_code')
    )
    op.create_table(
        'sites',
        sa.Column('site_id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('address', sa.Text(), nullable=False),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('timezone', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=255), server_default='ACTIVE', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name='site_status'),
        sa.CheckConstraint('latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180', name='site_coordinates'),
        sa.PrimaryKeyConstraint('site_id')
    )
    op.create_table(
        'users',
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('role', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=255), server_default='ACTIVE', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("role IN ('ADMIN', 'TECHNICIAN', 'VIEWER')", name='user_role'),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name='user_status'),
        sa.PrimaryKeyConstraint('user_id'),
        sa.UniqueConstraint('email')
    )
    op.create_table(
        'chillers',
        sa.Column('chiller_id', sa.Uuid(), nullable=False),
        sa.Column('site_id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('serial_number', sa.String(length=255), nullable=False),
        sa.Column('manufacturer', sa.String(length=255), nullable=False),
        sa.Column('model', sa.String(length=255), nullable=False),
        sa.Column('chiller_type', sa.String(length=255), nullable=True),
        sa.Column('rated_capacity_tr', sa.Float(), nullable=True),
        sa.Column('rated_cop', sa.Float(), nullable=True),
        sa.Column('rated_power_kw', sa.Float(), nullable=True),
        sa.Column('refrigerant_type', sa.String(length=255), nullable=True),
        sa.Column('compressor_count', sa.Integer(), nullable=True),
        sa.Column('controller_model', sa.String(length=255), nullable=True),
        sa.Column('firmware_version', sa.String(length=255), nullable=True),
        sa.Column('operating_limits', postgresql.JSONB(none_as_null=True), server_default='{}', nullable=False),
        sa.Column('expected_interval_seconds', sa.Integer(), server_default='600', nullable=False),
        sa.Column('configuration_version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('installation_date', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=255), server_default='ACTIVE', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name='chiller_status'),
        sa.CheckConstraint('expected_interval_seconds > 0 AND configuration_version > 0', name='chiller_intervals'),
        sa.ForeignKeyConstraint(['site_id'], ['sites.site_id'], ),
        sa.PrimaryKeyConstraint('chiller_id'),
        sa.UniqueConstraint('serial_number')
    )
    op.create_table(
        'energy_tariffs',
        sa.Column('tariff_id', sa.Uuid(), nullable=False),
        sa.Column('site_id', sa.Uuid(), nullable=False),
        sa.Column('price_per_kwh', sa.Numeric(precision=14, scale=6), nullable=False),
        sa.Column('currency', sa.String(length=255), nullable=False),
        sa.Column('effective_from', sa.DateTime(timezone=True), nullable=False),
        sa.Column('effective_to', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        postgresql.ExcludeConstraint((sa.column('site_id'), '='), (sa.text("tstzrange(effective_from, effective_to, '[)')"), '&&'), using='gist', name='nonoverlapping_tariffs'),
        sa.CheckConstraint('price_per_kwh >= 0 AND (effective_to IS NULL OR effective_from < effective_to)', name='valid_tariff'),
        sa.ForeignKeyConstraint(['site_id'], ['sites.site_id'], ),
        sa.PrimaryKeyConstraint('tariff_id')
    )
    op.create_table(
        'user_sessions',
        sa.Column('session_id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint('expires_at > created_at', name='session_expiry'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ),
        sa.PrimaryKeyConstraint('session_id'),
        sa.UniqueConstraint('token_hash')
    )
    op.create_table(
        'weather_readings',
        sa.Column('site_id', sa.Uuid(), nullable=False),
        sa.Column('source', sa.String(length=255), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('collected_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('temperature', sa.Float(), nullable=True),
        sa.Column('relative_humidity', sa.Float(), nullable=True),
        sa.Column('wet_bulb_temperature', sa.Float(), nullable=True),
        sa.Column('surface_pressure', sa.Float(), nullable=True),
        sa.Column('wind_speed', sa.Float(), nullable=True),
        sa.Column('wind_direction', sa.Float(), nullable=True),
        sa.Column('wind_gust', sa.Float(), nullable=True),
        sa.Column('dust', sa.Float(), nullable=True),
        sa.Column('pm10', sa.Float(), nullable=True),
        sa.Column('pm2_5', sa.Float(), nullable=True),
        sa.Column('visibility', sa.Float(), nullable=True),
        sa.Column('precipitation', sa.Float(), nullable=True),
        sa.Column('weather_code', sa.Integer(), nullable=True),
        sa.Column('dust_storm_status', sa.String(length=255), nullable=True),
        sa.Column('data_type', sa.String(length=255), nullable=False),
        sa.Column('quality_status', sa.String(length=255), nullable=False),
        sa.Column('quality_flags', postgresql.JSONB(none_as_null=True), nullable=False),
        sa.ForeignKeyConstraint(['site_id'], ['sites.site_id'], ),
        sa.PrimaryKeyConstraint('site_id', 'source', 'timestamp')
    )
    op.create_table(
        'chiller_readings',
        sa.Column('chiller_id', sa.Uuid(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('site_id', sa.Uuid(), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('physics_version', sa.String(length=255), nullable=True),
        sa.Column('tei', sa.Float(), nullable=True),
        sa.Column('teo', sa.Float(), nullable=True),
        sa.Column('tci', sa.Float(), nullable=True),
        sa.Column('tco', sa.Float(), nullable=True),
        sa.Column('pre', sa.Float(), nullable=True),
        sa.Column('prc', sa.Float(), nullable=True),
        sa.Column('fwe', sa.Float(), nullable=True),
        sa.Column('fwc', sa.Float(), nullable=True),
        sa.Column('discharge_temperature', sa.Float(), nullable=True),
        sa.Column('suction_temperature', sa.Float(), nullable=True),
        sa.Column('oil_temperature', sa.Float(), nullable=True),
        sa.Column('oil_pressure', sa.Float(), nullable=True),
        sa.Column('power_kw', sa.Float(), nullable=True),
        sa.Column('voltage', sa.Float(), nullable=True),
        sa.Column('current', sa.Float(), nullable=True),
        sa.Column('cop', sa.Float(), nullable=True),
        sa.Column('delta_te', sa.Float(), nullable=True),
        sa.Column('delta_tc', sa.Float(), nullable=True),
        sa.Column('cooling_load_kw', sa.Float(), nullable=True),
        sa.Column('capacity_tr', sa.Float(), nullable=True),
        sa.Column('kw_per_tr', sa.Float(), nullable=True),
        sa.Column('energy_kwh', sa.Float(), nullable=True),
        sa.Column('cumulative_energy_kwh', sa.Float(), nullable=True),
        sa.Column('load_percentage', sa.Float(), nullable=True),
        sa.Column('runtime_hours', sa.Float(), nullable=True),
        sa.Column('compressor_speed', sa.Float(), nullable=True),
        sa.Column('fan_speed', sa.Float(), nullable=True),
        sa.Column('temperature_setpoint', sa.Float(), nullable=True),
        sa.Column('operating_status', sa.String(length=255), nullable=True),
        sa.Column('operating_mode', sa.String(length=255), nullable=True),
        sa.Column('compressor_status', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('manual_override', sa.Boolean(), nullable=True),
        sa.Column('active_alarm_codes', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('quality_status', sa.String(length=255), nullable=False),
        sa.Column('quality_flags', postgresql.JSONB(none_as_null=True), nullable=False),
        sa.Column('extra_metrics', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.ForeignKeyConstraint(['chiller_id'], ['chillers.chiller_id'], ),
        sa.ForeignKeyConstraint(['site_id'], ['sites.site_id'], ),
        sa.PrimaryKeyConstraint('chiller_id', 'timestamp')
    )
    op.create_table(
        'configuration_events',
        sa.Column('event_id', sa.Uuid(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('entity_type', sa.String(length=255), nullable=False),
        sa.Column('entity_id', sa.Uuid(), nullable=False),
        sa.Column('chiller_id', sa.Uuid(), nullable=True),
        sa.Column('changed_by', sa.Uuid(), nullable=False),
        sa.Column('changed_field', sa.String(length=255), nullable=False),
        sa.Column('old_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('new_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('previous_version', sa.Integer(), nullable=False),
        sa.Column('new_version', sa.Integer(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['changed_by'], ['users.user_id'], ),
        sa.ForeignKeyConstraint(['chiller_id'], ['chillers.chiller_id'], ),
        sa.PrimaryKeyConstraint('event_id', 'timestamp')
    )
    op.create_table(
        'controller_events',
        sa.Column('event_id', sa.Uuid(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('chiller_id', sa.Uuid(), nullable=False),
        sa.Column('source_event_id', sa.String(length=255), nullable=False),
        sa.Column('event_type', sa.String(length=255), nullable=False),
        sa.Column('event_code', sa.String(length=255), nullable=True),
        sa.Column('component', sa.String(length=255), nullable=True),
        sa.Column('alarm_code', sa.String(length=255), nullable=True),
        sa.Column('severity', sa.String(length=255), nullable=True),
        sa.Column('triggered_by', sa.String(length=255), nullable=True),
        sa.Column('old_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('new_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('execution_status', sa.String(length=255), nullable=True),
        sa.Column('correlation_id', sa.String(length=255), nullable=True),
        sa.Column('source', sa.String(length=255), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('metadata', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.ForeignKeyConstraint(['chiller_id'], ['chillers.chiller_id'], ),
        sa.PrimaryKeyConstraint('event_id', 'timestamp'),
        sa.UniqueConstraint('chiller_id', 'source', 'source_event_id', 'timestamp')
    )
    op.create_table(
        'data_quality_events',
        sa.Column('event_id', sa.Uuid(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('issue_id', sa.Uuid(), nullable=False),
        sa.Column('chiller_id', sa.Uuid(), nullable=True),
        sa.Column('site_id', sa.Uuid(), nullable=True),
        sa.Column('source', sa.String(length=255), nullable=False),
        sa.Column('issue_type', sa.String(length=255), nullable=False),
        sa.Column('affected_field', sa.String(length=255), nullable=True),
        sa.Column('reading_timestamp', sa.DateTime(timezone=True), nullable=True),
        sa.Column('received_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('expected_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('corrected_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('severity', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=255), nullable=False),
        sa.Column('resolved_by', sa.Uuid(), nullable=True),
        sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("status IN ('OPEN', 'RESOLVED')", name='quality_issue_status'),
        sa.ForeignKeyConstraint(['chiller_id'], ['chillers.chiller_id'], ),
        sa.ForeignKeyConstraint(['resolved_by'], ['users.user_id'], ),
        sa.ForeignKeyConstraint(['site_id'], ['sites.site_id'], ),
        sa.PrimaryKeyConstraint('event_id', 'timestamp')
    )
    op.create_table(
        'fault_verification_events',
        sa.Column('event_id', sa.Uuid(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('chiller_id', sa.Uuid(), nullable=False),
        sa.Column('related_controller_event_id', sa.Uuid(), nullable=True),
        sa.Column('related_controller_event_timestamp', sa.DateTime(timezone=True), nullable=True),
        sa.Column('suspected_fault', sa.String(length=255), nullable=False),
        sa.Column('confirmed_fault', sa.String(length=255), nullable=True),
        sa.Column('verification_status', sa.String(length=255), nullable=False),
        sa.Column('verified_by', sa.Uuid(), nullable=False),
        sa.Column('observations', sa.Text(), nullable=True),
        sa.Column('verification_method', sa.String(length=255), nullable=True),
        sa.Column('attachments', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('(related_controller_event_id IS NULL) = (related_controller_event_timestamp IS NULL)', name='controller_reference_pair'),
        sa.ForeignKeyConstraint(['chiller_id'], ['chillers.chiller_id'], ),
        sa.ForeignKeyConstraint(['verified_by'], ['users.user_id'], ),
        sa.PrimaryKeyConstraint('event_id', 'timestamp')
    )
    op.create_table(
        'human_action_events',
        sa.Column('event_id', sa.Uuid(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('action_id', sa.Uuid(), nullable=False),
        sa.Column('chiller_id', sa.Uuid(), nullable=False),
        sa.Column('performed_by', sa.Uuid(), nullable=False),
        sa.Column('recorded_by', sa.Uuid(), nullable=False),
        sa.Column('action_type', sa.String(length=255), nullable=False),
        sa.Column('component', sa.String(length=255), nullable=True),
        sa.Column('status', sa.String(length=255), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('observations', sa.Text(), nullable=True),
        sa.Column('old_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('new_value', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('attachments', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('source', sa.String(length=255), nullable=False),
        sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('metadata', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.ForeignKeyConstraint(['chiller_id'], ['chillers.chiller_id'], ),
        sa.ForeignKeyConstraint(['performed_by'], ['users.user_id'], ),
        sa.ForeignKeyConstraint(['recorded_by'], ['users.user_id'], ),
        sa.PrimaryKeyConstraint('event_id', 'timestamp')
    )
    op.create_index(op.f('ix_chillers_site_id'), 'chillers', ['site_id'], unique=False)
    op.create_index(op.f('ix_user_sessions_expires_at'), 'user_sessions', ['expires_at'], unique=False)
    op.create_index(op.f('ix_user_sessions_user_id'), 'user_sessions', ['user_id'], unique=False)
    op.create_index('ix_readings_site_time', 'chiller_readings', ['site_id', 'timestamp'], unique=False)
    op.create_index('ix_configuration_events_chiller_time', 'configuration_events', ['chiller_id', 'timestamp'], unique=False)
    op.create_index('ix_controller_events_chiller_time', 'controller_events', ['chiller_id', 'timestamp'], unique=False)
    op.create_index('ix_data_quality_events_chiller_time', 'data_quality_events', ['chiller_id', 'timestamp'], unique=False)
    op.create_index('ix_quality_issue_time', 'data_quality_events', ['issue_id', 'timestamp'], unique=False)
    op.create_index('ix_quality_site_time', 'data_quality_events', ['site_id', 'timestamp'], unique=False)
    op.create_index('ix_fault_verification_events_chiller_time', 'fault_verification_events', ['chiller_id', 'timestamp'], unique=False)
    op.create_index('ix_human_action_events_chiller_time', 'human_action_events', ['chiller_id', 'timestamp'], unique=False)
    for table in HYPERTABLES:
        op.execute(
            f"SELECT create_hypertable('{table}', by_range('timestamp'), create_default_indexes => false)"
        )
    for table in HYPERTABLES:
        op.create_index(f"ix_{table}_time", table, [sa.text("timestamp DESC")])


def downgrade():
    op.drop_table("human_action_events")
    op.drop_table("fault_verification_events")
    op.drop_table("data_quality_events")
    op.drop_table("controller_events")
    op.drop_table("configuration_events")
    op.drop_table("chiller_readings")
    op.drop_table("weather_readings")
    op.drop_table("user_sessions")
    op.drop_table("energy_tariffs")
    op.drop_table("chillers")
    op.drop_table("users")
    op.drop_table("sites")
    op.drop_table("manufacturer_alarm_codes")
