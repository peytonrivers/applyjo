import { next } from "@vercel/functions";

// ── Configuration ───────────────────────────────

const API_URL = "https://api.applyjo.com";

const ACCESS_COOKIE_NAME = "applyjo_access_token";
const REFRESH_COOKIE_NAME = "applyjo_refresh_token";
const SIGNUP_COOKIE_NAME = "applyjo_signup_token";

const HOME_PAGE = "/index.html";
const SIGNUP_PAGE = "/signup.html";
const DASHBOARD_PAGE = "/apply.html";

// ── Protected Signup Pages ──────────────────────

const SIGNUP_PAGES = new Set([
    "/signup",
    "/signup1",
    "/skill",
    "/preferences",
    "/security",
    "/details"
]);

// ── Protected Dashboard Pages ───────────────────

const DASHBOARD_PAGES = new Set([
    "/apply",
    "/emails",
    "/applications",
    "/settings",
    "/complete"
]);

// ── Public Home Pages ───────────────────────────

const HOME_PAGES = new Set([
    "/",
    "/index",
    "/index1"
]);

// ── Normalize Requested Path ────────────────────

function normalizePath(pathname) {

    return decodeURIComponent(pathname)
        .toLowerCase()
        .replace(/\/+/g, "/")
        .replace(/\/+$/, "")
        .replace(/\.html$/, "") || "/";
}

// ── Retrieve Cookie ─────────────────────────────

function getCookie(request, cookieName) {

    const cookieHeader =
        request.headers.get("cookie") || "";

    for (const cookie of cookieHeader.split(";")) {

        const separator = cookie.indexOf("=");

        if (separator === -1) {
            continue;
        }

        const name = cookie
            .slice(0, separator)
            .trim();

        const value = cookie
            .slice(separator + 1)
            .trim();

        if (name === cookieName) {
            return value;
        }
    }

    return null;
}

// ── Redirect Response ───────────────────────────

function redirect(request, pathname, cookies = []) {

    const destination = new URL(
        pathname,
        request.url
    );

    const headers = new Headers({
        "Location": destination.toString(),
        "Cache-Control": "private, no-store"
    });

    for (const cookie of cookies) {

        headers.append(
            "Set-Cookie",
            cookie
        );
    }

    return new Response(null, {
        status: 302,
        headers
    });
}

// ── Allow Protected Page ────────────────────────

function allowProtectedPage() {

    return next({
        headers: {
            "Cache-Control": "private, no-store"
        }
    });
}

// ── Authentication Service Unavailable ──────────

function authenticationUnavailable() {

    return new Response(
        "Authentication is temporarily unavailable. Please try again.",
        {
            status: 503,
            headers: {
                "Content-Type": "text/plain",
                "Cache-Control": "no-store",
                "Retry-After": "5"
            }
        }
    );
}

// ── Contact FastAPI ─────────────────────────────

async function authenticationRequest(
    endpoint,
    cookieName,
    cookieValue
) {

    const response = await fetch(
        `${API_URL}${endpoint}`,
        {
            method: "POST",

            headers: {
                "Cookie": `${cookieName}=${cookieValue}`,
                "Cache-Control": "no-store"
            },

            cache: "no-store",
            redirect: "manual",

            signal: AbortSignal.timeout(10000)
        }
    );

    if (response.status === 401) {

        return {
            authenticated: false,
            cookies: []
        };
    }

    if (response.status !== 200) {

        throw new Error(
            "Authentication service unavailable"
        );
    }

    const data = await response.json();

    if (data.authenticated !== true) {

        throw new Error(
            "Unexpected authentication response"
        );
    }

    return {
        authenticated: true,
        cookies: response.headers.getSetCookie()
    };
}

// ── Validate Signup Session ─────────────────────

async function validateSignupSession(signupToken) {

    if (!signupToken) {
        return false;
    }

    const result = await authenticationRequest(
        "/auth/signup/session",
        SIGNUP_COOKIE_NAME,
        signupToken
    );

    return result.authenticated;
}

// ── Validate Production Session ─────────────────

