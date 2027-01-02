import sqlalchemy
from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean,
    Text, DateTime, func, ForeignKey, Date,
    Index, UniqueConstraint, CheckConstraint, text, ForeignKeyConstraint
)
from sqlalchemy.dialects.postgresql import JSONB, UUID, ARRAY, ENUM, INET
from sqlalchemy.orm import sessionmaker, declarative_base
import uuid
from uuid import uuid4
from dotenv import load_dotenv
import os
from datetime import datetime
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(url=DATABASE_URL, echo=False, pool_pre_ping=True, hide_parameters=True)

Session = sessionmaker(bind=engine, autocommit=False)

Base = declarative_base()

def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()

def gen_random_id():
    return str(uuid.uuid4())


class Users(Base):
    __tablename__ = "users"

    # ── Account Information ─────────────────────────
    user_id = Column(String, primary_key=True, nullable=False, default=gen_random_id)
    google_sub = Column(String, nullable=False, unique=True)
    email = Column(String, unique=True, nullable=False, index=True)
    application_email = Column(Text, nullable=True)
    application_password_12 = Column(Text, nullable=True)
    application_password_24 = Column(Text, nullable=True)
    profile_photo_url = Column(String, nullable=True)

    # ── Personal Information ────────────────────────
    first_name = Column(String, nullable=True, index=True)
    last_name = Column(String, nullable=True, index=True)
    middle_name = Column(Text, nullable=True)
    preferred_name = Column(Text, nullable=True)
    phone_number = Column(String, nullable=True, index=True)
    over_18 = Column(Boolean, nullable=True)

    # ── Residential Address ─────────────────────────
    country = Column(Text, nullable=True)
    address_line1 = Column(Text, nullable=True)
    address_line2 = Column(Text, nullable=True)
    user_state = Column(Text, nullable=True)
    city = Column(Text, nullable=True)
    zipcode = Column(Text, nullable=True)

    # ── Signup Status ───────────────────────────────
    signup_time = Column(DateTime, server_default=func.now(), nullable=True, index=True)
    signup_complete = Column(Boolean, nullable=True, server_default="false", index=True)

    # ── Professional Links ──────────────────────────
    linkedin_url = Column(Text, nullable=True)
    github_url = Column(Text, nullable=True)
    portfolio_url = Column(Text, nullable=True)

    # ── Work Experience and Education ───────────────
    work_experience = Column(JSONB, nullable=True, server_default="'[]'::jsonb")
    school = Column(JSONB, nullable=True, server_default="'[]'::jsonb")

    # ── Resume and Cover Letter ─────────────────────
    resume = Column(Text, nullable=True)
    resume_text = Column(Text, nullable=True)

    cover_letter = Column(Text, nullable=True)
    cover_letter_text = Column(Text, nullable=True)

    # ── Salary Preferences ──────────────────────────
    minimum_salary = Column(Integer, nullable=True)
    maximum_salary = Column(Integer, nullable=True)

    # ── Availability ────────────────────────────────
    available_start_date = Column(Date, nullable=True)

    # ── Relocation and Travel ────────────────────────
    willing_to_relocate = Column(Boolean, nullable=True)
    willing_to_travel = Column(Boolean, nullable=True)
    travel_percentage = Column(Integer, nullable=True)

    # ── Work Schedule Preferences ───────────────────
    willing_to_work_weekends = Column(Boolean, nullable=True)
    willing_to_work_evenings = Column(Boolean, nullable=True)
    willing_to_work_overtime = Column(Boolean, nullable=True)
    willing_to_work_holidays = Column(Boolean, nullable=True)
    willing_to_work_flexible_shifts = Column(Boolean, nullable=True)

    # ── Citizenship and Work Authorization ──────────
    us_citizen = Column(Boolean, nullable=True, index=True)
    us_work_authorization = Column(Boolean, nullable=True)
    requires_sponsorship = Column(Boolean, nullable=True)
    requires_future_sponsorship = Column(Boolean, nullable=True)

    # ── Employment Screening ────────────────────────
    willing_background_check = Column(Boolean, nullable=True)
    willing_drug_screening = Column(Boolean, nullable=True)
    willing_fingerprinting = Column(Boolean, nullable=True)

    # ── Government Employment ────────────────────────
    interested_government_employment = Column(Boolean, nullable=True)
    government_employee = Column(Boolean, nullable=True)
    government_contractor = Column(Boolean, nullable=True)
    selective_service = Column(Text, nullable=True)
    veterans_preference = Column(Text, nullable=True)

    # ── Security Clearance ──────────────────────────
    has_security_clearance = Column(Boolean, nullable=True)
    security_clearance_level = Column(Text, nullable=True)
    other_security_clearance = Column(Text, nullable=True)

    # ── Employment Agreements ───────────────────────
    has_nda = Column(Boolean, nullable=True)
    nda_explanation = Column(Text, nullable=True)
    has_non_compete = Column(Boolean, nullable=True)
    non_compete_explanation = Column(Text, nullable=True)

    # ── Additional Security Information ─────────────
    extra_security_information = Column(Text, nullable=True)

    # ── Demographic Information ─────────────────────
    disability = Column(JSONB, nullable=True)
    veteran = Column(JSONB, nullable=True)
    gender = Column(JSONB, nullable=True)
    ethnicity = Column(JSONB, nullable=True)

    # ── Additional Professional Information ─────────
    extra_professional_information = Column(Text, nullable=True)

    # ── Authorization and Agreements ────────────────
    information_confirmed = Column(
        Boolean, nullable=True, default=False, server_default="false"
    )

    application_authorized = Column(
        Boolean, nullable=True, default=False, server_default="false"
    )

    terms_accepted = Column(
        Boolean, nullable=True, default=False, server_default="false"
    )

    privacy_acknowledged = Column(
        Boolean, nullable=True, default=False, server_default="false"
    )
    
    companies_applied = Column(JSONB, nullable=False, server_default="'[]'::jsonb")
    apply_state = Column(ARRAY(Text), nullable=True)
    apply_industry = Column(Text, nullable=True)
    apply_niche = Column(ARRAY(Text), nullable=True)
    apply_level = Column(ARRAY(Text),nullable=True)


