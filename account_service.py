from uuid import UUID

import hashlib
import secrets

from typing import Literal
from urllib.parse import urlsplit

from fastapi import Request, Response
from pydantic import BaseModel, ConfigDict

from fastapi import HTTPException

from sqlalchemy import text
from sqlalchemy.orm import Session

from checkout import (
    STRIPE_MODE,
    STRIPE_LIVEMODE,
    check_completed_checkout
)

from subscription_service import (
    is_subscription_eligible,
    has_production_financial_coverage,
    has_unresolved_production_financial_events,
    has_sandbox_financial_coverage,
    has_unresolved_sandbox_financial_events
)

from urllib.parse import urlencode

from fastapi.responses import RedirectResponse

# ============================================================
# ACCOUNT ROUTING CONFIGURATION
# ============================================================

ROUTING_COOKIE_NAME = "__Host-applyjo_routing"

ROUTING_EXPIRATION_SECONDS = 900


# ============================================================
# ACCOUNT ROUTING REQUEST MODEL
# ============================================================

class AccountRouteRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    current_destination: Literal[
        "home",
        "google",
        "checkout",
        "signup",
        "apply",
        "settings"
    ]

    goal_destination: Literal[
        "apply",
        "signup",
        "checkout",
        "settings"
    ]

    selected_plan_id: UUID | None = None


# ============================================================
# VALIDATE ACCOUNT ROUTING ORIGIN
# ============================================================

def validate_account_routing_origin(
    request: Request
):

    _aj_trace('account_service.py:79 validate_account_routing_origin ImportFrom', locals())
    from auth import ALLOWED_FRONTEND_ORIGINS

    _aj_trace('account_service.py:81 validate_account_routing_origin If', locals())
    if request.headers.get("origin") not in ALLOWED_FRONTEND_ORIGINS:

        _aj_trace('account_service.py:83 validate_account_routing_origin Raise', locals())
        raise HTTPException(
            status_code=403,
            detail="Invalid request origin."
        )


# ============================================================
# VALIDATE ROUTING PLAN SELECTION
# ============================================================

def validate_routing_plan(
    db: Session,
    payload: AccountRouteRequest
):

    _aj_trace('account_service.py:98 validate_routing_plan If', locals())
    if payload.selected_plan_id is None:

        _aj_trace('account_service.py:100 validate_routing_plan Return', locals())
        return


    _aj_trace('account_service.py:103 validate_routing_plan If', locals())
    if payload.goal_destination not in (
        "checkout",
        "settings"
    ):

        _aj_trace('account_service.py:108 validate_routing_plan Raise', locals())
        raise HTTPException(
            status_code=400,
            detail="Invalid destination for plan selection."
        )


    _aj_trace('account_service.py:114 validate_routing_plan Assign', locals())
    plan_id = db.execute(
        text("""
            SELECT plan_id

            FROM public.subscription_plans

            WHERE plan_id = :plan_id

            AND is_active = true
        """),
        {
            "plan_id": payload.selected_plan_id
        }
    ).scalar_one_or_none()


    _aj_trace('account_service.py:130 validate_routing_plan If', locals())
    if plan_id is None:

        _aj_trace('account_service.py:132 validate_routing_plan Raise', locals())
        raise HTTPException(
            status_code=404,
            detail="Subscription plan not found."
        )


# ============================================================
# HASH TEMPORARY ROUTING TOKEN
# ============================================================

def hash_routing_token(
    token: str
) -> str:

    _aj_trace('account_service.py:146 hash_routing_token Return', locals())
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# ============================================================
# SET TEMPORARY ROUTING COOKIE
# ============================================================

def set_routing_cookie(
    response: Response,
    routing_token: str
):

    _aj_trace('account_service.py:160 set_routing_cookie Expr', locals())
    response.set_cookie(

        key=ROUTING_COOKIE_NAME,

        value=routing_token,

        httponly=True,

        secure=True,

        samesite="lax",

        max_age=ROUTING_EXPIRATION_SECONDS,

        path="/"

    )


# ============================================================
# CLEAR TEMPORARY ROUTING COOKIE
# ============================================================

