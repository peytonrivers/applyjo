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

    from auth import FRONTEND_URL

    configured_url = urlsplit(FRONTEND_URL or "")

    if (
        configured_url.scheme != "https"
        or not configured_url.netloc
    ):

        raise RuntimeError(
            "Invalid frontend URL configuration."
        )


    allowed_origin = (
        f"{configured_url.scheme}://"
        f"{configured_url.netloc}"
    )


    if request.headers.get("origin") != allowed_origin:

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

    if payload.selected_plan_id is None:

        return


    if payload.goal_destination not in (
        "checkout",
        "settings"
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid destination for plan selection."
        )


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


    if plan_id is None:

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

    validate_routing_plan(
        db=db,
        payload=payload
    )


    # ── Generate Random Routing Token ─────────────

    routing_token = secrets.token_urlsafe(32)


    # ── Store Only The Token Hash ─────────────────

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


    return routing_token

# ============================================================
# RESOLVE REQUESTED ACCOUNT DESTINATION
# ============================================================

def resolve_requested_destination(

    db: Session,

    user_id: str,

    payload: AccountRouteRequest

):

    validate_routing_plan(
        db=db,
        payload=payload
    )


    route = resolve_account_route(

        db=db,

        user_id=user_id,

        selected_plan_id=payload.selected_plan_id

    )


    # ── Respect Requested Settings Destination ────

    if (

        payload.goal_destination == "settings"

        and route["signup_complete"]

        and route["destination"] == "apply"

    ):

        route["destination"] = "settings"

        route["section"] = "subscription"

        route["action"] = "view_subscription"


    # ── Preserve Navigation Context ───────────────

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

    if checkout_pending:

        return {

            "destination": "checkout",

            "action": "verify_payment",

            "selected_plan_id": selected_plan_id

        }


    # ── Determine Existing Subscription Status ─────

    subscription_status = (

        subscription["status"]

        if subscription is not None

        else None

    )


    has_current_subscription = (

        subscription is not None

        and subscription_status
            not in TERMINAL_SUBSCRIPTION_STATUSES

    )


    # ── Handle Existing Subscription ───────────────

    if has_current_subscription:


        # ── Outstanding Subscription Payment ──────

        if subscription_status in PAYMENT_RECOVERY_STATUSES:

            return {

                "destination": "settings",

                "section": "billing",

                "action": "recover_payment",

                "selected_plan_id": selected_plan_id

            }


        # ── Subscription Payment Not Completed ─────

        if subscription_status == "incomplete":

            return {

                "destination": "checkout",

                "action": "verify_payment",

                "selected_plan_id": selected_plan_id

            }


        # ── Financial Access Restricted ─────────────

        if not financially_eligible:

            return {

                "destination": "settings",

                "section": "billing",

                "action": "review_financial_status",

                "selected_plan_id": selected_plan_id

            }


        # ── Complete Remaining Signup ──────────────

        if not signup_complete:

            return {

                "destination": "signup",

                "action": "resume_signup",

                "selected_plan_id": selected_plan_id

            }


        # ── Existing Customer Selected A Plan ──────

        if selected_plan_id is not None:

            current_plan_id = UUID(
                str(subscription["plan_id"])
            )


            if current_plan_id == selected_plan_id:

                return {

                    "destination": "settings",

                    "section": "subscription",

                    "action": "view_current_plan",

                    "selected_plan_id": selected_plan_id

                }


            return {

                "destination": "settings",

                "section": "subscription",

                "action": "change_plan",

                "selected_plan_id": selected_plan_id

            }


        # ── Registered And Financially Eligible ────

        return {

            "destination": "apply",

            "action": "open_dashboard",

            "selected_plan_id": None

        }


    # ── No Current Subscription ────────────────────

    if selected_plan_id is not None:

        return {

            "destination": "checkout",

            "action": "create_checkout",

            "selected_plan_id": selected_plan_id

        }


    # ── Resume Incomplete Registration ──────────────

    if not signup_complete:

        return {

            "destination": "signup",

            "action": "resume_signup",

            "selected_plan_id": None

        }


    # ── Registered User Without Subscription ────────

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

    if STRIPE_MODE == "test":

        schema = "sandbox"

    elif STRIPE_MODE == "live":

        schema = "public"

    else:

        raise RuntimeError(
            "Invalid subscription environment."
        )


    # ── Retrieve And Lock Authenticated User ───────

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


    if user is None:

        raise HTTPException(

            status_code=404,

            detail="User not found."

        )


    # ── Validate Selected Subscription Plan ────────

    if selected_plan_id is not None:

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


        if selected_plan is None:

            raise HTTPException(

                status_code=404,

                detail="Subscription plan not found."

            )


    # ── Retrieve Current Subscription ──────────────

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


    if subscription is not None:

        subscription = dict(subscription)


    # ── Retrieve Current Database Time ─────────────

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Initialize Financial Eligibility ───────────

    financially_eligible = False

    checkout_pending = False


    # ── Verify Existing Subscription ───────────────

    if subscription is not None:

        subscription_id = subscription[
            "subscription_id"
        ]


        if is_subscription_eligible(

            subscription=subscription,

            now=current_time

        ):

            if STRIPE_MODE == "test":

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

        try:

            check_completed_checkout(

                db=db,

                user_id=user_id

            )


        except HTTPException as exc:

            if exc.status_code != 409:

                raise


            # A checkout conflict must not result
            # in creating another subscription.

            checkout_pending = True


    # ── Return Authoritative Account State ─────────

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

    state = get_account_routing_state(

        db=db,

        user_id=user_id,

        selected_plan_id=selected_plan_id

    )


    # ── Determine Correct Destination ──────────────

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

    if (

        not state["signup_complete"]

        and route["destination"] == "settings"

    ):

        route = {

            **route,

            "destination": "checkout",

            "section": "billing",

            "action": "review_existing_subscription"

        }


    subscription = state["subscription"]


    # ── Return Public Routing Information ───────────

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

    routing_token = request.cookies.get(
        ROUTING_COOKIE_NAME
    )


    # Allow existing direct Google login during migration.

    if not routing_token:

        return False


    # ── Bind Pending Routing Request ──────────────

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


    if result is None:

        raise HTTPException(

            status_code=401,

            detail="Invalid or expired routing request."

        )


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

    if routing is None:

        return False


    routing_token = request.cookies.get(
        ROUTING_COOKIE_NAME
    )


    # ── Verify Original Browser ──────────────────

    if (

        not routing_token

        or not secrets.compare_digest(

            routing["token_hash"],

            hash_routing_token(routing_token)

        )

    ):

        raise HTTPException(

            status_code=401,

            detail="Routing browser verification failed."

        )


    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Reject Expired Or Replayed Requests ───────

    if (

        routing["status"] != "pending"

        or routing["expires_at"] <= current_time

    ):

        raise HTTPException(

            status_code=401,

            detail="Routing request is no longer valid."

        )


    # ── Associate Verified Google User ───────────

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


    if result.rowcount != 1:

        raise RuntimeError(
            "Unable to authenticate routing request."
        )


    return True

