from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    Response,
    Form,
    File,
    UploadFile,
    Query
)

from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt

from application_service import (
    get_sandbox_application_allowance,
    process_sandbox_application_swipe
)

from subscription_service import (
    consume_production_application_credit,
    is_production_worker_eligible,
    get_production_application_allowance,
    get_settings_subscription_information
)

from checkout import router as checkout_router

from auth import (
    router as auth_router,
    get_current_user_id,
    get_signup_user_id,
    create_user_session,
    invalidate_signup_tokens,
    clear_signup_cookie,
    set_access_cookie,
    set_refresh_cookie,
    validate_access_token
)

from plan_change_service import (

    PlanChangePreviewRequest,

    PlanChangeAuthorizationRequest,

    preview_plan_change,

    authorize_plan_change,
    get_plan_change_checkout_information,


)

from auth import get_checkout_user_id

from stripe_webhook import router as stripe_webhook_router

from dotenv import load_dotenv

from database.database import (
    Users,
    ApplicationEmail,
    Jobs,
    UserJobs,
    ApplicationQueue,
    ApplicationAttemptResults,
    UserApplicationAllowances,
    get_db
)

from fastapi.responses import RedirectResponse

from auth import FRONTEND_URL, ALLOWED_FRONTEND_ORIGINS

from account_service import (
    AccountRouteRequest,
    validate_account_routing_origin,
    create_account_routing_request,
    resolve_requested_destination,
    set_routing_cookie,
    clear_routing_cookie,
    resolve_account_route,
    resume_account_routing_request,
    build_account_destination_url,
)

from auth import get_checkout_user_id

from database.storage import supabase

from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session
from sqlalchemy import func, text, or_, tuple_
from sqlalchemy.exc import IntegrityError

from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID, uuid4

from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from pathlib import Path

import bleach
from bleach.css_sanitizer import CSSSanitizer

import os
import traceback
import io
import re
import secrets
import hashlib
import json

import pdfplumber
from docx import Document

from cryptography.fernet import Fernet

load_dotenv()

def encrypt_application_password(password: str) -> str:
    cipher = Fernet(
        os.environ["APPLICATION_PASSWORD_ENCRYPTION_KEY"].encode()
    )

    return cipher.encrypt(password.encode()).decode()


SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://apply-r.com",
        "https://www.apply-r.com",
        *sorted(ALLOWED_FRONTEND_ORIGINS),
        "https://www.api.apply-r.com",
        "https://api.apply-r.com",
        "https://applyr-one.vercel.app",
        "https://applyr-frontend.onrender.com",
        "https://applyr-12k0.onrender.com",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)

app.include_router(checkout_router)

app.include_router(stripe_webhook_router)

from immediate_plan_change_routes import router as immediate_plan_change_router
app.include_router(immediate_plan_change_router)

from scheduled_plan_change_routes import router as scheduled_plan_change_router
app.include_router(scheduled_plan_change_router)

# ── Industry and Niche Catalog ──────────────────

INDUSTRY_NICHES_PATH = (
    Path(__file__).resolve().parent / "industries_niches.json"
)

APPLY_LEVELS = [
    "internship",
    "entry_level",
    "mid_level",
    "senior_level"
]

APPLY_STATES = [
    "Remote",
    "Alabama",
    "Alaska",
    "Arizona",
    "Arkansas",
    "California",
    "Colorado",
    "Connecticut",
    "Delaware",
    "District of Columbia",
    "Florida",
    "Georgia",
    "Hawaii",
    "Idaho",
    "Illinois",
    "Indiana",
    "Iowa",
    "Kansas",
    "Kentucky",
    "Louisiana",
    "Maine",
    "Maryland",
    "Massachusetts",
    "Michigan",
    "Minnesota",
    "Mississippi",
    "Missouri",
    "Montana",
    "Nebraska",
    "Nevada",
    "New Hampshire",
    "New Jersey",
    "New Mexico",
    "New York",
    "North Carolina",
    "North Dakota",
    "Ohio",
    "Oklahoma",
    "Oregon",
    "Pennsylvania",
    "Rhode Island",
    "South Carolina",
    "South Dakota",
    "Tennessee",
    "Texas",
    "Utah",
    "Vermont",
    "Virginia",
    "Washington",
    "West Virginia",
    "Wisconsin",
    "Wyoming"
]

with INDUSTRY_NICHES_PATH.open("r", encoding="utf-8") as file:
    INDUSTRY_NICHES = json.load(file)

DEFAULT_INDUSTRY = "Business & Professional Services"

@app.get("/")
def root():
    return {"message": "ApplyJo API is live"}


class SignupForm(BaseModel):

    # ── Basic Information ──────────────────────────
    first_name: str
    last_name: str
    middle_name: str | None = None
    preferred_name: str | None = None
    phone_number: str

    # ── Age Eligibility ────────────────────────────
    over_18: bool

    # ── Residential Address ────────────────────────
    country: str
    address_line1: str
    address_line2: str | None = None
    city: str
    user_state: str
    zip_code: str


@app.post("/complete-signup")
def complete_signup(
    data: SignupForm,
    user_id: str = Depends(get_signup_user_id),
    db: Session = Depends(get_db),
):
    print("step 1 inside of query")
    user = db.query(Users).filter(Users.user_id == user_id).first()

    print("step 2 inside of query")
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    print("step 3 inside of query")
    try:

        # ── Basic Information ──────────────────────
        user.first_name = data.first_name
        user.last_name = data.last_name
        user.middle_name = data.middle_name
        user.preferred_name = data.preferred_name
        user.phone_number = data.phone_number

        # ── Age Eligibility ────────────────────────
        user.over_18 = data.over_18

        # ── Residential Address ────────────────────
        user.country = data.country
        user.address_line1 = data.address_line1
        user.address_line2 = data.address_line2
        user.city = data.city
        user.user_state = data.user_state
        user.zipcode = data.zip_code

        print("step 4 inside of query")
        # ── Save Information ───────────────────────
        db.commit()
        print("step 5 inside of query")
        db.refresh(user)

        print("step 6 inside of query")
        return {
            "message": "Signup completed successfully",
            "user_id": user.user_id,
            "email": user.email,
        }

    except Exception as e:
        print("COMPLETE SIGNUP ERROR:", type(e).__name__)
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

def extract_pdf_text(file_bytes: bytes) -> str:
    text_parts = []

    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text(
                x_tolerance=2,
                y_tolerance=3,
                layout=False
            )

            if text:
                text_parts.append(text.strip())

    return "\n\n".join(text_parts)


def extract_docx_text(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    parts = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(
                cell.text.strip() for cell in row.cells if cell.text.strip()
            )
            if row_text:
                parts.append(row_text)

    return "\n".join(parts)


def extract_text(file_bytes: bytes, filename: str) -> str:
    filename = filename.lower()

    if filename.endswith(".pdf"):
        return extract_pdf_text(file_bytes)

    if filename.endswith(".docx"):
        return extract_docx_text(file_bytes)

    raise HTTPException(
        status_code=400,
        detail="Only PDF and DOCX files are supported"
    )

DOCUMENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
}


def validate_document(filename):

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="Missing document filename"
        )

    filename = filename.replace("\\", "/").split("/")[-1]

    extension = os.path.splitext(filename)[1].lower()

    if extension not in DOCUMENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    return filename, DOCUMENT_TYPES[extension]