class UserSessions(Base):
    __tablename__ = "user_sessions"

    session_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    user_id = Column(
        String,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text(
            "NOW() + INTERVAL '2160 hours'"
        )
    )

    last_rotated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    last_active_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    revoked_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    ip_address = Column(
        INET,
        nullable=True
    )

    user_agent = Column(
        Text,
        nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "expires_at > created_at AND "
            "expires_at <= created_at + INTERVAL '2160 hours'",
            name="valid_session_expiration"
        ),
        Index(
            "idx_user_sessions_user_id",
            "user_id"
        ),
        Index(
            "idx_user_sessions_expiration",
            "expires_at"
        ),
    )

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id = Column(String, primary_key=True, default=gen_random_id)
    user_id = Column(String, ForeignKey("users.user_id"), nullable=False, index=True)
    token = Column(String, unique=True, nullable=False)
    is_valid = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)

class RefreshCookie(Base):
    __tablename__ = "refresh_cookie"

    refresh_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "user_sessions.session_id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    token_hash = Column(
        String(64),
        nullable=False,
        unique=True
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    invalidated_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "token_hash ~ '^[0-9a-f]{64}$'",
            name="valid_refresh_cookie_hash"
        ),
        Index(
            "idx_refresh_cookie_session",
            "session_id"
        ),
        Index(
            "idx_refresh_cookie_active",
            "session_id",
            unique=True,
            postgresql_where=text("invalidated_at IS NULL")
        ),
    )

