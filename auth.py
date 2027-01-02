import httpx
import os
import secrets
import hashlib
import uuid
import ipaddress

from fastapi import (
    APIRouter,
    Depends,
    Request,
    Response,
    HTTPException
)

from fastapi.responses import RedirectResponse, JSONResponse
from urllib.parse import urlencode, urlsplit
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from database.database import (
    Users,
    RefreshToken,
    RefreshCookie,
    UserSessions,
    SignupCookie,
    get_db
)


router = APIRouter()

load_dotenv()

# ── Google OAuth Configuration ──────────────────

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
ACCOUNT_ROUTER_CONTINUATION_URL = os.environ["ACCOUNT_ROUTER_CONTINUATION_URL"]
REDIRECT_URI = os.getenv("REDIRECT_URI")
FRONTEND_URL = os.getenv("FRONTEND_URL")


def normalize_frontend_origin(value):

    value = (value or "").strip()
    parsed = urlsplit(value)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or "*" in value
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise RuntimeError(
            "Invalid frontend origin configuration."
        )

    return f"{parsed.scheme}://{parsed.netloc}"


ALLOWED_FRONTEND_ORIGINS = frozenset(
    normalize_frontend_origin(origin)
    for origin in os.getenv(
        "ALLOWED_FRONTEND_ORIGINS",
        "https://applyjo.com,https://www.applyjo.com"
    ).split(",")
    if origin.strip()
)

if normalize_frontend_origin(FRONTEND_URL) not in ALLOWED_FRONTEND_ORIGINS:
    raise RuntimeError(
        "FRONTEND_URL must be an allowed frontend origin."
    )


# ── Legacy Authentication ───────────────────────

SECRET_KEY = os.getenv("SECRET_KEY")
REFRESH_SECRET_KEY = os.getenv("REFRESH_SECRET_KEY")

# ── New Authentication Configuration ────────────

ACCESS_SECRET_KEY = os.environ["APPLYJO_ACCESS_SECRET_KEY"]

ALGORITHM = "HS256"

ACCESS_COOKIE_NAME = "applyjo_access_token"
REFRESH_COOKIE_NAME = "applyjo_refresh_token"
SIGNUP_COOKIE_NAME = "applyjo_signup_token"

ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_ROTATION_DAYS = 7
SESSION_MAX_LIFETIME_DAYS = 90
SIGNUP_TOKEN_EXPIRE_MINUTES = 60

GOOGLE_STATE_COOKIE_NAME = "applyjo_google_state"
GOOGLE_STATE_EXPIRE_MINUTES = 10

def get_current_user_id(
    request: Request,
    db: Session = Depends(get_db)
) -> str:

    # ── Validate Access Token ────────────────────

    _aj_trace('auth.py:113 get_current_user_id Assign validate_access_token', locals())
    user_session = validate_access_token(
        request=request,
        db=db
    )

    # ── Return Authenticated User ID ─────────────

    _aj_trace('auth.py:120 get_current_user_id Return', locals())
    return str(user_session.user_id)

# ══════════════════════════════════════════════════
# CHECKOUT AUTHENTICATION
# ══════════════════════════════════════════════════

def get_checkout_user_id(
    request: Request,
    db: Session = Depends(get_db)
) -> str:

    # ── Retrieve Authentication Cookies ───────────

    _aj_trace('auth.py:133 get_checkout_user_id Assign request_cookie=ACCESS_COOKIE_NAME', locals())
    access_token = request.cookies.get(
        ACCESS_COOKIE_NAME
    )

    _aj_trace('auth.py:137 get_checkout_user_id Assign request_cookie=SIGNUP_COOKIE_NAME', locals())
    signup_token = request.cookies.get(
        SIGNUP_COOKIE_NAME
    )

    # ── Validate Registered User ─────────────────

    _aj_trace('auth.py:143 get_checkout_user_id If', locals())
    if access_token:

        _aj_trace('auth.py:145 get_checkout_user_id Assign validate_access_token', locals())
        user_session = validate_access_token(
            request=request,
            db=db
        )

        _aj_trace('auth.py:150 get_checkout_user_id Return', locals())
        return str(user_session.user_id)

    # ── Validate Incomplete Registration ─────────

    _aj_trace('auth.py:154 get_checkout_user_id If', locals())
    if signup_token:

        _aj_trace('auth.py:156 get_checkout_user_id Return get_signup_user_id', locals())
        return get_signup_user_id(
            request=request,
            db=db
        )

    # ── Authentication Required ──────────────────

    _aj_trace('auth.py:163 get_checkout_user_id Raise', locals())
    raise HTTPException(
        status_code=401,
        detail="Checkout authentication required"
    )

# ══════════════════════════════════════════════════
# TOKEN GENERATION
# ══════════════════════════════════════════════════

def generate_access_token(
    user_id: str,
    session_id: uuid.UUID,
    session_expires_at: datetime
) -> str:

    _aj_trace('auth.py:178 generate_access_token Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:180 generate_access_token Assign', locals())
    expires_at = min(
        now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        session_expires_at
    )

    _aj_trace('auth.py:187 generate_access_token Assign', locals())
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "type": "access",
        "iat": now,
        "exp": expires_at
    }

    _aj_trace('auth.py:195 generate_access_token Return jwt.encode', locals())
    return jwt.encode(
        payload,
        ACCESS_SECRET_KEY,
        algorithm=ALGORITHM
    )


def generate_refresh_token() -> str:

    _aj_trace('auth.py:204 generate_refresh_token Return', locals())
    return secrets.token_urlsafe(64)

def hash_refresh_token(token: str) -> str:

    _aj_trace('auth.py:208 hash_refresh_token Return', locals())
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

# ══════════════════════════════════════════════════
# Signup MANAGEMENT
# ══════════════════════════════════════════════════

def generate_signup_token() -> str:

    _aj_trace('auth.py:218 generate_signup_token Return', locals())
    return secrets.token_urlsafe(64)

def invalidate_signup_tokens(
    user_id: str,
    db: Session
):

    _aj_trace('auth.py:225 invalidate_signup_tokens Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:227 invalidate_signup_tokens Expr', locals())
    db.query(SignupCookie).filter(
        SignupCookie.user_id == user_id,
        SignupCookie.invalidated_at.is_(None)
    ).update(
        {
            SignupCookie.invalidated_at: now
        },
        synchronize_session=False
    )