@app.post("/complete-skill")
async def complete_skill(
    linkedin_url: str | None = Form(None),
    github_url: str | None = Form(None),
    portfolio_url: str | None = Form(None),
    work_experience: str | None = Form(None),
    school: str | None = Form(None),
    resume: UploadFile = File(...),
    cover_letter: UploadFile = File(...),
    user_id: str = Depends(get_signup_user_id),
    db: Session = Depends(get_db)
):
    user = db.query(Users).filter(
        Users.user_id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    try:
        # ── Process JSON Data ──────────────────────
        work_experience_data = (
            json.loads(work_experience)
            if work_experience else []
        )

        school_data = (
            json.loads(school)
            if school else []
        )

        # ── Validate Documents ─────────────────────
        resume_filename, resume_content_type = validate_document(
            resume.filename
        )

        cover_letter_filename, cover_letter_content_type = validate_document(
            cover_letter.filename
        )

        # ── Read Documents ─────────────────────────
        resume_bytes = await resume.read()
        cover_letter_bytes = await cover_letter.read()

        if not resume_bytes or not cover_letter_bytes:
            raise HTTPException(
                status_code=400,
                detail="Documents cannot be empty"
            )

        # ── Extract Document Text ──────────────────
        try:
            resume_text = extract_text(
                resume_bytes,
                resume_filename
            )

            cover_letter_text = extract_text(
                cover_letter_bytes,
                cover_letter_filename
            )

        except Exception:
            raise HTTPException(
                status_code=422,
                detail="Unable to read the uploaded documents"
            )

        # ── Previous Storage Paths ─────────────────
        old_resume_path = user.resume
        old_cover_letter_path = user.cover_letter

        # ── Generate Storage Paths ─────────────────
        resume_path = (
            f"{user_id}/resume/{resume_filename}"
        )

        cover_letter_path = (
            f"{user_id}/cover-letter/{cover_letter_filename}"
        )

        # ── Upload Documents ───────────────────────
        bucket = supabase.storage.from_("user-files")

        bucket.upload(
            path=resume_path,
            file=resume_bytes,
            file_options={
                "upsert": "true",
                "content-type": resume_content_type
            }
        )

        bucket.upload(
            path=cover_letter_path,
            file=cover_letter_bytes,
            file_options={
                "upsert": "true",
                "content-type": cover_letter_content_type
            }
        )

        # ── Professional Links ─────────────────────
        user.linkedin_url = linkedin_url or None
        user.github_url = github_url or None
        user.portfolio_url = portfolio_url or None

        # ── Work Experience ────────────────────────
        user.work_experience = work_experience_data

        # ── Education ──────────────────────────────
        user.school = school_data

        # ── Resume ─────────────────────────────────
        user.resume = resume_path
        user.resume_text = resume_text

        # ── Cover Letter ───────────────────────────
        user.cover_letter = cover_letter_path
        user.cover_letter_text = cover_letter_text

        # ── Save Information ───────────────────────
        db.commit()

        # ── Remove Previous Documents ──────────────
        old_files = []

        if (
            old_resume_path
            and old_resume_path != resume_path
            and old_resume_path.startswith(f"{user_id}/resume/")
        ):
            old_files.append(old_resume_path)

        if (
            old_cover_letter_path
            and old_cover_letter_path != cover_letter_path
            and old_cover_letter_path.startswith(f"{user_id}/cover-letter/")
        ):
            old_files.append(old_cover_letter_path)

        if old_files:
            try:
                bucket.remove(old_files)
                print("Previous documents removed successfully")

            except Exception as e:
                print(f"Previous document cleanup failed: {e}")

        return {
            "message": "Skill information saved successfully",
            "resume_path": resume_path,
            "cover_letter_path": cover_letter_path
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save skill information"
        )

class PreferencesForm(BaseModel):

    # ── Salary Preferences ─────────────────────
    minimum_salary: int | None = Field(default=None, ge=0)
    maximum_salary: int | None = Field(default=None, ge=0)

    # ── Availability ───────────────────────────
    available_start_date: date | None = None

    # ── Relocation and Travel ───────────────────
    willing_to_relocate: bool | None = None
    willing_to_travel: bool | None = None
    travel_percentage: int | None = Field(
        default=None,
        ge=0,
        le=100
    )

    # ── Work Schedule Preferences ───────────────
    willing_to_work_weekends: bool | None = None
    willing_to_work_evenings: bool | None = None
    willing_to_work_overtime: bool | None = None
    willing_to_work_holidays: bool | None = None
    willing_to_work_flexible_shifts: bool | None = None

@app.post("/complete-preferences")
async def complete_preferences(
    data: PreferencesForm,
    user_id: str = Depends(get_signup_user_id),
    db: Session = Depends(get_db)
):
    user = db.query(Users).filter(
        Users.user_id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # ── Validate Salary Range ──────────────────
    if (
        data.minimum_salary is not None
        and data.maximum_salary is not None
        and data.maximum_salary < data.minimum_salary
    ):
        raise HTTPException(
            status_code=400,
            detail="Maximum salary cannot be below minimum salary."
        )

    try:

        # ── Salary Preferences ─────────────────
        user.minimum_salary = data.minimum_salary
        user.maximum_salary = data.maximum_salary

        # ── Availability ───────────────────────
        user.available_start_date = data.available_start_date

        # ── Relocation and Travel ───────────────
        user.willing_to_relocate = data.willing_to_relocate
        user.willing_to_travel = data.willing_to_travel

        if data.willing_to_travel is False:
            user.travel_percentage = 0

        elif data.willing_to_travel is True:
            user.travel_percentage = data.travel_percentage

        else:
            user.travel_percentage = None

        # ── Work Schedule Preferences ───────────
        user.willing_to_work_weekends = (
            data.willing_to_work_weekends
        )

        user.willing_to_work_evenings = (
            data.willing_to_work_evenings
        )

        user.willing_to_work_overtime = (
            data.willing_to_work_overtime
        )

        user.willing_to_work_holidays = (
            data.willing_to_work_holidays
        )

        user.willing_to_work_flexible_shifts = (
            data.willing_to_work_flexible_shifts
        )

        # ── Save Information ────────────────────
        db.commit()
        db.refresh(user)

        return {
            "message": "Preferences saved successfully"
        }

    except Exception as e:
        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save preferences"
        )

class SecurityForm(BaseModel):

    # Employment Eligibility
    us_citizen: bool
    work_authorized: bool
    requires_sponsorship: bool
    requires_future_sponsorship: bool

    # Employment Screening
    willing_background_check: bool
    willing_drug_screening: bool
    willing_fingerprinting: bool

    # Government Employment
    interested_government_employment: bool

    # Security Clearance
    has_security_clearance: bool

    # Employment Agreements
    has_nda: bool
    has_non_compete: bool

    # Conditional Government Questions
    government_employee: bool | None = None
    government_contractor: bool | None = None
    selective_service: str | None = None
    veterans_preference: str | None = None

    # Conditional Security Clearance
    security_clearance_level: str | None = None
    other_security_clearance: str | None = None

    # Conditional Employment Agreements
    nda_explanation: str | None = None
    non_compete_explanation: str | None = None

    # Optional Additional Information
    extra_security_information: str | None = None

@app.post("/complete-security")
async def complete_security(
    data: SecurityForm,
    user_id: str = Depends(get_signup_user_id),
    db: Session = Depends(get_db)
):
    user = db.query(Users).filter(
        Users.user_id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    try:

        # ── Employment Eligibility ──────────────────
        user.us_citizen = data.us_citizen

        user.us_work_authorization = data.work_authorized

        user.requires_sponsorship = (
            data.requires_sponsorship
        )

        user.requires_future_sponsorship = (
            data.requires_future_sponsorship
        )

        # ── Employment Screening ────────────────────
        user.willing_background_check = (
            data.willing_background_check
        )

        user.willing_drug_screening = (
            data.willing_drug_screening
        )

        user.willing_fingerprinting = (
            data.willing_fingerprinting
        )

        # ── Government Employment ───────────────────
        user.interested_government_employment = (
            data.interested_government_employment
        )

        user.government_employee = data.government_employee

        user.government_contractor = data.government_contractor

        user.selective_service = data.selective_service

        user.veterans_preference = data.veterans_preference

        # ── Security Clearance ──────────────────────
        user.has_security_clearance = (
            data.has_security_clearance
        )

        user.security_clearance_level = (
            data.security_clearance_level
        )

        user.other_security_clearance = (
            data.other_security_clearance
        )

        # ── Employment Agreements ───────────────────
        user.has_nda = data.has_nda

        user.nda_explanation = data.nda_explanation

        user.has_non_compete = data.has_non_compete

        user.non_compete_explanation = (
            data.non_compete_explanation
        )

        # ── Additional Security Information ─────────
        user.extra_security_information = (
            data.extra_security_information
        )

        # ── Save Information ────────────────────────
        db.commit()
        db.refresh(user)

        return {
            "message": "Security information saved successfully"
        }

    except Exception as e:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save security information"
        )

class GenderInformation(BaseModel):
    gender: Literal["male", "female"]


class EthnicityInformation(BaseModel):
    hispanic_or_latino: bool
    multiple_ethnicities: bool

    ethnicities: list[Literal[
        "american_indian_alaska_native",
        "asian",
        "black_african_american",
        "native_hawaiian_pacific_islander",
        "white",
        "middle_eastern_north_african"
    ]]

    @model_validator(mode="after")
    def validate_ethnicities(self):

        # Prevent duplicate ethnicities
        if len(self.ethnicities) != len(set(self.ethnicities)):
            raise ValueError(
                "Duplicate ethnicities are not allowed."
            )

        # Require at least two ethnicities if multiple is selected
        if self.multiple_ethnicities:

            if len(self.ethnicities) < 2:
                raise ValueError(
                    "At least two ethnicities must be selected."
                )

        # Otherwise require exactly one ethnicity
        else:

            if len(self.ethnicities) != 1:
                raise ValueError(
                    "Exactly one ethnicity must be selected."
                )

        return self


class VeteranInformation(BaseModel):
    status: Literal[
        "not_veteran",
        "protected_veteran",
        "non_protected_veteran"
    ]


class DisabilityInformation(BaseModel):
    has_disability: bool


class DetailsForm(BaseModel):

    # ── Demographic Information ─────────────────────
    gender: GenderInformation
    ethnicity: EthnicityInformation
    veteran: VeteranInformation
    disability: DisabilityInformation

    # ── Additional Professional Information ─────────
    extra_professional_information: str | None = None

    # ── Authorization and Agreements ────────────────
    information_confirmed: bool
    application_authorized: bool
    terms_accepted: bool
    privacy_acknowledged: bool

    @model_validator(mode="after")
    def validate_details(self):

        # ── Additional Professional Information ─────

        if self.extra_professional_information is not None:

            self.extra_professional_information = (
                self.extra_professional_information.strip()
            )

            if not self.extra_professional_information:
                self.extra_professional_information = None

            elif len(self.extra_professional_information.split()) > 100:
                raise ValueError(
                    "Additional professional information cannot exceed 100 words."
                )

        # ── Required Agreements ─────────────────────

        if not self.information_confirmed:
            raise ValueError(
                "You must confirm your information."
            )

        if not self.application_authorized:
            raise ValueError(
                "You must authorize ApplyJo to submit applications."
            )

        if not self.terms_accepted:
            raise ValueError(
                "You must accept the terms of service."
            )

        if not self.privacy_acknowledged:
            raise ValueError(
                "You must acknowledge the privacy policy."
            )

        return self

def generate_application_email(
    first_name: str,
    last_name: str,
    db: Session
) -> str:

    # Generate lowercase base name
    base_name = f"{first_name or ''}{last_name or ''}".lower()

    # Remove spaces and unsupported characters
    base_name = re.sub(r"[^a-z0-9]", "", base_name)

    if not base_name:
        raise ValueError("Unable to generate application email")

    base_name = base_name[:50]

    # Prevent simultaneous signups from generating the same email
    db.execute(
        text("SELECT pg_advisory_xact_lock(20261211)")
    )

    # Retrieve all existing emails matching the base name
    existing_emails = db.query(
        Users.application_email
    ).filter(
        func.lower(Users.application_email).like(
            f"{base_name}%@applyjo.com"
        )
    ).all()

    # Convert results into a set for efficient lookup
    taken_emails = {
        email[0].lower()
        for email in existing_emails
        if email[0]
    }

    # Start without a numerical suffix
    email_index = 0
    application_email = f"{base_name}@applyjo.com"

    # Increment until an available email is found
    while application_email in taken_emails:
        email_index += 1
        application_email = (
            f"{base_name}{email_index}@applyjo.com"
        )

    return application_email

import secrets
import string

def generate_application_password(length: int) -> str:
    if length not in (12, 24):
        raise ValueError("Password length must be 12 or 24")

    uppercase = string.ascii_uppercase
    lowercase = string.ascii_lowercase
    numbers = string.digits
    special = "!@#$%&*"

    all_characters = uppercase + lowercase + numbers + special

    first_character = secrets.choice(uppercase)

    remaining = [
        secrets.choice(lowercase),
        secrets.choice(numbers),
        secrets.choice(special)
    ]

    remaining.extend(
        secrets.choice(all_characters)
        for _ in range(length - 4)
    )

    secrets.SystemRandom().shuffle(remaining)

    return first_character + "".join(remaining)

@app.post("/complete-details")
def process_details(
    data: DetailsForm,
    request: Request,
    response: Response,
    user_id: str = Depends(get_signup_user_id),
    db: Session = Depends(get_db)
):

    try:

        # ── Retrieve User ───────────────────────────

        user = db.query(Users).filter(
            Users.user_id == user_id
        ).with_for_update().first()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        # ── Prevent Duplicate Registration ──────────

        if user.signup_complete:
            raise HTTPException(
                status_code=409,
                detail="Registration already completed"
            )

        # ── Revalidate Signup Token ─────────────────

        verified_user_id = get_signup_user_id(
            request=request,
            db=db
        )

        if verified_user_id != user_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid signup session"
            )

        # ── Demographic Information ─────────────────

        user.gender = data.gender.model_dump()
        user.ethnicity = data.ethnicity.model_dump()
        user.veteran = data.veteran.model_dump()
        user.disability = data.disability.model_dump()

        # ── Additional Professional Information ─────

        user.extra_professional_information = (
            data.extra_professional_information
        )

        # ── Authorization and Agreements ────────────

        user.information_confirmed = data.information_confirmed
        user.application_authorized = data.application_authorized
        user.terms_accepted = data.terms_accepted
        user.privacy_acknowledged = data.privacy_acknowledged

        # ── Generate Application Email ──────────────

        if not user.application_email or not user.application_email.strip():

            user.application_email = generate_application_email(
                first_name=user.first_name,
                last_name=user.last_name,
                db=db
            )

        # ── Generate 12-Character Password ──────────

        if not user.application_password_12:

            user.application_password_12 = (
                encrypt_application_password(
                    generate_application_password(12)
                )
            )

        # ── Generate 24-Character Password ──────────

        if not user.application_password_24:

            user.application_password_24 = (
                encrypt_application_password(
                    generate_application_password(24)
                )
            )

        # ── Initialize Default Apply Filters ─────────────

        if user.apply_state is None:
            user.apply_state = [user.user_state]

        if user.apply_industry is None:
            user.apply_industry = DEFAULT_INDUSTRY

        if user.apply_niche is None:
            user.apply_niche = list(
                INDUSTRY_NICHES[user.apply_industry]
            )

        if user.apply_level is None:
            user.apply_level = list(APPLY_LEVELS)

        # ── Complete Registration ───────────────────

        user.signup_complete = True

        completed_user_id = str(user.user_id)

        # ── Create User Authentication Session ──────

        authentication_session = create_user_session(
            user_id=completed_user_id,
            request=request,
            db=db
        )

        # ── Invalidate All Signup Tokens ─────────────

        invalidate_signup_tokens(
            user_id=completed_user_id,
            db=db
        )

        # ── Delete Signup Cookie ────────────────────

        clear_signup_cookie(
            response=response
        )

        # ── Create Access Cookie ────────────────────

        set_access_cookie(
            response=response,
            access_token=authentication_session["access_token"],
            session_expires_at=authentication_session["expires_at"]
        )

        # ── Create Refresh Cookie ───────────────────

        set_refresh_cookie(
            response=response,
            refresh_token=authentication_session["refresh_token"],
            session_expires_at=authentication_session["expires_at"]
        )

        # ── Prevent Authentication Response Caching ─

        response.headers["Cache-Control"] = "no-store"

        # ── Commit All Database Changes ──────────────

        db.commit()

        # ── Successful Response ─────────────────────

        return {
            "message": "Details saved successfully",
            "user_id": completed_user_id
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Unable to save details information"
        )
    
# ============================================================
# SETTINGS FASTAPI SECTION
# ============================================================

class SettingsPersonalForm(SignupForm):

    gender: GenderInformation
    ethnicity: EthnicityInformation
    veteran: VeteranInformation
    disability: DisabilityInformation


# ============================================================
# SETTINGS FIELD MAPPINGS
# ============================================================

SETTINGS_FIELD_MAPPINGS = {
    "zip_code": "zipcode",
    "work_authorized": "us_work_authorization"
}


# ============================================================
# RETRIEVE SETTINGS USER
# ============================================================

def get_settings_user(
    user_id: str,
    db: Session,
    lock: bool = False
):

    query = db.query(Users).filter(
        Users.user_id == user_id
    )

    if lock:
        query = query.with_for_update()

    user = query.first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


# ============================================================
# FORMAT USER PROFILE
# ============================================================

def format_settings_profile(user):

    profile = {}

    # ── Account Information ──────────────────────

    profile["user_id"] = user.user_id
    profile["email"] = user.email
    profile["application_email"] = user.application_email

    # ── Personal Information ─────────────────────

    for field in SignupForm.model_fields:

        database_field = SETTINGS_FIELD_MAPPINGS.get(
            field,
            field
        )

        profile[field] = getattr(
            user,
            database_field
        )

    # ── Professional Links ───────────────────────

    profile["linkedin_url"] = user.linkedin_url
    profile["github_url"] = user.github_url
    profile["portfolio_url"] = user.portfolio_url

    # ── Work Experience and Education ─────────────

    profile["work_experience"] = (
        user.work_experience or []
    )

    profile["school"] = (
        user.school or []
    )

    # ── Resume Information ───────────────────────

    profile["has_resume"] = bool(user.resume)

    profile["resume_filename"] = (
        user.resume.rsplit("/", 1)[-1]
        if user.resume
        else None
    )

    # ── Cover Letter Information ─────────────────

    profile["has_cover_letter"] = bool(
        user.cover_letter
    )

    profile["cover_letter_filename"] = (
        user.cover_letter.rsplit("/", 1)[-1]
        if user.cover_letter
        else None
    )

    # ── Job Preferences ──────────────────────────

    for field in PreferencesForm.model_fields:

        profile[field] = getattr(
            user,
            field
        )

    # ── Security Information ─────────────────────

    for field in SecurityForm.model_fields:

        database_field = SETTINGS_FIELD_MAPPINGS.get(
            field,
            field
        )

        profile[field] = getattr(
            user,
            database_field
        )

    # ── Demographic Information ──────────────────

    profile["gender"] = user.gender
    profile["ethnicity"] = user.ethnicity
    profile["veteran"] = user.veteran
    profile["disability"] = user.disability

    # ── Additional Professional Information ─────

    profile["extra_professional_information"] = (
        user.extra_professional_information
    )

    return profile


# ============================================================
# GET COMPLETE USER PROFILE
# ============================================================