def clear_routing_cookie(
    response: Response
):

    _aj_trace('account_service.py:187 clear_routing_cookie Expr', locals())
    response.delete_cookie(

        key=ROUTING_COOKIE_NAME,

        httponly=True,

        secure=True,

        samesite="lax",

        path="/"

    )


# ============================================================
# CREATE TEMPORARY ACCOUNT ROUTING REQUEST
# ============================================================

def create_account_routing_request(

    db: Session,

    payload: AccountRouteRequest

):

    _aj_trace('account_service.py:214 create_account_routing_request Expr validate_routing_plan', locals())
    validate_routing_plan(
        db=db,
        payload=payload
    )


    # ── Generate Random Routing Token ─────────────

    _aj_trace('account_service.py:222 create_account_routing_request Assign', locals())
    routing_token = secrets.token_urlsafe(32)


    # ── Store Only The Token Hash ─────────────────

    _aj_trace('account_service.py:227 create_account_routing_request Expr', locals())
    db.execute(
        text("""

            INSERT INTO public.account_routing_requests (

                token_hash,

                current_destination,

                goal_destination,

                selected_plan_id,

                expires_at

            )

            VALUES (

                :token_hash,

                :current_destination,

                :goal_destination,

                :selected_plan_id,

                clock_timestamp()
                    + INTERVAL '15 minutes'

            )

        """),
        {

            "token_hash":
                hash_routing_token(routing_token),

            "current_destination":
                payload.current_destination,

            "goal_destination":
                payload.goal_destination,

            "selected_plan_id":
                payload.selected_plan_id

        }
    )


    _aj_trace('account_service.py:278 create_account_routing_request Return', locals())
    return routing_token

# ============================================================
# RESOLVE REQUESTED ACCOUNT DESTINATION
# ============================================================

def resolve_requested_destination(

    db: Session,

    user_id: str,

    payload: AccountRouteRequest

):

    _aj_trace('account_service.py:294 resolve_requested_destination Expr validate_routing_plan', locals())
    validate_routing_plan(
        db=db,
        payload=payload
    )


    _aj_trace('account_service.py:300 resolve_requested_destination Assign resolve_account_route', locals())
    route = resolve_account_route(

        db=db,

        user_id=user_id,

        selected_plan_id=payload.selected_plan_id

    )


    # ── Respect Requested Settings Destination ────

    _aj_trace('account_service.py:313 resolve_requested_destination If', locals())
    if (

        payload.goal_destination == "settings"

        and route["signup_complete"]

        and route["destination"] == "apply"

    ):

        _aj_trace('account_service.py:323 resolve_requested_destination Assign', locals())
        route["destination"] = "settings"

        _aj_trace('account_service.py:325 resolve_requested_destination Assign', locals())
        route["section"] = "subscription"

        _aj_trace('account_service.py:327 resolve_requested_destination Assign', locals())
        route["action"] = "view_subscription"


    # ── Preserve Navigation Context ───────────────

    _aj_trace('account_service.py:332 resolve_requested_destination Return', locals())
    return {

        **route,

        "current_destination":
            payload.current_destination,

        "goal_destination":
            payload.goal_destination,

        "resolved_destination":
            route["destination"]

    }

# ============================================================
# SUBSCRIPTION ROUTING CONSTANTS
# ============================================================

TERMINAL_SUBSCRIPTION_STATUSES = frozenset({
    "canceled",
    "incomplete_expired"
})


PAYMENT_RECOVERY_STATUSES = frozenset({
    "past_due",
    "unpaid"
})


# ============================================================
# DETERMINE ACCOUNT DESTINATION
# ============================================================