def create_signup_session(
    user_id: str,
    db: Session
) -> dict:

    # ── Retrieve and Lock User ───────────────────

    _aj_trace('auth.py:244 create_signup_session Assign', locals())
    user = db.query(Users).filter(
        Users.user_id == user_id
    ).with_for_update().first()

    _aj_trace('auth.py:248 create_signup_session If', locals())
    if not user:
        _aj_trace('auth.py:249 create_signup_session Raise', locals())
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    _aj_trace('auth.py:254 create_signup_session If', locals())
    if user.signup_complete:
        _aj_trace('auth.py:255 create_signup_session Raise', locals())
        raise HTTPException(
            status_code=409,
            detail="Registration already completed"
        )

    # ── Invalidate Previous Signup Tokens ────────

    _aj_trace('auth.py:262 create_signup_session Expr', locals())
    invalidate_signup_tokens(
        user_id=user_id,
        db=db
    )

    # ── Generate Signup Token ───────────────────

    _aj_trace('auth.py:269 create_signup_session Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:271 create_signup_session Assign', locals())
    expires_at = now + timedelta(
        minutes=SIGNUP_TOKEN_EXPIRE_MINUTES
    )

    _aj_trace('auth.py:275 create_signup_session Assign', locals())
    signup_token = generate_signup_token()

    # ── Store Signup Token Hash ─────────────────

    _aj_trace('auth.py:279 create_signup_session Assign', locals())
    signup_record = SignupCookie(
        signup_id=uuid.uuid4(),
        user_id=user_id,
        token_hash=hash_refresh_token(signup_token),
        created_at=now,
        expires_at=expires_at,
        invalidated_at=None
    )

    _aj_trace('auth.py:288 create_signup_session Expr', locals())
    db.add(signup_record)
    _aj_trace('auth.py:289 create_signup_session Expr', locals())
    db.flush()

    _aj_trace('auth.py:291 create_signup_session Return', locals())
    return {
        "signup_id": signup_record.signup_id,
        "signup_token": signup_token,
        "expires_at": expires_at
    }

def set_signup_cookie(
    response: Response,
    signup_token: str,
    expires_at: datetime
):

    _aj_trace('auth.py:303 set_signup_cookie Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:305 set_signup_cookie Assign', locals())
    max_age = max(
        0,
        int(
            (expires_at - now).total_seconds()
        )
    )

    _aj_trace('auth.py:312 set_signup_cookie Expr', locals())
    response.set_cookie(
        key=SIGNUP_COOKIE_NAME,
        value=signup_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=max_age,
        path="/"
    )

def clear_signup_cookie(
    response: Response
):

    _aj_trace('auth.py:326 clear_signup_cookie Expr', locals())
    response.delete_cookie(
        key=SIGNUP_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=True,
        samesite="lax"
    )

def get_signup_user_id(
    request: Request,
    db: Session = Depends(get_db)
) -> str:

    # ── Retrieve Signup Token ───────────────────

    _aj_trace('auth.py:341 get_signup_user_id Assign request_cookie=SIGNUP_COOKIE_NAME', locals())
    signup_token = request.cookies.get(
        SIGNUP_COOKIE_NAME
    )

    _aj_trace('auth.py:345 get_signup_user_id If', locals())
    if not signup_token:

        _aj_trace('auth.py:347 get_signup_user_id Raise', locals())
        raise HTTPException(
            status_code=401,
            detail="Signup token missing"
        )

    # ── Hash Signup Token ───────────────────────

    _aj_trace('auth.py:354 get_signup_user_id Assign', locals())
    token_hash = hash_refresh_token(
        signup_token
    )

    _aj_trace('auth.py:358 get_signup_user_id Assign', locals())
    now = datetime.now(timezone.utc)

    # ── Validate Signup Token ───────────────────

    _aj_trace('auth.py:362 get_signup_user_id Assign', locals())
    signup_record = db.query(
        SignupCookie
    ).join(
        Users,
        Users.user_id == SignupCookie.user_id
    ).filter(
        SignupCookie.token_hash == token_hash,
        SignupCookie.invalidated_at.is_(None),
        SignupCookie.expires_at > now,
        Users.signup_complete.is_(False)
    ).first()

    _aj_trace('auth.py:374 get_signup_user_id If', locals())
    if not signup_record:

        _aj_trace('auth.py:376 get_signup_user_id Raise', locals())
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired signup token"
        )

    _aj_trace('auth.py:381 get_signup_user_id Return', locals())
    return str(signup_record.user_id)

# ══════════════════════════════════════════════════
# COOKIE MANAGEMENT
# ══════════════════════════════════════════════════

def set_access_cookie(
    response: Response,
    access_token: str,
    session_expires_at: datetime
):

    _aj_trace('auth.py:393 set_access_cookie Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:395 set_access_cookie Assign', locals())
    remaining_seconds = max(
        0,
        int(
            (session_expires_at - now).total_seconds()
        )
    )

    _aj_trace('auth.py:402 set_access_cookie Assign', locals())
    max_age = min(
        ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        remaining_seconds
    )

    _aj_trace('auth.py:407 set_access_cookie Expr', locals())
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=max_age,
        path="/"
    )


def set_refresh_cookie(
    response: Response,
    refresh_token: str,
    session_expires_at: datetime
):

    _aj_trace('auth.py:424 set_refresh_cookie Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:426 set_refresh_cookie Assign', locals())
    max_age = max(
        0,
        int(
            (session_expires_at - now).total_seconds()
        )
    )

    _aj_trace('auth.py:433 set_refresh_cookie Expr', locals())
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=max_age,
        path="/"
    )


def clear_authentication_cookies(
    response: Response
):

    _aj_trace('auth.py:448 clear_authentication_cookies Expr', locals())
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=True,
        samesite="lax"
    )

    _aj_trace('auth.py:456 clear_authentication_cookies Expr', locals())
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=True,
        samesite="lax"
    )

    # Remove legacy refresh cookie path

    _aj_trace('auth.py:466 clear_authentication_cookies Expr', locals())
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/auth",
        httponly=True,
        secure=True,
        samesite="lax"
    )


# ══════════════════════════════════════════════════
# DEVICE INFORMATION
# ══════════════════════════════════════════════════

def get_device_information(
    request: Request
) -> dict:

    _aj_trace('auth.py:483 get_device_information Assign', locals())
    client_ip = None

    _aj_trace('auth.py:485 get_device_information If', locals())
    if request.client:

        _aj_trace('auth.py:487 get_device_information Try', locals())
        try:

            _aj_trace('auth.py:489 get_device_information Assign', locals())
            client_ip = str(
                ipaddress.ip_address(
                    request.client.host
                )
            )

        except ValueError:

            _aj_trace('auth.py:497 get_device_information Assign', locals())
            client_ip = None

    _aj_trace('auth.py:499 get_device_information Assign', locals())
    user_agent = request.headers.get(
        "user-agent"
    )

    _aj_trace('auth.py:503 get_device_information If', locals())
    if user_agent:

        _aj_trace('auth.py:505 get_device_information Assign', locals())
        user_agent = user_agent[:2048]

    _aj_trace('auth.py:507 get_device_information Return', locals())
    return {
        "ip_address": client_ip,
        "user_agent": user_agent
    }


# ══════════════════════════════════════════════════
# USER SESSION CREATION
# ══════════════════════════════════════════════════