async function validateProductionSession(accessToken) {

    if (!accessToken) {
        return false;
    }

    const result = await authenticationRequest(
        "/auth/session",
        ACCESS_COOKIE_NAME,
        accessToken
    );

    return result.authenticated;
}

// ── Refresh Production Session ──────────────────

async function refreshProductionSession(refreshToken) {

    if (!refreshToken) {

        return {
            authenticated: false,
            cookies: []
        };
    }

    const result = await authenticationRequest(
        "/auth/refresh",
        REFRESH_COOKIE_NAME,
        refreshToken
    );

    if (
        result.authenticated &&
        !result.cookies.some(cookie =>
            cookie.startsWith(`${ACCESS_COOKIE_NAME}=`)
        )
    ) {

        throw new Error(
            "Refresh response missing access cookie"
        );
    }

    return result;
}

// ── Main Vercel Middleware ──────────────────────

export default async function middleware(request) {

    const url = new URL(request.url);

    // ── Normalize Requested Page ────────────────

    let pathname;

    try {

        pathname = normalizePath(url.pathname);

    } catch {

        return new Response("Invalid URL", {
            status: 400
        });
    }

    const isSignupPage =
        SIGNUP_PAGES.has(pathname);

    const isDashboardPage =
        DASHBOARD_PAGES.has(pathname);

    const isHomePage =
        HOME_PAGES.has(pathname);

    const isCheckoutPage = pathname === "/checkout";

    // ── Ignore Unprotected Resources ────────────

    if (
        !isSignupPage &&
        !isDashboardPage &&
        !isCheckoutPage &&
        !isHomePage
    ) {

        return next();
    }

    // ── Retrieve Authentication Cookies ─────────

    const accessToken = getCookie(
        request,
        ACCESS_COOKIE_NAME
    );

    const refreshToken = getCookie(
        request,
        REFRESH_COOKIE_NAME
    );

    const signupToken = getCookie(
        request,
        SIGNUP_COOKIE_NAME
    );

    // ── No Authentication Cookies ───────────────

    if (
        !accessToken &&
        !refreshToken &&
        !signupToken
    ) {

        if (isHomePage) {
            return allowProtectedPage();
        }

        return redirect(
            request,
            HOME_PAGE
        );
    }

    try {

        // ── Signup Page Authentication ──────────

        if (isSignupPage && signupToken) {

            const signupValid =
                await validateSignupSession(
                    signupToken
                );

            if (signupValid) {
                return allowProtectedPage();
            }
        }

        // ── Production Access Authentication ────

        if (accessToken) {

            const accessValid =
                await validateProductionSession(
                    accessToken
                );

            if (accessValid) {

                if (isDashboardPage || isCheckoutPage) {
                    return allowProtectedPage();
                }

                return redirect(
                    request,
                    DASHBOARD_PAGE
                );
            }
        }

        // ── Refresh Authentication ──────────────

        if (refreshToken) {

            const refreshResult =
                await refreshProductionSession(
                    refreshToken
                );

            if (refreshResult.authenticated) {

                // Return refreshed cookies to browser.
                // Browser repeats navigation with
                // the newly generated access token.

                const destination = (isDashboardPage || isCheckoutPage)
                    ? url.pathname + url.search
                    : DASHBOARD_PAGE;

                return redirect(
                    request,
                    destination,
                    refreshResult.cookies
                );
            }
        }

        // ── Check Incomplete Registration ───────

        if (!isSignupPage && signupToken) {

            const signupValid =
                await validateSignupSession(
                    signupToken
                );

            if (signupValid) {

                if (isHomePage || isCheckoutPage) {
                    return allowProtectedPage();
                }

                return redirect(
                    request,
                    SIGNUP_PAGE
                );
            }
        }

        // ── Public Homepage ─────────────────────

        if (isHomePage) {
            return allowProtectedPage();
        }

        // ── Authentication Failed ───────────────

        return redirect(
            request,
            HOME_PAGE
        );

    } catch {

        // Never deliver protected HTML when
        // authentication cannot be verified.

        if (isHomePage) {
            return allowProtectedPage();
        }

        return authenticationUnavailable();
    }
}

// ── Vercel Runtime Configuration ────────────────

export const config = {
    runtime: "nodejs"
};
