from fastapi import FastAPI, Depends, HTTPException, Request, Form, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from auth import router as auth_router
from dotenv import load_dotenv

from database.database import Users, ApplicationEmail, get_db
from database.storage import supabase

from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError

from datetime import date, datetime, timezone
from typing import Literal
from uuid import uuid4
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from urllib.parse import urlparse
from bs4 import BeautifulSoup

import os
import traceback
import io
import re
import secrets
import hashlib


import pdfplumber
import json
from docx import Document #Docx

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://apply-r.com",
        "https://www.apply-r.com",
        "https://applyjo.com",
        "https://www.applyjo.com",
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


def get_current_user_id(request: Request) -> str:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="No access token")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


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
    user_id: str = Depends(get_current_user_id),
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
    user_id: str = Depends(get_current_user_id),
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
    user_id: str = Depends(get_current_user_id),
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
    user_id: str = Depends(get_current_user_id),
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

@app.post("/complete-details")
def process_details(
    data: DetailsForm,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user = db.query(Users).filter(
        Users.user_id == user_id
    ).with_for_update().first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    try:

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

        # ── Complete Registration ───────────────────
        user.signup_complete = True

        db.commit()
        db.refresh(user)

        return {
            "message": "Details saved successfully",
            "user_id": user.user_id
        }

    except Exception as e:

        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save details information"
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