def determine_account_destination(

    signup_complete: bool,

    subscription: dict | None,

    selected_plan_id: UUID | None = None,

    checkout_pending: bool = False,

    financially_eligible: bool = False

):

    # ── Outstanding Checkout Verification ─────────

    _aj_trace('account_service.py:383 determine_account_destination If', locals())
    if checkout_pending:

        _aj_trace('account_service.py:385 determine_account_destination Return', locals())
        return {

            "destination": "checkout",

            "action": "verify_payment",

            "selected_plan_id": selected_plan_id

        }


    # ── Determine Existing Subscription Status ─────

    _aj_trace('account_service.py:398 determine_account_destination Assign', locals())
    subscription_status = (

        subscription["status"]

        if subscription is not None

        else None

    )


    _aj_trace('account_service.py:409 determine_account_destination Assign', locals())
    has_current_subscription = (

        subscription is not None

        and subscription_status
            not in TERMINAL_SUBSCRIPTION_STATUSES

    )


    # ── Handle Existing Subscription ───────────────

    _aj_trace('account_service.py:421 determine_account_destination If', locals())
    if has_current_subscription:


        # ── Outstanding Subscription Payment ──────

        _aj_trace('account_service.py:426 determine_account_destination If', locals())
        if subscription_status in PAYMENT_RECOVERY_STATUSES:

            _aj_trace('account_service.py:428 determine_account_destination Return', locals())
            return {

                "destination": "settings",

                "section": "billing",

                "action": "recover_payment",

                "selected_plan_id": selected_plan_id

            }


        # ── Subscription Payment Not Completed ─────

        _aj_trace('account_service.py:443 determine_account_destination If', locals())
        if subscription_status == "incomplete":

            _aj_trace('account_service.py:445 determine_account_destination Return', locals())
            return {

                "destination": "checkout",

                "action": "verify_payment",

                "selected_plan_id": selected_plan_id

            }


        # ── Financial Access Restricted ─────────────

        _aj_trace('account_service.py:458 determine_account_destination If', locals())
        if not financially_eligible:

            _aj_trace('account_service.py:460 determine_account_destination Return', locals())
            return {

                "destination": "settings",

                "section": "billing",

                "action": "review_financial_status",

                "selected_plan_id": selected_plan_id

            }


        # ── Complete Remaining Signup ──────────────

        _aj_trace('account_service.py:475 determine_account_destination If', locals())
        if not signup_complete:

            _aj_trace('account_service.py:477 determine_account_destination Return', locals())
            return {

                "destination": "signup",

                "action": "resume_signup",

                "selected_plan_id": selected_plan_id

            }


        # ── Existing Customer Selected A Plan ──────

        _aj_trace('account_service.py:490 determine_account_destination If', locals())
        if selected_plan_id is not None:

            _aj_trace('account_service.py:492 determine_account_destination Assign', locals())
            current_plan_id = UUID(
                str(subscription["plan_id"])
            )


            _aj_trace('account_service.py:497 determine_account_destination If', locals())
            if current_plan_id == selected_plan_id:

                _aj_trace('account_service.py:499 determine_account_destination Return', locals())
                return {

                    "destination": "settings",

                    "section": "subscription",

                    "action": "view_current_plan",

                    "selected_plan_id": selected_plan_id

                }


            _aj_trace('account_service.py:512 determine_account_destination Return', locals())
            return {

                "destination": "settings",

                "section": "subscription",

                "action": "change_plan",

                "selected_plan_id": selected_plan_id

            }


        # ── Registered And Financially Eligible ────

        _aj_trace('account_service.py:527 determine_account_destination Return', locals())
        return {

            "destination": "apply",

            "action": "open_dashboard",

            "selected_plan_id": None

        }


    # ── No Current Subscription ────────────────────

    _aj_trace('account_service.py:540 determine_account_destination If', locals())
    if selected_plan_id is not None:

        _aj_trace('account_service.py:542 determine_account_destination Return', locals())
        return {

            "destination": "checkout",

            "action": "create_checkout",

            "selected_plan_id": selected_plan_id

        }


    # ── Resume Incomplete Registration ──────────────

    _aj_trace('account_service.py:555 determine_account_destination If', locals())
    if not signup_complete:

        _aj_trace('account_service.py:557 determine_account_destination Return', locals())
        return {

            "destination": "signup",

            "action": "resume_signup",

            "selected_plan_id": None

        }


    # ── Registered User Without Subscription ────────

    _aj_trace('account_service.py:570 determine_account_destination Return', locals())
    return {

        "destination": "apply",

        "action": "subscription_required",

        "selected_plan_id": None

    }


# ============================================================
# RETRIEVE AUTHENTICATED ACCOUNT ROUTING STATE
# ============================================================