@app.get("/settings/profile")
def get_settings_profile(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    user = get_settings_user(
        user_id=user_id,
        db=db
    )

    return {
        "profile": format_settings_profile(user)
    }


# ============================================================
# UPDATE PERSONAL INFORMATION
# ============================================================

@app.patch("/settings/personal")
def update_settings_personal(
    data: SettingsPersonalForm,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    user = get_settings_user(
        user_id=user_id,
        db=db,
        lock=True
    )

    try:

        # ── Basic Information ────────────────────

        user.first_name = data.first_name
        user.last_name = data.last_name
        user.middle_name = data.middle_name
        user.preferred_name = data.preferred_name
        user.phone_number = data.phone_number

        # ── Age Eligibility ──────────────────────

        user.over_18 = data.over_18

        # ── Residential Address ──────────────────

        user.country = data.country
        user.address_line1 = data.address_line1
        user.address_line2 = data.address_line2
        user.city = data.city
        user.user_state = data.user_state
        user.zipcode = data.zip_code

        # ── Demographic Information ──────────────

        user.gender = data.gender.model_dump()

        user.ethnicity = data.ethnicity.model_dump()

        user.veteran = data.veteran.model_dump()

        user.disability = data.disability.model_dump()

        # ── Save Information ─────────────────────

        db.commit()
        db.refresh(user)

        return {
            "message": "Personal information updated successfully",
            "profile": format_settings_profile(user)
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update personal information"
        )


# ============================================================
# SETTINGS WORK EXPERIENCE MODEL
# ============================================================

class SettingsWorkExperience(BaseModel):

    company: str = Field(min_length=1)
    position: str = Field(min_length=1)

    start_date: date
    end_date: date | None = None

    currently_working: bool

    description: str | None = None

    @model_validator(mode="after")
    def validate_work_experience(self):

        self.company = self.company.strip()
        self.position = self.position.strip()

        if not self.company or not self.position:

            raise ValueError(
                "Company and position are required."
            )

        if self.currently_working:

            self.end_date = None

        elif self.end_date is None:

            raise ValueError(
                "An end date is required for previous employment."
            )

        if (
            self.end_date is not None
            and self.end_date < self.start_date
        ):

            raise ValueError(
                "Employment end date cannot precede the start date."
            )

        return self


# ============================================================
# SETTINGS EDUCATION MODEL
# ============================================================

class SettingsEducation(BaseModel):

    school: str = Field(min_length=1)

    degree: Literal[
        "High School Diploma",
        "GED",
        "Associate Degree",
        "Bachelor's Degree",
        "Master's Degree",
        "Doctorate",
        "Professional Degree",
        "Trade or Technical School",
        "Other"
    ]

    major: str | None = None

    start_date: date
    end_date: date

    currently_attending: bool

    gpa: float | None = Field(
        default=None,
        ge=0
    )

    gpa_not_applicable: bool = False

    @model_validator(mode="after")
    def validate_education(self):

        self.school = self.school.strip()

        if not self.school:

            raise ValueError(
                "School name is required."
            )

        if self.major is not None:

            self.major = self.major.strip() or None

        # ── Validate Major ───────────────────────

        if self.degree not in (
            "High School Diploma",
            "GED"
        ):

            if not self.major:

                raise ValueError(
                    "A major or field of study is required."
                )

        # ── Validate Dates ───────────────────────

        if self.end_date < self.start_date:

            raise ValueError(
                "Education end date cannot precede the start date."
            )

        # ── Validate GPA ─────────────────────────

        if self.gpa_not_applicable:

            self.gpa = None

        elif self.gpa is None:

            raise ValueError(
                "GPA is required unless it is not applicable."
            )

        return self


# ============================================================
# VALIDATE SETTINGS JSON ENTRIES
# ============================================================

def parse_settings_entries(
    raw_data: str,
    model,
    maximum_entries: int,
    field_name: str
):

    try:

        entries = json.loads(raw_data)

        if not isinstance(entries, list):

            raise ValueError(
                f"{field_name} must be a list."
            )

        if len(entries) > maximum_entries:

            raise ValueError(
                f"{field_name} cannot exceed "
                f"{maximum_entries} entries."
            )

        return [
            model.model_validate(entry).model_dump(
                mode="json"
            )
            for entry in entries
        ]

    except ValueError as e:

        raise HTTPException(
            status_code=422,
            detail=f"Invalid {field_name}: {str(e)}"
        )


# ============================================================
# VALIDATE PROFESSIONAL URL
# ============================================================

def validate_settings_url(value: str | None):

    if not value:
        return None

    value = value.strip()

    if not value:
        return None

    try:

        parsed_url = urlparse(value)

        if (
            parsed_url.scheme not in ("http", "https")
            or not parsed_url.hostname
        ):

            raise ValueError()

    except ValueError:

        raise HTTPException(
            status_code=422,
            detail="Invalid professional URL"
        )

    return value


# ============================================================
# PROCESS REPLACEMENT DOCUMENT
# ============================================================

MAX_SETTINGS_DOCUMENT_SIZE = 5 * 1024 * 1024


async def prepare_settings_document(
    document: UploadFile
):

    # ── Validate Filename and Extension ──────────

    filename, content_type = validate_document(
        document.filename
    )

    # ── Read Document ────────────────────────────

    document_bytes = await document.read(
        MAX_SETTINGS_DOCUMENT_SIZE + 1
    )

    # ── Validate File Size ───────────────────────

    if not document_bytes:

        raise HTTPException(
            status_code=400,
            detail="Documents cannot be empty"
        )

    if len(document_bytes) > MAX_SETTINGS_DOCUMENT_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Documents cannot exceed 5 MB"
        )

    # ── Extract Document Text ────────────────────

    try:

        document_text = extract_text(
            document_bytes,
            filename
        )

    except Exception:

        raise HTTPException(
            status_code=422,
            detail="Unable to read the uploaded document"
        )

    return {
        "filename": filename,
        "content_type": content_type,
        "bytes": document_bytes,
        "text": document_text
    }


# ============================================================
# CLEAN UP DOCUMENTS
# ============================================================

def cleanup_settings_documents(
    bucket,
    paths: list[str]
):

    if not paths:
        return

    try:

        bucket.remove(paths)

    except Exception:

        print(
            "Settings document cleanup failed"
        )

        traceback.print_exc()


# ============================================================
# UPDATE APPLICATION PROFILE
# ============================================================

@app.patch("/settings/skill")
async def update_settings_skill(
    linkedin_url: str | None = Form(None),
    github_url: str | None = Form(None),
    portfolio_url: str | None = Form(None),

    work_experience: str = Form(...),
    school: str = Form(...),

    extra_professional_information: str | None = Form(None),

    resume: UploadFile | None = File(None),
    cover_letter: UploadFile | None = File(None),

    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    # ── Validate Professional Links ──────────────

    linkedin_url = validate_settings_url(
        linkedin_url
    )

    github_url = validate_settings_url(
        github_url
    )

    portfolio_url = validate_settings_url(
        portfolio_url
    )

    # ── Validate Work Experience ─────────────────

    work_experience_data = parse_settings_entries(
        raw_data=work_experience,
        model=SettingsWorkExperience,
        maximum_entries=7,
        field_name="work experience"
    )

    # ── Validate Education ───────────────────────

    school_data = parse_settings_entries(
        raw_data=school,
        model=SettingsEducation,
        maximum_entries=7,
        field_name="education"
    )

    # ── Validate Additional Information ──────────

    if extra_professional_information:

        extra_professional_information = (
            extra_professional_information.strip()
            or None
        )

        if (
            extra_professional_information
            and len(
                extra_professional_information.split()
            ) > 100
        ):

            raise HTTPException(
                status_code=422,
                detail=(
                    "Additional professional information "
                    "cannot exceed 100 words."
                )
            )

    # ── Prepare Replacement Documents ────────────

    resume_data = None
    cover_letter_data = None

    if resume is not None:

        resume_data = await prepare_settings_document(
            resume
        )

    if cover_letter is not None:

        cover_letter_data = await prepare_settings_document(
            cover_letter
        )

    # ── Retrieve User ────────────────────────────

    user = get_settings_user(
        user_id=user_id,
        db=db,
        lock=True
    )

    bucket = supabase.storage.from_("user-files")

    uploaded_paths = []
    old_paths = []

    committed = False

    try:

        # ── Ensure Required Documents Exist ──────

        if resume_data is None and not user.resume:

            raise HTTPException(
                status_code=400,
                detail="A resume is required"
            )

        if (
            cover_letter_data is None
            and not user.cover_letter
        ):

            raise HTTPException(
                status_code=400,
                detail="A cover letter is required"
            )

        # ── Replace Resume If Provided ───────────

        if resume_data is not None:

            old_resume_path = user.resume

            resume_path = (
                f"{user_id}/resume/"
                f"{uuid4()}/"
                f"{resume_data['filename']}"
            )

            uploaded_paths.append(resume_path)

            bucket.upload(
                path=resume_path,
                file=resume_data["bytes"],
                file_options={
                    "upsert": "false",
                    "content-type": resume_data["content_type"]
                }
            )

            user.resume = resume_path

            user.resume_text = resume_data["text"]

            if (
                old_resume_path
                and old_resume_path.startswith(
                    f"{user_id}/resume/"
                )
            ):

                old_paths.append(old_resume_path)

        # ── Replace Cover Letter If Provided ─────

        if cover_letter_data is not None:

            old_cover_letter_path = user.cover_letter

            cover_letter_path = (
                f"{user_id}/cover-letter/"
                f"{uuid4()}/"
                f"{cover_letter_data['filename']}"
            )

            uploaded_paths.append(
                cover_letter_path
            )

            bucket.upload(
                path=cover_letter_path,
                file=cover_letter_data["bytes"],
                file_options={
                    "upsert": "false",
                    "content-type": cover_letter_data["content_type"]
                }
            )

            user.cover_letter = cover_letter_path

            user.cover_letter_text = (
                cover_letter_data["text"]
            )

            if (
                old_cover_letter_path
                and old_cover_letter_path.startswith(
                    f"{user_id}/cover-letter/"
                )
            ):

                old_paths.append(
                    old_cover_letter_path
                )

        # ── Update Professional Links ────────────

        user.linkedin_url = linkedin_url
        user.github_url = github_url
        user.portfolio_url = portfolio_url

        # ── Update Work Experience ───────────────

        user.work_experience = work_experience_data

        # ── Update Education ─────────────────────

        user.school = school_data

        # ── Update Additional Information ────────

        user.extra_professional_information = (
            extra_professional_information
        )

        # ── Save Information ─────────────────────

        db.commit()

        committed = True

        # ── Remove Previous Documents ────────────

        cleanup_settings_documents(
            bucket,
            old_paths
        )

        db.refresh(user)

        return {
            "message": "Application profile updated successfully",
            "profile": format_settings_profile(user)
        }

    except HTTPException:

        db.rollback()

        if not committed:

            cleanup_settings_documents(
                bucket,
                uploaded_paths
            )

        raise

    except Exception:

        traceback.print_exc()

        db.rollback()

        if not committed:

            cleanup_settings_documents(
                bucket,
                uploaded_paths
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to update application profile"
        )


# ============================================================
# UPDATE JOB PREFERENCES
# ============================================================

@app.patch("/settings/preferences")
def update_settings_preferences(
    data: PreferencesForm,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    user = get_settings_user(
        user_id=user_id,
        db=db,
        lock=True
    )

    # ── Validate Salary Range ────────────────────

    if (
        data.minimum_salary is not None
        and data.maximum_salary is not None
        and data.maximum_salary < data.minimum_salary
    ):

        raise HTTPException(
            status_code=400,
            detail=(
                "Maximum salary cannot be below "
                "minimum salary."
            )
        )

    try:

        # ── Salary Preferences ───────────────────

        user.minimum_salary = data.minimum_salary
        user.maximum_salary = data.maximum_salary

        # ── Availability ─────────────────────────

        user.available_start_date = (
            data.available_start_date
        )

        # ── Relocation and Travel ────────────────

        user.willing_to_relocate = (
            data.willing_to_relocate
        )

        user.willing_to_travel = (
            data.willing_to_travel
        )

        if data.willing_to_travel is False:

            user.travel_percentage = 0

        elif data.willing_to_travel is True:

            user.travel_percentage = (
                data.travel_percentage
            )

        else:

            user.travel_percentage = None

        # ── Work Schedule Preferences ───────────

        user.willing_to_work_weekends = (
            data.willing_to_work_weekends
        )

        user.willing_to_work_evenings = (
            data.willing_to_work_evenings
        )

        user.willing_to_work_overtime = (
            data.willing_to_work_overtime
        )

        user.willing_to_work_holidays = (
            data.willing_to_work_holidays
        )

        user.willing_to_work_flexible_shifts = (
            data.willing_to_work_flexible_shifts
        )

        # ── Save Information ─────────────────────

        db.commit()
        db.refresh(user)

        return {
            "message": "Job preferences updated successfully",
            "profile": format_settings_profile(user)
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update job preferences"
        )


# ============================================================
# UPDATE SECURITY INFORMATION
# ============================================================

@app.patch("/settings/security")
def update_settings_security(
    data: SecurityForm,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    user = get_settings_user(
        user_id=user_id,
        db=db,
        lock=True
    )

    try:

        # ── Employment Eligibility ───────────────

        user.us_citizen = data.us_citizen

        user.us_work_authorization = (
            data.work_authorized
        )

        user.requires_sponsorship = (
            data.requires_sponsorship
        )

        user.requires_future_sponsorship = (
            data.requires_future_sponsorship
        )

        # ── Employment Screening ─────────────────

        user.willing_background_check = (
            data.willing_background_check
        )

        user.willing_drug_screening = (
            data.willing_drug_screening
        )

        user.willing_fingerprinting = (
            data.willing_fingerprinting
        )

        # ── Government Employment ────────────────

        user.interested_government_employment = (
            data.interested_government_employment
        )

        if data.interested_government_employment:

            user.government_employee = (
                data.government_employee
            )

            user.government_contractor = (
                data.government_contractor
            )

            user.selective_service = (
                data.selective_service
            )

            user.veterans_preference = (
                data.veterans_preference
            )

        else:

            user.government_employee = None
            user.government_contractor = None
            user.selective_service = None
            user.veterans_preference = None

        # ── Security Clearance ───────────────────

        user.has_security_clearance = (
            data.has_security_clearance
        )

        if data.has_security_clearance:

            user.security_clearance_level = (
                data.security_clearance_level
            )

            user.other_security_clearance = (
                data.other_security_clearance
                if data.security_clearance_level == "other"
                else None
            )

        else:

            user.security_clearance_level = None
            user.other_security_clearance = None

        # ── Employment Agreements ────────────────

        user.has_nda = data.has_nda

        user.nda_explanation = (
            data.nda_explanation
            if data.has_nda
            else None
        )

        user.has_non_compete = (
            data.has_non_compete
        )

        user.non_compete_explanation = (
            data.non_compete_explanation
            if data.has_non_compete
            else None
        )

        # ── Additional Security Information ──────

        user.extra_security_information = (
            data.extra_security_information
        )

        # ── Save Information ─────────────────────

        db.commit()
        db.refresh(user)

        return {
            "message": "Security information updated successfully",
            "profile": format_settings_profile(user)
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update security information"
        )

# ----------------- Email FastAPI Section ------------------
class EmailLinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for name, value in attrs:
                if name == "href" and value:
                    self.links.append(value)


def html_to_text(html: str) -> str:

    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")

    for element in soup(["script", "style", "head", "noscript"]):
        element.decompose()

    return soup.get_text(separator=" ", strip=True)


def parse_application_email(raw_email: bytes):
    message = BytesParser(
        policy=policy.default
    ).parsebytes(raw_email)

    headers = [
        {"name": name, "value": str(value)}
        for name, value in message.raw_items()
    ]

    text_part = message.get_body(
        preferencelist=("plain",)
    )

    html_part = message.get_body(
        preferencelist=("html",)
    )

    body_text = text_part.get_content() if text_part else None
    body_html = html_part.get_content() if html_part else None

    # Convert HTML to plain text when no plain-text body exists.
    if not body_text or not body_text.strip():

        if body_html:
            print("No plain-text email body. Converting HTML to text.")

            body_text = html_to_text(body_html)

            print(f"Extracted text length: {len(body_text)}")

        else:
            body_text = ""

    links = []

    if body_text:
        links.extend(
            re.findall(r'https?://[^\s<>"\']+', body_text)
        )

    if body_html:
        parser = EmailLinkParser()
        parser.feed(body_html)
        links.extend(parser.links)

    links = list(dict.fromkeys(
        link for link in links
        if urlparse(link).scheme.lower() in ("http", "https")
    ))

    attachments = []

    for part in message.walk():
        if part.is_multipart():
            continue

        if (
            part.get_content_disposition() == "attachment"
            or part.get_filename()
        ):
            content = part.get_payload(decode=True) or b""

            attachments.append({
                "filename": part.get_filename(),
                "content_type": part.get_content_type(),
                "content_id": part.get("Content-ID"),
                "size": len(content)
            })

    return {
        "message_id": message.get("Message-ID"),
        "subject": str(message.get("Subject", "")),
        "body_text": body_text,
        "body_html": body_html,
        "headers": headers,
        "links": links,
        "attachments": attachments
    }

CLOUDFLARE_EMAIL_SECRET = os.getenv("CLOUDFLARE_EMAIL_SECRET")
EMAIL_BUCKET = "user-emails"
MAX_EMAIL_SIZE = 25_000_000


@app.post("/email/inbound")
async def receive_application_email(
    request: Request,
    db: Session = Depends(get_db)
):
    # 1. Authenticate Cloudflare
    authorization = request.headers.get("Authorization", "")

    if not CLOUDFLARE_EMAIL_SECRET:
        raise HTTPException(
            status_code=503,
            detail="Email service not configured"
        )

    expected = f"Bearer {CLOUDFLARE_EMAIL_SECRET}"

    if not secrets.compare_digest(
        authorization.encode(),
        expected.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized"
        )

    # 2. Retrieve email information
    sender = request.headers.get("X-Email-From")
    recipient = request.headers.get("X-Email-To")
    received_at_header = request.headers.get(
        "X-Email-Received-At"
    )

    if sender is None or not recipient:
        raise HTTPException(
            status_code=400,
            detail="Missing email information"
        )

    recipient = recipient.strip().lower()

    try:
        received_at = (
            datetime.fromisoformat(
                received_at_header.replace("Z", "+00:00")
            )
            if received_at_header
            else datetime.now(timezone.utc)
        )
        if received_at.tzinfo is None:
            raise ValueError("Missing timezone")
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid receipt timestamp"
        )

    # 3. Identify the user
    user = db.query(Users).filter(
        Users.application_email == recipient
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Recipient not found"
        )

    user_id = user.user_id

    # 4. Retrieve original email
    buffer = bytearray()

    async for chunk in request.stream():
        if len(buffer) + len(chunk) > MAX_EMAIL_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Email exceeds size limit"
            )

        buffer.extend(chunk)

    raw_email = bytes(buffer)

    if not raw_email:
        raise HTTPException(
            status_code=400,
            detail="Empty email"
        )

    # 5. Generate hash and check duplicates
    content_hash = hashlib.sha256(raw_email).hexdigest()

    existing_email = db.query(ApplicationEmail).filter(
        ApplicationEmail.user_id == user_id,
        ApplicationEmail.content_hash == content_hash
    ).first()

    if existing_email:
        return {
            "success": True,
            "duplicate": True,
            "email_id": str(existing_email.email_id)
        }

    # 6. Parse email
    parsed_email = parse_application_email(raw_email)

    email_id = uuid4()

    raw_email_path = (
        f"{user_id}/{email_id}/original.eml"
    )

    # 7. Upload original email
    bucket = supabase.storage.from_(EMAIL_BUCKET)

    bucket.upload(
        path=raw_email_path,
        file=raw_email,
        file_options={
            "content-type": "message/rfc822",
            "upsert": "false"
        }
    )

    # 8. Create database record
    application_email = ApplicationEmail(
        email_id=email_id,
        user_id=user_id,
        sender=sender,
        recipient=recipient,
        received_at=received_at,
        raw_email_path=raw_email_path,
        content_hash=content_hash,
        is_read=False,
        **parsed_email
    )

    try:
        db.add(application_email)
        db.commit()

    except IntegrityError:
        db.rollback()

        existing_email = db.query(ApplicationEmail).filter(
            ApplicationEmail.user_id == user_id,
            ApplicationEmail.content_hash == content_hash
        ).first()

        bucket.remove([raw_email_path])

        if existing_email:
            return {
                "success": True,
                "duplicate": True,
                "email_id": str(existing_email.email_id)
            }

        raise HTTPException(
            status_code=500,
            detail="Database integrity error"
        )

    except Exception:
        db.rollback()
        # Retain the original object for reconciliation.
        raise HTTPException(
            status_code=500,
            detail="Email storage requires reconciliation"
        )

    # 9. Confirm successful ingestion
    return {
        "success": True,
        "duplicate": False,
        "email_id": str(email_id)
    }

@app.get("/emails/account")
def get_email_account(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    # ── Retrieve User Information ──────────────────
    user = db.query(Users).filter(
        Users.user_id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # ── Generate User Initials ─────────────────────
    first_initial = (
        user.first_name or ""
    ).strip()[:1].upper()

    last_initial = (
        user.last_name or ""
    ).strip()[:1].upper()

    initials = first_initial + last_initial

    # ── Return Account Information ─────────────────
    return {
        "email_address": user.application_email,
        "initials": initials or "AJ"
    }

@app.get("/emails")
def get_emails(
    limit: int = Query(default=20, ge=1, le=50),
    unread_only: bool = False,
    q: str = Query(default="", max_length=250),
    days: str = "all",
    before_received_at: datetime | None = None,
    before_email_id: UUID | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    try:

        # ── Retrieve User Emails ────────────────────
        query = db.query(
            ApplicationEmail.email_id,
            ApplicationEmail.sender,
            ApplicationEmail.subject,
            ApplicationEmail.received_at,
            ApplicationEmail.is_read,

            func.left(
                func.coalesce(
                    ApplicationEmail.body_text, ""
                ),
                150
            ).label("preview")

        ).filter(
            ApplicationEmail.user_id == user_id
        )

        # ── Unread Email Filter ─────────────────────
        if unread_only:

            query = query.filter(
                ApplicationEmail.is_read.is_(False)
            )

        # ── Case-Insensitive Search ─────────────────
        search = q.strip()

        if search:

            search = (
                search.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )

            search_pattern = f"%{search}%"

            query = query.filter(
                or_(
                    ApplicationEmail.sender.ilike(
                        search_pattern,
                        escape="\\"
                    ),
                    ApplicationEmail.subject.ilike(
                        search_pattern,
                        escape="\\"
                    ),
                    ApplicationEmail.body_text.ilike(
                        search_pattern,
                        escape="\\"
                    )
                )
            )

        # ── Email Date Filter ───────────────────────
        if days in ("7", "30"):

            cutoff = (
                datetime.now(timezone.utc)
                - timedelta(days=int(days))
            )

            query = query.filter(
                ApplicationEmail.received_at >= cutoff
            )

        elif days not in ("all", ""):

            raise HTTPException(
                status_code=400,
                detail="Invalid date filter"
            )

        # ── Validate Pagination Cursor ──────────────
        if (
            (before_received_at is None)
            != (before_email_id is None)
        ):

            raise HTTPException(
                status_code=400,
                detail="Incomplete pagination cursor"
            )

        # ── Lazy Loading ────────────────────────────
        if before_received_at is not None:

            if before_received_at.utcoffset() is None:

                raise HTTPException(
                    status_code=400,
                    detail="Cursor must include a timezone"
                )

            query = query.filter(
                tuple_(
                    ApplicationEmail.received_at,
                    ApplicationEmail.email_id
                ) < tuple_(
                    before_received_at,
                    before_email_id
                )
            )

        # ── Sort Emails by Most Recent ──────────────
        emails = query.order_by(
            ApplicationEmail.received_at.desc(),
            ApplicationEmail.email_id.desc()
        ).limit(limit + 1).all()

        # ── Determine Additional Emails ─────────────
        has_more = len(emails) > limit

        emails = emails[:limit]

        # ── Generate Pagination Cursor ───────────────
        next_cursor = None

        if has_more:

            last_email = emails[-1]

            next_cursor = {
                "received_at": (
                    last_email.received_at.isoformat()
                ),
                "email_id": str(last_email.email_id)
            }

        # ── Format Email Information ────────────────
        items = [
            {
                "email_id": str(email.email_id),
                "sender": email.sender,
                "subject": email.subject,
                "preview": email.preview,
                "received_at": email.received_at.isoformat(),
                "is_read": email.is_read
            }
            for email in emails
        ]

        # ── Return Email Information ────────────────
        return {
            "items": items,
            "next_cursor": next_cursor
        }

    except HTTPException:
        raise

    except Exception as e:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve emails"
        )

def sanitize_email_html(html: str) -> str:

    if not html:
        return ""

    # ── Remove Unsafe HTML Elements ─────────────────
    soup = BeautifulSoup(html, "html.parser")

    for element in soup([
        "script",
        "iframe",
        "object",
        "embed",
        "form",
        "input",
        "meta",
        "link",
        "base",
        "svg",
        "style"
    ]):
        element.decompose()

    # ── Allowed HTML Elements ───────────────────────
    allowed_tags = [
        "html", "head", "body",
        "div", "span", "p", "br", "hr",
        "h1", "h2", "h3", "h4", "h5", "h6",
        "strong", "b", "em", "i", "u",
        "s", "small", "sub", "sup",
        "table", "thead", "tbody", "tfoot",
        "tr", "td", "th",
        "ul", "ol", "li",
        "a", "blockquote", "pre", "code",
        "center", "font"
    ]

    # ── Allowed HTML Attributes ─────────────────────
    allowed_attributes = {
        "*": [
            "style",
            "align",
            "valign",
            "width",
            "height",
            "title",
            "dir"
        ],
        "a": [
            "href"
        ],
        "table": [
            "border",
            "cellpadding",
            "cellspacing",
            "bgcolor"
        ],
        "td": [
            "colspan",
            "rowspan",
            "bgcolor"
        ],
        "th": [
            "colspan",
            "rowspan",
            "bgcolor"
        ],
        "font": [
            "color",
            "face",
            "size"
        ]
    }

    # ── Allowed CSS Properties ──────────────────────
    css_sanitizer = CSSSanitizer(
        allowed_css_properties=[
            "color",
            "background-color",
            "font-family",
            "font-size",
            "font-weight",
            "font-style",
            "line-height",
            "text-align",
            "text-decoration",
            "text-transform",
            "vertical-align",
            "letter-spacing",
            "width",
            "height",
            "max-width",
            "min-width",
            "padding",
            "padding-top",
            "padding-bottom",
            "padding-left",
            "padding-right",
            "margin",
            "margin-top",
            "margin-bottom",
            "margin-left",
            "margin-right",
            "border",
            "border-color",
            "border-width",
            "border-style",
            "border-radius",
            "border-collapse",
            "border-spacing",
            "white-space",
            "word-break",
            "overflow-wrap",
            "display"
        ]
    )

    # ── Sanitize Email HTML ─────────────────────────
    safe_html = bleach.clean(
        str(soup),
        tags=allowed_tags,
        attributes=allowed_attributes,
        protocols=["http", "https", "mailto"],
        css_sanitizer=css_sanitizer,
        strip=True,
        strip_comments=True
    )

    return safe_html

@app.get("/emails/{email_id}")
def get_full_email(
    email_id: UUID,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    # ── Retrieve Email Information ──────────────────
    email = db.query(
        ApplicationEmail.email_id,
        ApplicationEmail.sender,
        ApplicationEmail.recipient,
        ApplicationEmail.received_at,
        ApplicationEmail.is_read,
        ApplicationEmail.raw_email_path
    ).filter(
        ApplicationEmail.email_id == email_id,
        ApplicationEmail.user_id == user_id
    ).first()

    if not email:

        raise HTTPException(
            status_code=404,
            detail="Email not found"
        )

    try:

        # ── Download Original Email From Storage ────
        raw_email = supabase.storage.from_(
            EMAIL_BUCKET
        ).download(
            email.raw_email_path
        )

        # ── Validate Downloaded Email ───────────────
        if not raw_email:

            raise HTTPException(
                status_code=500,
                detail="Unable to retrieve original email"
            )

        # ── Parse Original Email ────────────────────
        parsed_email = parse_application_email(
            raw_email
        )

        # ── Sanitize Email HTML ─────────────────────
        safe_body_html = sanitize_email_html(
            parsed_email.get("body_html") or ""
        )

        # ── Return Complete Email Information ───────
        return {
            "email_id": str(email.email_id),

            "message_id": parsed_email.get(
                "message_id"
            ),

            "sender": email.sender,

            "recipient": email.recipient,

            "subject": parsed_email.get(
                "subject"
            ),

            "body_text": parsed_email.get(
                "body_text"
            ),

            "safe_body_html": safe_body_html,

            "headers": parsed_email.get(
                "headers", []
            ),

            "links": parsed_email.get(
                "links", []
            ),

            "attachments": parsed_email.get(
                "attachments", []
            ),

            "received_at": (
                email.received_at.isoformat()
            ),

            "is_read": email.is_read
        }

    except HTTPException:
        raise

    except Exception as e:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve full email"
        )

class EmailReadForm(BaseModel):

    is_read: bool


@app.patch("/emails/{email_id}/read")
def update_email_read_status(
    email_id: UUID,
    data: EmailReadForm,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    try:

        # ── Retrieve User Email ──────────────────────
        email = db.query(ApplicationEmail).filter(
            ApplicationEmail.email_id == email_id,
            ApplicationEmail.user_id == user_id
        ).first()

        if not email:

            raise HTTPException(
                status_code=404,
                detail="Email not found"
            )

        # ── Update Email Read Status ────────────────
        email.is_read = data.is_read

        # ── Save Changes ───────────────────────────
        db.commit()

        # ── Return Updated Email Status ─────────────
        return {
            "message": "Email status updated successfully",
            "email_id": str(email_id),
            "is_read": data.is_read
        }

    except HTTPException:
        raise

    except Exception as e:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update email status"
        )


# ============================================================
# CENTRALIZED ACCOUNT ROUTING REQUEST
# ============================================================

class AccountRouteRequest(BaseModel):

    selected_plan_id: UUID | None = None



# ============================================================
# CENTRALIZED ACCOUNT ROUTING ENTRY POINT
# ============================================================

@app.post("/account/route")
def route_account(

    payload: AccountRouteRequest,

    request: Request,

    response: Response,

    db: Session = Depends(get_db)

):

    _aj_trace('main.py:3139 route_account Assign', locals())
    response.headers["Cache-Control"] = (
        "private, no-store"
    )


    _aj_trace('main.py:3144 route_account Try', locals())
    try:

        # ── Validate Request Origin ─────────────────

        _aj_trace('main.py:3148 route_account Expr validate_account_routing_origin', locals())
        validate_account_routing_origin(
            request=request
        )


        # ── Independently Validate Authentication ──

        _aj_trace('main.py:3155 route_account Try', locals())
        try:

            _aj_trace('main.py:3157 route_account Assign get_checkout_user_id', locals())
            user_id = get_checkout_user_id(

                request=request,

                db=db

            )


        except HTTPException as exc:

            _aj_trace('main.py:3168 route_account If', locals())
            if exc.status_code != 401:

                _aj_trace('main.py:3170 route_account Raise', locals())
                raise


            _aj_trace('main.py:3173 route_account Expr db.rollback', locals())
            db.rollback()

            _aj_trace('main.py:3175 route_account Assign', locals())
            user_id = None


        # ── Authenticated Account Routing ──────────

        _aj_trace('main.py:3180 route_account If', locals())
        if user_id is not None:

            _aj_trace('main.py:3182 route_account Assign resolve_requested_destination', locals())
            route = resolve_requested_destination(

                db=db,

                user_id=user_id,

                payload=payload

            )


            _aj_trace('main.py:3193 route_account Expr db.commit', locals())
            db.commit()


            _aj_trace('main.py:3196 route_account Expr clear_routing_cookie', locals())
            clear_routing_cookie(
                response=response
            )


            _aj_trace('main.py:3201 route_account Return', locals())
            return {

                "success": True,

                **route

            }


        # ── Unauthenticated Routing Request ─────────

        _aj_trace('main.py:3212 route_account Assign create_account_routing_request', locals())
        routing_token = create_account_routing_request(

            db=db,

            payload=payload

        )


        _aj_trace('main.py:3221 route_account Expr db.commit', locals())
        db.commit()


        _aj_trace('main.py:3224 route_account Expr set_routing_cookie', locals())
        set_routing_cookie(

            response=response,

            routing_token=routing_token

        )


        _aj_trace('main.py:3233 route_account Return', locals())
        return {

            "success": True,

            "authenticated": False,

            "current_destination":
                payload.current_destination,

            "goal_destination":
                payload.goal_destination,

            "resolved_destination":
                "google",

            "action":
                "authentication_required"

        }


    except HTTPException:

        _aj_trace('main.py:3256 route_account Expr db.rollback', locals())
        db.rollback()

        _aj_trace('main.py:3258 route_account Raise', locals())
        raise


    except Exception:

        _aj_trace('main.py:3263 route_account Expr db.rollback', locals())
        db.rollback()

        _aj_trace('main.py:3265 route_account Expr', locals())
        traceback.print_exc()


        _aj_trace('main.py:3268 route_account Raise', locals())
        raise HTTPException(

            status_code=500,

            detail="Unable to determine account destination."

        )


# ============================================================
# SERVER-SIDE ACCOUNT ROUTING CONTINUATION
# ============================================================

@app.get("/account/route/continue")
def continue_account_route(

    request: Request,

    db: Session = Depends(get_db)

):

    _aj_trace('main.py:3290 continue_account_route Try', locals())
    try:

        # ── Independently Validate Authentication ──

        _aj_trace('main.py:3294 continue_account_route Assign get_checkout_user_id', locals())
        user_id = get_checkout_user_id(

            request=request,

            db=db

        )


        # ── Resume Original Routing Request ────────

        _aj_trace('main.py:3305 continue_account_route Assign resume_account_routing_request', locals())
        route = resume_account_routing_request(

            db=db,

            request=request,

            user_id=user_id

        )


        # ── Build Approved Frontend Destination ────

        _aj_trace('main.py:3318 continue_account_route Assign build_account_destination_url', locals())
        destination_url = (
            build_account_destination_url(
                route=route
            )
        )


        # ── Prepare Server-Side Redirect ───────────

        _aj_trace('main.py:3327 continue_account_route Assign', locals())
        response = RedirectResponse(

            url=destination_url,

            status_code=303

        )


        # ── Remove Consumed Routing Cookie ─────────

        _aj_trace('main.py:3338 continue_account_route Expr clear_routing_cookie', locals())
        clear_routing_cookie(
            response=response
        )


        # ── Prevent Caching And Referrer Leakage ───

        _aj_trace('main.py:3345 continue_account_route Assign', locals())
        response.headers["Cache-Control"] = (
            "private, no-store"
        )

        _aj_trace('main.py:3349 continue_account_route Assign', locals())
        response.headers["Referrer-Policy"] = (
            "no-referrer"
        )


        # ── Commit Single-Use Routing Consumption ──

        _aj_trace('main.py:3356 continue_account_route Expr db.commit', locals())
        db.commit()


        _aj_trace('main.py:3359 continue_account_route Return', locals())
        return response


    except HTTPException as exc:

        _aj_trace('main.py:3364 continue_account_route Expr db.rollback', locals())
        db.rollback()


        # ── Invalid Or Expired Continuation ─────────

        _aj_trace('main.py:3369 continue_account_route If', locals())
        if exc.status_code not in (
            400,
            401,
            403,
            404,
            409,
            410
        ):

            _aj_trace('main.py:3378 continue_account_route Raise', locals())
            raise


        _aj_trace('main.py:3381 continue_account_route Assign', locals())
        response = RedirectResponse(

            url=f"{FRONTEND_URL.rstrip('/')}/error.html",

            status_code=303

        )


        _aj_trace('main.py:3390 continue_account_route Expr clear_routing_cookie', locals())
        clear_routing_cookie(
            response=response
        )


        _aj_trace('main.py:3395 continue_account_route Assign', locals())
        response.headers["Cache-Control"] = (
            "private, no-store"
        )

        _aj_trace('main.py:3399 continue_account_route Assign', locals())
        response.headers["Referrer-Policy"] = (
            "no-referrer"
        )


        _aj_trace('main.py:3404 continue_account_route Return', locals())
        return response


    except Exception:

        _aj_trace('main.py:3409 continue_account_route Expr db.rollback', locals())
        db.rollback()

        _aj_trace('main.py:3411 continue_account_route Expr', locals())
        traceback.print_exc()


        _aj_trace('main.py:3414 continue_account_route Assign', locals())
        response = RedirectResponse(

            url=f"{FRONTEND_URL.rstrip('/')}/error.html",

            status_code=303

        )


        _aj_trace('main.py:3423 continue_account_route Expr clear_routing_cookie', locals())
        clear_routing_cookie(
            response=response
        )


        _aj_trace('main.py:3428 continue_account_route Assign', locals())
        response.headers["Cache-Control"] = (
            "private, no-store"
        )

        _aj_trace('main.py:3432 continue_account_route Assign', locals())
        response.headers["Referrer-Policy"] = (
            "no-referrer"
        )


        _aj_trace('main.py:3437 continue_account_route Return', locals())
        return response

# ============================================================
# WORKER FASTAPI SECTION
# ============================================================

WORKER_API_SECRET = os.getenv("WORKER_API_SECRET")

MAX_APPLICATION_ATTEMPTS = 3
MAX_CONSECUTIVE_JOB_FAILURES = 21

WORKER_LEASE_SECONDS = 300

APPLICATION_RETRY_DELAYS = {
    1: 300,
    2: 900
}


# ============================================================
# WORKER AUTHENTICATION
# ============================================================

# ============================================================
# WORKER REQUEST MODELS
# ============================================================

class WorkerClaimForm(BaseModel):

    worker_id: str = Field(
        min_length=1,
        max_length=100
    )


class WorkerAssignmentForm(BaseModel):

    user_id: str
    job_id: UUID
    claim_token: UUID

    worker_id: str = Field(
        min_length=1,
        max_length=100
    )


class WorkerResultForm(WorkerAssignmentForm):

    success: bool
    error: str | None = None

def authenticate_worker(request: Request):

    authorization = request.headers.get(
        "Authorization", ""
    )

    if not WORKER_API_SECRET:

        raise HTTPException(
            status_code=503,
            detail="Worker service not configured"
        )

    expected = f"Bearer {WORKER_API_SECRET}"

    if not secrets.compare_digest(
        authorization.encode(),
        expected.encode()
    ):

        raise HTTPException(
            status_code=401,
            detail="Unauthorized worker"
        )

# ============================================================
# CLAIM NEXT APPLICATION
# ============================================================


# ============================================================
# WORKER HEARTBEAT
# ============================================================

@app.post("/worker/heartbeat")
def worker_heartbeat(
    data: WorkerAssignmentForm,
    authenticated: None = Depends(authenticate_worker),
    db: Session = Depends(get_db)
):

    try:

        # ── Retrieve Worker Assignment ───────────────

        application = db.query(
            ApplicationQueue
        ).filter(
            ApplicationQueue.user_id == data.user_id,
            ApplicationQueue.job_id == data.job_id,
            ApplicationQueue.worker_id == data.worker_id,
            ApplicationQueue.claim_token == data.claim_token
        ).with_for_update().first()

        if not application:

            raise HTTPException(
                status_code=409,
                detail="Invalid worker assignment"
            )

        # ── Extend Worker Lease ──────────────────────

        current_time = db.query(func.now()).scalar()

        application.locked_until = (
            current_time
            + timedelta(seconds=WORKER_LEASE_SECONDS)
        )

        locked_until = application.locked_until.isoformat()

        db.commit()

        return {
            "success": True,
            "locked_until": locked_until
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update worker heartbeat"
        )

# ============================================================
# PROCESS APPLICATION RESULT
# ============================================================


# ── Format Worker Application ────────────────────────

def format_worker_application(application, job):

    return {
        "user_id": application.user_id,
        "job_id": str(application.job_id),
        "company_name": job.company_name,
        "company_position": job.company_position,
        "url": job.url,
        "attempt_count": application.attempt_count,
        "claim_token": str(application.claim_token),
        "worker_id": application.worker_id
    }



# ============================================================
# CLAIM PRODUCTION APPLICATION
# ============================================================

@app.post("/worker/claim")
def claim_application(

    data: WorkerClaimForm,

    authenticated: None = Depends(authenticate_worker),

    db: Session = Depends(get_db)

):

    try:

        # ── Serialize Worker Claim Requests ─────────

        db.execute(
            text("""

                SELECT pg_advisory_xact_lock(

                    hashtextextended(:worker_id, 0)

                )

            """),
            {"worker_id": data.worker_id}
        )


        # ── Recover Existing Worker Assignment ──────

        existing_assignment = (

            db.query(ApplicationQueue, Jobs)

            .join(

                Jobs,

                Jobs.job_id == ApplicationQueue.job_id

            )

            .filter(

                ApplicationQueue.worker_id == data.worker_id,

                ApplicationQueue.claim_token.is_not(None)

            )

            .first()

        )


        if existing_assignment is not None:

            application, job = existing_assignment


            # Existing assignments may already be running.
            # Do not create another attempt or claim token.

            application_data = format_worker_application(

                application,

                job

            )


            db.commit()


            return application_data


        # ── Retrieve Candidate Applications ──────────

        from financial_service import FINANCIAL_EVENTS


        candidate = db.execute(
            text("""

                SELECT

                    q.user_id,

                    q.job_id

                FROM public.application_queue AS q

                JOIN public.jobs AS j

                    ON j.job_id = q.job_id

                JOIN public.user_jobs AS uj

                    ON uj.user_id = q.user_id

                    AND uj.job_id = q.job_id

                JOIN public.user_application_allowances AS a

                    ON a.allowance_id = uj.allowance_id

                JOIN public.user_subscriptions AS s

                    ON s.subscription_id = a.subscription_id

                    AND s.user_id = q.user_id

                WHERE j.is_active = true

                AND uj.status = 'queued'

                AND uj.swipe_refunded_at IS NULL

                AND uj.refund_allowance_id IS NULL

                AND a.swipes_used > 0

                AND q.attempt_count < :max_attempts

                AND q.next_attempt_at <= clock_timestamp()

                AND q.claim_token IS NULL

                AND (

                    q.worker_id IS NULL

                    OR q.worker_id = :worker_id

                )

                AND s.status = 'active'

                AND s.started_at <= clock_timestamp()

                AND s.billing_period_start <= clock_timestamp()

                AND s.billing_period_end > clock_timestamp()

                AND s.paid_through > clock_timestamp()

                AND EXISTS (

                    SELECT 1

                    FROM public.payments AS p

                    WHERE p.subscription_id = s.subscription_id

                    AND p.plan_revision = s.plan_revision

                    AND p.status = 'succeeded'

                    AND p.financial_access_blocked = false

                    AND p.financial_verified_at IS NOT NULL

                    AND p.refunded_amount_cents = 0

                    AND p.paid_at IS NOT NULL

                    AND p.paid_at <= clock_timestamp()

                    AND p.stripe_payment_intent_id IS NOT NULL

                    AND p.stripe_charge_id IS NOT NULL

                    AND p.billing_period_start <= clock_timestamp()

                    AND p.billing_period_end > clock_timestamp()

                )

                AND NOT EXISTS (

                    SELECT 1

                    FROM public.stripe_webhook_events AS e

                    WHERE e.livemode = true

                    AND e.status IN ('pending', 'failed')

                    AND e.event_type = ANY(:financial_events)

                    AND (

                        e.financial_charge_id IS NULL

                        OR EXISTS (

                            SELECT 1

                            FROM public.payments AS fp

                            WHERE fp.subscription_id =
                                s.subscription_id

                            AND fp.stripe_charge_id =
                                e.financial_charge_id

                        )

                    )

                )

                ORDER BY

                    (q.worker_id = :worker_id)
                        DESC NULLS LAST,

                    q.queued_at ASC,

                    q.user_id ASC,

                    q.job_id ASC

                LIMIT 1

                FOR UPDATE OF j SKIP LOCKED

            """),
            {

                "worker_id": data.worker_id,

                "max_attempts": MAX_APPLICATION_ATTEMPTS,

                "financial_events": sorted(FINANCIAL_EVENTS)

            }
        ).mappings().one_or_none()


        # ── No Financially Eligible Applications ─────

        if candidate is None:

            db.rollback()

            return Response(status_code=204)


        # ── Retrieve Locked Job ──────────────────────

        job = (

            db.query(Jobs)

            .filter(

                Jobs.job_id == candidate["job_id"],

                Jobs.is_active.is_(True)

            )

            .with_for_update()

            .first()

        )


        if job is None:

            db.rollback()

            return Response(status_code=204)


        # ── Retrieve And Lock Queue Entry ────────────

        application = (

            db.query(ApplicationQueue)

            .filter(

                ApplicationQueue.user_id ==
                    candidate["user_id"],

                ApplicationQueue.job_id ==
                    candidate["job_id"],

                ApplicationQueue.claim_token.is_(None),

                ApplicationQueue.attempt_count <
                    MAX_APPLICATION_ATTEMPTS,

                ApplicationQueue.next_attempt_at <=
                    func.clock_timestamp(),

                or_(

                    ApplicationQueue.worker_id.is_(None),

                    ApplicationQueue.worker_id ==
                        data.worker_id

                )

            )

            .with_for_update(skip_locked=True)

            .first()

        )


        if application is None:

            db.rollback()

            return Response(status_code=204)


        # ── Retrieve And Lock Application History ────

        user_job = (

            db.query(UserJobs)

            .filter(

                UserJobs.user_id == application.user_id,

                UserJobs.job_id == application.job_id,

                UserJobs.status == "queued",

                UserJobs.swipe_refunded_at.is_(None),

                UserJobs.refund_allowance_id.is_(None)

            )

            .with_for_update(skip_locked=True)

            .first()

        )


        if user_job is None:

            db.rollback()

            return Response(status_code=204)


        # ── Reverify Current Financial Eligibility ───

        if not is_production_worker_eligible(

            db=db,

            user_id=application.user_id,

            allowance_id=user_job.allowance_id

        ):

            db.rollback()

            return Response(status_code=204)


        # ── Retrieve Current Database Time ───────────

        current_time = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()


        # ── Assign Application To Worker ─────────────

        application.worker_id = data.worker_id

        application.claim_token = uuid4()

        application.locked_until = None


        # ── Record New Application Attempt ───────────

        application.attempt_count += 1


        if application.first_attempt_at is None:

            application.first_attempt_at = current_time


        application.last_attempt_at = current_time


        # ── Synchronize Application History ──────────

        user_job.attempt_count = application.attempt_count

        user_job.first_attempt_at = (

            application.first_attempt_at

        )

        user_job.last_attempt_at = (

            application.last_attempt_at

        )


        # ── Prepare Worker Response ──────────────────

        application_data = format_worker_application(

            application,

            job

        )


        # ── Commit Worker Assignment ─────────────────

        db.commit()


        print(

            f"New application assigned to "

            f"{data.worker_id}"

        )


        return application_data


    except HTTPException:

        db.rollback()

        raise


    except Exception:

        db.rollback()

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail="Unable to claim application"

        )



# ============================================================
# REFUND PRODUCTION APPLICATION CREDIT
# ============================================================

def refund_application_swipe(db, user_job, current_time):

    # ── Require Permanently Rejected Application ───

    if user_job.status != "rejected":

        return False


    # ── Prevent Duplicate Refunds ──────────────────

    if (

        user_job.swipe_refunded_at is not None

        or user_job.refund_allowance_id is not None

    ):

        return False


    # ── Require Originally Consumed Credit ─────────

    if user_job.allowance_id is None:

        return False


    # ── Retrieve And Lock Original Allowance ────────

    allowance = (

        db.query(UserApplicationAllowances)

        .filter(

            UserApplicationAllowances.allowance_id
                == user_job.allowance_id

        )

        .with_for_update()

        .first()

    )


    if allowance is None:

        raise RuntimeError(
            "Original application allowance not found."
        )


    # ── Verify Allowance Ownership ──────────────────

    ownership_verified = db.execute(

        text("""

            SELECT EXISTS (

                SELECT 1

                FROM public.user_subscriptions

                WHERE subscription_id = :subscription_id

                AND user_id = :user_id

            )

        """),

        {

            "subscription_id": allowance.subscription_id,

            "user_id": user_job.user_id

        }

    ).scalar_one()


    if ownership_verified is not True:

        raise RuntimeError(
            "Application allowance ownership mismatch."
        )


    # ── Retrieve Actual Refund Time ─────────────────

    refund_time = db.execute(

        text("SELECT clock_timestamp()")

    ).scalar_one()


    # ── Verify Original Allowance Period ────────────

    if refund_time < allowance.period_start:

        raise RuntimeError(
            "Original allowance has not started."
        )


    if allowance.retired_at is not None:

        return False


    if refund_time >= allowance.period_end:

        return False


    current_revision = db.execute(
        text("""

            SELECT plan_revision

            FROM public.user_subscriptions

            WHERE subscription_id = :subscription_id

            AND user_id = :user_id

        """),
        {
            "subscription_id": allowance.subscription_id,
            "user_id": user_job.user_id
        }
    ).scalar_one()


    if allowance.plan_revision != current_revision:

        return False


    # ── Prevent Excessive Credit Refunds ─────────────

    if allowance.swipes_refunded >= allowance.swipes_used:

        raise RuntimeError(
            "Application credit refund limit exceeded."
        )


    # ── Refund Original Application Credit ─────────

    allowance.swipes_refunded += 1

    allowance.updated_at = refund_time

    user_job.refund_allowance_id = allowance.allowance_id

    user_job.swipe_refunded_at = refund_time


    return True

# ── Process Application Result ──────────────────────

@app.post("/worker/result")
def process_application_result(
    data: WorkerResultForm,
    authenticated: None = Depends(authenticate_worker),
    db: Session = Depends(get_db)
):

    try:

        # ── Prevent Duplicate Result Processing ───────

        existing_result = db.execute(
            text("""
                INSERT INTO public.application_attempt_results (
                    claim_token,
                    user_id,
                    job_id,
                    worker_id,
                    success,
                    error
                )
                VALUES (
                    :claim_token,
                    :user_id,
                    :job_id,
                    :worker_id,
                    :success,
                    :error
                )
                ON CONFLICT (claim_token)
                DO NOTHING
                RETURNING claim_token
            """),
            {
                "claim_token": data.claim_token,
                "user_id": data.user_id,
                "job_id": data.job_id,
                "worker_id": data.worker_id,
                "success": data.success,
                "error": data.error
            }
        ).first()

        # This attempt has already been processed.

        if existing_result is None:

            previous_result = (
                db.query(ApplicationAttemptResults)
                .filter(
                    ApplicationAttemptResults.claim_token ==
                    data.claim_token
                )
                .first()
            )

            # Verify that the repeated result matches.

            if (
                previous_result is None
                or previous_result.user_id != data.user_id
                or previous_result.job_id != data.job_id
                or previous_result.worker_id != data.worker_id
                or previous_result.success != data.success
                or previous_result.error != data.error
            ):

                raise HTTPException(
                    status_code=409,
                    detail="Conflicting application result"
                )

            db.rollback()

            return {
                "success": True,
                "duplicate": True
            }

        # ── Retrieve Job ─────────────────────────────

        job = (
            db.query(Jobs)
            .filter(
                Jobs.job_id == data.job_id
            )
            .with_for_update()
            .first()
        )

        if job is None:

            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )

        # ── Verify Worker Assignment ─────────────────

        application = (
            db.query(ApplicationQueue)
            .filter(
                ApplicationQueue.user_id == data.user_id,
                ApplicationQueue.job_id == data.job_id,
                ApplicationQueue.worker_id == data.worker_id,
                ApplicationQueue.claim_token == data.claim_token
            )
            .with_for_update()
            .first()
        )

        if application is None:

            raise HTTPException(
                status_code=409,
                detail="Invalid worker assignment"
            )

        # ── Retrieve User Application ────────────────

        user_job = (
            db.query(UserJobs)
            .filter(
                UserJobs.user_id == data.user_id,
                UserJobs.job_id == data.job_id
            )
            .with_for_update()
            .first()
        )

        if user_job is None:

            raise HTTPException(
                status_code=404,
                detail="User application not found"
            )

        if user_job.status != "queued":

            raise HTTPException(
                status_code=409,
                detail="Application is no longer queued"
            )

        current_time = db.query(func.now()).scalar()

        # ── Synchronize Application History ──────────

        user_job.attempt_count = application.attempt_count
        user_job.first_attempt_at = application.first_attempt_at
        user_job.last_attempt_at = application.last_attempt_at
        user_job.last_error = data.error

        swipe_refunded = False
        inactive_applications_removed = 0

        # ── Successful Application ──────────────────

        if data.success:

            # Update user_jobs.

            user_job.status = "submitted"
            user_job.submitted_at = current_time
            user_job.rejection_reason = None
            user_job.last_error = None
            user_job.next_attempt_at = None

            # Update jobs.

            job.successful_applications += 1
            job.consecutive_failed_attempts = 0

            # Remove from application_queue.

            db.delete(application)

            application_status = "submitted"

        # ── Failed Application ──────────────────────

        else:

            # Record the failed attempt.

            application.last_error = data.error

            # Update global job counters.

            job.consecutive_failed_attempts += 1
            job.total_failed_attempts += 1

            # ── Deactivate Unreliable Job ─────────────

            if (
                job.is_active
                and job.consecutive_failed_attempts >=
                MAX_CONSECUTIVE_JOB_FAILURES
            ):

                job.is_active = False
                job.deactivated_at = current_time

                job.deactivation_reason = (
                    "max_consecutive_failures"
                )

            # ── Permanently Failed Application ───────

            if (
                application.attempt_count >=
                MAX_APPLICATION_ATTEMPTS
                or not job.is_active
            ):

                user_job.status = "rejected"
                user_job.next_attempt_at = None

                if not job.is_active:

                    user_job.rejection_reason = "job_inactive"

                else:

                    user_job.rejection_reason = (
                        "application_failed"
                    )

                # Refund the user's swipe.

                swipe_refunded = refund_application_swipe(
                    db=db,
                    user_job=user_job,
                    current_time=current_time
                )

                # Remove from application_queue.

                db.delete(application)

                application_status = "rejected"

            # ── Schedule Another Attempt ─────────────

            else:

                application.next_attempt_at = current_time
                user_job.next_attempt_at = current_time

                application.worker_id = data.worker_id
                application.claim_token = None
                application.locked_until = None

                application_status = "queued"

        # ── Clean Up Inactive Job Applications ───────

        if not job.is_active:

            db.flush()

            inactive_applications = (
                db.query(ApplicationQueue, UserJobs)
                .join(
                    UserJobs,
                    (
                        UserJobs.user_id ==
                        ApplicationQueue.user_id
                    ) & (
                        UserJobs.job_id ==
                        ApplicationQueue.job_id
                    )
                )
                .filter(
                    ApplicationQueue.job_id == job.job_id,
                    ApplicationQueue.claim_token.is_(None),
                    UserJobs.status == "queued"
                )
                .order_by(
                    ApplicationQueue.user_id.asc()
                )
                .with_for_update(
                    of=(ApplicationQueue, UserJobs)
                )
                .all()
            )

            for queued_application, queued_user_job in (
                inactive_applications
            ):

                # Reject the queued application.

                queued_user_job.status = "rejected"

                queued_user_job.rejection_reason = (
                    "job_inactive"
                )

                queued_user_job.next_attempt_at = None

                # Refund the user's swipe.

                refund_application_swipe(
                    db=db,
                    user_job=queued_user_job,
                    current_time=current_time
                )

                # Remove from application_queue.

                db.delete(queued_application)

                inactive_applications_removed += 1

        # ── Prepare Response ─────────────────────────

        result = {
            "success": True,
            "duplicate": False,
            "application_status": application_status,
            "attempt_count": user_job.attempt_count,
            "swipe_refunded": swipe_refunded,
            "job_is_active": job.is_active,
            "consecutive_failed_attempts": (
                job.consecutive_failed_attempts
            ),
            "total_failed_attempts": (
                job.total_failed_attempts
            ),
            "successful_applications": (
                job.successful_applications
            ),
            "inactive_applications_removed": (
                inactive_applications_removed
            )
        }

        # ── Commit All Database Changes ──────────────

        db.commit()

        print("==============================================")
        print("Application result successfully processed")
        print(f"Worker: {data.worker_id}")
        print(f"User ID: {data.user_id}")
        print(f"Job ID: {data.job_id}")
        print(f"Result: {result}")
        print("==============================================")

        return result

    except HTTPException:

        db.rollback()

        raise

    except Exception:

        db.rollback()

        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Unable to process application result"
        )

@app.get("/apply/jobs")
def get_apply_jobs(
    response: Response,
    states: list[str] = Query(...),
    industry: str = Query(...),
    niches: list[str] = Query(...),
    levels: list[str] = Query(...),
    cursor_created_at: datetime | None = Query(None),
    cursor_job_id: UUID | None = Query(None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    response.headers["Cache-Control"] = "private, no-store"

    BATCH_SIZE = 20

    # ── Normalize Filters ──────────────────────────

    states = list(dict.fromkeys(
        state.strip()
        for state in states
        if state.strip()
    ))

    industry = industry.strip()

    niches = list(dict.fromkeys(
        niche.strip()
        for niche in niches
        if niche.strip()
    ))

    levels = list(dict.fromkeys(
        level.strip()
        for level in levels
        if level.strip()
    ))

    # ── Validate Filters ───────────────────────────

    if not states or any(
        state not in APPLY_STATES
        for state in states
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid state selection."
        )

    if industry not in INDUSTRY_NICHES:
        raise HTTPException(
            status_code=400,
            detail="Invalid industry selection."
        )

    if not niches or any(
        niche not in INDUSTRY_NICHES[industry]
        for niche in niches
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid niche selection."
        )

    if not levels or any(
        level not in APPLY_LEVELS
        for level in levels
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid level selection."
        )

    # ── Validate Pagination Cursor ─────────────────

    if (
        (cursor_created_at is None)
        != (cursor_job_id is None)
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid pagination cursor."
        )

    if (
        cursor_created_at is not None
        and cursor_created_at.utcoffset() is None
    ):
        raise HTTPException(
            status_code=400,
            detail="Cursor timestamp must include a timezone."
        )

    # ── Exclude Previously Swiped Jobs ──────────────

    already_swiped = (
        db.query(UserJobs.job_id)
        .filter(
            UserJobs.user_id == user_id,
            UserJobs.job_id == Jobs.job_id
        )
        .exists()
    )

    # ── Retrieve Matching Jobs ─────────────────────

    query = (
        db.query(
            Jobs.job_id,
            Jobs.company_name,
            Jobs.state,
            Jobs.company_position,
            Jobs.level,
            Jobs.industry,
            Jobs.niches,
            Jobs.created_at
        )
        .filter(
            Jobs.is_active.is_(True),
            Jobs.state.overlap(states),
            Jobs.industry == industry,
            Jobs.niches.overlap(niches),
            Jobs.level.overlap(levels),
            ~already_swiped
        )
    )

    # ── Apply Cursor Pagination ────────────────────

    if cursor_created_at is not None:

        query = query.filter(
            tuple_(
                Jobs.created_at,
                Jobs.job_id
            ) < tuple_(
                cursor_created_at,
                cursor_job_id
            )
        )

    # ── Retrieve Batch ─────────────────────────────

    results = (
        query
        .order_by(
            Jobs.created_at.desc(),
            Jobs.job_id.desc()
        )
        .limit(BATCH_SIZE + 1)
        .all()
    )

    has_more = len(results) > BATCH_SIZE

    jobs = [
        {
            "job_id": str(job.job_id),
            "company_name": job.company_name,
            "state": job.state,
            "company_position": job.company_position,
            "level": job.level,
            "industry": job.industry,
            "niches": job.niches,
            "created_at": job.created_at.isoformat()
        }
        for job in results[:BATCH_SIZE]
    ]

    # ── Generate Next Cursor ───────────────────────

    next_cursor = None

    if has_more and jobs:

        next_cursor = {
            "created_at": jobs[-1]["created_at"],
            "job_id": jobs[-1]["job_id"]
        }

    return {
        "jobs": jobs,
        "count": len(jobs),
        "has_more": has_more,
        "next_cursor": next_cursor
    }

class ValidateApplyJobsRequest(BaseModel):
    job_ids: list[UUID] = Field(max_length=25)

@app.post("/apply/jobs/validate")
def validate_apply_jobs(
    payload: ValidateApplyJobsRequest,
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    response.headers["Cache-Control"] = "private, no-store"

    job_ids = list(dict.fromkeys(payload.job_ids))

    if not job_ids:
        return {
            "valid_job_ids": [],
            "invalid_job_ids": []
        }

    already_swiped = db.query(UserJobs.job_id).filter(
        UserJobs.user_id == user_id,
        UserJobs.job_id == Jobs.job_id
    ).exists()

    results = db.query(Jobs.job_id).filter(
        Jobs.job_id.in_(job_ids),
        Jobs.is_active.is_(True),
        ~already_swiped
    ).all()

    valid_ids = {str(row.job_id) for row in results}

    return {
        "valid_job_ids": [
            str(job_id)
            for job_id in job_ids
            if str(job_id) in valid_ids
        ],
        "invalid_job_ids": [
            str(job_id)
            for job_id in job_ids
            if str(job_id) not in valid_ids
        ]
    }

@app.get("/apply/stats")
def get_apply_stats(
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    response.headers["Cache-Control"] = "private, no-store"

    results = (
        db.query(
            UserJobs.status,
            func.count(UserJobs.job_id).label("count")
        )
        .filter(
            UserJobs.user_id == user_id,
            UserJobs.status.in_([
                "submitted",
                "queued",
                "rejected"
            ])
        )
        .group_by(UserJobs.status)
        .all()
    )

    stats = {
        "submitted": 0,
        "queued": 0,
        "rejected": 0
    }

    for row in results:
        status = (
            row.status.value
            if hasattr(row.status, "value")
            else row.status
        )

        if status in stats:
            stats[status] = row.count

    return {
        "total": sum(stats.values()),
        **stats
    }

class ApplySwipeRequest(BaseModel):
    job_id: UUID
    direction: Literal["left", "right"]


@app.post("/apply/swipe")
def process_apply_swipe(

    payload: ApplySwipeRequest,

    response: Response,

    user_id: str = Depends(get_current_user_id),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = "private, no-store"


    try:

        # ── Serialize User Operations ─────────────────

        locked_user = db.execute(
            text("""
                SELECT user_id

                FROM public.users

                WHERE user_id = :user_id

                FOR UPDATE
            """),
            {
                "user_id": user_id
            }
        ).scalar_one_or_none()


        if locked_user is None:

            raise HTTPException(
                status_code=404,
                detail="User not found."
            )


        # ── Lock And Validate Job ─────────────────────

        job = (

            db.query(Jobs)

            .filter(
                Jobs.job_id == payload.job_id
            )

            .with_for_update()

            .first()

        )


        if job is None:

            raise HTTPException(
                status_code=404,
                detail="Job not found."
            )


        # ── Prevent Duplicate Swipes ─────────────────

        existing = (

            db.query(UserJobs)

            .filter(

                UserJobs.user_id == user_id,

                UserJobs.job_id == payload.job_id

            )

            .first()

        )


        if existing is not None:

            db.rollback()

            return {

                "success": True,

                "already_swiped": True,

                "job_id": str(payload.job_id)

            }


        # ── Validate Active Job ──────────────────────

        if payload.direction == "right" and not job.is_active:

            raise HTTPException(

                status_code=409,

                detail="This job is no longer available."

            )


        # ── Initialize Credit Information ─────────────

        credit = None


        # ── Left Swipe ───────────────────────────────

        if payload.direction == "left":

            current_time = db.execute(
                text("SELECT clock_timestamp()")
            ).scalar_one()


            user_job = UserJobs(

                user_id=user_id,

                job_id=payload.job_id,

                status="swipe_rejected",

                swiped_at=current_time,

                next_attempt_at=None,

                allowance_id=None

            )


            db.add(user_job)


        # ── Right Swipe ──────────────────────────────

        else:

            # ── Verify And Consume Application Credit ─

            credit = consume_production_application_credit(

                db=db,

                user_id=user_id

            )


            if not credit["consumed"]:

                if credit["reason"] == "subscription_ineligible":

                    raise HTTPException(

                        status_code=402,

                        detail={

                            "code": "subscription_ineligible",

                            "message": (
                                "An eligible paid subscription "
                                "is required to apply for jobs."
                            ),

                            "remaining_swipes": 0

                        }

                    )


                if credit["reason"] == "allowance_exhausted_or_expired":

                    raise HTTPException(

                        status_code=409,

                        detail={

                            "code": "allowance_exhausted_or_expired",

                            "message": (
                                "No application credits are "
                                "currently available."
                            ),

                            "remaining_swipes": 0

                        }

                    )


                raise RuntimeError(
                    "Unexpected application credit response."
                )


            # ── Retrieve Application Timestamp ────────

            current_time = db.execute(
                text("SELECT clock_timestamp()")
            ).scalar_one()


            # ── Create Application History ────────────

            user_job = UserJobs(

                user_id=user_id,

                job_id=payload.job_id,

                status="queued",

                swiped_at=current_time,

                attempt_count=0,

                next_attempt_at=current_time,

                allowance_id=credit["allowance_id"]

            )


            db.add(user_job)


            # ── Insert Parent Before Queue Entry ──────

            db.flush()


            # ── Create Application Queue Entry ────────

            queue_entry = ApplicationQueue(

                user_id=user_id,

                job_id=payload.job_id,

                queued_at=current_time,

                attempt_count=0,

                next_attempt_at=current_time

            )


            db.add(queue_entry)


        # ── Prepare Successful Response ──────────────

        result = {

            "success": True,

            "already_swiped": False,

            "job_id": str(payload.job_id),

            "direction": payload.direction,

            "credit_consumed": (
                credit is not None
                and credit["consumed"]
            )

        }


        # ── Include Updated Application Balance ──────

        if credit is not None:

            result.update({

                "weekly_swipe_limit":
                    credit["weekly_swipe_limit"],

                "swipes_used":
                    credit["swipes_used"],

                "swipes_refunded":
                    credit["swipes_refunded"],

                "remaining_swipes":
                    credit["remaining_swipes"]

            })


        # ── Commit Entire Application Transaction ─────

        db.commit()


        return result


    except HTTPException:

        db.rollback()

        raise


    except Exception:

        db.rollback()

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail="Unable to process swipe."

        )



# ============================================================
# RESTRICT SANDBOX APPLICATION ACCESS
# ============================================================

def require_sandbox_application_user(user_id: str):

    allowed_user = os.getenv(
        "SANDBOX_APPLICATION_TEST_USER_ID"
    )

    if (
        not allowed_user
        or user_id != allowed_user
    ):

        raise HTTPException(
            status_code=403,
            detail="Sandbox application access denied."
        )


# ============================================================
# RETRIEVE SANDBOX WEEKLY ALLOWANCE
# ============================================================

@app.get("/sandbox/apply/allowance")
def get_sandbox_apply_allowance(
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    response.headers["Cache-Control"] = "private, no-store"

    require_sandbox_application_user(user_id)

    try:

        result = get_sandbox_application_allowance(
            db=db,
            user_id=user_id
        )

        db.commit()

        return result

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()

        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve application allowance."
        )


# ============================================================
# PROCESS SANDBOX SWIPE
# ============================================================

@app.post("/sandbox/apply/swipe")
def process_sandbox_swipe(
    payload: ApplySwipeRequest,
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    response.headers["Cache-Control"] = "private, no-store"

    require_sandbox_application_user(user_id)

    try:

        result = process_sandbox_application_swipe(
            db=db,
            user_id=user_id,
            job_id=payload.job_id,
            direction=payload.direction
        )

        db.commit()

        return result

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()

        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Unable to process sandbox swipe."
        )


# ============================================================
# RETRIEVE PRODUCTION APPLICATION ALLOWANCE
# ============================================================

@app.get("/apply/allowance")
def get_apply_allowance(

    response: Response,

    user_id: str = Depends(get_current_user_id),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = (

        "private, no-store"

    )


    try:

        # ── Retrieve User Application Allowance ──────

        allowance = get_production_application_allowance(

            db=db,

            user_id=user_id

        )


        # ── Commit Any Newly Created Weekly Allowance ─

        db.commit()


        # ── Return Application Credit Information ────

        return {

            "success": True,

            **allowance

        }


    except HTTPException:

        db.rollback()

        raise


    except Exception:

        db.rollback()

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail="Unable to retrieve application allowance."

        )

class ApplyFiltersRequest(BaseModel):
    apply_state: list[str] = Field(
        min_length=1,
        max_length=len(APPLY_STATES)
    )

    apply_industry: str = Field(
        min_length=1,
        max_length=100
    )

    apply_niche: list[str] = Field(
        min_length=1,
        max_length=max(
            len(niches)
            for niches in INDUSTRY_NICHES.values()
        )
    )

    apply_level: list[str] = Field(
        min_length=1,
        max_length=len(APPLY_LEVELS)
    )

# ============================================================
# GET APPLY FILTERS
# ============================================================

@app.get("/apply/filters")
def get_apply_filters(
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    response.headers["Cache-Control"] = "private, no-store"

    user = (
        db.query(
            Users.user_state,
            Users.apply_state,
            Users.apply_industry,
            Users.apply_niche,
            Users.apply_level
        )
        .filter(Users.user_id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    # ── State ──────────────────────────────────────

    states = [
        state for state in APPLY_STATES
        if state in (user.apply_state or [])
    ]

    if not states and user.user_state in APPLY_STATES:
        states = [user.user_state]

    # ── Industry ───────────────────────────────────

    industry = user.apply_industry

    if industry not in INDUSTRY_NICHES:
        industry = DEFAULT_INDUSTRY

    # ── Niches ─────────────────────────────────────

    available_niches = INDUSTRY_NICHES[industry]

    niches = [
        niche for niche in available_niches
        if niche in (user.apply_niche or [])
    ]

    if not niches:
        niches = list(available_niches)

    # ── Levels ─────────────────────────────────────

    levels = [
        level for level in APPLY_LEVELS
        if level in (user.apply_level or [])
    ]

    if not levels:
        levels = list(APPLY_LEVELS)

    # ── Return Filters and Options ─────────────────

    return {
        "user_id": user_id,
        "filters": {
            "apply_state": states,
            "apply_industry": industry,
            "apply_niche": niches,
            "apply_level": levels
        },
        "options": {
            "states": APPLY_STATES,
            "industries": list(INDUSTRY_NICHES.keys()),
            "industry_niches": INDUSTRY_NICHES,
            "levels": APPLY_LEVELS
        }
    }


# ============================================================
# UPDATE APPLY FILTERS
# ============================================================

@app.put("/apply/filters")
def update_apply_filters(
    payload: ApplyFiltersRequest,
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    response.headers["Cache-Control"] = "private, no-store"

    try:

        # ── Normalize Filters ──────────────────────

        states = list(dict.fromkeys(
            state.strip()
            for state in payload.apply_state
            if state.strip()
        ))

        industry = payload.apply_industry.strip()

        niches = list(dict.fromkeys(
            niche.strip()
            for niche in payload.apply_niche
            if niche.strip()
        ))

        levels = list(dict.fromkeys(
            level.strip()
            for level in payload.apply_level
            if level.strip()
        ))

        # ── Validate States ────────────────────────

        if not states or any(
            state not in APPLY_STATES
            for state in states
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid state selection."
            )

        # ── Validate Industry ──────────────────────

        if industry not in INDUSTRY_NICHES:
            raise HTTPException(
                status_code=400,
                detail="Invalid industry selection."
            )

        # ── Validate Niches ─────────────────────────

        available_niches = INDUSTRY_NICHES[industry]

        if not niches or any(
            niche not in available_niches
            for niche in niches
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid niche selection."
            )

        # ── Validate Levels ─────────────────────────

        if not levels or any(
            level not in APPLY_LEVELS
            for level in levels
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid level selection."
            )

        # ── Maintain Consistent Ordering ─────────────

        states = [
            state for state in APPLY_STATES
            if state in states
        ]

        niches = [
            niche for niche in available_niches
            if niche in niches
        ]

        levels = [
            level for level in APPLY_LEVELS
            if level in levels
        ]

        # ── Update User Filters ─────────────────────

        updated = (
            db.query(Users)
            .filter(Users.user_id == user_id)
            .update(
                {
                    Users.apply_state: states,
                    Users.apply_industry: industry,
                    Users.apply_niche: niches,
                    Users.apply_level: levels
                },
                synchronize_session=False
            )
        )

        if updated == 0:
            raise HTTPException(
                status_code=404,
                detail="User not found."
            )

        db.commit()

        return {
            "success": True,
            "filters": {
                "apply_state": states,
                "apply_industry": industry,
                "apply_niche": niches,
                "apply_level": levels
            }
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Unable to update filters."
        )


# ============================================================
# APPLICATIONS FASTAPI SECTION
# ============================================================

@app.get("/applications")
def get_applications(
    response: Response,

    limit: int = Query(default=20, ge=1, le=50),

    status: Literal[
        "all",
        "submitted",
        "queued",
        "rejected"
    ] = "all",

    sort: Literal[
        "recent",
        "oldest",
        "company_asc",
        "company_desc"
    ] = "recent",

    q: str = Query(default="", max_length=250),

    before_swiped_at: datetime | None = None,
    before_job_id: UUID | None = None,
    before_company_name: str | None = None,

    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    response.headers["Cache-Control"] = "private, no-store"

    try:

        # ── Company Sorting Expression ──────────────

        company_sort = func.lower(Jobs.company_name)


        # ── Retrieve User Applications ───────────────

        query = (
            db.query(
                UserJobs.job_id,
                UserJobs.status,
                UserJobs.swiped_at,
                UserJobs.submitted_at,
                Jobs.company_name,
                Jobs.company_position,
                Jobs.state,
                Jobs.level,
                company_sort.label("company_sort_name")
            )
            .join(
                Jobs,
                Jobs.job_id == UserJobs.job_id
            )
            .filter(
                UserJobs.user_id == user_id,
                UserJobs.status.in_([
                    "submitted",
                    "queued",
                    "rejected"
                ])
            )
        )


        # ── Application Status Filter ───────────────

        if status != "all":

            query = query.filter(
                UserJobs.status == status
            )


        # ── Case-Insensitive Search ──────────────────

        search = q.strip()

        if search:

            search = (
                search.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )

            search_pattern = f"%{search}%"

            query = query.filter(
                or_(
                    Jobs.company_name.ilike(
                        search_pattern,
                        escape="\\"
                    ),
                    Jobs.company_position.ilike(
                        search_pattern,
                        escape="\\"
                    )
                )
            )


        # ── Validate Pagination Cursor ──────────────

        has_cursor = any(
            value is not None
            for value in (
                before_swiped_at,
                before_job_id,
                before_company_name
            )
        )

        if has_cursor:

            if (
                before_swiped_at is None
                or before_job_id is None
            ):

                raise HTTPException(
                    status_code=400,
                    detail="Incomplete pagination cursor."
                )

            if before_swiped_at.utcoffset() is None:

                raise HTTPException(
                    status_code=400,
                    detail="Cursor must include a timezone."
                )

            if sort in ("company_asc", "company_desc"):

                if before_company_name is None:

                    raise HTTPException(
                        status_code=400,
                        detail="Company pagination cursor is required."
                    )

            elif before_company_name is not None:

                raise HTTPException(
                    status_code=400,
                    detail="Invalid cursor for selected sorting."
                )


        # ── Timestamp Pagination Expressions ────────

        timestamp_columns = tuple_(
            UserJobs.swiped_at,
            UserJobs.job_id
        )

        timestamp_cursor = None

        if has_cursor:

            timestamp_cursor = tuple_(
                before_swiped_at,
                before_job_id
            )


        # ====================================================
        # MOST RECENT
        # ====================================================

        if sort == "recent":

            if has_cursor:

                query = query.filter(
                    timestamp_columns < timestamp_cursor
                )

            query = query.order_by(
                UserJobs.swiped_at.desc(),
                UserJobs.job_id.desc()
            )


        # ====================================================
        # OLDEST FIRST
        # ====================================================

        elif sort == "oldest":

            if has_cursor:

                query = query.filter(
                    timestamp_columns > timestamp_cursor
                )

            query = query.order_by(
                UserJobs.swiped_at.asc(),
                UserJobs.job_id.asc()
            )


        # ====================================================
        # COMPANY A–Z
        # ====================================================

        elif sort == "company_asc":

            if has_cursor:

                query = query.filter(
                    or_(
                        company_sort > before_company_name,

                        (
                            (company_sort == before_company_name)
                            &
                            (timestamp_columns < timestamp_cursor)
                        )
                    )
                )

            query = query.order_by(
                company_sort.asc(),
                UserJobs.swiped_at.desc(),
                UserJobs.job_id.desc()
            )


        # ====================================================
        # COMPANY Z–A
        # ====================================================

        elif sort == "company_desc":

            if has_cursor:

                query = query.filter(
                    or_(
                        company_sort < before_company_name,

                        (
                            (company_sort == before_company_name)
                            &
                            (timestamp_columns < timestamp_cursor)
                        )
                    )
                )

            query = query.order_by(
                company_sort.desc(),
                UserJobs.swiped_at.desc(),
                UserJobs.job_id.desc()
            )


        # ── Retrieve Applications ───────────────────

        results = (
            query
            .limit(limit + 1)
            .all()
        )


        # ── Determine Whether More Applications Exist

        has_more = len(results) > limit

        results = results[:limit]


        # ── Format Applications ─────────────────────

        items = []

        for row in results:

            application_status = (
                row.status.value
                if hasattr(row.status, "value")
                else row.status
            )

            items.append({
                "job_id": str(row.job_id),

                "company_name": row.company_name,

                "company_position": row.company_position,

                "state": row.state,

                "level": row.level,

                "status": application_status,

                "swiped_at": row.swiped_at.isoformat(),

                "submitted_at": (
                    row.submitted_at.isoformat()
                    if row.submitted_at is not None
                    else None
                )
            })


        # ── Generate Next Pagination Cursor ─────────

        next_cursor = None

        if has_more and results:

            last_application = results[-1]

            next_cursor = {
                "swiped_at": (
                    last_application.swiped_at.isoformat()
                ),

                "job_id": str(last_application.job_id)
            }

            if sort in ("company_asc", "company_desc"):

                next_cursor["company_name"] = (
                    last_application.company_sort_name
                )


        # ── Return Applications ─────────────────────

        return {
            "items": items,
            "next_cursor": next_cursor,
            "has_more": has_more
        }


    except HTTPException:
        raise

    except Exception:

        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve applications."
        )


# ============================================================
# GET SETTINGS SUBSCRIPTION
# ============================================================

@app.get("/settings/subscription")
def get_settings_subscription(

    response: Response,

    user_id: str = Depends(get_current_user_id),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = (

        "private, no-store"

    )


    try:

        subscription_information = (

            get_settings_subscription_information(

                db=db,

                user_id=user_id

            )

        )


        db.commit()


        return {

            "success": True,

            **subscription_information

        }


    except HTTPException:

        db.rollback()

        raise


    except Exception:

        db.rollback()

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail="Unable to retrieve subscription information."

        )


# ============================================================
# PREVIEW SUBSCRIPTION PLAN CHANGE
# ============================================================

@app.post("/subscriptions/change/preview")
def subscription_change_preview(

    payload: PlanChangePreviewRequest,

    request: Request,

    response: Response,

    user_id: str = Depends(get_current_user_id),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = (
        "private, no-store"
    )


    try:

        validate_account_routing_origin(
            request=request
        )


        preview = preview_plan_change(

            db=db,

            user_id=user_id,

            payload=payload

        )


        # Internal Stripe configuration is not
        # required by the Settings frontend.

        preview.pop(
            "target_stripe_price_id",
            None
        )


        db.commit()


        return {

            "success": True,

            **preview

        }


    except HTTPException:

        db.rollback()

        raise


    except Exception:

        db.rollback()

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail="Unable to preview subscription change."

        )

# ============================================================
# AUTHORIZE SUBSCRIPTION PLAN CHANGE
# ============================================================

@app.post("/subscriptions/change/authorize")
def subscription_change_authorize(

    payload: PlanChangeAuthorizationRequest,

    request: Request,

    response: Response,

    user_id: str = Depends(get_current_user_id),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = (
        "private, no-store"
    )


    try:

        validate_account_routing_origin(
            request=request
        )


        authorization = authorize_plan_change(

            db=db,

            user_id=user_id,

            payload=payload

        )


        db.commit()


        return {

            "success": True,

            **authorization

        }


    except HTTPException:

        db.rollback()

        raise


    except Exception:

        db.rollback()

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail="Unable to authorize subscription change."

        )

# ============================================================
# GET SUBSCRIPTION CHANGE CHECKOUT INFORMATION
# ============================================================

@app.get("/subscriptions/change/{change_id}/checkout")
def subscription_change_checkout_information(

    change_id: UUID,

    response: Response,

    user_id: str = Depends(get_current_user_id),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = (

        "private, no-store"

    )


    try:

        information = (

            get_plan_change_checkout_information(

                db=db,

                user_id=user_id,

                change_id=change_id

            )

        )


        db.commit()


        return {

            "success": True,

            **information

        }


    except HTTPException:

        db.rollback()

        raise


    except Exception:

        db.rollback()

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail="Unable to retrieve plan change checkout."

        )




# APPLYJO_AUTH_TRACE_BEGIN

def _aj_trace(label, scope):
    try:
        import sys
        from urllib.parse import urlsplit
        from http.cookies import SimpleCookie

        print("\n" + "=" * 75, flush=True)
        print("[AUTH_TRACE]", label, flush=True)

        request = scope.get("request")
        response = scope.get("response")

        expected_cookies = (
            "__Host-applyjo_routing",
            "applyjo_google_state",
            "applyjo_access_token",
            "applyjo_refresh_token",
            "applyjo_signup_token",
        )

        # ==============================================
        # INCOMING REQUEST COOKIES
        # ==============================================

        print("[REQUEST COOKIES]", flush=True)

        if request is not None:

            print(
                "Hostname:", request.url.hostname,
                flush=True
            )

            print(
                "Path:", request.url.path,
                flush=True
            )

            print(
                "Forwarded hostname:",
                request.headers.get("x-forwarded-host"),
                flush=True
            )

            print(
                "Cookie header present:",
                bool(request.headers.get("cookie")),
                flush=True
            )

            print(
                "Received cookie names:",
                list(request.cookies.keys()),
                flush=True
            )

            for name in expected_cookies:
                print(
                    f"  {name}: "
                    f"{'PRESENT' if name in request.cookies else 'MISSING'}",
                    flush=True
                )

        else:
            print(
                "No request object in this function.",
                flush=True
            )

        # ==============================================
        # OUTGOING RESPONSE COOKIES
        # ==============================================

        print("[RESPONSE COOKIES]", flush=True)

        if response is not None and hasattr(response, "headers"):

            print(
                "Response status:", response.status_code,
                flush=True
            )

            cookie_headers = response.headers.getlist(
                "set-cookie"
            )

            print(
                "Total Set-Cookie headers:",
                len(cookie_headers),
                flush=True
            )

            issued_names = []

            for header in cookie_headers:

                parsed = SimpleCookie()
                parsed.load(header)

                for name, cookie in parsed.items():

                    issued_names.append(name)

                    print(f"  Cookie: {name}", flush=True)

                    print(
                        "    Value present:",
                        bool(cookie.value),
                        flush=True
                    )

                    print(
                        "    Domain:",
                        cookie["domain"] or "HOST-ONLY",
                        flush=True
                    )

                    print(
                        "    Path:", cookie["path"],
                        flush=True
                    )

                    print(
                        "    Max-Age:", cookie["max-age"],
                        flush=True
                    )

                    print(
                        "    Expires:", cookie["expires"],
                        flush=True
                    )

                    print(
                        "    SameSite:", cookie["samesite"],
                        flush=True
                    )

                    print(
                        "    Secure:", bool(cookie["secure"]),
                        flush=True
                    )

                    print(
                        "    HttpOnly:", bool(cookie["httponly"]),
                        flush=True
                    )

            print(
                "Outgoing cookie names:", issued_names,
                flush=True
            )

            location = response.headers.get("location")

            if location:
                parsed_url = urlsplit(location)

                print(
                    "Redirect hostname:",
                    parsed_url.hostname,
                    flush=True
                )

                print(
                    "Redirect path:",
                    parsed_url.path,
                    flush=True
                )

        else:
            print(
                "No response object created yet.",
                flush=True
            )

        # ==============================================
        # AUTHENTICATION VARIABLES
        # ==============================================

        print("[AUTHENTICATION VARIABLES]", flush=True)

        for name in (
            "stored_state",
            "routing_token",
            "access_token",
            "refresh_token",
            "signup_token",
            "google_access_token",
            "user_id",
            "code",
            "state",
        ):

            if name in scope:
                print(
                    f"  {name}_present: {bool(scope[name])}",
                    flush=True
                )

        for name in ("client_data", "information"):

            if name in scope and hasattr(
                scope[name], "status_code"
            ):
                print(
                    f"  {name}_status: "
                    f"{scope[name].status_code}",
                    flush=True
                )

        if "routing_authenticated" in scope:
            print(
                "Routing authenticated:",
                bool(scope["routing_authenticated"]),
                flush=True
            )

        exc = sys.exc_info()[1]

        if exc is not None:
            print(
                "Exception type:",
                type(exc).__name__,
                flush=True
            )

            if hasattr(exc, "status_code"):
                print(
                    "Exception status:",
                    exc.status_code,
                    flush=True
                )

        print("=" * 75, flush=True)

    except Exception as exc:
        print(
            "[AUTH_TRACE_FAILURE]",
            type(exc).__name__,
            flush=True
        )

# APPLYJO_AUTH_TRACE_END

