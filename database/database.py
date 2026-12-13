import sqlalchemy
from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean,
    Text, DateTime, func, ForeignKey, Date,
    Index, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import sessionmaker, declarative_base
import uuid
from uuid import uuid4
from dotenv import load_dotenv
import os
from datetime import datetime
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(url=DATABASE_URL, echo=True, pool_pre_ping=True)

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

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id = Column(String, primary_key=True, default=gen_random_id)
    user_id = Column(String, ForeignKey("users.user_id"), nullable=False, index=True)
    token = Column(String, unique=True, nullable=False)
    is_valid = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)

class Jobs(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, nullable=False, index=True)
    job_name = Column(String, nullable=False)
    job_location = Column(String, nullable=False)
    job_url = Column(String, nullable=False, unique=True)
    industry = Column(String, nullable=False)
    niche = Column(String, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    scraped_at = Column(DateTime, nullable=False, default=datetime.utcnow)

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
    

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    init_db()