def get_account_routing_state(

    db: Session,

    user_id: str,

    selected_plan_id: UUID | None = None

):

    # ── Validate Subscription Environment ──────────

    _aj_trace('account_service.py:597 get_account_routing_state If', locals())
    if STRIPE_MODE == "test":

        _aj_trace('account_service.py:599 get_account_routing_state Assign', locals())
        schema = "sandbox"

    elif STRIPE_MODE == "live":

        _aj_trace('account_service.py:603 get_account_routing_state Assign', locals())
        schema = "public"

    else:

        _aj_trace('account_service.py:607 get_account_routing_state Raise', locals())
        raise RuntimeError(
            "Invalid subscription environment."
        )


    # ── Retrieve And Lock Authenticated User ───────

    _aj_trace('account_service.py:614 get_account_routing_state Assign', locals())
    user = db.execute(
        text("""

            SELECT

                user_id,

                signup_complete

            FROM public.users

            WHERE user_id = :user_id

            FOR UPDATE

        """),
        {
            "user_id": user_id
        }
    ).mappings().one_or_none()


    _aj_trace('account_service.py:636 get_account_routing_state If', locals())
    if user is None:

        _aj_trace('account_service.py:638 get_account_routing_state Raise', locals())
        raise HTTPException(

            status_code=404,

            detail="User not found."

        )


    # ── Validate Selected Subscription Plan ────────

    _aj_trace('account_service.py:649 get_account_routing_state If', locals())
    if selected_plan_id is not None:

        _aj_trace('account_service.py:651 get_account_routing_state Assign', locals())
        selected_plan = db.execute(
            text("""

                SELECT plan_id

                FROM public.subscription_plans

                WHERE plan_id = :plan_id

                AND is_active = true

            """),
            {
                "plan_id": selected_plan_id
            }
        ).scalar_one_or_none()


        _aj_trace('account_service.py:669 get_account_routing_state If', locals())
        if selected_plan is None:

            _aj_trace('account_service.py:671 get_account_routing_state Raise', locals())
            raise HTTPException(

                status_code=404,

                detail="Subscription plan not found."

            )


    # ── Retrieve Current Subscription ──────────────

    _aj_trace('account_service.py:682 get_account_routing_state Assign', locals())
    subscription = db.execute(
        text(f"""

            SELECT

                s.subscription_id,

                s.user_id,

                s.plan_id,

                s.status,

                s.started_at,

                s.billing_period_start,

                s.billing_period_end,

                s.paid_through,

                s.cancel_at_period_end,

                s.canceled_at,

                p.plan_name,

                p.weekly_swipe_limit

            FROM {schema}.user_subscriptions AS s

            JOIN public.subscription_plans AS p

                ON p.plan_id = s.plan_id

            WHERE s.user_id = :user_id

            AND s.status NOT IN (

                'canceled',

                'incomplete_expired'

            )

            FOR UPDATE OF s

        """),
        {
            "user_id": user_id
        }
    ).mappings().one_or_none()


    _aj_trace('account_service.py:736 get_account_routing_state If', locals())
    if subscription is not None:

        _aj_trace('account_service.py:738 get_account_routing_state Assign', locals())
        subscription = dict(subscription)


    # ── Retrieve Current Database Time ─────────────

    _aj_trace('account_service.py:743 get_account_routing_state Assign', locals())
    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Initialize Financial Eligibility ───────────

    _aj_trace('account_service.py:750 get_account_routing_state Assign', locals())
    financially_eligible = False

    _aj_trace('account_service.py:752 get_account_routing_state Assign', locals())
    checkout_pending = False


    # ── Verify Existing Subscription ───────────────

    _aj_trace('account_service.py:757 get_account_routing_state If', locals())
    if subscription is not None:

        _aj_trace('account_service.py:759 get_account_routing_state Assign', locals())
        subscription_id = subscription[
            "subscription_id"
        ]


        _aj_trace('account_service.py:764 get_account_routing_state If', locals())
        if is_subscription_eligible(

            subscription=subscription,

            now=current_time

        ):

            _aj_trace('account_service.py:772 get_account_routing_state If', locals())
            if STRIPE_MODE == "test":

                _aj_trace('account_service.py:774 get_account_routing_state Assign', locals())
                financially_eligible = (

                    has_sandbox_financial_coverage(

                        db=db,

                        subscription_id=subscription_id,

                        now=current_time

                    )

                    and not
                    has_unresolved_sandbox_financial_events(

                        db=db,

                        subscription_id=subscription_id

                    )

                )


            else:

                _aj_trace('account_service.py:800 get_account_routing_state Assign', locals())
                financially_eligible = (

                    has_production_financial_coverage(

                        db=db,

                        subscription_id=subscription_id,

                        now=current_time

                    )

                    and not
                    has_unresolved_production_financial_events(

                        db=db,

                        subscription_id=subscription_id

                    )

                )


    # ── Check Unreconciled Completed Checkouts ──────

    else:

        _aj_trace('account_service.py:828 get_account_routing_state Try', locals())
        try:

            _aj_trace('account_service.py:830 get_account_routing_state Expr', locals())
            check_completed_checkout(

                db=db,

                user_id=user_id

            )


        except HTTPException as exc:

            _aj_trace('account_service.py:841 get_account_routing_state If', locals())
            if exc.status_code != 409:

                _aj_trace('account_service.py:843 get_account_routing_state Raise', locals())
                raise


            # A checkout conflict must not result
            # in creating another subscription.

            _aj_trace('account_service.py:849 get_account_routing_state Assign', locals())
            checkout_pending = True


    # ── Return Authoritative Account State ─────────

    _aj_trace('account_service.py:854 get_account_routing_state Return', locals())
    return {

        "authenticated": True,

        "signup_complete":
            user["signup_complete"] is True,

        "subscription":
            subscription,

        "selected_plan_id":
            selected_plan_id,

        "financially_eligible":
            financially_eligible,

        "checkout_pending":
            checkout_pending,

        "livemode":
            STRIPE_LIVEMODE

    }