class SignupCookie(Base):

    __tablename__ = "signup_cookie"

    signup_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    user_id = Column(
        String,
        ForeignKey(
            "users.user_id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    token_hash = Column(
        String(64),
        nullable=False,
        unique=True
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text(
            "(NOW() + INTERVAL '60 minutes')"
        )
    )

    invalidated_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    __table_args__ = (

        CheckConstraint(
            "token_hash ~ '^[0-9a-f]{64}$'",
            name="valid_signup_cookie_hash"
        ),

        CheckConstraint(
            """
            expires_at > created_at
            AND expires_at <= created_at + INTERVAL '60 minutes'
            """,
            name="valid_signup_cookie_expiration"
        ),

        Index(
            "idx_signup_cookie_user_id",
            "user_id"
        ),

        Index(
            "idx_signup_cookie_expiration",
            "expires_at"
        ),
    )

class AuthHandoffs(Base):

    __tablename__ = "auth_handoffs"

    token_hash = Column(
        Text,
        primary_key=True
    )

    purpose = Column(
        Text,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("clock_timestamp()")
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    consumed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "token_hash ~ '^[0-9a-f]{64}$'"
        ),

        CheckConstraint(
            "purpose IN ('prepare', 'start', 'handoff')"
        ),

        CheckConstraint(
            "expires_at > created_at"
        ),

        CheckConstraint(
            "consumed_at IS NULL "
            "OR consumed_at >= created_at"
        ),

        Index(
            "auth_handoffs_expiry_idx",
            "expires_at"
        ),

        {"schema": "public"}
    )

class Jobs(Base):
    __tablename__ = "jobs"

    # ── Job Information ─────────────────────────────
    job_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=func.gen_random_uuid()
    )

    company_name = Column(Text, nullable=False)
    state = Column(ARRAY(Text), nullable=False)
    company_position = Column(Text, nullable=False)
    level = Column(ARRAY(Text), nullable=False)
    url = Column(Text, nullable=False, unique=True)

    # ── Job Classification ──────────────────────────
    industry = Column(Text, nullable=False)

    niches = Column(
        ARRAY(Text),
        nullable=False,
        server_default=text("'{}'::text[]")
    )

    application_deadline = Column(
        DateTime(timezone=True),
        nullable=True
    )

    # ── Application Performance ─────────────────────
    consecutive_failed_attempts = Column(
        Integer, nullable=False, server_default="0"
    )

    total_failed_attempts = Column(
        Integer, nullable=False, server_default="0"
    )

    successful_applications = Column(
        Integer, nullable=False, server_default="0"
    )

    consecutive_failures = Column(
        Integer, nullable=False, server_default="0"
    )

    # ── Job Status ──────────────────────────────────
    is_active = Column(
        Boolean, nullable=False, server_default="true"
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    deactivated_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    deactivation_reason = Column(Text, nullable=True)

    # ── Database Constraints ────────────────────────
    __table_args__ = (
        CheckConstraint(
            "consecutive_failed_attempts >= 0",
            name="jobs_consecutive_failed_attempts_check"
        ),

        CheckConstraint(
            "total_failed_attempts >= 0",
            name="jobs_total_failed_attempts_check"
        ),

        CheckConstraint(
            "successful_applications >= 0",
            name="jobs_successful_applications_check"
        ),

        CheckConstraint(
            "consecutive_failures >= 0",
            name="jobs_consecutive_failures_check"
        ),

        CheckConstraint(
            """
            cardinality(level) > 0
            AND level <@ ARRAY[
                'internship',
                'entry_level',
                'mid_level',
                'senior_level'
            ]::text[]
            """,
            name="jobs_level_check"
        ),
    )

class UserJobs(Base):
    __tablename__ = "user_jobs"

    # ── User and Job Information ────────────────────
    user_id = Column(String, ForeignKey("users.user_id"), primary_key=True, nullable=False)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.job_id"), primary_key=True, nullable=False)

    # ── Application Status ──────────────────────────
    status = Column(ENUM("queued", "submitted", "rejected", "swipe_rejected", name="application_status", create_type=True), nullable=False)
    swiped_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(Text, nullable=True)

    # ── Application Attempts ────────────────────────
    attempt_count = Column(Integer, nullable=False, server_default="0")
    first_attempt_at = Column(DateTime(timezone=True), nullable=True)
    last_attempt_at = Column(DateTime(timezone=True), nullable=True)
    next_attempt_at = Column(DateTime(timezone=True), nullable=True, server_default=func.now())
    last_error = Column(Text, nullable=True)

    # ── Worker Assignment ───────────────────────────
    worker_id = Column(Text, nullable=True)
    claim_token = Column(UUID(as_uuid=True), nullable=True)
    locked_until = Column(DateTime(timezone=True), nullable=True)

    # ── Subscription Allowance ──────────────────────
    allowance_id = Column(UUID(as_uuid=True), ForeignKey("user_application_allowances.allowance_id", name="fk_user_jobs_allowance"), nullable=True)
    refund_allowance_id = Column(UUID(as_uuid=True), ForeignKey("user_application_allowances.allowance_id", name="fk_user_jobs_refund_allowance"), nullable=True)
    swipe_refunded_at = Column(DateTime(timezone=True), nullable=True)

    # ── Database Constraints ────────────────────────
    __table_args__ = (
        CheckConstraint("attempt_count BETWEEN 0 AND 3"),
    )

class ApplicationQueue(Base):
    __tablename__ = "application_queue"

    # ── User and Job Information ────────────────────
    user_id = Column(String, primary_key=True, nullable=False)
    job_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False)

    # ── Queue Information ──────────────────────────
    queued_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # ── Application Attempts ────────────────────────
    attempt_count = Column(Integer, nullable=False, server_default="0")
    first_attempt_at = Column(DateTime(timezone=True), nullable=True)
    last_attempt_at = Column(DateTime(timezone=True), nullable=True)
    next_attempt_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_error = Column(Text, nullable=True)

    # ── Worker Assignment ───────────────────────────
    worker_id = Column(Text, nullable=True)
    claim_token = Column(UUID(as_uuid=True), nullable=True)
    locked_until = Column(DateTime(timezone=True), nullable=True)

    # ── Database Constraints and Indexes ─────────────
    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "job_id"],
            ["user_jobs.user_id", "user_jobs.job_id"],
            name="application_queue_user_job_fkey",
            ondelete="CASCADE"
        ),
        CheckConstraint("attempt_count BETWEEN 0 AND 3"),
        Index(
            "idx_application_queue_order",
            queued_at.asc(),
            user_id.asc(),
            job_id.asc()
        ),
        Index(
            "idx_application_queue_next_attempt",
            next_attempt_at.asc()
        ),
        Index(
            "idx_application_queue_job_id",
            job_id
        ),
        Index(
            "idx_application_queue_worker_claim",
            worker_id,
            unique=True,
            postgresql_where=claim_token.is_not(None)
        ),
    )

