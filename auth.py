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
from urllib.parse import urlencode
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from database.database import (
    Users,
    RefreshToken,
    RefreshCookie,
    UserSessions,
    get_db
)

router = APIRouter()

load_dotenv()

# ── Google OAuth Configuration ──────────────────

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI")
FRONTEND_URL = os.getenv("FRONTEND_URL")

# ── Legacy Authentication ───────────────────────

SECRET_KEY = os.getenv("SECRET_KEY")
REFRESH_SECRET_KEY = os.getenv("REFRESH_SECRET_KEY")

# ── New Authentication Configuration ────────────

ACCESS_SECRET_KEY = os.environ["APPLYJO_ACCESS_SECRET_KEY"]

ALGORITHM = "HS256"

ACCESS_COOKIE_NAME = "applyjo_access_token"
REFRESH_COOKIE_NAME = "applyjo_refresh_token"

ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_ROTATION_DAYS = 7
SESSION_MAX_LIFETIME_DAYS = 90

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
        path="/auth"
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


@router.get("/auth/google")
def login_page():
    query_params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": "openid https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/userinfo.profile",
        "access_type": "offline",
        "prompt": "consent",
    }
    url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(query_params)}"
    return RedirectResponse(url)


@router.get("/auth/google/callback")
async def retrieve_information(code: str, db: Session = Depends(get_db)):
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code",
    }

    async with httpx.AsyncClient() as client:
        client_data = await client.post(token_url, data=data)
        if client_data.status_code != 200:
            return RedirectResponse(url=f"{FRONTEND_URL}/error.html")

        info = client_data.json()
        google_access_token = info.get("access_token")
        if not google_access_token:
            return RedirectResponse(url=f"{FRONTEND_URL}/error.html")

        userinfo_url = "https://openidconnect.googleapis.com/v1/userinfo"
        information = await client.get(
            userinfo_url, headers={"Authorization": f"Bearer {google_access_token}"}
        )
        if information.status_code != 200:
            return RedirectResponse(url=f"{FRONTEND_URL}/error.html")

        google_user = information.json()
        google_sub = google_user.get("sub")
        email = google_user.get("email")
        picture = google_user.get("picture")

    try:
        user = db.query(Users).filter(Users.google_sub == google_sub).first()

        if not user:
            user = Users(
                google_sub=google_sub,
                email=email,
                profile_photo_url=picture,
                signup_complete=False,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            user.email = email
            user.profile_photo_url = picture
            db.commit()

        access_token = create_access_token({"sub": str(user.user_id)})
        refresh_token = create_refresh_token({"sub": str(user.user_id)})

        db_refresh_token = RefreshToken(
            user_id=str(user.user_id),
            token=refresh_token,
            is_valid=True,
            expires_at=datetime.utcnow() + timedelta(days=7),
        )
        db.add(db_refresh_token)
        db.commit()

        if user.signup_complete:
            redirect_url = f"{FRONTEND_URL}/emails.html"
        else:
            redirect_url = f"{FRONTEND_URL}/signup.html"
        response = RedirectResponse(url=redirect_url, status_code=302)
        response.set_cookie("access_token", access_token, httponly=True, samesite="none", secure=True, max_age=1200, domain=".applyjo.com")
        response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="none", secure=True, max_age=604800, domain=".applyjo.com")
        return response

    except Exception as e:
        print(f"Auth error: {e}")
        db.rollback()
        return RedirectResponse(url=f"{FRONTEND_URL}/error.html")


@router.post("/auth/refresh")
async def refresh_tokens(request: Request, db: Session = Depends(get_db)):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        return JSONResponse(status_code=401, content={"detail": "No refresh token"})

    try:
        payload = jwt.decode(refresh_token, REFRESH_SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
    except JWTError:
        return JSONResponse(status_code=401, content={"detail": "Invalid refresh token"})

    db_token = db.query(RefreshToken).filter(
        RefreshToken.token == refresh_token,
        RefreshToken.is_valid == True,
        RefreshToken.expires_at > datetime.utcnow()
    ).first()

    if not db_token:
        return JSONResponse(status_code=401, content={"detail": "Refresh token has been rotated or invalidated"})

    db_token.is_valid = False
    db.commit()

    new_access_token = create_access_token({"sub": user_id})
    new_refresh_token = create_refresh_token({"sub": user_id})

    new_db_token = RefreshToken(
        user_id=user_id,
        token=new_refresh_token,
        is_valid=True,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    db.add(new_db_token)
    db.commit()

    response = JSONResponse({"message": "Tokens refreshed"})
    response.set_cookie("access_token", new_access_token, httponly=True, samesite="none", secure=True, max_age=1200, domain=".applyjo.com")
    response.set_cookie("refresh_token", new_refresh_token, httponly=True, samesite="none", secure=True, max_age=604800, domain=".applyjo.com")
    return response