# ============================================================
# RESOLVE AUTHENTICATED ACCOUNT ROUTE
# ============================================================

def resolve_account_route(

    db: Session,

    user_id: str,

    selected_plan_id: UUID | None = None

):

    # ── Retrieve Authoritative Account State ───────

    _aj_trace('account_service.py:895 resolve_account_route Assign get_account_routing_state', locals())
    state = get_account_routing_state(

        db=db,

        user_id=user_id,

        selected_plan_id=selected_plan_id

    )


    # ── Determine Correct Destination ──────────────

    _aj_trace('account_service.py:908 resolve_account_route Assign determine_account_destination', locals())
    route = determine_account_destination(

        signup_complete=state["signup_complete"],

        subscription=state["subscription"],

        selected_plan_id=state["selected_plan_id"],

        checkout_pending=state["checkout_pending"],

        financially_eligible=state[
            "financially_eligible"
        ]

    )


    # ── Protect Incomplete Registration ────────────

    _aj_trace('account_service.py:927 resolve_account_route If', locals())
    if (

        not state["signup_complete"]

        and route["destination"] == "settings"

    ):

        _aj_trace('account_service.py:935 resolve_account_route Assign', locals())
        route = {

            **route,

            "destination": "checkout",

            "section": "billing",

            "action": "review_existing_subscription"

        }


    _aj_trace('account_service.py:948 resolve_account_route Assign', locals())
    subscription = state["subscription"]


    # ── Return Public Routing Information ───────────

    _aj_trace('account_service.py:953 resolve_account_route Return', locals())
    return {

        "authenticated": True,

        "signup_complete":
            state["signup_complete"],

        "financially_eligible":
            state["financially_eligible"],

        "has_subscription":
            subscription is not None,

        "subscription_status": (

            subscription["status"]

            if subscription is not None

            else None

        ),

        "current_plan_id": (

            subscription["plan_id"]

            if subscription is not None

            else None

        ),

        "current_plan_name": (

            subscription["plan_name"]

            if subscription is not None

            else None

        ),

        "billing_period_end": (

            subscription["billing_period_end"]

            if subscription is not None

            else None

        ),

        "livemode":
            state["livemode"],

        **route

    }


# ============================================================
# BIND ROUTING REQUEST TO GOOGLE OAUTH STATE
# ============================================================