class Payments(Base):
    __tablename__ = "payments"

    plan_revision = Column(Integer, nullable=False, server_default="1")

    # ── Payment Information ─────────────────────────
    payment_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, server_default=func.gen_random_uuid())
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("user_subscriptions.subscription_id"), nullable=False, index=True)

    # ── Payment Amount ──────────────────────────────
    amount_cents = Column(Integer, nullable=False)
    currency = Column(Text, nullable=False, server_default="usd")
    refunded_amount_cents = Column(Integer, nullable=False, server_default="0")

    # ── Payment Status ──────────────────────────────
    status = Column(Text, nullable=False, server_default="pending")
    failure_reason = Column(Text, nullable=True)

    # ── Stripe Information ──────────────────────────
    stripe_invoice_id = Column(Text, nullable=True, index=True)
    stripe_payment_intent_id = Column(Text, nullable=True, unique=True)
    stripe_charge_id = Column(Text, nullable=True, unique=True)

    # ── Billing Period ──────────────────────────────
    billing_period_start = Column(DateTime(timezone=True), nullable=True)
    billing_period_end = Column(DateTime(timezone=True), nullable=True)

    # ── Payment History ─────────────────────────────
    paid_at = Column(DateTime(timezone=True), nullable=True)
    refunded_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # ── Database Constraints ────────────────────────
    __table_args__ = (
        CheckConstraint("amount_cents >= 0"),
        CheckConstraint("refunded_amount_cents >= 0"),
        CheckConstraint("refunded_amount_cents <= amount_cents"),
        CheckConstraint("billing_period_end > billing_period_start"),
        CheckConstraint(
            "status IN ('pending', 'succeeded', 'failed', "
            "'canceled', 'refunded', 'partially_refunded')"
        ),
    )

