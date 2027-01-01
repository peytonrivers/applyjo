import os
import json
import stripe
import checkout
import secrets
import webbrowser

from http.server import HTTPServer, BaseHTTPRequestHandler
from sqlalchemy import text
from database.database import Session


checkout.validate_checkout_environment()

assert checkout.STRIPE_MODE == "test"
assert checkout.STRIPE_LIVEMODE is False
assert checkout.STRIPE_PUBLISHABLE_KEY.startswith("pk_test_")
assert stripe.api_key.startswith(("sk_test_", "rk_test_"))

assert os.environ["STRIPE_PLAN_CHANGE_EXECUTION_ENABLED"] == "false"
assert os.environ["STRIPE_WEBHOOK_ENABLED"] == "false"


USER_ID = os.environ["CHECKOUT_TEST_USER_B"]

SESSION_ID = (
    "cs_test_a08hXB5RpgbjKgAa7H3C3TA9Ej2cO4TYk"
    "TtcLKKuEvQnXdZt6fuaxyeehq"
)

TOKEN = secrets.token_urlsafe(32)
PORT = 8765


def verify_session():

    with Session() as db:

        remaining = db.execute(text("""
            SELECT EXTRACT(
                EPOCH FROM (
                    ca.expires_at - clock_timestamp()
                )
            )
            FROM public.checkout_sessions cs

            JOIN public.checkout_authorizations ca
                ON ca.authorization_id = cs.authorization_id

            WHERE cs.stripe_session_id = :session_id
            AND cs.user_id = :user_id
            AND ca.user_id = :user_id
            AND cs.livemode = false
            AND ca.livemode = false
            AND ca.status = 'active'
            AND cs.status = 'open'
        """), {
            "session_id": SESSION_ID,
            "user_id": USER_ID
        }).scalar_one_or_none()

        db.rollback()

    assert remaining is not None, "Authorization not found"

    assert remaining > 30, (
        "Authorization expired or too close to expiry"
    )

    session = stripe.checkout.Session.retrieve(SESSION_ID)

    assert session.livemode is False
    assert session.status == "open"
    assert session.payment_status == "unpaid"
    assert session.mode == "subscription"
    assert session.ui_mode == "elements"
    assert session.amount_total == 1999
    assert session.currency == "usd"
    assert session.client_secret
    assert session.subscription is None
    assert session.invoice is None

    return session, remaining


HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="referrer" content="no-referrer">
<title>ApplyJo Sandbox Payment</title>

<script src="https://js.stripe.com/endive/stripe.js"></script>

<style>
body {
    background: #f5f7fa;
    font-family: Arial, sans-serif;
    padding: 40px 16px;
}

main {
    max-width: 480px;
    margin: auto;
    background: white;
    border-radius: 16px;
    padding: 32px;
}

button {
    width: 100%;
    padding: 15px;
    background: #2563eb;
    color: white;
    border: 0;
    border-radius: 8px;
    margin-top: 24px;
    font-size: 16px;
    cursor: pointer;
}

button:disabled {
    opacity: .5;
    cursor: not-allowed;
}

#message {
    line-height: 1.5;
}

#countdown {
    color: #64748b;
    font-size: 14px;
}
</style>
</head>

<body>

<main>

    <p>APPLYJO — SANDBOX ONLY</p>

    <h1>Starter</h1>
    <h2>$19.99 / month</h2>

    <p>50 weekly application credits</p>

    <p id="countdown"></p>

    <p>Use Stripe test card information only.</p>

    <div id="payment"></div>

    <button id="pay" disabled>
        Pay $19.99 (Test)
    </button>

    <p id="message">Loading Stripe...</p>

</main>

<script>

const config = CONFIG_PLACEHOLDER;

const button = document.getElementById("pay");
const message = document.getElementById("message");
const countdown = document.getElementById("countdown");

const deadline = Date.now() + config.remaining * 1000;

let ready = false;
let submitted = false;

