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

    user_session = validate_access_token(
        request=request,
        db=db
    )

    # ── Return Authenticated User ID ─────────────

    return str(user_session.user_id)

# ══════════════════════════════════════════════════
# CHECKOUT AUTHENTICATION
# ══════════════════════════════════════════════════

def get_checkout_user_id(
    request: Request,
    db: Session = Depends(get_db)
) -> str:

    # ── Retrieve Authentication Cookies ───────────

    access_token = request.cookies.get(
        ACCESS_COOKIE_NAME
    )

    signup_token = request.cookies.get(
        SIGNUP_COOKIE_NAME
    )

    # ── Validate Registered User ─────────────────

    if access_token:

        user_session = validate_access_token(
            request=request,
            db=db
        )

        return str(user_session.user_id)

    # ── Validate Incomplete Registration ─────────

    if signup_token:

        return get_signup_user_id(
            request=request,
            db=db
        )

    # ── Authentication Required ──────────────────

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

    now = datetime.now(timezone.utc)

    expires_at = min(
        now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        session_expires_at
    )

    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "type": "access",
        "iat": now,
        "exp": expires_at
    }

    return jwt.encode(
        payload,
        ACCESS_SECRET_KEY,
        algorithm=ALGORITHM
    )


def generate_refresh_token() -> str:

    return secrets.token_urlsafe(64)

def hash_refresh_token(token: str) -> str:

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

# ══════════════════════════════════════════════════
# Signup MANAGEMENT
# ══════════════════════════════════════════════════

def generate_signup_token() -> str:

    return secrets.token_urlsafe(64)

def invalidate_signup_tokens(
    user_id: str,
    db: Session
):

    now = datetime.now(timezone.utc)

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

    user = db.query(Users).filter(
        Users.user_id == user_id
    ).with_for_update().first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.signup_complete:
        raise HTTPException(
            status_code=409,
            detail="Registration already completed"
        )

    # ── Invalidate Previous Signup Tokens ────────

    invalidate_signup_tokens(
        user_id=user_id,
        db=db
    )

    # ── Generate Signup Token ───────────────────

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=SIGNUP_TOKEN_EXPIRE_MINUTES
    )

    signup_token = generate_signup_token()

    # ── Store Signup Token Hash ─────────────────

    signup_record = SignupCookie(
        signup_id=uuid.uuid4(),
        user_id=user_id,
        token_hash=hash_refresh_token(signup_token),
        created_at=now,
        expires_at=expires_at,
        invalidated_at=None
    )

    db.add(signup_record)
    db.flush()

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

    now = datetime.now(timezone.utc)

    max_age = max(
        0,
        int(
            (expires_at - now).total_seconds()
        )
    )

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

    signup_token = request.cookies.get(
        SIGNUP_COOKIE_NAME
    )

    if not signup_token:

        raise HTTPException(
            status_code=401,
            detail="Signup token missing"
        )

    # ── Hash Signup Token ───────────────────────

    token_hash = hash_refresh_token(
        signup_token
    )

    now = datetime.now(timezone.utc)

    # ── Validate Signup Token ───────────────────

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

    if not signup_record:

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired signup token"
        )

    return str(signup_record.user_id)

# ══════════════════════════════════════════════════
# COOKIE MANAGEMENT
# ══════════════════════════════════════════════════

def set_access_cookie(
    response: Response,
    access_token: str,
    session_expires_at: datetime
):

    now = datetime.now(timezone.utc)

    remaining_seconds = max(
        0,
        int(
            (session_expires_at - now).total_seconds()
        )
    )

    max_age = min(
        ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        remaining_seconds
    )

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

    now = datetime.now(timezone.utc)

    max_age = max(
        0,
        int(
            (session_expires_at - now).total_seconds()
        )
    )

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

    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=True,
        samesite="lax"
    )

    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=True,
        samesite="lax"
    )

    # Remove legacy refresh cookie path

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

    client_ip = None

    if request.client:

        try:

            client_ip = str(
                ipaddress.ip_address(
                    request.client.host
                )
            )

        except ValueError:

            client_ip = None

    user_agent = request.headers.get(
        "user-agent"
    )

    if user_agent:

        user_agent = user_agent[:2048]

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

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        days=SESSION_MAX_LIFETIME_DAYS
    )

    device_information = get_device_information(
        request
    )

    # ── Create User Session ─────────────────────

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

    db.add(user_session)
    db.flush()

    # ── Generate Refresh Token ──────────────────

    refresh_token = generate_refresh_token()

    refresh_record = RefreshCookie(
        refresh_id=uuid.uuid4(),
        session_id=user_session.session_id,
        token_hash=hash_refresh_token(
            refresh_token
        ),
        created_at=now,
        invalidated_at=None
    )

    db.add(refresh_record)
    db.flush()

    # ── Generate Access Token ───────────────────

    access_token = generate_access_token(
        user_id=user_id,
        session_id=user_session.session_id,
        session_expires_at=expires_at
    )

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

    access_token = request.cookies.get(
        ACCESS_COOKIE_NAME
    )

    if not access_token:

        raise HTTPException(
            status_code=401,
            detail="Access token missing"
        )

    # ── Validate JWT ────────────────────────────

    try:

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

        if payload.get("type") != "access":

            raise ValueError(
                "Invalid token type"
            )

        user_id = payload.get("sub")

        session_id = uuid.UUID(
            payload["sid"]
        )

        if not user_id:

            raise ValueError(
                "Missing user ID"
            )

    except (
        JWTError,
        ValueError,
        KeyError,
        TypeError
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid access token"
        )

    # ── Validate Database Session ───────────────

    now = datetime.now(timezone.utc)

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

    if not user_session:

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session"
        )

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