def create_user_session(
    user_id: str,
    request: Request,
    db: Session
) -> dict:

    _aj_trace('auth.py:523 create_user_session Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:525 create_user_session Assign', locals())
    expires_at = now + timedelta(
        days=SESSION_MAX_LIFETIME_DAYS
    )

    _aj_trace('auth.py:529 create_user_session Assign get_device_information', locals())
    device_information = get_device_information(
        request
    )

    # ── Create User Session ─────────────────────

    _aj_trace('auth.py:535 create_user_session Assign', locals())
    user_session = UserSessions(
        session_id=uuid.uuid4(),
        user_id=user_id,
        created_at=now,
        expires_at=expires_at,
        last_rotated_at=now,
        last_active_at=now,
        revoked_at=None,
        ip_address=device_information["ip_address"],
        user_agent=device_information["user_agent"]
    )

    _aj_trace('auth.py:547 create_user_session Expr', locals())
    db.add(user_session)
    _aj_trace('auth.py:548 create_user_session Expr', locals())
    db.flush()

    # ── Generate Refresh Token ──────────────────

    _aj_trace('auth.py:552 create_user_session Assign', locals())
    refresh_token = generate_refresh_token()

    _aj_trace('auth.py:554 create_user_session Assign', locals())
    refresh_record = RefreshCookie(
        refresh_id=uuid.uuid4(),
        session_id=user_session.session_id,
        token_hash=hash_refresh_token(
            refresh_token
        ),
        created_at=now,
        invalidated_at=None
    )

    _aj_trace('auth.py:564 create_user_session Expr', locals())
    db.add(refresh_record)
    _aj_trace('auth.py:565 create_user_session Expr', locals())
    db.flush()

    # ── Generate Access Token ───────────────────

    _aj_trace('auth.py:569 create_user_session Assign', locals())
    access_token = generate_access_token(
        user_id=user_id,
        session_id=user_session.session_id,
        session_expires_at=expires_at
    )

    _aj_trace('auth.py:575 create_user_session Return', locals())
    return {
        "session_id": user_session.session_id,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_at": expires_at
    }


# ══════════════════════════════════════════════════
# ACCESS TOKEN VALIDATION
# ══════════════════════════════════════════════════

def validate_access_token(
    request: Request,
    db: Session
) -> UserSessions:

    # ── Retrieve Access Token ───────────────────

    _aj_trace('auth.py:594 validate_access_token Assign request_cookie=ACCESS_COOKIE_NAME', locals())
    access_token = request.cookies.get(
        ACCESS_COOKIE_NAME
    )

    _aj_trace('auth.py:598 validate_access_token If', locals())
    if not access_token:

        _aj_trace('auth.py:600 validate_access_token Raise', locals())
        raise HTTPException(
            status_code=401,
            detail="Access token missing"
        )

    # ── Validate JWT ────────────────────────────

    _aj_trace('auth.py:607 validate_access_token Try', locals())
    try:

        _aj_trace('auth.py:609 validate_access_token Assign jwt.decode', locals())
        payload = jwt.decode(
            access_token,
            ACCESS_SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require_exp": True,
                "require_iat": True,
                "require_sub": True
            }
        )

        _aj_trace('auth.py:620 validate_access_token If', locals())
        if payload.get("type") != "access":

            _aj_trace('auth.py:622 validate_access_token Raise', locals())
            raise ValueError(
                "Invalid token type"
            )

        _aj_trace('auth.py:626 validate_access_token Assign', locals())
        user_id = payload.get("sub")

        _aj_trace('auth.py:628 validate_access_token Assign', locals())
        session_id = uuid.UUID(
            payload["sid"]
        )

        _aj_trace('auth.py:632 validate_access_token If', locals())
        if not user_id:

            _aj_trace('auth.py:634 validate_access_token Raise', locals())
            raise ValueError(
                "Missing user ID"
            )

    except (
        JWTError,
        ValueError,
        KeyError,
        TypeError
    ):

        _aj_trace('auth.py:645 validate_access_token Raise', locals())
        raise HTTPException(
            status_code=401,
            detail="Invalid access token"
        )

    # ── Validate Database Session ───────────────

    _aj_trace('auth.py:652 validate_access_token Assign', locals())
    now = datetime.now(timezone.utc)

    _aj_trace('auth.py:654 validate_access_token Assign', locals())
    user_session = db.query(
        UserSessions
    ).join(
        Users,
        Users.user_id == UserSessions.user_id
    ).filter(
        UserSessions.session_id == session_id,
        UserSessions.user_id == user_id,
        UserSessions.revoked_at.is_(None),
        UserSessions.expires_at > now,
        Users.signup_complete.is_(True)
    ).first()

    _aj_trace('auth.py:667 validate_access_token If', locals())
    if not user_session:

        _aj_trace('auth.py:669 validate_access_token Raise', locals())
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session"
        )

    _aj_trace('auth.py:674 validate_access_token Return', locals())
    return user_session

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=20)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, REFRESH_SECRET_KEY, algorithm=ALGORITHM)


# ============================================================
# INITIATE GOOGLE AUTHENTICATION
# ============================================================

# Browser-bound, single-use OAuth handoff. PostgreSQL stores only hashed
# issuance identifiers; all redemption checks fail closed.
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from fastapi.responses import HTMLResponse
from fastapi import Form
from html import escape as html_escape

HANDOFF_FRONTEND_ORIGINS = frozenset({"https://applyjo.com", "https://www.applyjo.com"}) & ALLOWED_FRONTEND_ORIGINS
HANDOFF_AUDIENCE = "applyjo-frontend-handoff"
HANDOFF_API = "https://api.applyjo.com"
HANDOFF_SECRET_KEY = os.environ["APPLYJO_HANDOFF_SECRET_KEY"]
if len(HANDOFF_SECRET_KEY) < 43 or HANDOFF_SECRET_KEY == ACCESS_SECRET_KEY:
    raise RuntimeError("Configure an independent random handoff signing key.")
HANDOFF_BROWSER_COOKIE = "__Host-applyjo_handoff_browser"
HANDOFF_API_COOKIE = "__Host-applyjo_oauth_prepare"
HANDOFF_TTL = 60
PREPARE_TTL = 600