# ============================================================
# RESUME AUTHENTICATED ACCOUNT ROUTING REQUEST
# ============================================================

def resume_account_routing_request(

    db: Session,

    request: Request,

    user_id: str

):

    routing_token = request.cookies.get(
        ROUTING_COOKIE_NAME
    )


    if not routing_token:

        raise HTTPException(

            status_code=401,

            detail="Routing token missing."

        )


    # ── Retrieve And Lock Routing Request ──────────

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


    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Independently Verify Routing Ownership ─────

    if (

        routing is None

        or routing["status"] != "authenticated"

        or routing["expires_at"] <= current_time

        or str(routing["user_id"]) != user_id

    ):

        raise HTTPException(

            status_code=401,

            detail="Invalid or expired routing request."

        )


    # ── Recover Original Navigation Context ────────

    payload = AccountRouteRequest(

        current_destination=
            routing["current_destination"],

        goal_destination=
            routing["goal_destination"],

        selected_plan_id=
            routing["selected_plan_id"]

    )


    # ── Independently Resolve Current Account ──────

    route = resolve_requested_destination(

        db=db,

        user_id=user_id,

        payload=payload

    )


    # ── Consume Routing Request Exactly Once ───────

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


    if result.rowcount != 1:

        raise HTTPException(

            status_code=410,

            detail="Routing request has expired."

        )


    return route


# ============================================================
# BUILD APPROVED ACCOUNT DESTINATION URL
# ============================================================

def build_account_destination_url(
    route: dict
) -> str:

    from auth import FRONTEND_URL


    # ── Validate Frontend Configuration ──────────

    frontend_url = (FRONTEND_URL or "").rstrip("/")

    parsed_url = urlsplit(frontend_url)


    if (

        parsed_url.scheme != "https"

        or not parsed_url.hostname

        or parsed_url.username is not None

        or parsed_url.password is not None

        or parsed_url.path

        or parsed_url.query

        or parsed_url.fragment

    ):

        raise RuntimeError(
            "Invalid frontend URL configuration."
        )


    # ── Approved Frontend Destinations ───────────

    approved_destinations = {

        "apply": "/apply.html",

        "signup": "/signup.html",

        "checkout": "/checkout.html",

        "settings": "/settings.html"

    }


    destination = route["resolved_destination"]


    if destination not in approved_destinations:

        raise RuntimeError(
            "Invalid resolved account destination."
        )


    # ── Approved Navigation Actions ──────────────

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


    action = route.get("action")


    if action not in approved_actions:

        raise RuntimeError(
            "Invalid account routing action."
        )


    # ── Build Non-Sensitive Navigation Context ────

    parameters = {}


    if destination in ("checkout", "settings"):

        parameters["action"] = action


        selected_plan_id = route.get(
            "selected_plan_id"
        )


        if selected_plan_id is not None:

            parameters["plan_id"] = str(
                UUID(str(selected_plan_id))
            )


    if destination == "settings":

        section = route.get("section")


        if section not in (
            None,
            "subscription",
            "billing"
        ):

            raise RuntimeError(
                "Invalid settings section."
            )


        if section is not None:

            parameters["section"] = section


    # ── Construct Approved Destination URL ───────

    destination_url = (

        frontend_url

        + approved_destinations[destination]

    )


    if parameters:

        destination_url += (
            "?" + urlencode(parameters)
        )

    # ── Scroll To Approved Settings Section ─────────

    if destination == "settings":

        if route.get("section") == "subscription":

            destination_url += "#subscription"

        elif route.get("section") == "billing":

            destination_url += "#billing"


    return destination_url
