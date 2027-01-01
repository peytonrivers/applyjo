/* ============================================================
   APPLYJO — CHECKOUT | shared apiFetch / API_URL / Stripe.js
   ============================================================ */
(() => {
    "use strict";
    const content = document.getElementById("checkoutContent");
    const get = id => document.getElementById(id);
    const params = new URLSearchParams(location.search);
    const state = { plans: [], plan: null, stripe: null, checkout: null,
        actions: null, element: null, authorization: params.get("authorization_id"),
        session: params.get("session_id"), busy: false, ready: false, uncertain: false,
        route: null, mode: null, verifying: false, verified: false };
    const icons = {
        Starter: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m13 2-9 12h7l-1 8 10-12h-7l1-8z"/></svg>',
        Pro: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 10 5-10 5L2 8l10-5zM2 12l10 5 10-5M2 16l10 5 10-5"/></svg>',
        Elite: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m2 7 5 4 5-7 5 7 5-4-3 13H5L2 7z"/></svg>',
        check: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>',
        lock: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>',
        info: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7h.01"/></svg>'
    };
    const appearance = { theme: "stripe", variables: { colorPrimary: "#0869ed",
        colorBackground: "#ffffff", colorText: "#101114", colorDanger: "#c71929",
        colorTextSecondary: "#697383", fontFamily: "Inter, system-ui, sans-serif",
        fontSizeBase: "16px", spacingUnit: "4px", borderRadius: "9px" },
        rules: { ".Input": { border: "1px solid #cfd7e2", boxShadow: "none" },
            ".Label": { fontWeight: "600" } } };

    /* Shared authenticated transport; no second authentication system. */
    async function request(path, body) {
        const options = { cache: "no-store", credentials: "include" };
        if (body !== undefined) Object.assign(options, { method: "POST",
            headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        const response = await apiFetch(`${API_URL}${path}`, options);
        if (!response) throw new Error("Authentication required.");
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
            const error = new Error(typeof data.detail === "string" ? data.detail : "Request could not be completed.");
            error.status = response.status;
            throw error;
        }
        return data;
    }
    function remember(key, value) {
        const url = new URL(location.href);
        if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
        history.replaceState(history.state, "", url);
    }
    async function accountRoute(planId = null, goal = "checkout") {
        const route = await request("/account/route", { current_destination: "checkout",
            goal_destination: goal, selected_plan_id: planId });
        if (route.authenticated !== true || typeof route.livemode !== "boolean" || typeof route.signup_complete !== "boolean") {
            throw new Error("Authenticated account required.");
        }
        if (!state.mode || route.livemode !== (state.mode === "live")) {
            throw new Error("Payment environment mismatch.");
        }
        state.route = route;
        const back = route.signup_complete ? "settings.html#subscription" : "index.html#subscription";
        document.querySelectorAll(".site-header .brand, .back-button").forEach(a => a.href = back);
        return route;
    }
    async function paymentConfig() {
        const config = await request("/checkout/config");
        if (!["test", "live"].includes(config.mode) ||
            typeof config.publishable_key !== "string" ||
            !config.publishable_key.startsWith(`pk_${config.mode}_`)) {
            throw new Error("Invalid Stripe configuration.");
        }
        if (state.mode && state.mode !== config.mode) {
            throw new Error("Payment environment changed. Reload before continuing.");
        }
        state.mode = config.mode;
        return config;
    }
    function validSessionId(id) {
        return typeof id === "string" && /^[A-Za-z0-9_]+$/.test(id) &&
            Boolean(state.mode) && id.startsWith(`cs_${state.mode}_`);
    }
    function navigate(route) {
        const paths = { apply: "apply.html", signup: "signup.html", settings: "settings.html" };
        const path = paths[route.resolved_destination];
        if (!path) throw new Error("Account requires checkout review.");
        const url = new URL(path, location.href);
        if (route.resolved_destination === "settings") {
            if (["billing", "subscription"].includes(route.section)) {
                url.searchParams.set("section", route.section); url.hash = route.section;
            }
            if (route.selected_plan_id) url.searchParams.set("plan_id", route.selected_plan_id);
            if (route.action) url.searchParams.set("action", route.action);
        }
        location.replace(url.href);
    }
    /* ============================================================
       PAYMENT VERIFICATION — SAME PAGE, NO SECOND CHECKOUT
       ============================================================ */
    async function completion() {
        if (state.verifying || state.verified) return;
        state.verifying = true;
        state.uncertain = true;
        destroy();
        remember("payment_review", "1");
        controls();
        try {
            await paymentConfig();
            if (!validSessionId(state.session)) {
                throw new Error("No checkout session is available for review. Contact ApplyJo support before paying again.");
            }
            for (let attempt = 0; attempt < 12; attempt++) {
                placeholder("Verifying payment…", "Checking your subscription with ApplyJo. Please do not submit another payment.");
                const session = await sessionState();
                if (session.session_id !== state.session) throw new Error("Checkout session mismatch.");
                const route = await accountRoute(null, "apply");
                if (session.status === "complete" && session.payment_status === "paid" &&
                    route.financially_eligible === true && route.current_plan_id === session.plan_id &&
                    ["signup", "apply"].includes(route.resolved_destination)) {
                    state.verified = true;
                    placeholder("Subscription verified", "Your paid subscription has been verified by ApplyJo.");
                    content.setAttribute("aria-busy", "false");
                    const spinner = content.querySelector(".checkout-spinner");
                    if (spinner) spinner.remove();
                    const button = document.createElement("button");
                    button.className = "checkout-retry-button";
                    button.textContent = route.resolved_destination === "signup" ? "Continue signup" : "Open ApplyJo";
                    button.onclick = () => navigate(route);
                    content.querySelector("section").append(button);
                    // Keep the verified session in the URL until navigation so refresh is safe.
                    return;
                }
                if (session.status === "expired" && session.payment_status === "unpaid") {
                    placeholder("Checkout expired", "The payment session expired. Return to plan selection to start again.", true, () => {
                        state.session = state.authorization = null;
                        state.uncertain = false;
                        for (const key of ["session_id", "authorization_id", "payment_review"]) remember(key, null);
                        initialize();
                    });
                    return;
                }
                if (session.status === "open" && session.payment_status === "unpaid") {
                    placeholder("Payment not yet verified", "Your session is still open. Check again before attempting another payment.", true, completion);
                    return;
                }
                if (attempt < 11) await new Promise(resolve => setTimeout(resolve, 5000));
            }
            placeholder("Payment verification pending", "Your payment is still being reconciled. Check again or contact ApplyJo support. Do not pay again.", true, completion);
        } catch (error) {
            placeholder("Unable to verify payment", error.message || "Check again before attempting another payment.", true, completion);
        } finally {
            state.verifying = false;
            controls();
        }
    }
    function placeholder(title, message, retry = false, retryAction = initialize) {
        content.setAttribute("aria-busy", String(!retry));
        content.innerHTML = '<section class="checkout-placeholder" role="status"><h2></h2><p></p></section>';
        content.querySelector("h2").textContent = title;
        content.querySelector("p").textContent = message;
        if (!retry) {
            const spinner = document.createElement("div"); spinner.className = "checkout-spinner";
            content.querySelector("section").prepend(spinner);
        } else {
            const button = document.createElement("button"); button.className = "checkout-retry-button";
            button.textContent = "Check again"; button.onclick = retryAction;
            content.querySelector("section").append(button);
        }
    }
    function destroy() {
        state.ready = false;
        const element = state.element;
        state.element = state.checkout = state.actions = null;
        if (element) { try { element.destroy(); } catch (_) {} }
    }
    function controls() {
        const button = get("subscribeButton");
        if (button) button.disabled = state.busy || state.uncertain || !state.ready || !state.actions?.getSession()?.canConfirm;
        document.querySelectorAll(".plan-button").forEach(b => b.disabled = state.busy || state.uncertain);
        document.querySelectorAll(".site-header a").forEach(a => a.setAttribute("aria-disabled", String(state.busy)));
    }
    function status(message, error = false) {
        const node = get("paymentStatus");
        if (node) { node.textContent = message; node.classList.toggle("is-error", error); }
    }
    function money(cents, currency) {
        return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(cents / 100);
    }
    function render(plan) {
        content.innerHTML = `<section id="checkoutLayout" class="checkout-card">
            <div class="checkout-plan-section"><div id="planSelector" class="plan-selector" aria-label="Subscription plans"></div>
            <div class="plan-card"><div class="plan-heading"><div class="plan-icon">${icons[plan.plan_name]}</div><div><h2 id="planName"></h2><p id="planAllowance"></p></div></div>
            <div class="plan-price"><span id="planPrice" class="price-amount"></span><span class="price-interval">/ month</span></div><div class="plan-divider"></div>
            <ul class="plan-benefits">${["Weekly allowance resets automatically", "No rollover", "Cancel anytime"].map(t => `<li><span class="check-icon">${icons.check}</span>${t}</li>`).join("")}</ul>
            <div class="account-notice">${icons.info}<p>Your subscription will automatically connect to your ApplyJo account.</p></div></div></div>
            <div class="checkout-payment-section"><div class="payment-heading"><h2>Payment Details</h2><p>Enter your payment information to start your subscription.</p></div>
            <div id="checkoutEmail" class="billing-notice"></div><div id="payment-element" class="payment-element"></div>
            <div class="order-summary"><h3>Order Summary</h3><div class="summary-row"><span id="summaryPlanName"></span><span id="summaryPlanPrice"></span></div><div class="summary-divider"></div>
            <div class="summary-row"><span>Subtotal</span><span id="subtotal"></span></div><div id="taxRow" class="summary-row" hidden><span>Tax</span><span id="taxPrice"></span></div>
            <div class="summary-row summary-total"><span>Total due today</span><span id="totalPrice"></span></div><p id="billingNotice" class="billing-notice"></p></div>
            <p id="paymentStatus" class="payment-status" role="status" aria-live="polite"></p><button id="subscribeButton" class="subscribe-button" type="button" disabled>Subscribe</button>
            <div class="security-notice">${icons.lock}<span>Secure checkout powered by Stripe</span></div></div></section>`;
        get("planName").textContent = `ApplyJo ${plan.plan_name}`;
        get("planAllowance").textContent = `${plan.weekly_swipe_limit} applications per week`;
        get("planPrice").textContent = money(plan.price_cents, plan.currency);
        get("summaryPlanName").textContent = `${plan.plan_name} Plan (Monthly)`;
        for (const item of state.plans) {
            const button = document.createElement("button"); button.type = "button";
            button.className = "plan-button"; button.textContent = item.plan_name;
            button.classList.toggle("active", item.plan_id === plan.plan_id);
            button.setAttribute("aria-pressed", String(item.plan_id === plan.plan_id));
            button.onclick = () => { if (item.plan_id !== state.plan.plan_id) switchPlan(item); };
            get("planSelector").append(button);
        }
        get("subscribeButton").onclick = confirm;
        controls();
    }
    function summary(session) {
        if (!get("totalPrice") || !session?.total) return;
        const t = session.total;
        get("summaryPlanPrice").textContent = session.lineItems?.[0]?.subtotal?.amount || t.subtotal.amount;
        get("subtotal").textContent = t.subtotal.amount;
        get("totalPrice").textContent = t.total.amount;
        get("taxRow").hidden = !t.taxExclusive || t.taxExclusive.minorUnitsAmount === 0;
        get("taxPrice").textContent = t.taxExclusive?.amount || "";
        get("billingNotice").textContent = `You'll be billed ${session.recurring?.dueNext?.total?.amount || money(state.plan.price_cents, state.plan.currency)} every month until you cancel.`;
        get("checkoutEmail").textContent = session.email ? `Account email: ${session.email}` : "";
        controls();
    }
    async function authorization() {
        if (state.authorization) {
            try {
                const a = await request(`/checkout/authorization/${encodeURIComponent(state.authorization)}`);
                if (a.status !== "active" || a.authorization_id !== state.authorization) throw new Error("Invalid authorization.");
                return;
            } catch (e) {
                if (![404, 410].includes(e.status)) throw e;
                // No automatic restart if a prior session may still need verification.
                if (state.session) throw e;
                state.authorization = null; remember("authorization_id", null);
            }
        }
        const a = await request("/checkout/authorize", {});
        if (a.status !== "active" || typeof a.authorization_id !== "string") throw new Error("Invalid authorization.");
        state.authorization = a.authorization_id; remember("authorization_id", a.authorization_id);
    }
    async function sessionState() {
        if (!validSessionId(state.session)) throw new Error("Checkout session environment mismatch.");
        return request(`/checkout/session/${encodeURIComponent(state.session)}`);
    }
    async function loadPlan(plan) {
        destroy();
        state.plan = plan;
        // Remember the requested plan only after successful session creation.
        placeholder("Loading checkout…", `Preparing your ${plan.plan_name} subscription.`);
        const data = await request("/checkout/create-session", { plan_id: plan.plan_id, authorization_id: state.authorization });
        if (!validSessionId(data.session_id) || data.status !== "open" || data.payment_status !== "unpaid" ||
            data.authorization_id !== state.authorization || typeof data.client_secret !== "string") throw new Error("Invalid checkout session.");
        state.session = data.session_id; remember("session_id", state.session); remember("plan_id", plan.plan_id);
        render(plan);
        const checkout = state.stripe.initCheckoutElementsSdk({ clientSecret: data.client_secret,
            elementsOptions: { appearance, loader: "auto", fonts: [{ cssSrc: "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" }] } });
        state.checkout = checkout;
        checkout.on("change", session => { if (state.checkout === checkout) summary(session); });
        const result = await checkout.loadActions();
        if (result.type !== "success") throw new Error(result.error?.message || "Unable to load Stripe.");
        state.actions = result.actions;
        const current = state.actions.getSession();
        if ((typeof current.livemode === "boolean" && current.livemode !== (state.mode === "live")) || current.status.type !== "open") throw new Error("Checkout is not open in the configured payment environment.");
        summary(current);
        const element = checkout.createPaymentElement({ layout: "tabs" });
        state.element = element;
        await new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(new Error("Payment fields took too long to load.")), 30000);
            element.on("ready", () => { clearTimeout(timer); resolve(); });
            element.on("loaderror", () => { clearTimeout(timer); reject(new Error("Payment fields failed to load.")); });
            try { element.mount("#payment-element"); } catch (e) { clearTimeout(timer); reject(e); }
        });
        state.ready = true; content.setAttribute("aria-busy", "false"); summary(state.actions.getSession());
    }
    async function recover(error) {
        destroy();
        if (state.session) {
            try {
                const remote = await sessionState();
                if (remote.status === "complete" || remote.payment_status === "paid") { await completion(); return; }
                if (remote.status === "expired") {
                    state.session = state.authorization = null; remember("session_id", null); remember("authorization_id", null); remember("payment_review", null);
                    placeholder("Checkout expired", "Your Stripe session has ended. Start again when ready.", true); return;
                }
            } catch (_) { /* Never create a replacement based on an uncertain response. */ }
        }
        placeholder("Unable to prepare checkout", error.message || "Check your connection and try again.", true);
    }
    async function switchPlan(plan) {
        if (state.busy || state.uncertain) return;
        state.busy = true; controls();
        try { await authorization(); await loadPlan(plan); }
        catch (e) { await recover(e); }
        finally { state.busy = false; controls(); }
    }
    async function confirm() {
        if (state.busy || state.uncertain || !state.ready || !state.actions?.getSession()?.canConfirm) return;
        state.busy = true; controls(); status("");
        const button = get("subscribeButton"); button.textContent = "Processing payment…";
        try {
            await authorization();
            const remote = await sessionState();
            if (remote.status === "complete" || remote.payment_status === "paid") { await completion(); return; }
            if (remote.status !== "open" || remote.payment_status !== "unpaid" || remote.plan_id !== state.plan.plan_id) throw new Error("Checkout changed. Review it before paying.");
            if (!state.actions.getSession().canConfirm) return;
            state.uncertain = true; remember("payment_review", "1"); // Set before submitting; a transport failure is not a decline.
            const result = await state.actions.confirm({ redirect: "if_required" });
            if (result.type === "error") {
                const latest = await sessionState();
                if (latest.status === "complete" || latest.payment_status === "paid") { await completion(); return; }
                // Only an explicit Stripe card/validation error permits retry; ambiguous failures stay locked.
                if (latest.status === "open" && latest.payment_status === "unpaid" && ["card_error", "validation_error"].includes(result.error?.type)) {
                    state.uncertain = false; remember("payment_review", null); status(result.error.message || "Check your card details.", true); return;
                }
                await completion(); return;
            }
            await completion();
        } catch (e) {
            if (state.uncertain) { await completion(); return; }
            await recover(e);
        } finally { state.busy = false; if (button.isConnected) button.textContent = "Subscribe"; controls(); }
    }
    async function initialize() {
        if (state.busy || state.verifying || state.verified) return;
        if (state.uncertain) { await completion(); return; }
        state.busy = true; destroy(); placeholder("Loading checkout…", "Preparing your secure payment session.");
        try {
            // A Stripe return URL has a session ID but no local authorization ID.
            // Resume verification before requesting a new session or selecting a plan.
            if (state.session && (new URLSearchParams(location.search).get("payment_review") === "1" || !state.authorization)) {
                await completion(); return;
            }
            const [config, received] = await Promise.all([paymentConfig(), request("/checkout/plans")]);
            state.plans = (Array.isArray(received) ? received : received.plans);
            if (!Array.isArray(state.plans) || !state.plans.length || state.plans.some(p => !Object.hasOwn(icons, p.plan_name) || !["Starter", "Pro", "Elite"].includes(p.plan_name) || typeof p.plan_id !== "string" || !Number.isInteger(p.price_cents) || !Number.isInteger(p.weekly_swipe_limit) || p.currency?.toLowerCase() !== "usd" || p.billing_interval !== "month")) throw new Error("Invalid plans.");
            state.plans.sort((a,b) => a.price_cents - b.price_cents);
            const requested = new URLSearchParams(location.search).get("plan_id");
            const plan = state.plans.find(p => p.plan_id === requested) || state.plans.find(p => p.plan_name === "Starter") || state.plans[0];
            const route = await accountRoute(plan.plan_id);
            if (state.session && new URLSearchParams(location.search).get("payment_review") === "1") { await completion(); return; }
            if (state.session) {
                const remote = await sessionState();
                if (remote.status === "complete" || remote.payment_status === "paid") { await completion(); return; }
                if (remote.status === "expired") { state.session = state.authorization = null; remember("session_id", null); remember("authorization_id", null); remember("payment_review", null); }
            }
            if (route.resolved_destination !== "checkout") { navigate(route); return; }
            if (route.action !== "create_checkout") throw new Error("An existing payment requires review. Do not submit a second payment.");
            if (typeof Stripe !== "function") throw new Error("Stripe failed to load.");
            state.stripe = Stripe(config.publishable_key);
            if (typeof state.stripe.initCheckoutElementsSdk !== "function") throw new Error("Stripe Checkout Elements SDK is unavailable.");
            await authorization(); await loadPlan(plan);
        } catch (e) { await recover(e); }
        finally { state.busy = false; controls(); }
    }
    document.querySelectorAll(".site-header a").forEach(a => a.addEventListener("click", e => {
        if (state.busy || state.verifying || !state.route) e.preventDefault();
    }));
    window.addEventListener("pageshow", e => { if (e.persisted) initialize(); });
    initialize();
})();