class ApplicationEmail(Base):
    __tablename__ = "application_email"

    email_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(String, ForeignKey("users.user_id"), nullable=False)
    message_id = Column(Text, nullable=True)
    sender = Column(Text, nullable=False)
    recipient = Column(Text, nullable=False)
    subject = Column(Text, nullable=True)

    body_text = Column(Text, nullable=True)
    body_html = Column(Text, nullable=True)
    headers = Column(JSONB, nullable=False, default=list)
    links = Column(JSONB, nullable=False, default=list)
    attachments = Column(JSONB, nullable=False, default=list)

    received_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    raw_email_path = Column(Text, nullable=False)
    is_read = Column(Boolean, nullable=False, server_default="false")
    content_hash = Column(String(64), nullable=False)

    __table_args__ = (
        Index(
            "idx_application_email_user_time",
            user_id,
            received_at.desc(),
            email_id.desc()
        ),
        UniqueConstraint(
            "user_id",
            "content_hash",
            name="uq_application_email_user_hash"
        ),
    )
    
class SubscriptionPlans(Base):
    __tablename__ = "subscription_plans"

    # ── Plan Information ────────────────────────────
    plan_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, server_default=func.gen_random_uuid())
    plan_name = Column(Text, nullable=False, unique=True)

    # ── Pricing and Billing ─────────────────────────
    price_cents = Column(Integer, nullable=False)
    currency = Column(Text, nullable=False, server_default="usd")
    billing_interval = Column(Text, nullable=False, server_default="month")
    stripe_price_id = Column(Text, nullable=True, unique=True)

    # ── Application Allowance ───────────────────────
    weekly_swipe_limit = Column(Integer, nullable=False)

    # ── Plan Status ─────────────────────────────────
    is_active = Column(Boolean, nullable=False, server_default="true")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # ── Database Constraints ────────────────────────
    __table_args__ = (
        CheckConstraint("price_cents >= 0"),
        CheckConstraint("weekly_swipe_limit > 0"),
        CheckConstraint("billing_interval = 'month'"),
    )

class UserSubscriptions(Base):
    __tablename__ = "user_subscriptions"

    plan_revision = Column(Integer, nullable=False, server_default="1")
    allowance_anchor_at = Column(DateTime(timezone=True), nullable=True)

    # ── Subscription Information ────────────────────
    subscription_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, server_default=func.gen_random_uuid())
    user_id = Column(String, ForeignKey("users.user_id"), nullable=False, index=True)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("subscription_plans.plan_id"), nullable=False)

    # ── Subscription Status ─────────────────────────
    status = Column(Text, nullable=False, server_default="incomplete")
    cancel_at_period_end = Column(Boolean, nullable=False, server_default="false")

    # ── Stripe Information ──────────────────────────
    stripe_customer_id = Column(Text, nullable=True)
    stripe_subscription_id = Column(Text, nullable=True, unique=True)

    # ── Billing Period ──────────────────────────────
    billing_period_start = Column(DateTime(timezone=True), nullable=True)
    billing_period_end = Column(DateTime(timezone=True), nullable=True)
    paid_through = Column(DateTime(timezone=True),nullable=True)

    # ── Subscription History ────────────────────────
    started_at = Column(DateTime(timezone=True), nullable=True)
    canceled_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # ── Database Constraints ────────────────────────
    __table_args__ = (
        CheckConstraint(
            "status IN ('incomplete', 'incomplete_expired', "
            "'trialing', 'active', 'past_due', 'canceled', "
            "'unpaid', 'paused')"
        ),
        CheckConstraint("billing_period_end > billing_period_start"),
    )

