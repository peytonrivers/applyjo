CREATE TABLE sandbox.subscription_schedule_operations (

    operation_id uuid PRIMARY KEY
        DEFAULT gen_random_uuid(),

    change_id uuid NOT NULL
        REFERENCES sandbox.subscription_plan_changes(change_id)
        ON DELETE RESTRICT,

    operation_type text NOT NULL,

    status text NOT NULL
        DEFAULT 'prepared',

    stripe_idempotency_key text NOT NULL UNIQUE,

    stripe_api_version text NOT NULL,

    stripe_schedule_id text,

    request_params jsonb NOT NULL,

    failure_reason text,

    created_at timestamptz NOT NULL
        DEFAULT clock_timestamp(),

    updated_at timestamptz NOT NULL
        DEFAULT clock_timestamp(),

    started_at timestamptz,

    completed_at timestamptz,

    CONSTRAINT schedule_operation_type_check
        CHECK (
            operation_type IN (
                'create_schedule',
                'configure_schedule',
                'release_schedule'
            )
        ),

    CONSTRAINT schedule_operation_status_check
        CHECK (
            status IN (
                'prepared',
                'processing',
                'succeeded',
                'uncertain',
                'failed'
            )
        ),

    CONSTRAINT schedule_operation_request_check
        CHECK (
            jsonb_typeof(request_params) = 'object'
        ),

    CONSTRAINT schedule_operation_key_check
        CHECK (
            length(stripe_idempotency_key)
            BETWEEN 1 AND 255
        ),

    CONSTRAINT schedule_operation_api_version_check
        CHECK (
            length(stripe_api_version) > 0
        ),

    CONSTRAINT schedule_operation_stripe_id_check
        CHECK (
            stripe_schedule_id IS NULL
            OR stripe_schedule_id ~ '^sub_sched_'
        ),

    CONSTRAINT schedule_operation_started_check
        CHECK (
            started_at IS NULL
            OR started_at >= created_at
        ),

    CONSTRAINT schedule_operation_completed_check
        CHECK (
            completed_at IS NULL
            OR (
                started_at IS NOT NULL
                AND completed_at >= started_at
            )
        ),

    CONSTRAINT schedule_operation_success_check
        CHECK (
            status <> 'succeeded'
            OR (
                stripe_schedule_id IS NOT NULL
                AND completed_at IS NOT NULL
            )
        ),

    CONSTRAINT schedule_operation_processing_check
        CHECK (
            status NOT IN (
                'processing',
                'uncertain'
            )
            OR started_at IS NOT NULL
        )
);

CREATE INDEX idx_schedule_operation_history
    ON sandbox.subscription_schedule_operations (
        change_id,
        created_at DESC
    );

CREATE UNIQUE INDEX idx_schedule_operation_unresolved
    ON sandbox.subscription_schedule_operations (
        change_id
    )
    WHERE status IN (
        'prepared',
        'processing',
        'uncertain'
    );

CREATE UNIQUE INDEX idx_plan_change_unique_stripe_schedule
    ON sandbox.subscription_plan_changes (
        stripe_schedule_id
    )
    WHERE stripe_schedule_id IS NOT NULL;

ALTER TABLE sandbox.subscription_plan_changes
    ADD CONSTRAINT plan_change_stripe_schedule_format
    CHECK (
        stripe_schedule_id IS NULL
        OR (
            change_timing = 'at_renewal'
            AND stripe_schedule_id ~ '^sub_sched_'
        )
    );

ALTER TABLE sandbox.subscription_schedule_operations
    ENABLE ROW LEVEL SECURITY;