def _handoff_headers(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def _handoff_hash(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _handoff_error():
    return _handoff_headers(JSONResponse(
        {"detail": "Authentication transition invalid or expired. Restart login."},
        status_code=401))


def _handoff_cookie(response, name, value, ttl):
    response.set_cookie(name, value, max_age=ttl, path="/", secure=True,
                        httponly=True, samesite="lax")


def _handoff_clear(response, name):
    response.delete_cookie(name, path="/", secure=True, httponly=True, samesite="lax")


def _handoff_sign(db, kind, claims, ttl):
    now = datetime.now(timezone.utc)
    payload = dict(claims, type=kind, jti=secrets.token_urlsafe(32),
                   iss=HANDOFF_API, aud=HANDOFF_AUDIENCE, iat=now,
                   exp=now + timedelta(seconds=ttl))
    token = jwt.encode(payload, HANDOFF_SECRET_KEY, algorithm="HS256")
    db.execute(text("""
        INSERT INTO public.auth_handoffs (token_hash, purpose, expires_at)
        VALUES (:token_hash, :purpose, to_timestamp(:expiry))
    """), {"token_hash": _handoff_hash(payload["jti"]), "purpose": kind,
           "expiry": int((now + timedelta(seconds=ttl)).timestamp())})
    return token


def _handoff_decode(token, kind):
    if not isinstance(token, str) or len(token) > 4096:
        raise ValueError("Invalid transition token")
    payload = jwt.decode(token, HANDOFF_SECRET_KEY, algorithms=["HS256"],
        issuer=HANDOFF_API, audience=HANDOFF_AUDIENCE,
        options={"require_exp": True, "require_iat": True, "require_jti": True,
                 "require_iss": True, "require_aud": True})
    if payload.get("type") != kind or not isinstance(payload.get("binding"), str):
        raise ValueError("Invalid transition purpose")
    if payload.get("frontend") not in HANDOFF_FRONTEND_ORIGINS:
        raise ValueError("Invalid frontend origin")
    if datetime.now(timezone.utc).timestamp() >= payload["exp"]:
        raise ValueError("Expired transition")
    return payload


def _handoff_consume(db, payload):
    # A single UPDATE obtains the row lock and checks both expiry and unused status.
    # Caller commits this together with the associated operation.
    consumed = db.execute(text("""
        UPDATE public.auth_handoffs
        SET consumed_at = clock_timestamp()
        WHERE token_hash = :token_hash AND purpose = :purpose
          AND consumed_at IS NULL AND expires_at > clock_timestamp()
        RETURNING token_hash
    """), {"token_hash": _handoff_hash(payload["jti"]),
           "purpose": payload["type"]}).scalar_one_or_none()
    if consumed is None:
        raise ValueError("Missing or redeemed transition")


def _handoff_origin(request, expected):
    if request.headers.get("origin") != expected:
        raise HTTPException(status_code=403, detail="Invalid authentication origin")


@router.post("/auth/initialize")
def initialize_handoff(request: Request, payload: dict | None = None,
                       db: Session = Depends(get_db)):
    frontend = request.headers.get("origin")
    if frontend not in HANDOFF_FRONTEND_ORIGINS:
        raise HTTPException(status_code=403, detail="Invalid authentication origin")
    from account_service import (ROUTING_COOKIE_NAME, AccountRouteRequest,
        create_account_routing_request, set_routing_cookie)
    from pydantic import ValidationError
    binding = secrets.token_urlsafe(32)
    routing = request.cookies.get(ROUTING_COOKIE_NAME)
    new_routing = None
    try:
        # A new explicit navigation intent replaces stale routing cookies.
        # Callers already using /account/route may omit the payload to retain it.
        if payload is not None:
            intent = AccountRouteRequest.model_validate(payload)
            new_routing = create_account_routing_request(db=db, payload=intent)
            routing = new_routing
        # Bounded opportunistic cleanup; expired rows are never redeemable.
        db.execute(text("""
            DELETE FROM public.auth_handoffs WHERE token_hash IN (
                SELECT token_hash FROM public.auth_handoffs
                WHERE expires_at <= clock_timestamp()
                ORDER BY expires_at LIMIT 200 FOR UPDATE SKIP LOCKED
            )
        """))
        token = _handoff_sign(db, "prepare", {"binding": _handoff_hash(binding),
            "frontend": frontend, "routing": _handoff_hash(routing) if routing else None}, PREPARE_TTL)
        response = _handoff_headers(JSONResponse({"prepare_token": token}))
        _handoff_cookie(response, HANDOFF_BROWSER_COOKIE, binding, PREPARE_TTL + HANDOFF_TTL)
        if new_routing:
            set_routing_cookie(response, new_routing)
        db.commit()
        _aj_trace("handoff: frontend browser binding issued", locals())
        return response
    except ValidationError:
        db.rollback()
        return _handoff_headers(JSONResponse({"detail": "Invalid routing request"}, status_code=400))
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError as exc:
        original = getattr(exc, "orig", exc)
        print(
            "[AUTH_DATABASE_ERROR]",
            "Type:", type(original).__name__,
            "SQLSTATE:", getattr(original, "pgcode", None),
            "Message:", getattr(
                getattr(original, "diag", None),
                "message_primary",
                "Unavailable"
            ),
            flush=True
        )
        db.rollback()
        return _handoff_headers(JSONResponse({"detail": "Authentication unavailable"}, status_code=503))


@router.post("/auth/google/prepare")
def prepare_google_handoff(request: Request, data: dict,
                           db: Session = Depends(get_db)):
    if request.headers.get("origin") not in HANDOFF_FRONTEND_ORIGINS:
        raise HTTPException(status_code=403, detail="Invalid authentication origin")
    try:
        payload = _handoff_decode(data.get("prepare_token"), "prepare")
        _handoff_origin(request, payload["frontend"])
        _handoff_consume(db, payload)
        token = _handoff_sign(db, "start", {"binding": payload["binding"],
            "frontend": payload["frontend"], "routing": payload.get("routing")}, PREPARE_TTL)
        response = _handoff_headers(JSONResponse({"ready": True}))
        _handoff_cookie(response, HANDOFF_API_COOKIE, token, PREPARE_TTL)
        db.commit()
        _aj_trace("handoff: API preparation issued", locals())
        return response
    except (JWTError, ValueError, TypeError, AttributeError, HTTPException):
        db.rollback()
        return _handoff_error()
    except SQLAlchemyError as exc:
        original = getattr(exc, "orig", exc)
        print(
            "[AUTH_DATABASE_ERROR]",
            "Type:", type(original).__name__,
            "SQLSTATE:", getattr(original, "pgcode", None),
            "Message:", getattr(
                getattr(original, "diag", None),
                "message_primary",
                "Unavailable"
            ),
            flush=True
        )
        db.rollback()
        return _handoff_headers(JSONResponse({"detail": "Authentication unavailable"}, status_code=503))


def _handoff_form(token, frontend):
    # POST rather than query string: no credential in browser URL or access logs.
    nonce = secrets.token_urlsafe(24)
    if frontend not in HANDOFF_FRONTEND_ORIGINS:
        raise ValueError("Invalid frontend origin")
    action = frontend + "/api/auth/handoff"
    response = HTMLResponse(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="origin">
<title>Signing in to ApplyJo</title>
<style nonce="{nonce}">
* {{ box-sizing: border-box; }}
body {{ margin: 0; min-height: 100vh; display: grid; place-items: center;
    background: #f1f8ff; color: #101828; font-family: Arial, sans-serif; }}
main {{ width: min(100%, 440px); padding: 32px 24px; text-align: center; }}
.brand {{ display: flex; align-items: center; justify-content: center;
    gap: 8px; font-size: 30px; font-weight: 800; letter-spacing: -1px; }}
.brand span {{ color: #1685e5; }}
.spinner {{ width: 44px; height: 44px; margin: 40px auto 24px;
    border: 4px solid #d5e5f5; border-top-color: #1685e5;
    border-radius: 50%; animation: spin .8s linear infinite; }}
@keyframes spin {{ to {{ transform: rotate(360deg); }} }}
@media (prefers-reduced-motion: reduce) {{ .spinner {{ animation: none; }} }}
h1 {{ font-size: 26px; margin: 0 0 12px; letter-spacing: -.5px; }}
p {{ color: #667085; font-size: 15px; line-height: 1.6; margin: 0; }}
.secure {{ margin-top: 24px; color: #667085; font-size: 13px;
    display: flex; justify-content: center; align-items: center; gap: 6px; }}
button {{ margin-top: 24px; padding: 12px 22px; border: 0; border-radius: 24px;
    background: #1685e5; color: white; font: inherit; font-weight: 600; cursor: pointer; }}
[hidden] {{ display: none !important; }}
</style></head><body>
<main>
<div class="brand"><svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">
<defs><linearGradient id="logo" x1="0" y1="0" x2="0" y2="1">
<stop offset="0%" stop-color="#00bceb"/><stop offset="100%" stop-color="#0055dd"/>
</linearGradient></defs>
<path d="M4 35 L20 4 L36 35 L20 24 Z" stroke="url(#logo)" stroke-width="4.5" fill="none" stroke-linejoin="round"/>
</svg><div>Apply<span>Jo</span></div></div>
<div class="spinner" aria-hidden="true"></div>
<h1>Signing you in...</h1>
<p role="status">Securely connecting to your ApplyJo account.</p>
<div class="secure"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 3l8 3v6c0 5-8 9-8 9s-8-4-8-9V6z"/><path d="m9 12 2 2 4-4"/></svg>Secure authentication</div>
<form id="handoff" method="post" action="{action}">
<input type="hidden" name="transition_code" value="{html_escape(token, quote=True)}">
<button id="continue-button" type="submit">Continue to ApplyJo</button>
</form></main>
<script nonce="{nonce}">
const button = document.getElementById('continue-button');
button.hidden = true;
try {{ document.getElementById('handoff').submit(); }}
catch (error) {{ button.hidden = false; }}
</script></body></html>""")
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
        f"form-action {frontend}; script-src 'nonce-{nonce}'; "
        f"style-src 'nonce-{nonce}'")
    # no-referrer on a cross-origin form POST can cause Origin: null.
    # Use origin-only policy here to preserve the explicit Origin check.
    _handoff_headers(response)
    response.headers["Referrer-Policy"] = "origin"
    return response


@router.post("/auth/handoff")
def redeem_handoff(request: Request, transition_code: str = Form(...),
                   db: Session = Depends(get_db)):
    _handoff_origin(request, HANDOFF_API)
    from account_service import (ROUTING_COOKIE_NAME, AccountRouteRequest,
        bind_routing_to_oauth_state, authenticate_routing_request,
        resume_account_routing_request, resolve_requested_destination,
        build_account_destination_url, clear_routing_cookie)
    try:
        payload = _handoff_decode(transition_code, "handoff")
        binding = request.cookies.get(HANDOFF_BROWSER_COOKIE)
        if not binding or not secrets.compare_digest(_handoff_hash(binding), payload["binding"]):
            return _handoff_error()
        routing = request.cookies.get(ROUTING_COOKIE_NAME)
        if payload.get("routing") and (not routing or not secrets.compare_digest(
                _handoff_hash(routing), payload["routing"])):
            return _handoff_error()
        user_id = str(uuid.UUID(payload["sub"]))
        _handoff_consume(db, payload)
        user = db.query(Users).filter(Users.user_id == user_id).with_for_update().first()
        if not user:
            raise ValueError("User missing")
        if payload.get("routing"):
            # The original routing cookie is available on this frontend request.
            bind_routing_to_oauth_state(db=db, request=request, oauth_state=payload["jti"])
            if not authenticate_routing_request(db=db, request=request,
                    oauth_state=payload["jti"], user_id=user_id):
                raise ValueError("Routing authentication failed")
            route = resume_account_routing_request(db=db, request=request, user_id=user_id)
        else:
            route = resolve_requested_destination(db=db, user_id=user_id,
                payload=AccountRouteRequest(current_destination="google", goal_destination="apply"))
        target = urlsplit(build_account_destination_url(route))
        destination = (payload["frontend"] + target.path
                       + (("?" + target.query) if target.query else "")
                       + (("#" + target.fragment) if target.fragment else ""))
        response = RedirectResponse(destination, status_code=303)
        if user.signup_complete:
            session = create_user_session(user_id=user_id, request=request, db=db)
            invalidate_signup_tokens(user_id=user_id, db=db)
            set_access_cookie(response, session["access_token"], session["expires_at"])
            set_refresh_cookie(response, session["refresh_token"], session["expires_at"])
            clear_signup_cookie(response)
        else:
            session = create_signup_session(user_id=user_id, db=db)
            clear_authentication_cookies(response)
            set_signup_cookie(response, session["signup_token"], session["expires_at"])
        for legacy_name in ("access_token", "refresh_token"):
            response.delete_cookie(legacy_name, domain=".applyjo.com", path="/",
                                   secure=True, httponly=True, samesite="none")
        _handoff_clear(response, HANDOFF_BROWSER_COOKIE)
        clear_routing_cookie(response)
        _handoff_headers(response)
        db.commit()
        _aj_trace("handoff: frontend session issued", locals())
        return response
    except (JWTError, ValueError, KeyError, TypeError, HTTPException):
        db.rollback()
        return _handoff_error()
    except Exception as exc:
        db.rollback()
        print("Handoff failed:", type(exc).__name__)
        return _handoff_headers(JSONResponse({"detail": "Authentication unavailable. Restart login."}, status_code=503))


@router.get("/auth/google")
def login_page(

    request: Request,

    db: Session = Depends(get_db)

):

    # Local import prevents circular imports.

    _aj_trace('auth.py:705 login_page ImportFrom', locals())
    from account_service import (

        clear_routing_cookie

    )


    _aj_trace('auth.py:714 login_page Try', locals())
    try:

        prepared = _handoff_decode(request.cookies.get(HANDOFF_API_COOKIE), "start")
        _handoff_consume(db, prepared)

        # ── Generate Unique OAuth State ─────────────

        _aj_trace('auth.py:718 login_page Assign', locals())
        now = datetime.now(timezone.utc)

        state = jwt.encode(
            {
                "nonce": secrets.token_urlsafe(32),
                "handoff_binding": prepared["binding"],
                "handoff_frontend": prepared["frontend"],
                "handoff_routing": prepared.get("routing"),
                "type": "google_oauth_state",
                "iat": now,
                "exp": now + timedelta(
                    minutes=GOOGLE_STATE_EXPIRE_MINUTES
                )
            },
            ACCESS_SECRET_KEY,
            algorithm=ALGORITHM
        )


        # ── Prepare Google OAuth Parameters ─────────

        _aj_trace('auth.py:736 login_page Assign', locals())
        query_params = {

            "client_id": GOOGLE_CLIENT_ID,

            "redirect_uri": REDIRECT_URI,

            "response_type": "code",

            "scope": (

                "openid "

                "https://www.googleapis.com/auth/userinfo.email "

                "https://www.googleapis.com/auth/userinfo.profile"

            ),

            "prompt": "consent",

            "state": state

        }


        # ── Build Google Authentication URL ─────────

        _aj_trace('auth.py:763 login_page Assign', locals())
        url = (

            "https://accounts.google.com/o/oauth2/v2/auth"

            f"?{urlencode(query_params)}"

        )


        # ── Create Authentication Redirect ─────────

        _aj_trace('auth.py:774 login_page Assign', locals())
        response = RedirectResponse(

            url=url,

            status_code=302

        )


        # ── Store Temporary OAuth State ────────────

        _aj_trace('auth.py:785 login_page Expr', locals())
        response.set_cookie(

            key=GOOGLE_STATE_COOKIE_NAME,

            value=state,

            httponly=True,

            secure=True,

            samesite="lax",

            max_age=GOOGLE_STATE_EXPIRE_MINUTES * 60,

            path="/auth/google/callback"

        )


        _handoff_clear(response, HANDOFF_API_COOKIE)

        # ── Prevent Response Caching ───────────────

        _aj_trace('auth.py:806 login_page Assign', locals())
        response.headers["Cache-Control"] = "no-store"

        _aj_trace('auth.py:808 login_page Assign', locals())
        response.headers["Referrer-Policy"] = "no-referrer"


        # ── Commit OAuth Routing Association ────────

        _aj_trace('auth.py:813 login_page Expr db.commit', locals())
        db.commit()


        _aj_trace('auth.py:816 login_page Return', locals())
        return response


    except (JWTError, ValueError, TypeError):
        db.rollback()
        response = RedirectResponse(FRONTEND_URL.rstrip("/") + "/index.html", status_code=303)
        _handoff_clear(response, HANDOFF_API_COOKIE)
        return _handoff_headers(response)

    except HTTPException as exc:

        _aj_trace('auth.py:821 login_page Expr db.rollback', locals())
        db.rollback()


        _aj_trace('auth.py:824 login_page If', locals())
        if exc.status_code == 401:

            _aj_trace('auth.py:826 login_page Assign', locals())
            response = RedirectResponse(

                url=f"{FRONTEND_URL}/error.html",

                status_code=302

            )


            _aj_trace('auth.py:835 login_page Expr clear_routing_cookie', locals())
            clear_routing_cookie(

                response=response

            )


            _aj_trace('auth.py:842 login_page Assign', locals())
            response.headers["Cache-Control"] = "no-store"


            _aj_trace('auth.py:845 login_page Return', locals())
            return response


        _aj_trace('auth.py:848 login_page Raise', locals())
        raise


    except Exception:

        _aj_trace('auth.py:853 login_page Expr db.rollback', locals())
        db.rollback()


        _aj_trace('auth.py:856 login_page Raise', locals())
        raise HTTPException(

            status_code=500,

            detail="Unable to initiate Google authentication."

        )




@router.get("/auth/google/callback")
async def retrieve_information(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db)
):


    # ── Error Response Helper ─────────────────────


    _aj_trace('auth.py:880 retrieve_information ImportFrom', locals())
    from account_service import (
        clear_routing_cookie
    )

    def authentication_error():

        _aj_trace('auth.py:887 retrieve_information.authentication_error Assign', locals())
        response = RedirectResponse(

            url=f"{FRONTEND_URL}/error.html",

            status_code=302

        )


        # ── Remove Temporary OAuth State ────────────

        _aj_trace('auth.py:898 retrieve_information.authentication_error Expr', locals())
        response.delete_cookie(

            key=GOOGLE_STATE_COOKIE_NAME,

            path="/auth/google/callback",

            httponly=True,

            secure=True,

            samesite="lax"

        )


        # ── Remove Temporary Account Routing Cookie ─

        _aj_trace('auth.py:915 retrieve_information.authentication_error Expr clear_routing_cookie', locals())
        clear_routing_cookie(

            response=response

        )


        # ── Prevent Response Caching ────────────────

        _aj_trace('auth.py:924 retrieve_information.authentication_error Assign', locals())
        response.headers["Cache-Control"] = "no-store"

        _aj_trace('auth.py:926 retrieve_information.authentication_error Assign', locals())
        response.headers["Referrer-Policy"] = "no-referrer"


        _aj_trace('auth.py:929 retrieve_information.authentication_error Return', locals())
        return response


    # ── Validate OAuth State Cookie ───────────────

    _aj_trace('auth.py:934 retrieve_information Assign request_cookie=GOOGLE_STATE_COOKIE_NAME', locals())
    stored_state = request.cookies.get(
        GOOGLE_STATE_COOKIE_NAME
    )

    _aj_trace('auth.py:938 retrieve_information If', locals())
    if (
        error
        or not code
        or not state
        or not stored_state
        or not secrets.compare_digest(
            state.encode("utf-8"),
            stored_state.encode("utf-8")
        )
    ):
        _aj_trace('auth.py:948 retrieve_information Return authentication_error', locals())
        return authentication_error()

    _aj_trace('auth.py:950 retrieve_information Try', locals())
    try:

        # ══════════════════════════════════════════
        # VALIDATE SIGNED OAUTH STATE
        # ══════════════════════════════════════════

        _aj_trace('auth.py:956 retrieve_information Assign jwt.decode', locals())
        state_payload = jwt.decode(
            state,
            ACCESS_SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require_exp": True,
                "require_iat": True
            }
        )

        _aj_trace('auth.py:966 retrieve_information If', locals())
        if (
            state_payload.get("type")
            != "google_oauth_state"
        ):
            _aj_trace('auth.py:970 retrieve_information Return authentication_error', locals())
            return authentication_error()


        if (not isinstance(state_payload.get("handoff_binding"), str)
                or state_payload.get("handoff_frontend") not in HANDOFF_FRONTEND_ORIGINS):
            return authentication_error()

        # ── Retrieve Selected Subscription ────────

        _aj_trace('auth.py:975 retrieve_information Assign', locals())
        selected_plan_id = state_payload.get(
            "plan_id"
        )

        _aj_trace('auth.py:979 retrieve_information Assign', locals())
        checkout_url = None

        _aj_trace('auth.py:981 retrieve_information If', locals())
        if selected_plan_id is not None:

            _aj_trace('auth.py:983 retrieve_information Assign', locals())
            selected_plan_id = str(
                uuid.UUID(selected_plan_id)
            )

            _aj_trace('auth.py:987 retrieve_information Assign', locals())
            checkout_url = (
                f"{FRONTEND_URL}/checkout.html?"
                + urlencode({
                    "plan_id": selected_plan_id
                })
            )


        # ══════════════════════════════════════════
        # GOOGLE AUTHORIZATION
        # ══════════════════════════════════════════

        # ── Exchange Google Authorization Code ───

        _aj_trace('auth.py:1001 retrieve_information Assign', locals())
        token_url = "https://oauth2.googleapis.com/token"

        _aj_trace('auth.py:1003 retrieve_information Assign', locals())
        data = {
            "code": code,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
            "grant_type": "authorization_code"
        }

        _aj_trace('auth.py:1011 retrieve_information AsyncWith', locals())
        async with httpx.AsyncClient(
            timeout=15.0
        ) as client:

            _aj_trace('auth.py:1015 retrieve_information Assign client.post', locals())
            client_data = await client.post(
                token_url,
                data=data
            )

            _aj_trace('auth.py:1020 retrieve_information If', locals())
            if client_data.status_code != 200:
                _aj_trace('auth.py:1021 retrieve_information Return authentication_error', locals())
                return authentication_error()

            _aj_trace('auth.py:1023 retrieve_information Assign', locals())
            info = client_data.json()

            _aj_trace('auth.py:1025 retrieve_information Assign', locals())
            google_access_token = info.get(
                "access_token"
            )

            _aj_trace('auth.py:1029 retrieve_information If', locals())
            if not google_access_token:
                _aj_trace('auth.py:1030 retrieve_information Return authentication_error', locals())
                return authentication_error()


            # ── Retrieve Google User Information ─

            _aj_trace('auth.py:1035 retrieve_information Assign', locals())
            userinfo_url = (
                "https://openidconnect.googleapis.com/v1/userinfo"
            )

            _aj_trace('auth.py:1039 retrieve_information Assign client.get', locals())
            information = await client.get(
                userinfo_url,
                headers={
                    "Authorization": (
                        f"Bearer {google_access_token}"
                    )
                }
            )

            _aj_trace('auth.py:1048 retrieve_information If', locals())
            if information.status_code != 200:
                _aj_trace('auth.py:1049 retrieve_information Return authentication_error', locals())
                return authentication_error()

            _aj_trace('auth.py:1051 retrieve_information Assign', locals())
            google_user = information.json()

            _aj_trace('auth.py:1053 retrieve_information Assign', locals())
            google_sub = google_user.get("sub")

            _aj_trace('auth.py:1055 retrieve_information Assign', locals())
            email = google_user.get("email")

            _aj_trace('auth.py:1057 retrieve_information Assign', locals())
            picture = google_user.get("picture")

            _aj_trace('auth.py:1059 retrieve_information Assign', locals())
            email_verified = google_user.get(
                "email_verified"
            )

            _aj_trace('auth.py:1063 retrieve_information If', locals())
            if (
                not google_sub
                or not email
                or email_verified is not True
            ):
                _aj_trace('auth.py:1068 retrieve_information Return authentication_error', locals())
                return authentication_error()


        # ══════════════════════════════════════════
        # APPLYJO USER MANAGEMENT
        # ══════════════════════════════════════════

        # ── Retrieve Existing ApplyJo User ────────

        _aj_trace('auth.py:1077 retrieve_information Assign', locals())
        user = db.query(Users).filter(
            Users.google_sub == google_sub
        ).with_for_update().first()


        # ── Create New User ───────────────────────

        _aj_trace('auth.py:1084 retrieve_information If', locals())
        if not user:

            _aj_trace('auth.py:1086 retrieve_information Assign', locals())
            user = Users(
                google_sub=google_sub,
                email=email,
                profile_photo_url=picture,
                signup_complete=False
            )

            _aj_trace('auth.py:1093 retrieve_information Expr', locals())
            db.add(user)
            _aj_trace('auth.py:1094 retrieve_information Expr', locals())
            db.flush()


        # ── Update Existing User ─────────────────

        else:

            _aj_trace('auth.py:1101 retrieve_information Assign', locals())
            user.email = email

            _aj_trace('auth.py:1103 retrieve_information Assign', locals())
            user.profile_photo_url = picture

        _aj_trace('auth.py:1105 retrieve_information Assign', locals())
        user_id = str(user.user_id)


        # Google identity is verified. No durable session credentials are issued here.
        transition_code = _handoff_sign(db, "handoff", {
            "sub": user_id,
            "binding": state_payload["handoff_binding"],
            "frontend": state_payload["handoff_frontend"],
            "routing": state_payload.get("handoff_routing")
        }, HANDOFF_TTL)
        response = _handoff_form(transition_code, state_payload["handoff_frontend"])
        db.commit()
        response.delete_cookie(GOOGLE_STATE_COOKIE_NAME, path="/auth/google/callback",
                               secure=True, httponly=True, samesite="lax")
        # Remove stale API-host session cookies from previous deployments.
        clear_authentication_cookies(response)
        clear_signup_cookie(response)
        _aj_trace("handoff: Google verified, transition issued", locals())
        return response

    except Exception as e:

        _aj_trace('auth.py:1303 retrieve_information Expr db.rollback', locals())
        db.rollback()

        _aj_trace('auth.py:1305 retrieve_information Expr', locals())
        print(
            f"Google authentication failed: "
            f"{type(e).__name__}"
        )

        _aj_trace('auth.py:1310 retrieve_information Return authentication_error', locals())
        return authentication_error()


@router.post("/auth/refresh")
def refresh_tokens(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    _aj_trace('auth.py:1320 refresh_tokens Try', locals())
    try:

        # ── Retrieve Refresh Token ──────────────────

        _aj_trace('auth.py:1324 refresh_tokens Assign request_cookie=REFRESH_COOKIE_NAME', locals())
        refresh_token = request.cookies.get(
            REFRESH_COOKIE_NAME
        )

        _aj_trace('auth.py:1328 refresh_tokens If', locals())
        if not refresh_token:

            _aj_trace('auth.py:1330 refresh_tokens Raise', locals())
            raise HTTPException(
                status_code=401,
                detail="Refresh token missing"
            )

        # ── Hash Refresh Token ──────────────────────

        _aj_trace('auth.py:1337 refresh_tokens Assign', locals())
        token_hash = hash_refresh_token(
            refresh_token
        )

        # ── Retrieve Refresh Token Record ───────────

        _aj_trace('auth.py:1343 refresh_tokens Assign', locals())
        refresh_record = db.query(
            RefreshCookie
        ).filter(
            RefreshCookie.token_hash == token_hash
        ).first()

        _aj_trace('auth.py:1349 refresh_tokens If', locals())
        if not refresh_record:

            _aj_trace('auth.py:1351 refresh_tokens Raise', locals())
            raise HTTPException(
                status_code=401,
                detail="Invalid refresh token"
            )

        # ── Retrieve and Lock User Session ──────────

        _aj_trace('auth.py:1358 refresh_tokens Assign', locals())
        user_session = db.query(
            UserSessions
        ).filter(
            UserSessions.session_id ==
            refresh_record.session_id
        ).with_for_update().first()

        _aj_trace('auth.py:1365 refresh_tokens If', locals())
        if not user_session:

            _aj_trace('auth.py:1367 refresh_tokens Raise', locals())
            raise HTTPException(
                status_code=401,
                detail="User session not found"
            )

        # ── Revalidate Refresh Token After Lock ─────

        _aj_trace('auth.py:1374 refresh_tokens Expr', locals())
        db.refresh(refresh_record)

        _aj_trace('auth.py:1376 refresh_tokens Assign', locals())
        now = datetime.now(timezone.utc)

        _aj_trace('auth.py:1378 refresh_tokens If', locals())
        if refresh_record.invalidated_at is not None:

            _aj_trace('auth.py:1380 refresh_tokens Raise', locals())
            raise HTTPException(
                status_code=401,
                detail="Refresh token invalidated"
            )

        # ── Validate User Session ───────────────────

        _aj_trace('auth.py:1387 refresh_tokens If', locals())
        if (
            user_session.revoked_at is not None
            or user_session.expires_at <= now
        ):

            _aj_trace('auth.py:1392 refresh_tokens Raise', locals())
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired user session"
            )

        # ── Validate Registered User ────────────────

        _aj_trace('auth.py:1399 refresh_tokens Assign', locals())
        user = db.query(
            Users
        ).filter(
            Users.user_id == user_session.user_id,
            Users.signup_complete.is_(True)
        ).first()

        _aj_trace('auth.py:1406 refresh_tokens If', locals())
        if not user:

            _aj_trace('auth.py:1408 refresh_tokens Raise', locals())
            raise HTTPException(
                status_code=401,
                detail="Invalid registered user"
            )

        # ── Determine Refresh Token Rotation ───────

        _aj_trace('auth.py:1415 refresh_tokens Assign', locals())
        rotation_required = (
            now >= (
                user_session.last_rotated_at
                + timedelta(
                    days=REFRESH_TOKEN_ROTATION_DAYS
                )
            )
        )

        _aj_trace('auth.py:1424 refresh_tokens Assign', locals())
        new_refresh_token = None

        # ── Rotate Refresh Token If Required ────────

        _aj_trace('auth.py:1428 refresh_tokens If', locals())
        if rotation_required:

            # Invalidate Existing Refresh Token

            _aj_trace('auth.py:1432 refresh_tokens Assign', locals())
            refresh_record.invalidated_at = now

            _aj_trace('auth.py:1434 refresh_tokens Expr', locals())
            db.flush()

            # Generate New Refresh Token

            _aj_trace('auth.py:1438 refresh_tokens Assign', locals())
            new_refresh_token = generate_refresh_token()

            # Store New Refresh Token Hash

            _aj_trace('auth.py:1442 refresh_tokens Assign', locals())
            new_refresh_record = RefreshCookie(
                refresh_id=uuid.uuid4(),
                session_id=user_session.session_id,
                token_hash=hash_refresh_token(
                    new_refresh_token
                ),
                created_at=now,
                invalidated_at=None
            )

            _aj_trace('auth.py:1452 refresh_tokens Expr', locals())
            db.add(new_refresh_record)

            # Update Last Rotation Time

            _aj_trace('auth.py:1456 refresh_tokens Assign', locals())
            user_session.last_rotated_at = now

        # ── Update Last Active Time ─────────────────

        _aj_trace('auth.py:1460 refresh_tokens Assign', locals())
        user_session.last_active_at = now

        # ── Generate New Access Token ───────────────

        _aj_trace('auth.py:1464 refresh_tokens Assign', locals())
        new_access_token = generate_access_token(
            user_id=str(user_session.user_id),
            session_id=user_session.session_id,
            session_expires_at=user_session.expires_at
        )

        # ── Issue New Access Cookie ─────────────────

        _aj_trace('auth.py:1472 refresh_tokens Expr set_access_cookie', locals())
        set_access_cookie(
            response=response,
            access_token=new_access_token,
            session_expires_at=user_session.expires_at
        )

        # ── Issue New Refresh Cookie If Rotated ─────

        _aj_trace('auth.py:1480 refresh_tokens If', locals())
        if new_refresh_token is not None:

            _aj_trace('auth.py:1482 refresh_tokens Expr set_refresh_cookie', locals())
            set_refresh_cookie(
                response=response,
                refresh_token=new_refresh_token,
                session_expires_at=user_session.expires_at
            )

        # ── Prevent Authentication Response Caching ─

        _aj_trace('auth.py:1490 refresh_tokens Assign', locals())
        response.headers["Cache-Control"] = "no-store"

        # ── Commit All Database Changes ──────────────

        _aj_trace('auth.py:1494 refresh_tokens Expr db.commit', locals())
        db.commit()

        # ── Successful Response ─────────────────────

        _aj_trace('auth.py:1498 refresh_tokens Return', locals())
        return {
            "authenticated": True,
            "refresh_token_rotated": rotation_required
        }

    except HTTPException:

        _aj_trace('auth.py:1505 refresh_tokens Expr db.rollback', locals())
        db.rollback()
        _aj_trace('auth.py:1506 refresh_tokens Raise', locals())
        raise

    except Exception:

        _aj_trace('auth.py:1510 refresh_tokens Expr db.rollback', locals())
        db.rollback()

        _aj_trace('auth.py:1512 refresh_tokens Raise', locals())
        raise HTTPException(
            status_code=500,
            detail="Unable to refresh authentication"
        )

@router.post("/auth/signup/session")
def verify_signup_session(
    response: Response,
    user_id: str = Depends(get_signup_user_id)
):

    # ── Prevent Authentication Response Caching ──

    _aj_trace('auth.py:1525 verify_signup_session Assign', locals())
    response.headers["Cache-Control"] = "no-store"

    # ── Successful Signup Authentication ────────

    _aj_trace('auth.py:1529 verify_signup_session Return', locals())
    return {
        "authenticated": True
    }

@router.post("/auth/session")
def verify_user_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    # ── Validate Access Token ────────────────────

    _aj_trace('auth.py:1542 verify_user_session Assign validate_access_token', locals())
    user_session = validate_access_token(
        request=request,
        db=db
    )

    # ── Prevent Authentication Response Caching ──

    _aj_trace('auth.py:1549 verify_user_session Assign', locals())
    response.headers["Cache-Control"] = "no-store"

    # ── Successful Authentication ───────────────

    _aj_trace('auth.py:1553 verify_user_session Return', locals())
    return {
        "authenticated": True
    }

@router.post("/auth/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    try:

        # ── Identify Current User Session ───────────

        session_id = None

        try:

            user_session = validate_access_token(
                request=request,
                db=db
            )

            session_id = user_session.session_id

        except HTTPException as exc:

            if exc.status_code != 401:
                raise

        # ── Fallback to Refresh Token ───────────────

        if session_id is None:

            refresh_token = request.cookies.get(
                REFRESH_COOKIE_NAME
            )

            if refresh_token:

                refresh_record = db.query(
                    RefreshCookie
                ).filter(
                    RefreshCookie.token_hash ==
                    hash_refresh_token(refresh_token),
                    RefreshCookie.invalidated_at.is_(None)
                ).first()

                if refresh_record:

                    session_id = refresh_record.session_id

        # ── Revoke Current User Session ─────────────

        if session_id is not None:

            user_session = db.query(
                UserSessions
            ).filter(
                UserSessions.session_id == session_id
            ).with_for_update().first()

            now = datetime.now(timezone.utc)

            if user_session:

                if user_session.revoked_at is None:

                    user_session.revoked_at = now

                # Invalidate All Active Refresh Tokens
                # Associated With This Session

                db.query(
                    RefreshCookie
                ).filter(
                    RefreshCookie.session_id == session_id,
                    RefreshCookie.invalidated_at.is_(None)
                ).update(
                    {
                        RefreshCookie.invalidated_at: now
                    },
                    synchronize_session=False
                )

        # ── Invalidate Current Signup Token ──────────

        signup_token = request.cookies.get(
            SIGNUP_COOKIE_NAME
        )

        if signup_token:

            db.query(
                SignupCookie
            ).filter(
                SignupCookie.token_hash ==
                hash_refresh_token(signup_token),
                SignupCookie.invalidated_at.is_(None)
            ).update(
                {
                    SignupCookie.invalidated_at:
                    datetime.now(timezone.utc)
                },
                synchronize_session=False
            )

        # ── Commit Database Changes ─────────────────

        db.commit()

        # ── Delete Authentication Cookies ───────────

        clear_authentication_cookies(
            response=response
        )

        clear_signup_cookie(
            response=response
        )

        # ── Prevent Authentication Response Caching ─

        response.headers["Cache-Control"] = "no-store"

        # ── Successful Logout ───────────────────────

        return {
            "authenticated": False,
            "message": "Successfully logged out"
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to log out"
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
            "__Host-applyjo_handoff_browser",
            "__Host-applyjo_oauth_prepare",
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