class UserApplicationAllowances(Base):
    __tablename__ = "user_application_allowances"

    # ── Subscription Plan Revision ─────────────────
    plan_revision = Column(Integer, nullable=False, server_default="1")
    retired_at = Column(DateTime(timezone=True), nullable=True)

    # ── Allowance Information ────────────────────────
    allowance_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, server_default=func.gen_random_uuid())
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("user_subscriptions.subscription_id"), nullable=False)

    # ── Weekly Allowance Period ──────────────────────
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)

    # ── Swipe Allowance ──────────────────────────────
    weekly_swipe_limit = Column(Integer, nullable=False)
    swipes_used = Column(Integer, nullable=False, server_default="0")
    swipes_refunded = Column(Integer, nullable=False, server_default="0")

    # ── Allowance History ────────────────────────────
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # ── Database Constraints ────────────────────────
    __table_args__ = (
        UniqueConstraint("subscription_id", "plan_revision", "period_start"),
        CheckConstraint("weekly_swipe_limit > 0"),
        CheckConstraint("swipes_used >= 0"),
        CheckConstraint("swipes_refunded >= 0"),
        CheckConstraint("swipes_used <= weekly_swipe_limit + swipes_refunded"),
        CheckConstraint("period_end = period_start + INTERVAL '168 hours'"),
    )

class ApplicationAttemptResults(Base):
    __tablename__ = "application_attempt_results"

    # ── Application Identification ──────────────────

    claim_token = Column(
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False
    )

    user_id = Column(
        String,
        nullable=False
    )

    job_id = Column(
        UUID(as_uuid=True),
        nullable=False
    )

    # ── Worker Information ──────────────────────────

    worker_id = Column(
        Text,
        nullable=False
    )

    # ── Application Result ──────────────────────────

    success = Column(
        Boolean,
        nullable=False
    )

    error = Column(
        Text,
        nullable=True
    )

    # ── Processing Information ──────────────────────

    processed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

class CheckoutCreationAttempts(Base):

    __tablename__ = "checkout_creation_attempts"

    attempt_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    user_id = Column(
        String,
        ForeignKey("users.user_id"),
        nullable=False
    )

    authorization_id = Column(
        UUID(as_uuid=True),
        nullable=True
    )

    plan_id = Column(
        UUID(as_uuid=True),
        ForeignKey("subscription_plans.plan_id"),
        nullable=False
    )

    livemode = Column(
        Boolean,
        nullable=False
    )

    request_params = Column(
        JSONB,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "livemode",
            name="checkout_creation_attempts_user_mode_key"
        ),

    ForeignKeyConstraint(
        [
            "authorization_id",
            "user_id",
            "livemode"
        ],
        [
            "checkout_authorizations.authorization_id",
            "checkout_authorizations.user_id",
            "checkout_authorizations.livemode"
        ],
        name="checkout_attempt_authorization_fkey"
    ),

    )

class CheckoutSessions(Base):

    __tablename__ = "checkout_sessions"

    # ── Checkout Identification ───────────────────

    checkout_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    stripe_session_id = Column(
        Text,
        nullable=False,
        unique=True
    )

    authorization_id = Column(
        UUID(as_uuid=True),
        nullable=True
    )

    # ── User and Subscription Plan ────────────────

    user_id = Column(
        String,
        ForeignKey("users.user_id"),
        nullable=False
    )

    plan_id = Column(
        UUID(as_uuid=True),
        ForeignKey("subscription_plans.plan_id"),
        nullable=False
    )

    # ── Checkout Status ───────────────────────────

    status = Column(
        Text,
        nullable=False,
        server_default="open"
    )

    payment_status = Column(
        Text,
        nullable=False,
        server_default="unpaid"
    )

    # ── Stripe Environment ────────────────────────

    livemode = Column(
        Boolean,
        nullable=False
    )

    # ── Checkout Timestamps ────────────────────────

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    # ── Database Constraints and Indexes ──────────

    __table_args__ = (

        CheckConstraint(
            "status IN ('open', 'complete', 'expired')",
            name="checkout_sessions_status_check"
        ),

        CheckConstraint(
            """
            payment_status IN (
                'unpaid',
                'paid',
                'no_payment_required'
            )
            """,
            name="checkout_sessions_payment_status_check"
        ),

        CheckConstraint(
            "expires_at > created_at",
            name="checkout_sessions_expiration_check"
        ),

        Index(
            "idx_checkout_sessions_user_id",
            "user_id"
        ),

        Index(
            "idx_checkout_sessions_plan_id",
            "plan_id"
        ),

        Index(
            "idx_checkout_sessions_analytics",
            "livemode",
            "created_at",
            "status"
        ),

        Index(
            "idx_checkout_sessions_single_open",
            "user_id",
            "livemode",
            unique=True,
            postgresql_where=text("status = 'open'")
        ),

        ForeignKeyConstraint(
            [
                "authorization_id",
                "user_id",
                "livemode"
            ],
            [
                "checkout_authorizations.authorization_id",
                "checkout_authorizations.user_id",
                "checkout_authorizations.livemode"
            ],
            name="checkout_session_authorization_fkey"
        ),

        Index(
            "idx_checkout_session_authorization",
            "authorization_id"
        ),
    )