def bind_routing_to_oauth_state(

    db: Session,

    request: Request,

    oauth_state: str

):

    _aj_trace('account_service.py:1028 bind_routing_to_oauth_state Assign request_cookie=ROUTING_COOKIE_NAME', locals())
    routing_token = request.cookies.get(
        ROUTING_COOKIE_NAME
    )


    # Allow existing direct Google login during migration.

    _aj_trace('account_service.py:1035 bind_routing_to_oauth_state If', locals())
    if not routing_token:

        _aj_trace('account_service.py:1037 bind_routing_to_oauth_state Return', locals())
        return False


    # ── Bind Pending Routing Request ──────────────

    _aj_trace('account_service.py:1042 bind_routing_to_oauth_state Assign', locals())
    result = db.execute(
        text("""

            UPDATE public.account_routing_requests

            SET oauth_state_hash = :state_hash

            WHERE token_hash = :token_hash

            AND status = 'pending'

            AND oauth_state_hash IS NULL

            AND expires_at > clock_timestamp()

            RETURNING routing_id

        """),
        {

            "state_hash":
                hash_routing_token(oauth_state),

            "token_hash":
                hash_routing_token(routing_token)

        }
    ).scalar_one_or_none()


    _aj_trace('account_service.py:1072 bind_routing_to_oauth_state If', locals())
    if result is None:

        _aj_trace('account_service.py:1074 bind_routing_to_oauth_state Raise', locals())
        raise HTTPException(

            status_code=401,

            detail="Invalid or expired routing request."

        )


    _aj_trace('account_service.py:1083 bind_routing_to_oauth_state Return', locals())
    return True


# ============================================================
# AUTHENTICATE ROUTING REQUEST AFTER GOOGLE LOGIN
# ============================================================

def authenticate_routing_request(

    db: Session,

    request: Request,

    oauth_state: str,

    user_id: str

):

    # ── Retrieve Routing Request By OAuth State ────

    _aj_trace('account_service.py:1104 authenticate_routing_request Assign', locals())
    routing = db.execute(
        text("""

            SELECT

                routing_id,

                token_hash,

                status,

                expires_at

            FROM public.account_routing_requests

            WHERE oauth_state_hash = :state_hash

            FOR UPDATE

        """),
        {

            "state_hash":
                hash_routing_token(oauth_state)

        }
    ).mappings().one_or_none()


    # Existing direct Google login without routing.

    _aj_trace('account_service.py:1135 authenticate_routing_request If', locals())
    if routing is None:

        _aj_trace('account_service.py:1137 authenticate_routing_request Return', locals())
        return False


    _aj_trace('account_service.py:1140 authenticate_routing_request Assign request_cookie=ROUTING_COOKIE_NAME', locals())
    routing_token = request.cookies.get(
        ROUTING_COOKIE_NAME
    )


    # ── Verify Original Browser ──────────────────

    _aj_trace('account_service.py:1147 authenticate_routing_request If', locals())
    if (

        not routing_token

        or not secrets.compare_digest(

            routing["token_hash"],

            hash_routing_token(routing_token)

        )

    ):

        _aj_trace('account_service.py:1161 authenticate_routing_request Raise', locals())
        raise HTTPException(

            status_code=401,

            detail="Routing browser verification failed."

        )


    _aj_trace('account_service.py:1170 authenticate_routing_request Assign', locals())
    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Reject Expired Or Replayed Requests ───────

    _aj_trace('account_service.py:1177 authenticate_routing_request If', locals())
    if (

        routing["status"] != "pending"

        or routing["expires_at"] <= current_time

    ):

        _aj_trace('account_service.py:1185 authenticate_routing_request Raise', locals())
        raise HTTPException(

            status_code=401,

            detail="Routing request is no longer valid."

        )


    # ── Associate Verified Google User ───────────

    _aj_trace('account_service.py:1196 authenticate_routing_request Assign', locals())
    result = db.execute(
        text("""

            UPDATE public.account_routing_requests

            SET

                user_id = :user_id,

                status = 'authenticated'

            WHERE routing_id = :routing_id

            AND status = 'pending'

            AND expires_at > clock_timestamp()

        """),
        {

            "user_id": user_id,

            "routing_id": routing["routing_id"]

        }
    )


    _aj_trace('account_service.py:1224 authenticate_routing_request If', locals())
    if result.rowcount != 1:

        _aj_trace('account_service.py:1226 authenticate_routing_request Raise', locals())
        raise RuntimeError(
            "Unable to authenticate routing request."
        )


    _aj_trace('account_service.py:1231 authenticate_routing_request Return', locals())
    return True