@router.get("/auth/google")
def login_page(

    request: Request,

    db: Session = Depends(get_db)

):

    # Local import prevents circular imports.

    from account_service import (

        bind_routing_to_oauth_state,

        clear_routing_cookie

    )


    try:

        # ── Generate Unique OAuth State ─────────────

        state = secrets.token_urlsafe(32)


        # ── Bind Centralized Routing Request ─────────

        routing_bound = bind_routing_to_oauth_state(

            db=db,

            request=request,

            oauth_state=state

        )


        # ── Prepare Google OAuth Parameters ─────────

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

        url = (

            "https://accounts.google.com/o/oauth2/v2/auth"

            f"?{urlencode(query_params)}"

        )


        # ── Create Authentication Redirect ─────────

        response = RedirectResponse(

            url=url,

            status_code=302

        )


        # ── Store Temporary OAuth State ────────────

        response.set_cookie(

            key=GOOGLE_STATE_COOKIE_NAME,

            value=state,

            httponly=True,

            secure=True,

            samesite="lax",

            max_age=GOOGLE_STATE_EXPIRE_MINUTES * 60,

            path="/api/auth/google/callback"

        )


        # ── Prevent Response Caching ───────────────

        response.headers["Cache-Control"] = "no-store"

        response.headers["Referrer-Policy"] = "no-referrer"


        # ── Commit OAuth Routing Association ────────

        db.commit()


        return response


    except HTTPException as exc:

        db.rollback()


        if exc.status_code == 401:

            response = RedirectResponse(

                url=f"{FRONTEND_URL}/error.html",

                status_code=302

            )


            clear_routing_cookie(

                response=response

            )


            response.headers["Cache-Control"] = "no-store"


            return response


        raise


    except Exception:

        db.rollback()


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


    from account_service import (
        authenticate_routing_request,
        clear_routing_cookie
    )

    def authentication_error():

        response = RedirectResponse(

            url=f"{FRONTEND_URL}/error.html",

            status_code=302

        )


        # ── Remove Temporary OAuth State ────────────

        response.delete_cookie(

            key=GOOGLE_STATE_COOKIE_NAME,

            path="/api/auth/google/callback",

            httponly=True,

            secure=True,

            samesite="lax"

        )


        # ── Remove Temporary Account Routing Cookie ─

        clear_routing_cookie(

            response=response

        )


        # ── Prevent Response Caching ────────────────

        response.headers["Cache-Control"] = "no-store"

        response.headers["Referrer-Policy"] = "no-referrer"


        return response


    # ── Validate OAuth State Cookie ───────────────

    stored_state = request.cookies.get(
        GOOGLE_STATE_COOKIE_NAME
    )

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
        return authentication_error()

    try:

        # ══════════════════════════════════════════
        # VALIDATE SIGNED OAUTH STATE
        # ══════════════════════════════════════════

        state_payload = jwt.decode(
            state,
            ACCESS_SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require_exp": True,
                "require_iat": True
            }
        )

        if (
            state_payload.get("type")
            != "google_oauth_state"
        ):
            return authentication_error()


        # ── Retrieve Selected Subscription ────────

        selected_plan_id = state_payload.get(
            "plan_id"
        )

        checkout_url = None

        if selected_plan_id is not None:

            selected_plan_id = str(
                uuid.UUID(selected_plan_id)
            )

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

        token_url = "https://oauth2.googleapis.com/token"

        data = {
            "code": code,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
            "grant_type": "authorization_code"
        }

        async with httpx.AsyncClient(
            timeout=15.0
        ) as client:

            client_data = await client.post(
                token_url,
                data=data
            )

            if client_data.status_code != 200:
                return authentication_error()

            info = client_data.json()

            google_access_token = info.get(
                "access_token"
            )

            if not google_access_token:
                return authentication_error()


            # ── Retrieve Google User Information ─

            userinfo_url = (
                "https://openidconnect.googleapis.com/v1/userinfo"
            )

            information = await client.get(
                userinfo_url,
                headers={
                    "Authorization": (
                        f"Bearer {google_access_token}"
                    )
                }
            )

            if information.status_code != 200:
                return authentication_error()

            google_user = information.json()

            google_sub = google_user.get("sub")

            email = google_user.get("email")

            picture = google_user.get("picture")

            email_verified = google_user.get(
                "email_verified"
            )

            if (
                not google_sub
                or not email
                or email_verified is not True
            ):
                return authentication_error()


        # ══════════════════════════════════════════
        # APPLYJO USER MANAGEMENT
        # ══════════════════════════════════════════

        # ── Retrieve Existing ApplyJo User ────────

        user = db.query(Users).filter(
            Users.google_sub == google_sub
        ).with_for_update().first()


        # ── Create New User ───────────────────────

        if not user:

            user = Users(
                google_sub=google_sub,
                email=email,
                profile_photo_url=picture,
                signup_complete=False
            )

            db.add(user)
            db.flush()


        # ── Update Existing User ─────────────────

        else:

            user.email = email

            user.profile_photo_url = picture

        user_id = str(user.user_id)


        # ── Authenticate Original Account Routing Request ─

        routing_authenticated = authenticate_routing_request(

            db=db,

            request=request,

            oauth_state=state,

            user_id=user_id

        )


        # ── Determine Authentication Continuation URL ──────

        if routing_authenticated:

            continuation_url = (
                ACCOUNT_ROUTER_CONTINUATION_URL
            )


        else:

            # Temporary compatibility with direct Google login.

            if user.signup_complete:

                continuation_url = (
                    f"{FRONTEND_URL}/apply.html"
                )

            else:

                continuation_url = (
                    f"{FRONTEND_URL}/signup.html"
                )

        # ══════════════════════════════════════════
        # COMPLETED REGISTRATION
        # ══════════════════════════════════════════

        if user.signup_complete:

            # ── Create Production Session ────────

            authentication_session = create_user_session(
                user_id=user_id,
                request=request,
                db=db
            )


            # ── Invalidate Remaining Signup Tokens

            invalidate_signup_tokens(
                user_id=user_id,
                db=db
            )


            # ── Determine Redirect Destination ───

            response = RedirectResponse(
                url=continuation_url,
                status_code=302
            )


            # ── Issue Access Cookie ───────────────

            set_access_cookie(
                response=response,
                access_token=authentication_session[
                    "access_token"
                ],
                session_expires_at=authentication_session[
                    "expires_at"
                ]
            )


            # ── Issue Refresh Cookie ──────────────

            set_refresh_cookie(
                response=response,
                refresh_token=authentication_session[
                    "refresh_token"
                ],
                session_expires_at=authentication_session[
                    "expires_at"
                ]
            )


            # ── Remove Signup Cookie ──────────────

            clear_signup_cookie(
                response=response
            )


        # ══════════════════════════════════════════
        # INCOMPLETE REGISTRATION
        # ══════════════════════════════════════════

        else:

            # ── Create Temporary Signup Session ──

            signup_session = create_signup_session(
                user_id=user_id,
                db=db
            )


            # ── Determine Redirect Destination ───

            response = RedirectResponse(
                url=continuation_url,
                status_code=302
            )


            # ── Remove Existing Production Cookies

            clear_authentication_cookies(
                response=response
            )


            # ── Issue Signup Cookie ───────────────

            set_signup_cookie(
                response=response,
                signup_token=signup_session[
                    "signup_token"
                ],
                expires_at=signup_session[
                    "expires_at"
                ]
            )


        # ══════════════════════════════════════════
        # FINAL AUTHENTICATION CLEANUP
        # ══════════════════════════════════════════

        # ── Remove Temporary OAuth State Cookie ──

        response.delete_cookie(
            key=GOOGLE_STATE_COOKIE_NAME,
            path="/api/auth/google/callback",
            httponly=True,
            secure=True,
            samesite="lax"
        )


        # ── Remove Legacy Authentication Cookies ─

        response.delete_cookie(
            key="access_token",
            domain=".applyjo.com",
            path="/",
            httponly=True,
            secure=True,
            samesite="none"
        )

        response.delete_cookie(
            key="refresh_token",
            domain=".applyjo.com",
            path="/",
            httponly=True,
            secure=True,
            samesite="none"
        )


        # ── Prevent Response Caching ──────────────

        response.headers["Cache-Control"] = "no-store"


        # ── Commit All Database Changes ──────────

        db.commit()

        return response

    except Exception as e:

        db.rollback()

        print(
            f"Google authentication failed: "
            f"{type(e).__name__}"
        )

        return authentication_error()