class CheckoutAuthorizations(Base):

    __tablename__ = "checkout_authorizations"

    # ── Authorization Information ─────────────────

    authorization_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=func.gen_random_uuid()
    )

    user_id = Column(
        String,
        ForeignKey("users.user_id"),
        nullable=False
    )

    livemode = Column(
        Boolean,
        nullable=False
    )

    status = Column(
        Text,
        nullable=False,
        server_default="active"
    )


    # ── Authorization Lifecycle ───────────────────

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    closed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )


    # ── Database Constraints ───────────────────────

    __table_args__ = (

        CheckConstraint(
            """
            status IN (
                'active',
                'expired',
                'completed',
                'canceled'
            )
            """,
            name="checkout_authorization_status_check"
        ),

        CheckConstraint(
            """
            expires_at IS NULL OR expires_at > created_at
            """,
            name="checkout_authorization_duration_check"
        ),

        CheckConstraint(
            """
            (
                status = 'active'
                AND closed_at IS NULL
            )
            OR
            (
                status <> 'active'
                AND closed_at IS NOT NULL
            )
            """,
            name="checkout_authorization_closed_check"
        ),

        UniqueConstraint(
            "authorization_id",
            "user_id",
            "livemode",
            name="checkout_authorization_owner_key"
        ),


        # ── Database Indexes ───────────────────────

        Index(
            "idx_checkout_authorization_single_active",
            "user_id",
            "livemode",
            unique=True,
            postgresql_where=text(
                "status = 'active'"
            )
        ),


        Index(
            "idx_checkout_authorization_user_history",
            user_id,
            livemode,
            created_at.desc()
        ),

    )

class StripeWebhookEvents(Base):

    __tablename__ = "stripe_webhook_events"

    # ── Stripe Event Identification ────────────────

    stripe_event_id = Column(
        Text,
        primary_key=True,
        nullable=False
    )

    event_type = Column(
        Text,
        nullable=False
    )

    stripe_object_id = Column(
        Text,
        nullable=False
    )

    financial_charge_id = Column(
        Text,
        nullable=True
    )

    # ── Stripe Environment ─────────────────────────

    livemode = Column(
        Boolean,
        nullable=False
    )

    api_version = Column(
        Text,
        nullable=True
    )

    # ── Event Timestamps ───────────────────────────

    event_created_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    received_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    processed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    # ── Processing Information ────────────────────

    status = Column(
        Text,
        nullable=False,
        server_default="pending"
    )

    attempt_count = Column(
        Integer,
        nullable=False,
        server_default="0"
    )
    next_attempt_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    last_error = Column(
        Text,
        nullable=True
    )

    # ── Database Constraints and Indexes ────────────

    __table_args__ = (

        CheckConstraint(
            "status IN "
            "('pending', 'processed', 'failed', 'ignored')",
            name="stripe_webhook_events_status_check"
        ),

        CheckConstraint(
            "attempt_count >= 0",
            name="stripe_webhook_events_attempt_count_check"
        ),

        Index(
            "idx_stripe_webhook_events_pending",
            received_at,
            postgresql_where=status.in_(
                ["pending", "failed"]
            )
        ),
        Index(
            "idx_stripe_webhook_retry_queue",
            "livemode",
            "next_attempt_at",
            "received_at",
            postgresql_where=text(
                "status IN ('pending', 'failed')"
            )
        ),

    )
    
def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    init_db()