# ============================================================
# RESUME AUTHENTICATED ACCOUNT ROUTING REQUEST
# ============================================================

def resume_account_routing_request(

    db: Session,

    request: Request,

    user_id: str

):

    _aj_trace('account_service.py:1247 resume_account_routing_request Assign request_cookie=ROUTING_COOKIE_NAME', locals())
    routing_token = request.cookies.get(
        ROUTING_COOKIE_NAME
    )


    _aj_trace('account_service.py:1252 resume_account_routing_request If', locals())
    if not routing_token:

        _aj_trace('account_service.py:1254 resume_account_routing_request Raise', locals())
        raise HTTPException(

            status_code=401,

            detail="Routing token missing."

        )


    # ── Retrieve And Lock Routing Request ──────────

    _aj_trace('account_service.py:1265 resume_account_routing_request Assign', locals())
    routing = db.execute(
        text("""

            SELECT

                routing_id,

                user_id,

                current_destination,

                goal_destination,

                selected_plan_id,

                status,

                expires_at

            FROM public.account_routing_requests

            WHERE token_hash = :token_hash

            FOR UPDATE

        """),
        {

            "token_hash":
                hash_routing_token(routing_token)

        }
    ).mappings().one_or_none()


    _aj_trace('account_service.py:1300 resume_account_routing_request Assign', locals())
    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Independently Verify Routing Ownership ─────

    _aj_trace('account_service.py:1307 resume_account_routing_request If', locals())
    if (

        routing is None

        or routing["status"] != "authenticated"

        or routing["expires_at"] <= current_time

        or str(routing["user_id"]) != user_id

    ):

        _aj_trace('account_service.py:1319 resume_account_routing_request Raise', locals())
        raise HTTPException(

            status_code=401,

            detail="Invalid or expired routing request."

        )


    # ── Recover Original Navigation Context ────────

    _aj_trace('account_service.py:1330 resume_account_routing_request Assign', locals())
    payload = AccountRouteRequest(

        current_destination=
            routing["current_destination"],

        goal_destination=
            routing["goal_destination"],

        selected_plan_id=
            routing["selected_plan_id"]

    )


    # ── Independently Resolve Current Account ──────

    _aj_trace('account_service.py:1346 resume_account_routing_request Assign resolve_requested_destination', locals())
    route = resolve_requested_destination(

        db=db,

        user_id=user_id,

        payload=payload

    )


    # ── Consume Routing Request Exactly Once ───────

    _aj_trace('account_service.py:1359 resume_account_routing_request Assign', locals())
    result = db.execute(
        text("""

            UPDATE public.account_routing_requests

            SET

                status = 'consumed',

                consumed_at = clock_timestamp()

            WHERE routing_id = :routing_id

            AND status = 'authenticated'

            AND expires_at > clock_timestamp()

        """),
        {

            "routing_id": routing["routing_id"]

        }
    )


    _aj_trace('account_service.py:1385 resume_account_routing_request If', locals())
    if result.rowcount != 1:

        _aj_trace('account_service.py:1387 resume_account_routing_request Raise', locals())
        raise HTTPException(

            status_code=410,

            detail="Routing request has expired."

        )


    _aj_trace('account_service.py:1396 resume_account_routing_request Return', locals())
    return route


# ============================================================
# BUILD APPROVED ACCOUNT DESTINATION URL
# ============================================================