@router.post("/auth/refresh")
def refresh_tokens(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    try:

        # ── Retrieve Refresh Token ──────────────────

        refresh_token = request.cookies.get(
            REFRESH_COOKIE_NAME
        )

        if not refresh_token:

            raise HTTPException(
                status_code=401,
                detail="Refresh token missing"
            )

        # ── Hash Refresh Token ──────────────────────

        token_hash = hash_refresh_token(
            refresh_token
        )

        # ── Retrieve Refresh Token Record ───────────

        refresh_record = db.query(
            RefreshCookie
        ).filter(
            RefreshCookie.token_hash == token_hash
        ).first()

        if not refresh_record:

            raise HTTPException(
                status_code=401,
                detail="Invalid refresh token"
            )

        # ── Retrieve and Lock User Session ──────────

        user_session = db.query(
            UserSessions
        ).filter(
            UserSessions.session_id ==
            refresh_record.session_id
        ).with_for_update().first()

        if not user_session:

            raise HTTPException(
                status_code=401,
                detail="User session not found"
            )

        # ── Revalidate Refresh Token After Lock ─────

        db.refresh(refresh_record)

        now = datetime.now(timezone.utc)

        if refresh_record.invalidated_at is not None:

            raise HTTPException(
                status_code=401,
                detail="Refresh token invalidated"
            )

        # ── Validate User Session ───────────────────

        if (
            user_session.revoked_at is not None
            or user_session.expires_at <= now
        ):

            raise HTTPException(
                status_code=401,
                detail="Invalid or expired user session"
            )

        # ── Validate Registered User ────────────────

        user = db.query(
            Users
        ).filter(
            Users.user_id == user_session.user_id,
            Users.signup_complete.is_(True)
        ).first()

        if not user:

            raise HTTPException(
                status_code=401,
                detail="Invalid registered user"
            )

        # ── Determine Refresh Token Rotation ───────

        rotation_required = (
            now >= (
                user_session.last_rotated_at
                + timedelta(
                    days=REFRESH_TOKEN_ROTATION_DAYS
                )
            )
        )

        new_refresh_token = None

        # ── Rotate Refresh Token If Required ────────

        if rotation_required:

            # Invalidate Existing Refresh Token

            refresh_record.invalidated_at = now

            db.flush()

            # Generate New Refresh Token

            new_refresh_token = generate_refresh_token()

            # Store New Refresh Token Hash

            new_refresh_record = RefreshCookie(
                refresh_id=uuid.uuid4(),
                session_id=user_session.session_id,
                token_hash=hash_refresh_token(
                    new_refresh_token
                ),
                created_at=now,
                invalidated_at=None
            )

            db.add(new_refresh_record)

            # Update Last Rotation Time

            user_session.last_rotated_at = now

        # ── Update Last Active Time ─────────────────

        user_session.last_active_at = now

        # ── Generate New Access Token ───────────────

        new_access_token = generate_access_token(
            user_id=str(user_session.user_id),
            session_id=user_session.session_id,
            session_expires_at=user_session.expires_at
        )

        # ── Issue New Access Cookie ─────────────────

        set_access_cookie(
            response=response,
            access_token=new_access_token,
            session_expires_at=user_session.expires_at
        )

        # ── Issue New Refresh Cookie If Rotated ─────

        if new_refresh_token is not None:

            set_refresh_cookie(
                response=response,
                refresh_token=new_refresh_token,
                session_expires_at=user_session.expires_at
            )

        # ── Prevent Authentication Response Caching ─

        response.headers["Cache-Control"] = "no-store"

        # ── Commit All Database Changes ──────────────

        db.commit()

        # ── Successful Response ─────────────────────

        return {
            "authenticated": True,
            "refresh_token_rotated": rotation_required
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()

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

    response.headers["Cache-Control"] = "no-store"

    # ── Successful Signup Authentication ────────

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

    user_session = validate_access_token(
        request=request,
        db=db
    )

    # ── Prevent Authentication Response Caching ──

    response.headers["Cache-Control"] = "no-store"

    # ── Successful Authentication ───────────────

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