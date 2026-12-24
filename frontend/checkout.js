
/* ============================================================
   APPLYJO — CHECKOUT

   Dependencies:
       style.js
       Stripe.js
   ============================================================ */

(() => {

    "use strict";

    const content = document.getElementById("checkoutContent");

    const get = id => document.getElementById(id);


    /* ========================================================
       CHECKOUT STATE
       ======================================================== */

    let plans = [];

    let selectedPlan = null;

    let stripe = null;
    let checkout = null;
    let actions = null;
    let paymentElement = null;

    let currentSessionId = null;

    let loading = false;
    let processing = false;
    let paymentReady = false;


    /* ========================================================
       STRIPE APPEARANCE
       ======================================================== */

    const appearance = {

        theme: "stripe",

        variables: {

            colorPrimary: "#0869ed",
            colorBackground: "#ffffff",
            colorText: "#101114",
            colorDanger: "#c71929",
            colorTextSecondary: "#697383",

            fontFamily: "Inter, system-ui, sans-serif",
            fontSizeBase: "16px",

            spacingUnit: "4px",
            borderRadius: "9px"

        },

        rules: {

            ".Input": {

                border: "1px solid #cfd7e2",
                boxShadow: "none"

            },

            ".Input:focus": {

                borderColor: "#0869ed",

                boxShadow:
                    "0 0 0 2px rgba(8, 105, 237, .12)"

            },

            ".Label": {

                fontWeight: "600"

            },

            ".Tab": {

                border: "1px solid #dde4ee",
                boxShadow: "none"

            },

            ".Tab--selected": {

                borderColor: "#0869ed",

                backgroundColor: "#e8f2ff"

            }

        }

    };


    /* ========================================================
       AUTHENTICATED API REQUESTS
       ======================================================== */

    async function request(path, options = {}) {

        const response = await apiFetch(

            `${API_URL}${path}`,

            {
                ...options,
                cache: "no-store"
            }

        );

        if (!response) {

            throw new Error(
                "Authentication is required."
            );

        }

        if (!response.ok) {

            let message = "Unable to complete request.";

            try {

                const data = await response.json();

                if (typeof data.detail === "string") {

                    message = data.detail;

                }

            } catch (_) {

                // Response did not contain JSON.

            }

            const error = new Error(message);

            error.status = response.status;

            throw error;

        }

        return response.json();

    }


    /* ========================================================
       LOADING STATE
       ======================================================== */

    function showLoading(

        title = "Loading checkout...",

        description =
            "Preparing your secure payment session."

    ) {

        content.setAttribute("aria-busy", "true");

        content.innerHTML = `

            <section class="checkout-placeholder"
                     role="status"
                     aria-live="polite">

                <div class="checkout-spinner"
                     aria-hidden="true">
                </div>

                <h2></h2>

                <p></p>

            </section>

        `;

        content.querySelector("h2").textContent = title;

        content.querySelector("p").textContent =
            description;

    }


    /* ========================================================
       ERROR STATE
       ======================================================== */

    function showError(

        description =
            "Unable to load checkout. Please try again."

    ) {

        content.setAttribute("aria-busy", "false");

        content.innerHTML = `

            <section class="checkout-placeholder">

                <div class="checkout-error-icon">

                    <svg viewBox="0 0 24 24"
                         aria-hidden="true">

                        <circle cx="12" cy="12" r="9"/>

                        <path d="M12 8v5"/>

                        <path d="M12 16h.01"/>

                    </svg>

                </div>

                <h2>Unable to load checkout</h2>

                <p role="alert"></p>

                <button
                    id="retryCheckout"
                    class="checkout-retry-button"
                    type="button">

                    Try again

                </button>

            </section>

        `;

        content.querySelector("p").textContent =
            description;

        get("retryCheckout").addEventListener(
            "click",
            initializeCheckout
        );

    }


    /* ========================================================
       CURRENCY FORMATTING
       ======================================================== */

    function formatPrice(cents, currency = "usd") {

        return new Intl.NumberFormat("en-US", {

            style: "currency",

            currency: currency.toUpperCase()

        }).format(cents / 100);

    }


    /* ========================================================
       DETERMINE SELECTED PLAN
       ======================================================== */

    function determineSelectedPlan() {

        const params = new URLSearchParams(
            window.location.search
        );

        const requestedPlan = params.get("plan_id");

        return (

            plans.find(plan =>

                plan.plan_id === requestedPlan

            ) ||

            plans.find(plan =>

                plan.plan_name === "Starter"

            ) ||

            plans[0]

        );

    }


    /* ========================================================
       UPDATE SELECTED PLAN URL
       ======================================================== */

    function updatePlanURL(plan) {

        const url = new URL(window.location.href);

        url.searchParams.set(
            "plan_id",
            plan.plan_id
        );

        window.history.replaceState(
            null,
            "",
            url
        );

    }


    /* ========================================================
       RETRIEVE STRIPE CONFIGURATION
       ======================================================== */

    async function initializeStripe() {

        const config = await request(
            "/checkout/config"
        );

        if (

            config.mode !== "test" ||

            typeof config.publishable_key !== "string" ||

            !config.publishable_key.startsWith("pk_test_")

        ) {

            throw new Error(
                "Checkout must currently use Stripe test mode."
            );

        }

        if (typeof Stripe !== "function") {

            throw new Error(
                "Stripe failed to load."
            );

        }

        stripe = Stripe(config.publishable_key);

        if (

            typeof stripe.initCheckoutElementsSdk
                !== "function"

        ) {

            throw new Error(
                "Stripe Checkout Elements SDK is unavailable."
            );

        }

    }


    /* ========================================================
       RETRIEVE SUBSCRIPTION PLANS
       ======================================================== */

    async function retrievePlans() {

        const data = await request(
            "/checkout/plans"
        );

        const receivedPlans = Array.isArray(data)
            ? data
            : data.plans;

        if (

            !Array.isArray(receivedPlans) ||

            receivedPlans.length === 0

        ) {

            throw new Error(
                "No subscription plans are available."
            );

        }

        for (const plan of receivedPlans) {

            if (

                typeof plan.plan_id !== "string" ||

                typeof plan.plan_name !== "string" ||

                !Number.isInteger(plan.price_cents) ||

                !Number.isInteger(plan.weekly_swipe_limit) ||

                plan.currency?.toLowerCase() !== "usd" ||

                plan.billing_interval !== "month"

            ) {

                throw new Error(
                    "Invalid subscription plan information."
                );

            }

        }

        plans = [...receivedPlans].sort(

            (a, b) => a.price_cents - b.price_cents

        );

    }


    /* ========================================================
       CREATE OR REUSE CHECKOUT SESSION
       ======================================================== */

    async function createSession(plan) {

        const data = await request(

            "/checkout/create-session",

            {

                method: "POST",

                headers: {

                    "Content-Type": "application/json"

                },

                body: JSON.stringify({

                    plan_id: plan.plan_id

                })

            }

        );

        if (

            typeof data.session_id !== "string" ||

            !data.session_id.startsWith("cs_test_") ||

            !data.client_secret ||

            data.status !== "open"

        ) {

            throw new Error(
                "Invalid Checkout Session."
            );

        }

        currentSessionId = data.session_id;

        return data;

    }


    /* ========================================================
       CLEAN UP PREVIOUS STRIPE ELEMENT
       ======================================================== */

    function destroyPaymentElement() {

        paymentReady = false;

        if (paymentElement) {

            paymentElement.destroy();

        }

        paymentElement = null;

        checkout = null;
        actions = null;

    }


    /* ========================================================
       SVG ICONS
       ======================================================== */

    const icons = {

        crown: `

            <svg viewBox="0 0 24 24"
                 aria-hidden="true">

                <path d="m2 7 5 4 5-7 5 7 5-4-3 13H5L2 7z"/>

            </svg>

        `,

        check: `

            <svg viewBox="0 0 24 24"
                 aria-hidden="true">

                <path d="m5 12 4 4L19 6"/>

            </svg>

        `,

        info: `

            <svg viewBox="0 0 24 24"
                 aria-hidden="true">

                <circle cx="12" cy="12" r="9"/>

                <path d="M12 11v5"/>

                <path d="M12 7h.01"/>

            </svg>

        `,

        lock: `

            <svg viewBox="0 0 24 24"
                 aria-hidden="true">

                <rect x="5" y="10"
                      width="14"
                      height="11"
                      rx="2"/>

                <path d="M8 10V7a4 4 0 0 1 8 0v3"/>

                <path d="M12 14v3"/>

            </svg>

        `

    };


    /* ========================================================
       RENDER CHECKOUT LAYOUT

       Only the layout is generated here.
       Stripe renders all actual payment fields.
       ======================================================== */

    function renderCheckout(plan) {

        const layout = document.createElement("section");

        layout.id = "checkoutLayout";

        layout.className = "checkout-card";

        layout.style.visibility = "hidden";

        layout.setAttribute("inert", "");


        layout.innerHTML = `

            <div class="checkout-plan-section">

                <div id="planSelector"
                     class="plan-selector"
                     aria-label="Subscription plans">
                </div>

                <div class="plan-card">

                    <div class="plan-heading">

                        <div class="plan-icon">

                            ${icons.crown}

                        </div>

                        <div>

                            <h2 id="planName"></h2>

                            <p id="planAllowance"></p>

                        </div>

                    </div>

                    <div class="plan-price">

                        <span id="planPrice"
                              class="price-amount">
                        </span>

                        <span class="price-interval">
                            / month
                        </span>

                    </div>

                    <div class="plan-divider"></div>

                    <ul class="plan-benefits">

                        <li>

                            <span class="check-icon">

                                ${icons.check}

                            </span>

                            Weekly allowance resets automatically

                        </li>

                        <li>

                            <span class="check-icon">

                                ${icons.check}

                            </span>

                            No rollover

                        </li>

                        <li>

                            <span class="check-icon">

                                ${icons.check}

                            </span>

                            Cancel anytime

                        </li>

                    </ul>

                    <div class="account-notice">

                        ${icons.info}

                        <p>

                            Your subscription will automatically
                            connect to your ApplyJo account.

                        </p>

                    </div>

                </div>

            </div>


            <div class="checkout-payment-section">

                <div class="payment-heading">

                    <h2>Payment Details</h2>

                    <p>

                        Enter your payment information to
                        start your subscription.

                    </p>

                </div>


                <div id="checkoutEmail"
                     class="billing-notice">
                </div>


                <div id="payment-element"
                     class="payment-element">
                </div>


                <div class="order-summary">

                    <h3>Order Summary</h3>

                    <div class="summary-row">

                        <span id="summaryPlanName"></span>

                        <span id="summaryPlanPrice"></span>

                    </div>

                    <div class="summary-divider"></div>

                    <div class="summary-row">

                        <span>Subtotal</span>

                        <span id="subtotal"></span>

                    </div>

                    <div id="taxRow"
                         class="summary-row"
                         hidden>

                        <span>Tax</span>

                        <span id="taxPrice"></span>

                    </div>

                    <div class="summary-row summary-total">

                        <span>Total due today</span>

                        <span id="totalPrice"></span>

                    </div>

                    <p id="billingNotice"
                       class="billing-notice">
                    </p>

                </div>


                <p id="paymentStatus"
                   class="payment-status"
                   role="status"
                   aria-live="polite">
                </p>


                <button
                    id="subscribeButton"
                    class="subscribe-button"
                    type="button"
                    disabled>

                    Subscribe

                </button>


                <div class="security-notice">

                    ${icons.lock}

                    <span>

                        Secure checkout powered by Stripe

                    </span>

                </div>

            </div>

        `;

        content.append(layout);


        /* Populate backend-provided plan data safely. */

        get("planName").textContent =
            `${plan.plan_name} Plan`;

        get("planAllowance").textContent =
            `${plan.weekly_swipe_limit} swipes per week`;

        get("planPrice").textContent = formatPrice(

            plan.price_cents,

            plan.currency

        );

        get("summaryPlanName").textContent =
            `${plan.plan_name} Plan (Monthly)`;


        renderPlanSelector();

        get("subscribeButton").addEventListener(
            "click",
            confirmPayment
        );

    }


    /* ========================================================
       RENDER PLAN SELECTOR
       ======================================================== */

    function renderPlanSelector() {

        const selector = get("planSelector");

        selector.replaceChildren();

        for (const plan of plans) {

            const button = document.createElement("button");

            const active =
                plan.plan_id === selectedPlan.plan_id;

            button.type = "button";

            button.className = "plan-button";

            button.classList.toggle("active", active);

            button.textContent = plan.plan_name;

            button.setAttribute(
                "aria-pressed",
                String(active)
            );

            button.disabled = true;

            button.addEventListener("click", () => {

                if (

                    loading ||

                    processing ||

                    plan.plan_id === selectedPlan.plan_id

                ) return;

                selectPlan(plan);

            });

            selector.append(button);

        }

    }


    /* ========================================================
       UPDATE STRIPE ORDER SUMMARY

       Stripe is the source of truth for charged totals.
       ======================================================== */

    function updateOrderSummary(session) {

        if (!get("totalPrice")) return;

        const total = session.total;

        if (!total) return;

        get("summaryPlanPrice").textContent =

            session.lineItems[0]?.subtotal.amount ||

            total.subtotal.amount;

        get("subtotal").textContent =
            total.subtotal.amount;

        get("totalPrice").textContent =
            total.total.amount;

        const tax = total.taxExclusive;

        get("taxRow").hidden =
            !tax || tax.minorUnitsAmount === 0;

        get("taxPrice").textContent =
            tax?.amount || "";

        const recurringAmount =

            session.recurring?.dueNext?.total?.amount ||

            formatPrice(

                selectedPlan.price_cents,

                selectedPlan.currency

            );

        get("billingNotice").textContent =

            `You'll be billed ${recurringAmount} every month ` +

            "until you cancel.";

        get("checkoutEmail").textContent = session.email

            ? `Account email: ${session.email}`

            : "";

        updateControls(session);

    }


    /* ========================================================
       UPDATE CHECKOUT BUTTONS
       ======================================================== */

    function updateControls(session = null) {

        if (!get("subscribeButton")) return;

        const current = session || actions?.getSession();

        get("subscribeButton").disabled =

            loading ||

            processing ||

            !paymentReady ||

            !current?.canConfirm;

        document.querySelectorAll(".plan-button")

            .forEach(button => {

                button.disabled = loading || processing;

            });

    }


    /* ========================================================
       WAIT FOR STRIPE PAYMENT ELEMENT
       ======================================================== */

    function mountPaymentElement(element) {

        return new Promise((resolve, reject) => {

            const timeout = setTimeout(() => {

                reject(new Error(

                    "Payment fields took too long to load."

                ));

            }, 30000);

            element.on("ready", () => {

                clearTimeout(timeout);

                resolve();

            });

            element.on("loaderror", () => {

                clearTimeout(timeout);

                reject(new Error(

                    "Unable to load secure payment fields."

                ));

            });

            try {

                element.mount("#payment-element");

            } catch (error) {

                clearTimeout(timeout);

                reject(error);

            }

        });

    }


    /* ========================================================
       INITIALIZE STRIPE CHECKOUT ELEMENTS
       ======================================================== */

    async function mountStripeCheckout(clientSecret) {

        checkout = stripe.initCheckoutElementsSdk({

            clientSecret,

            elementsOptions: {

                appearance,

                loader: "auto",

                fonts: [

                    {

                        cssSrc:

                            "https://fonts.googleapis.com/css2" +

                            "?family=Inter:wght@400;500;600;700&display=swap"

                    }

                ]

            }

        });

        const activeCheckout = checkout;

        checkout.on("change", session => {

            if (checkout !== activeCheckout) return;

            updateOrderSummary(session);

        });

        const result = await checkout.loadActions();

        if (result.type !== "success") {

            throw new Error(

                result.error?.message ||

                "Unable to initialize Stripe Checkout."

            );

        }

        actions = result.actions;

        const session = actions.getSession();

        if (

            session.livemode ||

            session.status.type !== "open"

        ) {

            throw new Error(
                "Stripe Checkout Session is not available."
            );

        }

        updateOrderSummary(session);

        paymentElement = checkout.createPaymentElement({

            layout: "tabs"

        });

        await mountPaymentElement(paymentElement);

        paymentReady = true;

        updateOrderSummary(actions.getSession());

    }


    /* ========================================================
       LOAD SELECTED SUBSCRIPTION
       ======================================================== */

    async function loadPlan(plan) {

        selectedPlan = plan;

        destroyPaymentElement();

        showLoading(

            "Loading checkout...",

            `Preparing your ${plan.plan_name} subscription.`

        );

        const session = await createSession(plan);

        renderCheckout(plan);

        await mountStripeCheckout(
            session.client_secret
        );

        const placeholder = content.querySelector(
            ".checkout-placeholder"
        );

        if (placeholder) {

            placeholder.remove();

        }

        const layout = get("checkoutLayout");

        layout.style.visibility = "";

        layout.removeAttribute("inert");

        content.setAttribute("aria-busy", "false");

        updatePlanURL(plan);

    }


    /* ========================================================
       SWITCH SUBSCRIPTION PLAN
       ======================================================== */

    async function selectPlan(plan) {

        if (loading || processing) return;

        loading = true;

        try {

            await loadPlan(plan);

        } catch (error) {

            destroyPaymentElement();

            showError(error.message);

        } finally {

            loading = false;

            updateControls();

        }

    }


    /* ========================================================
       PAYMENT STATUS
       ======================================================== */

    function setPaymentStatus(message = "", error = false) {

        const status = get("paymentStatus");

        if (!status) return;

        status.textContent = message;

        status.classList.toggle(
            "is-error",
            error
        );

    }


    /* ========================================================
       CONFIRM PAYMENT
       ======================================================== */

    async function confirmPayment() {

        if (

            loading ||

            processing ||

            !actions ||

            !paymentReady

        ) return;

        const session = actions.getSession();

        if (!session.canConfirm) return;

        processing = true;

        updateControls(session);

        setPaymentStatus();

        const button = get("subscribeButton");

        button.innerHTML = `

            <span class="button-spinner"
                  aria-hidden="true">
            </span>

            Processing payment...

        `;

        try {

            const result = await actions.confirm({

                redirect: "if_required"

            });

            if (result.type === "error") {

                setPaymentStatus(

                    result.error.message ||

                    "Payment could not be completed.",

                    true

                );

                return;

            }

            /*
             * The completion page must verify payment and
             * subscription activation through the backend.
             *
             * Never grant application allowances from
             * this client-side confirmation result.
             */

            window.location.href =

                "checkout-complete.html?session_id=" +

                encodeURIComponent(currentSessionId);

        } catch (error) {

            setPaymentStatus(

                error.message ||

                "Unable to confirm payment.",

                true

            );

        } finally {

            processing = false;

            button.textContent = "Subscribe";

            updateControls();

        }

    }


    /* ========================================================
       INITIALIZE CHECKOUT
       ======================================================== */

    async function initializeCheckout() {

        if (loading || processing) return;

        loading = true;

        destroyPaymentElement();

        showLoading();

        try {

            await Promise.all([

                initializeStripe(),

                retrievePlans()

            ]);

            const plan = determineSelectedPlan();

            await loadPlan(plan);

        } catch (error) {

            destroyPaymentElement();

            showError(

                error.message ||

                "Unable to prepare your checkout."

            );

        } finally {

            loading = false;

            updateControls();

        }

    }


    /* ========================================================
       START CHECKOUT
       ======================================================== */

    initializeCheckout();

})();
