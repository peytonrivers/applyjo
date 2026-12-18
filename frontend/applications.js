
(() => {

    "use strict";


    /* ============================================================
       CONFIGURATION
       ============================================================ */

    const PAGE_SIZE = 20;

    const SEARCH_DELAY = 300;

    const REFRESH_INTERVAL = 30_000;

    const LAZY_LOAD_DISTANCE = 350;

    const MAX_REFRESH_PAGES = 10;


    /* ============================================================
       ELEMENT HELPER
       ============================================================ */

    const get = id => document.getElementById(id);


    /* ============================================================
       APPLICATION STATUS CONFIGURATION
       ============================================================ */

    const STATUS_CONFIG = {

        submitted: {
            label: "Submitted",
            className: "is-submitted",
            icon: `
                <svg viewBox="0 0 24 24" aria-hidden="true">
                    <circle cx="12" cy="12" r="9"></circle>
                    <path d="m8 12 3 3 5-6"></path>
                </svg>
            `
        },

        queued: {
            label: "Queued",
            className: "is-queued",
            icon: `
                <svg viewBox="0 0 24 24" aria-hidden="true">
                    <circle cx="12" cy="12" r="9"></circle>
                    <path d="M12 7v5l3 2"></path>
                </svg>
            `
        },

        rejected: {
            label: "Rejected",
            className: "is-rejected",
            icon: `
                <svg viewBox="0 0 24 24" aria-hidden="true">
                    <circle cx="12" cy="12" r="9"></circle>
                    <path d="m9 9 6 6M15 9l-6 6"></path>
                </svg>
            `
        }

    };


    /* ============================================================
       APPLICATION STATE
       ============================================================ */

    let applications = [];

    let applicationIds = new Set();

    let selectedStatus = "all";

    let selectedSort = "recent";

    let searchQuery = "";

    let nextCursor = null;

    let hasMore = true;

    let loading = false;

    let refreshing = false;

    let initialized = false;

    let requestFailed = false;

    let searchPending = false;

    let generation = 0;

    let statsGeneration = 0;

    let pagesLoaded = 0;

    let searchTimer = null;

    let refreshTimer = null;

    let observer = null;

    let activeController = null;

    let refreshController = null;

    let lastRefreshAt = 0;


    /* ============================================================
       FASTAPI REQUEST HELPER

       Uses API_URL and apiFetch from style.js.

       Authentication and access-token refresh are handled
       by our existing authentication system.
       ============================================================ */

    async function request(path, options = {}) {

        const response = await apiFetch(
            `${API_URL}${path}`,
            {
                ...options,
                cache: "no-store"
            }
        );

        if (!response || !response.ok) {

            throw new Error(
                "Unable to complete request."
            );

        }

        return response.json();

    }


    /* ============================================================
       CREATE APPLICATION QUERY PARAMETERS
       ============================================================ */

    function buildApplicationQuery(cursor = null) {

        const params = new URLSearchParams();

        params.set("limit", String(PAGE_SIZE));

        params.set("status", selectedStatus);

        params.set("sort", selectedSort);


        /* Search */

        if (searchQuery) {

            params.set("q", searchQuery);

        }


        /* Pagination */

        if (cursor) {

            params.set(
                "before_swiped_at",
                cursor.swiped_at
            );

            params.set(
                "before_job_id",
                cursor.job_id
            );


            /* Alphabetical Pagination */

            if (
                selectedSort === "company_asc" ||
                selectedSort === "company_desc"
            ) {

                if (
                    typeof cursor.company_name !== "string"
                ) {

                    throw new Error(
                        "Missing company pagination cursor."
                    );

                }

                params.set(
                    "before_company_name",
                    cursor.company_name
                );

            }

        }

        return params.toString();

    }


    /* ============================================================
       COMPANY INITIALS

       One word:
           Microsoft       -> MI
           Amazon          -> AM
           IBM             -> IB

       Multiple words:
           State Street    -> SS
           Bank of America -> BA
           The Hartford    -> TH
       ============================================================ */

    function getCompanyInitials(companyName) {

        const name = String(
            companyName || ""
        ).trim();

        if (!name) {

            return "—";

        }

        const words = name
            .split(/\s+/)
            .filter(Boolean);


        /* Single Word */

        if (words.length === 1) {

            return Array.from(words[0])
                .slice(0, 2)
                .join("")
                .toUpperCase();

        }


        /* Multiple Words */

        const firstWord = words[0];

        const lastWord = words[
            words.length - 1
        ];

        const firstLetter = Array.from(
            firstWord
        )[0];

        const lastLetter = Array.from(
            lastWord
        )[0];

        return (
            firstLetter + lastLetter
        ).toUpperCase();

    }


    /* ============================================================
       LOCAL DATE AND TIME FORMATTING

       PostgreSQL timestamps are converted into the user's
       local timezone by JavaScript.
       ============================================================ */

    function formatApplicationDate(timestamp) {

        if (!timestamp) {

            return "";

        }

        const date = new Date(timestamp);

        if (Number.isNaN(date.getTime())) {

            return "";

        }

        const now = new Date();


        /* Local Date */

        const dateOptions = {

            month: "short",

            day: "numeric"

        };


        /* Include Year for Previous Years */

        if (
            date.getFullYear() !== now.getFullYear()
        ) {

            dateOptions.year = "numeric";

        }

        const formattedDate =
            date.toLocaleDateString(
                "en-US",
                dateOptions
            );


        /* Local Time */

        const formattedTime =
            date.toLocaleTimeString(
                "en-US",
                {
                    hour: "numeric",
                    minute: "2-digit",
                    hour12: true
                }
            );

        return (
            `Swiped ${formattedDate}, ${formattedTime}`
        );

    }


    /* ============================================================
       CREATE APPLICATION ROW

       Database-provided text is inserted using textContent,
       not innerHTML.
       ============================================================ */

    function createApplicationRow(application) {

        const config = STATUS_CONFIG[
            application.status
        ];

        if (!config) {

            return null;

        }


        /* Application Row */

        const row = document.createElement("article");

        row.className = (
            `application-row ${config.className}`
        );

        row.dataset.jobId = String(
            application.job_id
        );

        row.setAttribute(
            "role",
            "listitem"
        );


        /* Company Initials */

        const initials = document.createElement("div");

        initials.className = "company-initials";

        initials.textContent = getCompanyInitials(
            application.company_name
        );

        initials.setAttribute(
            "aria-hidden",
            "true"
        );


        /* Application Information */

        const information =
            document.createElement("div");

        information.className =
            "application-information";


        /* Company Name */

        const company = document.createElement("h2");

        company.className = "application-company";

        company.textContent =
            application.company_name || "Unknown Company";


        /* Job Position */

        const position = document.createElement("p");

        position.className = "application-position";

        position.textContent =
            application.company_position || "Job Application";


        /* Swipe Date */

        const date = document.createElement("p");

        date.className = "application-date";

        date.textContent = formatApplicationDate(
            application.swiped_at
        );

        information.append(
            company,
            position,
            date
        );


        /* Application Status */

        const status = document.createElement("div");

        status.className = "application-status";


        /* Only Static, Trusted SVG Markup */

        status.innerHTML = config.icon;

        const statusLabel =
            document.createElement("span");

        statusLabel.textContent = config.label;

        status.appendChild(statusLabel);


        /* Assemble Application Row */

        row.append(
            initials,
            information,
            status
        );

        return row;

    }


    /* ============================================================
       UPDATE EXISTING APPLICATION ROW
       ============================================================ */

    function updateApplicationRow(row, application) {

        const config = STATUS_CONFIG[
            application.status
        ];

        if (!config) {

            return;

        }

        row.className = (
            `application-row ${config.className}`
        );

        row.querySelector(
            ".company-initials"
        ).textContent = getCompanyInitials(
            application.company_name
        );

        row.querySelector(
            ".application-company"
        ).textContent = (
            application.company_name ||
            "Unknown Company"
        );

        row.querySelector(
            ".application-position"
        ).textContent = (
            application.company_position ||
            "Job Application"
        );

        row.querySelector(
            ".application-date"
        ).textContent = formatApplicationDate(
            application.swiped_at
        );

        const status = row.querySelector(
            ".application-status"
        );

        status.innerHTML = config.icon;

        const label = document.createElement("span");

        label.textContent = config.label;

        status.appendChild(label);

    }


    /* ============================================================
       APPEND APPLICATIONS

       Prevent duplicate job IDs from appearing.
       ============================================================ */

    function appendApplications(items) {

        const fragment =
            document.createDocumentFragment();

        for (const application of items) {

            if (
                !application ||
                !application.job_id ||
                !STATUS_CONFIG[application.status]
            ) {

                continue;

            }

            const jobId = String(
                application.job_id
            );

            if (applicationIds.has(jobId)) {

                continue;

            }

            const row = createApplicationRow(
                application
            );

            if (!row) {

                continue;

            }

            applicationIds.add(jobId);

            applications.push(application);

            fragment.appendChild(row);

        }

        get("applicationList").appendChild(
            fragment
        );

    }


    /* ============================================================
       RECONCILE APPLICATION LIST

       Reuse existing DOM elements where possible.

       This updates application statuses without rebuilding
       every application row.
       ============================================================ */

    function reconcileApplications(items) {

        const list = get("applicationList");

        const existingRows = new Map();

        for (const row of list.children) {

            existingRows.set(
                row.dataset.jobId,
                row
            );

        }


        /* Preserve Current Scroll Anchor */

        const header = document.querySelector(
            ".site-header"
        );

        const headerBottom = header
            ? header.getBoundingClientRect().bottom
            : 0;

        let anchorId = null;

        let anchorTop = 0;

        for (const row of list.children) {

            const rect = row.getBoundingClientRect();

            if (rect.bottom > headerBottom) {

                anchorId = row.dataset.jobId;

                anchorTop = rect.top;

                break;

            }

        }


        /* Deduplicate Incoming Applications */

        const updatedApplications = [];

        const updatedIds = new Set();

        for (const application of items) {

            if (
                !application ||
                !application.job_id ||
                !STATUS_CONFIG[application.status]
            ) {

                continue;

            }

            const jobId = String(
                application.job_id
            );

            if (updatedIds.has(jobId)) {

                continue;

            }

            updatedIds.add(jobId);

            updatedApplications.push(application);

        }


        /* Remove Applications No Longer Matching */

        for (const [jobId, row] of existingRows) {

            if (!updatedIds.has(jobId)) {

                row.remove();

                existingRows.delete(jobId);

            }

        }


        /* Update and Reorder Application Rows */

        updatedApplications.forEach(
            (application, index) => {

                const jobId = String(
                    application.job_id
                );

                let row = existingRows.get(jobId);

                if (row) {

                    updateApplicationRow(
                        row,
                        application
                    );

                } else {

                    row = createApplicationRow(
                        application
                    );

                }

                if (!row) return;

                const currentRow =
                    list.children[index] || null;

                if (currentRow !== row) {

                    list.insertBefore(
                        row,
                        currentRow
                    );

                }

            }
        );

        applications = updatedApplications;

        applicationIds = updatedIds;


        /* Restore Scroll Anchor */

        if (anchorId) {

            const anchor = Array.from(
                list.children
            ).find(
                row => row.dataset.jobId === anchorId
            );

            if (anchor) {

                const newTop =
                    anchor.getBoundingClientRect().top;

                const difference = newTop - anchorTop;

                if (Math.abs(difference) > 1) {

                    window.scrollBy(
                        0,
                        difference
                    );

                }

            }

        }

    }


    /* ============================================================
       STATUS MESSAGE
       ============================================================ */

    function setStatus(message = "", isError = false) {

        const element = get("status");

        element.textContent = message;

        element.classList.toggle(
            "is-error",
            isError
        );

    }


    /* ============================================================
       LOADING STATE
       ============================================================ */

    function setLoadingState(isLoading) {

        get("loadingState").hidden = !isLoading;

        get("applicationList").setAttribute(
            "aria-busy",
            String(isLoading)
        );

        if (isLoading) {

            get("emptyState").hidden = true;

            get("retry").hidden = true;

        }

    }


    /* ============================================================
       EMPTY STATE
       ============================================================ */

    function renderEmptyState() {

        const emptyState = get("emptyState");

        if (
            loading ||
            requestFailed ||
            searchPending ||
            applications.length > 0
        ) {

            emptyState.hidden = true;

            return;

        }

        emptyState.hidden = false;


        /* Search Returned No Results */

        if (searchQuery) {

            get("emptyTitle").textContent =
                "No matching applications";

            get("emptyDescription").textContent =
                "Try searching for a different company or job title.";

            get("emptyApplyLink").hidden = true;

            return;

        }


        /* Status Filter Returned No Results */

        if (selectedStatus !== "all") {

            const label = STATUS_CONFIG[
                selectedStatus
            ].label.toLowerCase();

            get("emptyTitle").textContent =
                `No ${label} applications`;

            get("emptyDescription").textContent =
                `Your ${label} applications will appear here.`;

            get("emptyApplyLink").hidden = true;

            return;

        }


        /* No Application History */

        get("emptyTitle").textContent =
            "No applications yet";

        get("emptyDescription").textContent =
            "Your job applications will appear here after you swipe right on a job.";

        get("emptyApplyLink").hidden = false;

    }


    /* ============================================================
       VALIDATE APPLICATION RESPONSE
       ============================================================ */

    function validateApplicationResponse(data) {

        if (
            !data ||
            !Array.isArray(data.items) ||
            typeof data.has_more !== "boolean"
        ) {

            throw new Error(
                "Invalid application response."
            );

        }

        if (data.has_more) {

            const cursor = data.next_cursor;

            if (
                !cursor ||
                !cursor.swiped_at ||
                !cursor.job_id
            ) {

                throw new Error(
                    "Missing application pagination cursor."
                );

            }

            if (
                selectedSort === "company_asc" ||
                selectedSort === "company_desc"
            ) {

                if (
                    typeof cursor.company_name !== "string"
                ) {

                    throw new Error(
                        "Invalid company pagination cursor."
                    );

                }

            }

        }

    }


    /* ============================================================
       RETRIEVE NEXT APPLICATION BATCH
       ============================================================ */

    async function loadApplications() {

        if (
            loading ||
            refreshing ||
            searchPending ||
            requestFailed ||
            !hasMore
        ) {

            return;

        }

        const currentGeneration = generation;

        const controller = new AbortController();

        activeController = controller;

        loading = true;

        setLoadingState(true);

        setStatus();

        try {

            const params = buildApplicationQuery(
                nextCursor
            );

            const data = await request(
                `/applications?${params}`,
                {
                    signal: controller.signal
                }
            );


            /* Ignore Outdated Requests */

            if (
                currentGeneration !== generation ||
                controller.signal.aborted
            ) {

                return;

            }

            validateApplicationResponse(data);


            /* Prevent Repeated Pagination Cursors */

            if (
                data.has_more &&
                nextCursor &&
                JSON.stringify(data.next_cursor) ===
                JSON.stringify(nextCursor)
            ) {

                throw new Error(
                    "Pagination cursor did not advance."
                );

            }


            /* Append Applications */

            appendApplications(data.items);

            nextCursor = data.next_cursor || null;

            hasMore = data.has_more;

            pagesLoaded += 1;

            requestFailed = false;

            lastRefreshAt = Date.now();


            /* End of Application History */

            if (
                !hasMore &&
                applications.length > 0
            ) {

                setStatus(
                    "You're all caught up."
                );

            }

        } catch (error) {

            if (
                currentGeneration !== generation ||
                controller.signal.aborted
            ) {

                return;

            }

            console.error(
                "Application retrieval failed:",
                error
            );

            requestFailed = true;

            setStatus(
                "Unable to load applications. Please try again.",
                true
            );

            get("retry").hidden = false;

        } finally {

            if (
                currentGeneration === generation &&
                activeController === controller
            ) {

                activeController = null;

                loading = false;

                setLoadingState(false);

                renderEmptyState();

                requestAnimationFrame(
                    checkLazyLoading
                );

            }

        }

    }


    /* ============================================================
       CANCEL OUTDATED REQUESTS
       ============================================================ */

    function cancelActiveRequests() {

        if (activeController) {

            activeController.abort();

            activeController = null;

        }

        if (refreshController) {

            refreshController.abort();

            refreshController = null;

        }

        loading = false;

        refreshing = false;

    }


    /* ============================================================
       RESET APPLICATION PAGINATION
       ============================================================ */

    function resetApplications() {

        generation += 1;

        cancelActiveRequests();

        applications = [];

        applicationIds = new Set();

        nextCursor = null;

        hasMore = true;

        requestFailed = false;

        pagesLoaded = 0;

        get("applicationList").replaceChildren();

        get("emptyState").hidden = true;

        get("retry").hidden = true;

        setStatus();

        setLoadingState(false);

    }


    /* ============================================================
       RELOAD APPLICATIONS

       Used whenever the search, status filter or sort changes.
       ============================================================ */

    async function reloadApplications() {

        clearTimeout(searchTimer);

        searchTimer = null;

        searchPending = false;

        searchQuery = get(
            "searchApplication"
        ).value.trim();

        resetApplications();

        await loadApplications();

    }


    /* ============================================================
       SEARCH APPLICATIONS

       Wait 300 milliseconds after the user stops typing.
       ============================================================ */

    function initializeSearch() {

        const searchInput = get(
            "searchApplication"
        );

        searchInput.addEventListener(
            "input",
            () => {

                clearTimeout(searchTimer);

                searchPending = true;

                generation += 1;

                cancelActiveRequests();

                setLoadingState(false);

                get("emptyState").hidden = true;

                get("retry").hidden = true;

                setStatus();

                searchTimer = setTimeout(
                    () => {

                        reloadApplications();

                    },
                    SEARCH_DELAY
                );

            }
        );

        searchInput.addEventListener(
            "keydown",
            event => {

                if (event.key === "Enter") {

                    event.preventDefault();

                    reloadApplications();

                }

            }
        );

    }


    /* ============================================================
       QUICK STATUS FILTERS
       ============================================================ */

    function initializeStatusFilters() {

        const buttons = document.querySelectorAll(
            ".tabs button[data-status]"
        );

        buttons.forEach(button => {

            button.addEventListener(
                "click",
                () => {

                    const status =
                        button.dataset.status;

                    if (
                        status !== "all" &&
                        !STATUS_CONFIG[status]
                    ) {

                        return;

                    }

                    if (
                        status === selectedStatus &&
                        !searchPending
                    ) {

                        return;

                    }

                    selectedStatus = status;


                    /* Update Active Filter */

                    buttons.forEach(item => {

                        const active = (
                            item.dataset.status ===
                            selectedStatus
                        );

                        item.classList.toggle(
                            "active",
                            active
                        );

                        item.setAttribute(
                            "aria-pressed",
                            String(active)
                        );

                    });


                    /* Retrieve Matching Applications */

                    reloadApplications();

                }
            );

        });

    }


    /* ============================================================
       APPLICATION SORTING
       ============================================================ */

    function initializeSorting() {

        const select = get(
            "sortApplications"
        );

        select.addEventListener(
            "change",
            () => {

                const sort = select.value;

                if (
                    ![
                        "recent",
                        "oldest",
                        "company_asc",
                        "company_desc"
                    ].includes(sort)
                ) {

                    return;

                }

                if (
                    sort === selectedSort &&
                    !searchPending
                ) {

                    return;

                }

                selectedSort = sort;

                reloadApplications();

            }
        );

    }


    /* ============================================================
       CHECK LAZY LOADING

       Also handles situations where the initial batch does
       not fill the entire viewport.
       ============================================================ */

    function checkLazyLoading() {

        if (
            !initialized ||
            loading ||
            refreshing ||
            searchPending ||
            requestFailed ||
            !hasMore ||
            document.hidden
        ) {

            return;

        }

        const sentinel = get("sentinel");

        const rect = sentinel.getBoundingClientRect();

        if (
            rect.top <=
            window.innerHeight + LAZY_LOAD_DISTANCE
        ) {

            loadApplications();

        }

    }


    /* ============================================================
       INITIALIZE LAZY LOADING
       ============================================================ */

    function initializeLazyLoading() {

        if ("IntersectionObserver" in window) {

            observer = new IntersectionObserver(

                entries => {

                    for (const entry of entries) {

                        if (entry.isIntersecting) {

                            checkLazyLoading();

                        }

                    }

                },

                {
                    root: null,

                    rootMargin:
                        `0px 0px ${LAZY_LOAD_DISTANCE}px 0px`,

                    threshold: 0
                }

            );

            observer.observe(
                get("sentinel")
            );

        } else {

            window.addEventListener(
                "scroll",
                checkLazyLoading,
                {
                    passive: true
                }
            );

        }

        window.addEventListener(
            "resize",
            checkLazyLoading
        );

    }


    /* ============================================================
       RETRIEVE APPLICATION STATISTICS
       ============================================================ */

    async function refreshStats() {

        const currentStatsGeneration =
            ++statsGeneration;

        try {

            const data = await request(
                "/apply/stats"
            );

            if (
                currentStatsGeneration !==
                statsGeneration
            ) {

                return;

            }

            const formatter = new Intl.NumberFormat(
                "en-US"
            );

            const fields = {

                totalCount: data.total,

                submittedCount: data.submitted,

                queuedCount: data.queued,

                rejectedCount: data.rejected

            };

            for (const [id, value] of Object.entries(fields)) {

                if (
                    typeof value === "number" &&
                    Number.isFinite(value) &&
                    value >= 0
                ) {

                    get(id).textContent =
                        formatter.format(value);

                }

            }

        } catch (error) {

            console.error(
                "Unable to retrieve application statistics:",
                error
            );

        }

    }


    /* ============================================================
       RETRIEVE USER ACCOUNT INITIALS
       ============================================================ */

    async function loadAccount() {

        try {

            const data = await request(
                "/emails/account"
            );

            const initials = String(
                data.initials || "AJ"
            ).trim();

            get("initials").textContent =
                initials || "AJ";

        } catch (error) {

            console.error(
                "Unable to retrieve account information:",
                error
            );

        }

    }


    /* ============================================================
       REFRESH APPLICATION STATUSES

       Retrieve the currently loaded application history again.

       Preserve:
           - Search
           - Status filter
           - Sorting
           - Existing scroll position where possible

       This also detects newly queued applications and
       applications that no longer match the selected status.
       ============================================================ */

    async function refreshApplications() {

        if (
            !initialized ||
            loading ||
            refreshing ||
            searchPending ||
            requestFailed ||
            document.hidden
        ) {

            return;

        }

        const currentGeneration = generation;

        const controller = new AbortController();

        refreshController = controller;

        refreshing = true;

        try {

            const updatedItems = [];

            let cursor = null;

            let more = true;

            let retrievedPages = 0;

            const targetPages = Math.max(
                1,
                pagesLoaded
            );


            /* Limit Background Retrieval */

            if (
                targetPages > MAX_REFRESH_PAGES
            ) {

                return;

            }


            /* Refresh Currently Loaded Pages */

            while (
                more &&
                retrievedPages < targetPages
            ) {

                if (
                    currentGeneration !== generation ||
                    controller.signal.aborted ||
                    document.hidden
                ) {

                    return;

                }

                const params = buildApplicationQuery(
                    cursor
                );

                const data = await request(
                    `/applications?${params}`,
                    {
                        signal: controller.signal
                    }
                );

                if (
                    currentGeneration !== generation ||
                    controller.signal.aborted ||
                    document.hidden
                ) {

                    return;

                }

                validateApplicationResponse(data);

                if (
                    data.has_more &&
                    cursor &&
                    JSON.stringify(data.next_cursor) ===
                    JSON.stringify(cursor)
                ) {

                    throw new Error(
                        "Refresh pagination cursor did not advance."
                    );

                }

                updatedItems.push(
                    ...data.items
                );

                cursor = data.next_cursor || null;

                more = data.has_more;

                retrievedPages += 1;

            }


            /* Ignore Outdated Refresh */

            if (
                currentGeneration !== generation ||
                controller.signal.aborted
            ) {

                return;

            }


            /* Update Application Rows */

            reconcileApplications(
                updatedItems
            );


            /* Update Pagination State */

            nextCursor = cursor;

            hasMore = more;

            pagesLoaded = retrievedPages;

            lastRefreshAt = Date.now();

            if (
                !hasMore &&
                applications.length > 0
            ) {

                setStatus(
                    "You're all caught up."
                );

            } else {

                setStatus();

            }

            renderEmptyState();

        } catch (error) {

            if (
                currentGeneration !== generation ||
                controller.signal.aborted
            ) {

                return;

            }

            console.error(
                "Unable to refresh applications:",
                error
            );


            /*
               Preserve the existing application list if a
               background refresh fails.
            */

        } finally {

            if (
                currentGeneration === generation &&
                refreshController === controller
            ) {

                refreshController = null;

                refreshing = false;

                requestAnimationFrame(
                    checkLazyLoading
                );

            }

        }

    }


    /* ============================================================
       REFRESH DASHBOARD
       ============================================================ */

    async function refreshDashboard() {

        if (
            !initialized ||
            document.hidden
        ) {

            return;

        }

        await Promise.allSettled([

            refreshStats(),

            refreshApplications()

        ]);

    }


    /* ============================================================
       AUTOMATIC REFRESH

       Refresh every 30 seconds while the page is visible.
       ============================================================ */

    function initializeAutomaticRefresh() {

        if (refreshTimer !== null) {

            clearInterval(refreshTimer);

        }

        refreshTimer = setInterval(
            refreshDashboard,
            REFRESH_INTERVAL
        );


        /* Returning to the Applications Page */

        document.addEventListener(
            "visibilitychange",
            () => {

                if (document.hidden) {

                    return;

                }

                if (
                    Date.now() - lastRefreshAt >=
                    REFRESH_INTERVAL
                ) {

                    refreshDashboard();

                } else {

                    refreshStats();

                }

                checkLazyLoading();

            }
        );


        /* Restore from Browser Back/Forward Cache */

        window.addEventListener(
            "pageshow",
            event => {

                if (event.persisted) {

                    refreshDashboard();

                }

            }
        );


        /* Internet Connection Restored */

        window.addEventListener(
            "online",
            () => {

                if (requestFailed) {

                    requestFailed = false;

                    get("retry").hidden = true;

                    loadApplications();

                }

                refreshDashboard();

            }
        );

    }


    /* ============================================================
       RETRY FAILED APPLICATION RETRIEVAL
       ============================================================ */

    function initializeRetry() {

        get("retry").addEventListener(
            "click",
            () => {

                if (
                    loading ||
                    refreshing ||
                    searchPending
                ) {

                    return;

                }

                requestFailed = false;

                get("retry").hidden = true;

                setStatus();

                loadApplications();

                refreshStats();

            }
        );

    }


    /* ============================================================
       INITIALIZE APPLICATIONS PAGE
       ============================================================ */

    async function initialize() {

        if (initialized) {

            return;

        }

        initialized = true;


        /* Initialize User Interface */

        initializeSearch();

        initializeStatusFilters();

        initializeSorting();

        initializeRetry();

        initializeLazyLoading();

        initializeAutomaticRefresh();


        /* Retrieve Dashboard Information */

        await Promise.allSettled([

            loadAccount(),

            refreshStats(),

            reloadApplications()

        ]);

        checkLazyLoading();

    }


    /* ============================================================
       START APPLICATIONS PAGE
       ============================================================ */

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initialize,
            {
                once: true
            }
        );

    } else {

        initialize();

    }

})();