def build_account_destination_url(
    route: dict
) -> str:

    _aj_trace('account_service.py:1407 build_account_destination_url ImportFrom', locals())
    from auth import FRONTEND_URL


    # ── Validate Frontend Configuration ──────────

    _aj_trace('account_service.py:1412 build_account_destination_url Assign', locals())
    frontend_url = (FRONTEND_URL or "").rstrip("/")

    _aj_trace('account_service.py:1414 build_account_destination_url Assign', locals())
    parsed_url = urlsplit(frontend_url)


    _aj_trace('account_service.py:1417 build_account_destination_url If', locals())
    if (

        parsed_url.scheme != "https"

        or not parsed_url.hostname

        or parsed_url.username is not None

        or parsed_url.password is not None

        or parsed_url.path

        or parsed_url.query

        or parsed_url.fragment

    ):

        _aj_trace('account_service.py:1435 build_account_destination_url Raise', locals())
        raise RuntimeError(
            "Invalid frontend URL configuration."
        )


    # ── Approved Frontend Destinations ───────────

    _aj_trace('account_service.py:1442 build_account_destination_url Assign', locals())
    approved_destinations = {

        "apply": "/apply.html",

        "signup": "/signup.html",

        "checkout": "/checkout.html",

        "settings": "/settings.html"

    }


    _aj_trace('account_service.py:1455 build_account_destination_url Assign', locals())
    destination = route["resolved_destination"]


    _aj_trace('account_service.py:1458 build_account_destination_url If', locals())
    if destination not in approved_destinations:

        _aj_trace('account_service.py:1460 build_account_destination_url Raise', locals())
        raise RuntimeError(
            "Invalid resolved account destination."
        )


    # ── Approved Navigation Actions ──────────────

    _aj_trace('account_service.py:1467 build_account_destination_url Assign', locals())
    approved_actions = {

        "open_dashboard",

        "subscription_required",

        "resume_signup",

        "create_checkout",

        "verify_payment",

        "review_existing_subscription",

        "recover_payment",

        "review_financial_status",

        "view_current_plan",

        "view_subscription",

        "change_plan"

    }


    _aj_trace('account_service.py:1494 build_account_destination_url Assign', locals())
    action = route.get("action")


    _aj_trace('account_service.py:1497 build_account_destination_url If', locals())
    if action not in approved_actions:

        _aj_trace('account_service.py:1499 build_account_destination_url Raise', locals())
        raise RuntimeError(
            "Invalid account routing action."
        )


    # ── Build Non-Sensitive Navigation Context ────

    _aj_trace('account_service.py:1506 build_account_destination_url Assign', locals())
    parameters = {}


    _aj_trace('account_service.py:1509 build_account_destination_url If', locals())
    if destination in ("checkout", "settings"):

        _aj_trace('account_service.py:1511 build_account_destination_url Assign', locals())
        parameters["action"] = action


        _aj_trace('account_service.py:1514 build_account_destination_url Assign', locals())
        selected_plan_id = route.get(
            "selected_plan_id"
        )


        _aj_trace('account_service.py:1519 build_account_destination_url If', locals())
        if selected_plan_id is not None:

            _aj_trace('account_service.py:1521 build_account_destination_url Assign', locals())
            parameters["plan_id"] = str(
                UUID(str(selected_plan_id))
            )


    _aj_trace('account_service.py:1526 build_account_destination_url If', locals())
    if destination == "settings":

        _aj_trace('account_service.py:1528 build_account_destination_url Assign', locals())
        section = route.get("section")


        _aj_trace('account_service.py:1531 build_account_destination_url If', locals())
        if section not in (
            None,
            "subscription",
            "billing"
        ):

            _aj_trace('account_service.py:1537 build_account_destination_url Raise', locals())
            raise RuntimeError(
                "Invalid settings section."
            )


        _aj_trace('account_service.py:1542 build_account_destination_url If', locals())
        if section is not None:

            _aj_trace('account_service.py:1544 build_account_destination_url Assign', locals())
            parameters["section"] = section


    # ── Construct Approved Destination URL ───────

    _aj_trace('account_service.py:1549 build_account_destination_url Assign', locals())
    destination_url = (

        frontend_url

        + approved_destinations[destination]

    )


    _aj_trace('account_service.py:1558 build_account_destination_url If', locals())
    if parameters:

        _aj_trace('account_service.py:1560 build_account_destination_url AugAssign', locals())
        destination_url += (
            "?" + urlencode(parameters)
        )

    # ── Scroll To Approved Settings Section ─────────

    _aj_trace('account_service.py:1566 build_account_destination_url If', locals())
    if destination == "settings":

        _aj_trace('account_service.py:1568 build_account_destination_url If', locals())
        if route.get("section") == "subscription":

            _aj_trace('account_service.py:1570 build_account_destination_url AugAssign', locals())
            destination_url += "#subscription"

        elif route.get("section") == "billing":

            _aj_trace('account_service.py:1574 build_account_destination_url AugAssign', locals())
            destination_url += "#billing"


    _aj_trace('account_service.py:1577 build_account_destination_url Return', locals())
    return destination_url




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