function updateCountdown() {

    const remaining = Math.max(
        0,
        Math.floor((deadline - Date.now()) / 1000)
    );

    const minutes = Math.floor(remaining / 60);

    const seconds = String(
        remaining % 60
    ).padStart(2, "0");

    countdown.textContent =
        `Authorization remaining: ${minutes}:${seconds}`;

    button.disabled =
        !ready || submitted || remaining <= 30;

    if (remaining <= 30 && !submitted) {

        message.textContent =
            "Authorization expired or too close to expiry.";

        button.disabled = true;
    }
}

setInterval(updateCountdown, 250);
updateCountdown();


async function initialize() {

    const stripe = Stripe(config.key);

    const checkout = stripe.initCheckoutElementsSdk({
        clientSecret: config.secret
    });

    const element = checkout.createPaymentElement();

    element.mount("#payment");

    const result = await checkout.loadActions();

    if (result.type !== "success") {

        throw new Error(result.error.message);
    }

    const actions = result.actions;

    ready = true;

    message.textContent = "Ready for test payment.";

    updateCountdown();


    button.onclick = async () => {

        if (submitted || Date.now() >= deadline - 30000) {

            return;
        }

        submitted = true;
        button.disabled = true;

        try {

            const check = await fetch(
                config.verifyUrl,
                { method: "POST" }
            );

            if (!check.ok) {

                throw new Error(
                    "Authorization or checkout no longer valid."
                );
            }

            message.textContent =
                "Submitting test payment...";


            // The original Checkout Session already
            // has a return_url. Do not override it.

            const result = await actions.confirm({
                redirect: "if_required"
            });


            if (result.type === "error") {

                throw new Error(result.error.message);
            }

            message.textContent =
                "Payment submitted. Verify Stripe status in terminal.";

        } catch (error) {

            message.textContent =
                error.message +
                " — Check Stripe status before retrying.";
        }
    };
}


initialize().catch(error => {

    message.textContent = error.message;

    button.disabled = true;
});

</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass


    def respond(self, status, body):

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )

        self.send_header(
            "Cache-Control", "no-store"
        )

        self.send_header(
            "Referrer-Policy", "no-referrer"
        )

        self.send_header(
            "X-Frame-Options", "DENY"
        )

        self.end_headers()

        self.wfile.write(body.encode())


    def do_GET(self):

        if self.headers.get("Host") != f"127.0.0.1:{PORT}":

            self.respond(403, "Forbidden")
            return

        if self.path != "/" + TOKEN:

            self.respond(404, "Not found")
            return

        try:

            session, remaining = verify_session()

            config = json.dumps({
                "key": checkout.STRIPE_PUBLISHABLE_KEY,
                "secret": session.client_secret,
                "remaining": float(remaining),
                "verifyUrl": "/" + TOKEN + "/verify"
            }).replace("<", "\\u003c")

            self.respond(
                200,
                HTML.replace("CONFIG_PLACEHOLDER", config)
            )

        except Exception as error:

            print(
                "Checkout validation failed:",
                type(error).__name__, str(error) if isinstance(error, TypeError) else ""
            )

            self.respond(
                403,
                "Checkout validation failed."
            )


    def do_POST(self):

        if (
            self.headers.get("Host") != f"127.0.0.1:{PORT}"
            or self.path != "/" + TOKEN + "/verify"
            or self.headers.get("Origin")
                != f"http://127.0.0.1:{PORT}"
        ):

            self.respond(403, "Forbidden")
            return

        try:

            verify_session()

            self.respond(200, "Verified")

        except Exception:

            self.respond(
                403,
                "Checkout validation failed."
            )


if __name__ == "__main__":

    session, remaining = verify_session()

    server = HTTPServer(
        ("127.0.0.1", PORT),
        Handler
    )

    print("PASS: Stripe sandbox safety configuration")
    print("PASS: Existing checkout verified")
    print("PASS: Checkout is open and unpaid")
    print("PASS: Duplicate return URL removed")
    print("Authorization seconds remaining:", int(remaining))
    print("Opening isolated payment page...")
    print("Press Ctrl+C after payment submission.")

    webbrowser.open(
        f"http://127.0.0.1:{PORT}/{TOKEN}"
    )

    try:

        server.serve_forever()

    except KeyboardInterrupt:

        print("\nPayment harness stopped.")

    finally:

        server.server_close()
