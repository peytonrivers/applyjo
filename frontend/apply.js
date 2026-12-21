
/* ============================================================
   APPLYJO — APPLY DASHBOARD

   Dependencies:
       style.js
       vendor/dexie.min.js
       apply-db.js
   ============================================================ */

(() => {

    "use strict";

    const get = id => document.getElementById(id);

    const card = get("demo-card");
    const placeholder = get("jobPlaceholder");
    const feedback = get("demo-feedback");

    const LEVEL_LABELS = {
        internship: "Internship",
        entry_level: "Entry Level",
        mid_level: "Mid Level",
        senior_level: "Senior Level"
    };

    const SWIPE_DURATION = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches ? 0 : 450;

    const SWIPE_THRESHOLD = 0.15;


    /* ========================================================
       APPLICATION STATE
       ======================================================== */

    let user_id = null;

    let savedFilters = null;
    let draftFilters = null;
    let filterOptions = null;

    let jobs = [];
    let currentJob = null;

    let metadata = null;

    let initialized = false;
    let loading = false;
    let saving = false;
    let busy = false;
    let failed = false;
    let syncing = false;
    let maintaining = false;

    let generation = 0;
    let completedSwipes = 0;

    let activeFilter = null;

    let jobSubscription = null;
    let swipeSubscription = null;

    let toastTimer = null;
    let retryTimer = null;

    let pointer = null;
    let startX = 0;
    let startY = 0;
    let dragX = 0;
    let dragY = 0;
    let dragAxis = null;

    const confirmedSwipes = new Set();
    const validatedJobs = new Map();

    const FILTERS = {
        state: {
            button: "stateFilterButton",
            panel: "stateOptions",
            list: "stateOptionList",
            key: "apply_state"
        },
        industry: {
            button: "industryFilterButton",
            panel: "industryOptions",
            list: "industryOptionList",
            key: "apply_industry"
        },
        niche: {
            button: "nicheFilterButton",
            panel: "nicheOptions",
            list: "nicheOptionList",
            key: "apply_niche"
        },
        level: {
            button: "levelFilterButton",
            panel: "levelOptions",
            list: "levelOptionList",
            key: "apply_level"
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

        if (!response || !response.ok) {

            let detail = "Request failed.";

            if (response) {

                try {

                    const data = await response.json();

                    if (typeof data.detail === "string") {
                        detail = data.detail;
                    }

                } catch (_) {
                    // Response did not contain JSON.
                }
            }

            const error = new Error(detail);

            error.status = response?.status || 0;

            throw error;
        }

        return response.json();
    }


    /* ========================================================
       FILTER UTILITIES
       ======================================================== */

    function cloneFilters(filters) {

        return {
            apply_state: [...filters.apply_state],
            apply_industry: filters.apply_industry,
            apply_niche: [...filters.apply_niche],
            apply_level: [...filters.apply_level]
        };
    }


    function filterKey(filters) {

        if (!filters) return "";

        return JSON.stringify({
            apply_state: [...filters.apply_state].sort(),
            apply_industry: filters.apply_industry,
            apply_niche: [...filters.apply_niche].sort(),
            apply_level: [...filters.apply_level].sort()
        });
    }


    function filtersChanged() {

        if (!savedFilters || !draftFilters) return false;

        return filterKey(savedFilters) !==
               filterKey(draftFilters);
    }


    function filtersValid() {

        return Boolean(
            draftFilters &&
            draftFilters.apply_state.length &&
            draftFilters.apply_industry &&
            draftFilters.apply_niche.length &&
            draftFilters.apply_level.length
        );
    }


    function matchesFilters(job) {

        if (!savedFilters) return false;

        return (
            Array.isArray(job.state) &&
            job.state.some(state =>
                savedFilters.apply_state.includes(state)
            ) &&

            savedFilters.apply_industry === job.industry &&

            Array.isArray(job.level) &&
            job.level.some(level =>
                savedFilters.apply_level.includes(level)
            ) &&

            Array.isArray(job.niches) &&
            job.niches.some(niche =>
                savedFilters.apply_niche.includes(niche)
            )
        );
    }


    /* ========================================================
       FILTER STATUS AND BUTTONS
       ======================================================== */

    function setFilterStatus(message = "", error = false) {

        const status = get("filterStatus");

        status.textContent = message;

        status.classList.toggle("is-error", error);
    }


    function updateFilterButtons() {

        const disabled = !initialized || saving || busy;

        for (const config of Object.values(FILTERS)) {

            get(config.button).disabled = disabled;
        }

        get("cancelFilters").disabled =
            disabled || !filtersChanged();

        get("saveFilters").disabled =
            disabled ||
            !filtersChanged() ||
            !filtersValid();

        get("saveFilters").textContent =
            saving ? "Saving…" : "Save";
    }


    /* ========================================================
       GENERATE FILTER OPTIONS
       ======================================================== */

    function renderFilterOptions(type) {

        const config = FILTERS[type];
        const list = get(config.list);

        list.replaceChildren();

        let options = [];

        switch (type) {

            case "state":
                options = filterOptions.states;
                break;

            case "industry":
                options = filterOptions.industries;
                break;

            case "niche":
                options = filterOptions.industry_niches[
                    draftFilters.apply_industry
                ] || [];
                break;

            case "level":
                options = filterOptions.levels;
                break;
        }

        const single = type === "industry";

        for (const value of options) {

            const label = document.createElement("label");
            const input = document.createElement("input");
            const text = document.createElement("span");

            input.type = single ? "radio" : "checkbox";

            input.name = config.key;
            input.value = value;

            input.checked = single
                ? draftFilters[config.key] === value
                : draftFilters[config.key].includes(value);

            text.textContent = type === "level"
                ? LEVEL_LABELS[value] || value
                : value;

            input.addEventListener("change", () => {

                if (saving) return;

                if (single) {

                    if (!input.checked) return;

                    if (
                        draftFilters.apply_industry !== value
                    ) {

                        draftFilters.apply_industry = value;

                        draftFilters.apply_niche = [
                            ...(
                                filterOptions
                                    .industry_niches[value]
                                || []
                            )
                        ];

                        renderFilterOptions("niche");
                    }

                } else {

                    const values = new Set(
                        draftFilters[config.key]
                    );

                    if (input.checked) {

                        values.add(value);

                    } else {

                        values.delete(value);
                    }

                    draftFilters[config.key] =
                        Array.from(values);
                }

                setFilterStatus();
                updateFilterButtons();
            });

            label.append(input, text);

            list.append(label);
        }
    }


    function renderAllFilters() {

        for (const type of Object.keys(FILTERS)) {

            renderFilterOptions(type);
        }

        updateFilterButtons();
    }


    /* ========================================================
       OPEN / CLOSE FILTER PANELS
       ======================================================== */

    function closeFilterPanels() {

        for (const config of Object.values(FILTERS)) {

            get(config.panel).hidden = true;

            get(config.button).setAttribute(
                "aria-expanded",
                "false"
            );
        }

        activeFilter = null;
    }


    function openFilter(type) {

        if (!initialized || saving || busy) return;

        const wasOpen = activeFilter === type;

        closeFilterPanels();

        if (wasOpen) return;

        const config = FILTERS[type];

        renderFilterOptions(type);

        get(config.panel).hidden = false;

        get(config.button).setAttribute(
            "aria-expanded",
            "true"
        );

        activeFilter = type;
    }


    function cancelFilters() {

        if (!savedFilters || saving) return;

        draftFilters = cloneFilters(savedFilters);

        closeFilterPanels();

        setFilterStatus();

        renderAllFilters();
    }


    for (const [type, config] of Object.entries(FILTERS)) {

        get(config.button).addEventListener("click", () => {

            openFilter(type);
        });
    }


    get("cancelFilters").addEventListener(
        "click",
        cancelFilters
    );


    /* Clicking outside closes the panels but preserves draft filters. */

    document.addEventListener("click", event => {

        if (!initialized || saving) return;

        if (
            !get("jobFilters").contains(event.target) &&
            activeFilter
        ) {

            closeFilterPanels();
        }
    });


    document.addEventListener("keydown", event => {

        if (
            event.key === "Escape" &&
            activeFilter
        ) {

            closeFilterPanels();
        }
    });


    /* ========================================================
       SAVE FILTERS
       ======================================================== */

    async function saveFilters() {

        if (
            saving ||
            busy ||
            !filtersChanged() ||
            !filtersValid()
        ) return;

        saving = true;

        updateFilterButtons();

        setFilterStatus("Saving filters…");

        try {

            const data = await request(
                "/apply/filters",
                {
                    method: "PUT",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(draftFilters)
                }
            );

            generation++;

            savedFilters = cloneFilters(data.filters);
            draftFilters = cloneFilters(data.filters);

            closeFilterPanels();

            jobs = [];
            currentJob = null;
            metadata = null;
            failed = false;

            confirmedSwipes.clear();
            validatedJobs.clear();

            showPlaceholder("loading");

            /*
             * Atomically invalidate the old feed and save
             * the newly selected filters.
             */

            await applyDB.transaction(
                "rw",
                applyDB.jobs,
                applyDB.filters,
                applyDB.feed_metadata,
                async () => {

                    await clearCachedJobs(user_id);

                    await storeFilters(
                        user_id,
                        savedFilters
                    );

                    await applyDB.feed_metadata.delete(
                        user_id
                    );
                }
            );

            renderAllFilters();

            setFilterStatus();

        } catch (error) {

            console.error("Filter save error:", error);

            setFilterStatus(
                error.message || "Unable to save filters.",
                true
            );

        } finally {

            saving = false;

            updateFilterButtons();

            await maintainFeed();
        }
    }


    get("saveFilters").addEventListener(
        "click",
        saveFilters
    );


    /* ========================================================
       JOB API QUERY PARAMETERS
       ======================================================== */

    function buildJobQuery(cursor = null) {

        const params = new URLSearchParams();

        for (const state of savedFilters.apply_state) {

            params.append("states", state);
        }

        params.set(
            "industry",
            savedFilters.apply_industry
        );

        for (const niche of savedFilters.apply_niche) {

            params.append("niches", niche);
        }

        for (const level of savedFilters.apply_level) {

            params.append("levels", level);
        }

        if (cursor) {

            params.set(
                "cursor_created_at",
                cursor.created_at
            );

            params.set(
                "cursor_job_id",
                cursor.job_id
            );
        }

        return params.toString();
    }


    /* ========================================================
       RETRIEVE JOBS

       FastAPI returns up to 20 jobs per request.
       ======================================================== */

    async function retrieveJobs(replace = false) {

        if (loading || saving || !initialized) return;

        if (
            !replace &&
            metadata &&
            !metadata.has_more
        ) return;

        const currentGeneration = generation;

        const currentFilterKey = filterKey(savedFilters);

        const cursor = replace
            ? null
            : metadata?.next_cursor || null;

        loading = true;
        failed = false;

        if (!jobs.length && !busy) {

            showPlaceholder("loading");
        }

        try {

            const data = await request(
                `/apply/jobs?${buildJobQuery(cursor)}`
            );

            if (
                currentGeneration !== generation ||
                currentFilterKey !== filterKey(savedFilters)
            ) return;

            if (!Array.isArray(data.jobs)) {

                throw new Error("Invalid job response.");
            }

            if (data.has_more && !data.next_cursor) {

                throw new Error("Missing pagination cursor.");
            }

            const incomingJobs = data.jobs.filter(job =>
                matchesFilters(job) &&
                !confirmedSwipes.has(job.job_id)
            );

            const newMetadata = {
                filter_key: currentFilterKey,
                next_cursor: data.next_cursor || null,
                has_more: Boolean(data.has_more),
                last_fetched_at: new Date().toISOString(),
                last_validated_at: replace
                    ? null
                    : metadata?.last_validated_at || null
            };

            /*
             * Store the jobs and cursor together.
             * A failed transaction cannot advance the cursor.
             */

            await applyDB.transaction(
                "rw",
                applyDB.jobs,
                applyDB.pending_swipes,
                applyDB.feed_metadata,
                async () => {

                    if (replace) {

                        await replaceCachedJobs(
                            user_id,
                            incomingJobs
                        );

                    } else {

                        await storeJobs(
                            user_id,
                            incomingJobs
                        );
                    }

                    await storeFeedMetadata(
                        user_id,
                        newMetadata
                    );
                }
            );

            if (currentGeneration !== generation) return;

            metadata = newMetadata;

        } catch (error) {

            if (currentGeneration !== generation) return;

            console.error("Job retrieval error:", error);

            failed = true;

            if (!jobs.length && !busy) {

                showPlaceholder("error");

            } else {

                showToast(
                    "Unable to retrieve more jobs.",
                    "error"
                );
            }

        } finally {

            loading = false;

            if (currentGeneration === generation) {

                renderCurrentJob();
            }

            /*
             * Recheck after an old request finishes, including
             * when filters changed during that request.
             */

            setTimeout(maintainFeed, 0);
        }
    }


    /* ========================================================
       JOB VALIDATION

       Validate jobs between 4 and 24 hours old.
       Maximum 25 IDs per API request.
       ======================================================== */

    async function validateJobs(staleJobs) {

        if (!staleJobs.length) return;

        const currentGeneration = generation;

        const ids = staleJobs.map(job => job.job_id);

        for (let i = 0; i < ids.length; i += 25) {

            const batch = ids.slice(i, i + 25);

            const data = await request(
                "/apply/jobs/validate",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        job_ids: batch
                    })
                }
            );

            if (currentGeneration !== generation) return;

            const invalid = data.invalid_job_ids || [];
            const valid = data.valid_job_ids || [];

            await removeCachedJobs(user_id, invalid);

            for (const job_id of valid) {

                validatedJobs.set(job_id, Date.now());
            }
        }

        const last_validated_at =
            new Date().toISOString();

        await storeFeedMetadata(user_id, {
            last_validated_at
        });

        if (metadata) {

            metadata.last_validated_at =
                last_validated_at;
        }
    }


    /* ========================================================
       AUTOMATIC CACHE MAINTENANCE

       0–4 hours:
           Use cached jobs.

       4–24 hours:
           Validate in the background.

       24+ hours:
           Remove expired jobs and refresh the feed.

       5 or fewer jobs:
           Retrieve another batch of 20.
       ======================================================== */

    async function maintainFeed() {

        if (
            !initialized ||
            maintaining ||
            loading ||
            saving ||
            busy ||
            failed
        ) return;

        maintaining = true;

        try {

            const inspection =
                await inspectCachedJobs(user_id);

            if (saving || busy) return;

            /*
             * Expiration takes priority over refilling.
             */

            if (inspection.expired.length) {

                await removeCachedJobs(
                    user_id,
                    inspection.expired.map(
                        job => job.job_id
                    )
                );

                await retrieveJobs(true);

                return;
            }

            /*
             * No existing feed: retrieve the initial batch.
             */

            if (!metadata) {

                await retrieveJobs(true);

                return;
            }

            /*
             * Refill automatically when <= 5 jobs remain.
             */

            const available = [
                ...inspection.fresh,
                ...inspection.needsValidation
            ].filter(matchesFilters);

            if (
                available.length <=
                    APPLY_CACHE.REFILL_THRESHOLD &&
                metadata.has_more
            ) {

                await retrieveJobs(false);

                return;
            }

            /*
             * Avoid repeatedly validating the same jobs
             * during one browsing session.
             */

            const staleJobs =
                inspection.needsValidation.filter(job => {

                    const lastValidation =
                        validatedJobs.get(job.job_id);

                    return (
                        !lastValidation ||
                        Date.now() - lastValidation >=
                            APPLY_CACHE.VALIDATION_AGE
                    );
                });

            if (staleJobs.length) {

                try {

                    await validateJobs(staleJobs);

                } catch (error) {

                    console.error(
                        "Background validation failed:",
                        error
                    );
                }
            }

        } catch (error) {

            console.error(
                "Cache maintenance error:",
                error
            );

            failed = true;

            if (!jobs.length) {

                showPlaceholder("error");
            }

        } finally {

            maintaining = false;

            renderCurrentJob();
        }
    }


    /* ========================================================
       JOB BACKGROUND IMAGES

       Optional manifest:
           applyjo-job-images/manifest.json

       Uses local images when available.
       Otherwise, the CSS gradient remains visible.
       ======================================================== */

    let imageManifest = {};

    async function loadImageManifest() {

        try {

            const response = await fetch(
                "applyjo-job-images/manifest.json"
            );

            if (!response.ok) return;

            const data = await response.json();

            if (data && typeof data === "object") {

                imageManifest = data;

                if (!busy && currentJob) {

                    renderJobImage(currentJob);
                }
            }

        } catch (_) {

            // Background images are optional.
        }
    }


    function getJobImage(job) {

        const images = [];

        for (const niche of job.niches || []) {

            const available = imageManifest[niche];

            if (Array.isArray(available)) {

                images.push(...available);
            }
        }

        if (!images.length) return null;

        let hash = 0;

        for (const character of job.job_id) {

            hash = (
                (hash * 31) + character.charCodeAt(0)
            ) >>> 0;
        }

        return images[hash % images.length];
    }


    function renderJobImage(job) {

        const image = get("demo-image");

        const source = getJobImage(job);

        image.onerror = () => {

            image.removeAttribute("src");
        };

        if (source) {

            image.src = source;

        } else {

            image.removeAttribute("src");
        }
    }


    /* ========================================================
       LOADING / EMPTY / ERROR SCREENS
       ======================================================== */

    function showPlaceholder(type) {

        card.hidden = true;

        get("jobProgress").hidden = true;

        placeholder.hidden = false;

        const spinner = get("jobSpinner");
        const title = get("placeholderTitle");
        const description = get("placeholderDescription");
        const retry = get("retryJobs");

        spinner.hidden = type !== "loading";

        retry.hidden = type === "loading";

        switch (type) {

            case "loading":

                title.textContent = "Loading jobs…";

                description.textContent =
                    "Finding jobs that match your preferences.";

                break;

            case "error":

                title.textContent = "Unable to load jobs";

                description.textContent =
                    "Something went wrong while retrieving jobs. Please try again.";

                retry.textContent = "Try again";

                break;

            case "no-matches":

                title.textContent = "No matching jobs found";

                description.textContent =
                    "Try adjusting your state, industry, niche or level filters to discover more opportunities.";

                retry.textContent = "Check for New Jobs";

                break;

            default:

                title.textContent = "You're all caught up!";

                description.textContent =
                    "You've viewed all available jobs matching your preferences. Check back later or adjust your filters.";

                retry.textContent = "Check for New Jobs";

                break;
        }
    }


    get("retryJobs").addEventListener("click", async () => {

        if (loading || saving || busy) return;

        failed = false;

        if (!initialized) {

            await initialize();

        } else {

            await retrieveJobs(true);
        }
    });


    /* ========================================================
       RENDER JOB CARD
       ======================================================== */

    function renderCurrentJob() {

        if (!initialized || busy || saving || pointer !== null) {

            return;
        }

        const available = jobs.filter(job =>

            matchesFilters(job) &&

            !confirmedSwipes.has(job.job_id) &&

            getJobAge(job) < APPLY_CACHE.EXPIRATION_AGE
        );

        if (!available.length) {

            currentJob = null;

            if (loading || maintaining) {

                showPlaceholder("loading");

            } else if (failed) {

                showPlaceholder("error");

            } else if (!metadata || metadata.has_more) {

                showPlaceholder("loading");

            } else {

                showPlaceholder(
                    completedSwipes
                        ? "empty"
                        : "no-matches"
                );
            }

            return;
        }

        /*
         * Preserve the displayed job during background refills.
         */

        const nextJob = available.find(job =>
            job.job_id === currentJob?.job_id
        ) || available[0];

        const changed =
            nextJob.job_id !== currentJob?.job_id;

        currentJob = nextJob;

        if (changed || card.hidden) {

            get("demo-company").textContent =
                currentJob.company_name;

            get("demo-state").textContent = currentJob.state.join(", ");

            get("demo-level").textContent = currentJob.level.map(level => LEVEL_LABELS[level] || level).join(", ");

            get("demo-title").textContent =
                currentJob.company_position;

            renderJobImage(currentJob);
        }

        placeholder.hidden = true;

        card.hidden = false;

        get("jobProgress").hidden = false;

        get("demo-like").disabled = false;
        get("demo-dislike").disabled = false;

        updateProgress();
    }


    /* ========================================================
       PROGRESS DOTS

       Visual indicator only.
       Does not limit the user to five jobs.
       ======================================================== */

    function updateProgress() {

        const dots = document.querySelectorAll(
            ".job-demo-dot"
        );

        if (!dots.length) return;

        const active = completedSwipes % dots.length;

        dots.forEach((dot, index) => {

            dot.classList.toggle(
                "active",
                index === active
            );
        });
    }


    /* ========================================================
       TOAST NOTIFICATIONS
       ======================================================== */

    function showToast(message, type = "success") {

        const toast = get("swipeToast");

        clearTimeout(toastTimer);

        toast.className = `swipe-toast is-${type}`;

        toast.textContent = message;

        toast.hidden = false;

        toastTimer = setTimeout(() => {

            toast.hidden = true;

        }, 2800);
    }


    /* ========================================================
       APPLICATION STATISTICS
       ======================================================== */

    let statsGeneration = 0;

    async function refreshStats() {

        const token = ++statsGeneration;

        try {

            const data = await request("/apply/stats");

            if (token !== statsGeneration) return;

            const format = value =>
                Number(value || 0).toLocaleString("en-US");

            get("totalCount").textContent =
                format(data.total);

            get("submittedCount").textContent =
                format(data.submitted);

            get("queuedCount").textContent =
                format(data.queued);

            get("rejectedCount").textContent =
                format(data.rejected);

        } catch (error) {

            console.error(
                "Statistics retrieval error:",
                error
            );
        }
    }


    /* ========================================================
       PROFILE INITIALS

       Same account endpoint as emails.js.
       ======================================================== */

    async function loadAccount() {

        try {

            const data = await request("/emails/account");

            get("initials").textContent =
                data.initials || "AJ";

        } catch (error) {

            console.error(
                "Account retrieval error:",
                error
            );
        }
    }


    /* ========================================================
       SEND PENDING SWIPES TO FASTAPI

       Pending swipes are preserved in IndexedDB until the
       server confirms or definitively rejects them.
       ======================================================== */

    function scheduleSwipeRetry() {

        clearTimeout(retryTimer);

        retryTimer = setTimeout(() => {

            syncPendingSwipes();

        }, 5000);
    }


    async function syncPendingSwipes() {

        if (
            syncing ||
            !initialized ||
            !navigator.onLine
        ) return;

        syncing = true;

        let statsChanged = false;

        try {

            const pending = await getPendingSwipes(user_id);

            for (const swipe of pending) {

                try {

                    const data = await request(
                        "/apply/swipe",
                        {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                job_id: swipe.job_id,
                                direction: swipe.direction
                            })
                        }
                    );

                    if (!data.success) {

                        throw new Error(
                            "Swipe was not confirmed."
                        );
                    }

                    confirmedSwipes.add(swipe.job_id);

                    await applyDB.transaction(
                        "rw",
                        applyDB.jobs,
                        applyDB.pending_swipes,
                        async () => {

                            await removeCachedJob(
                                user_id,
                                swipe.job_id
                            );

                            await confirmPendingSwipe(
                                user_id,
                                swipe.job_id
                            );
                        }
                    );

                    statsChanged = true;

                    if (data.already_swiped) {

                        showToast(
                            "Job already processed.",
                            "success"
                        );

                    } else if (swipe.direction === "right") {

                        showToast(
                            "Application Queued!",
                            "success"
                        );

                    } else {

                        showToast(
                            "Job Skipped",
                            "success"
                        );
                    }

                } catch (error) {

                    /*
                     * The job no longer exists or is inactive.
                     * Do not retry these requests indefinitely.
                     */

                    if (
                        error.status === 404 ||
                        error.status === 409
                    ) {

                        confirmedSwipes.add(swipe.job_id);

                        await confirmPendingSwipe(
                            user_id,
                            swipe.job_id
                        );

                        showToast(
                            "This job is no longer available.",
                            "error"
                        );

                        statsChanged = true;

                        continue;
                    }

                    /*
                     * Invalid or forbidden requests require
                     * attention rather than endless retries.
                     */

                    if (
                        error.status === 400 ||
                        error.status === 403 ||
                        error.status === 422
                    ) {

                        showToast(
                            error.message,
                            "error"
                        );

                        break;
                    }

                    /*
                     * Authentication, network and server
                     * failures preserve the pending swipe.
                     */

                    console.error(
                        "Pending swipe delivery failed:",
                        error
                    );

                    showToast(
                        "Swipe saved. Waiting for confirmation.",
                        "pending"
                    );

                    scheduleSwipeRetry();

                    break;
                }
            }

        } catch (error) {

            console.error("Swipe synchronization error:", error);

            scheduleSwipeRetry();

        } finally {

            syncing = false;

            if (statsChanged) {

                refreshStats();
            }
        }
    }


    /* ========================================================
       SWIPE FEEDBACK
       ======================================================== */

    function clearFeedback() {

        feedback.classList.remove(
            "visible",
            "is-apply",
            "is-skip"
        );

        feedback.textContent = "";
    }


    function showFeedback(direction, recorded = false) {

        const applying = direction === "right";

        feedback.textContent = applying

            ? recorded
                ? "✓ Apply"
                : "✓ Apply"

            : recorded
                ? "× Skip"
                : "× Skip";

        feedback.classList.toggle(
            "is-apply",
            applying
        );

        feedback.classList.toggle(
            "is-skip",
            !applying
        );

        feedback.classList.add("visible");
    }


    function resetDrag() {

        pointer = null;
        dragAxis = null;

        dragX = 0;
        dragY = 0;

        card.classList.remove("is-dragging");

        card.style.transform = "";

        clearFeedback();
    }


    /* ========================================================
       PROCESS A SWIPE

       1. Persist pending swipe in IndexedDB.
       2. Atomically remove the cached job.
       3. Animate the old card.
       4. Display the next job.
       5. Deliver the swipe to FastAPI.
       ======================================================== */

    async function swipeJob(direction) {

        if (
            busy ||
            saving ||
            !initialized ||
            !currentJob
        ) return;

        if (
            direction !== "left" &&
            direction !== "right"
        ) return;

        const job = currentJob;

        if (
            getJobAge(job) >=
            APPLY_CACHE.EXPIRATION_AGE
        ) {

            resetDrag();

            showToast(
                "Refreshing expired jobs…",
                "pending"
            );

            maintainFeed();

            return;
        }

        if (activeFilter) {

            closeFilterPanels();
        }

        busy = true;

        pointer = null;

        card.classList.remove("is-dragging");

        get("demo-like").disabled = true;
        get("demo-dislike").disabled = true;

        updateFilterButtons();

        try {

            /*
             * This transaction must succeed before the job
             * disappears from the screen.
             */

            const recorded = await recordPendingSwipe(
                user_id,
                job.job_id,
                direction
            );

            /*
             * Another tab may have recorded this job first.
             * Respect the direction that was actually saved.
             */

            direction = recorded.direction;

            showFeedback(direction, true);

            card.classList.add(
                direction === "right"
                    ? "swipe-right"
                    : "swipe-left"
            );

            card.style.transform = "";

            get("demo-hint").textContent =
                direction === "right"
                    ? "Application request saved."
                    : "Skip request saved.";

            if (!navigator.onLine) {

                showToast(
                    "Swipe saved. Will sync when online.",
                    "pending"
                );
            }

            syncPendingSwipes();

            await new Promise(resolve => {

                setTimeout(resolve, SWIPE_DURATION);
            });

            completedSwipes++;

            /*
             * Read the newest cache snapshot after animation.
             * liveQuery remains responsible for normal updates.
             */

            jobs = await getCachedJobs(user_id);

            currentJob = null;

            card.classList.add("demo-reset");

            card.classList.remove(
                "swipe-right",
                "swipe-left"
            );

            card.style.transform = "";

            clearFeedback();

        } catch (error) {

            console.error("Swipe error:", error);

            resetDrag();

            showToast(
                "Unable to process swipe. Please try again.",
                "error"
            );

        } finally {

            busy = false;

            updateFilterButtons();

            renderCurrentJob();

            requestAnimationFrame(() => {

                requestAnimationFrame(() => {

                    card.classList.remove("demo-reset");
                });
            });

            maintainFeed();
        }
    }


    /* ========================================================
       THUMBS UP / THUMBS DOWN
       ======================================================== */

    get("demo-like").addEventListener("click", () => {

        swipeJob("right");
    });


    get("demo-dislike").addEventListener("click", () => {

        swipeJob("left");
    });


    /* ========================================================
       TOUCH AND MOUSE SWIPE GESTURES
       ======================================================== */

    card.addEventListener("pointerdown", event => {

        if (
            busy ||
            saving ||
            !currentJob ||
            pointer !== null ||
            !event.isPrimary ||
            event.button !== 0 ||
            event.target.closest("button")
        ) return;

        pointer = event.pointerId;

        startX = event.clientX;
        startY = event.clientY;

        dragX = 0;
        dragY = 0;

        dragAxis = null;

        card.setPointerCapture(pointer);
    });


    card.addEventListener("pointermove", event => {

        if (
            pointer !== event.pointerId ||
            busy
        ) return;

        dragX = event.clientX - startX;
        dragY = event.clientY - startY;

        /*
         * Determine whether the user is swiping horizontally
         * or scrolling vertically.
         */

        if (!dragAxis) {

            if (
                Math.abs(dragX) < 7 &&
                Math.abs(dragY) < 7
            ) return;

            dragAxis =
                Math.abs(dragX) > Math.abs(dragY)
                    ? "x"
                    : "y";
        }

        if (dragAxis === "y") return;

        card.classList.add("is-dragging");

        const width = card.offsetWidth || 1;

        const rotation = Math.max(
            -16,
            Math.min(
                16,
                (dragX / width) * 30
            )
        );

        card.style.transform = `
            translate3d(
                ${dragX}px,
                ${dragY * .25}px,
                0
            )
            rotate(${rotation}deg)
        `;

        if (Math.abs(dragX) > 12) {

            showFeedback(
                dragX > 0 ? "right" : "left"
            );

        } else {

            clearFeedback();
        }
    });


    card.addEventListener("pointerup", event => {

        if (pointer !== event.pointerId) return;

        const pointerId = pointer;

        const horizontal = dragAxis === "x";

        const distance = dragX;

        pointer = null;

        if (card.hasPointerCapture(pointerId)) {

            card.releasePointerCapture(pointerId);
        }

        const threshold =
            card.offsetWidth * SWIPE_THRESHOLD;

        if (
            horizontal &&
            Math.abs(distance) >= threshold
        ) {

            swipeJob(
                distance > 0 ? "right" : "left"
            );

        } else {

            resetDrag();

            renderCurrentJob();
        }
    });


    card.addEventListener("pointercancel", event => {

        if (pointer === event.pointerId) {

            resetDrag();

            renderCurrentJob();
        }
    });


    card.addEventListener("lostpointercapture", event => {

        if (pointer === event.pointerId) {

            resetDrag();

            renderCurrentJob();
        }
    });


    /* ========================================================
       KEYBOARD SWIPING

       Only active while the job card itself has focus.
       ======================================================== */

    card.addEventListener("keydown", event => {

        if (
            event.target !== card ||
            event.repeat ||
            activeFilter ||
            filtersChanged()
        ) return;

        if (event.key === "ArrowRight") {

            event.preventDefault();

            swipeJob("right");

        } else if (event.key === "ArrowLeft") {

            event.preventDefault();

            swipeJob("left");
        }
    });


    /* ========================================================
       DEXIE LIVEQUERY SUBSCRIPTIONS
       ======================================================== */

    function subscribeToDatabase() {

        jobSubscription?.unsubscribe();

        swipeSubscription?.unsubscribe();

        jobSubscription = subscribeToJobs(

            user_id,

            updatedJobs => {

                jobs = updatedJobs;

                /*
                 * Never replace the card during a swipe
                 * animation or active drag.
                 */

                if (!busy && pointer === null) {

                    renderCurrentJob();
                }

                maintainFeed();
            },

            error => {

                console.error(
                    "Job subscription failed:",
                    error
                );

                failed = true;

                showPlaceholder("error");
            }
        );

        swipeSubscription = subscribeToPendingSwipes(

            user_id,

            pending => {

                if (pending.length) {

                    syncPendingSwipes();
                }
            },

            error => {

                console.error(
                    "Swipe subscription failed:",
                    error
                );
            }
        );
    }


    /* ========================================================
       PAGE FOCUS AND NETWORK RECOVERY
       ======================================================== */

    window.addEventListener("online", () => {

        if (!initialized) {

            initialize();

            return;
        }

        failed = false;

        syncPendingSwipes();

        maintainFeed();

        refreshStats();
    });


    async function resumePage() {

        if (!initialized || saving || busy) return;

        try {

            /*
             * Recheck authentication and saved filters.
             * Another browser tab may have changed them.
             */

            const data = await request("/apply/filters");

            if (data.user_id !== user_id) {

                window.location.reload();

                return;
            }

            if (
                filterKey(data.filters) !==
                filterKey(savedFilters)
            ) {

                window.location.reload();

                return;
            }

            syncPendingSwipes();

            maintainFeed();

            refreshStats();

        } catch (error) {

            console.error("Page resume error:", error);
        }
    }


    document.addEventListener("visibilitychange", () => {

        if (!document.hidden) {

            resumePage();
        }
    });


    window.addEventListener("pageshow", event => {

        if (event.persisted) {

            resumePage();
        }
    });


    /*
     * liveQuery detects database writes, not the passage of
     * time. This timer checks expiration while the page is open.
     */

    setInterval(() => {

        if (!document.hidden && initialized) {

            maintainFeed();
        }

    }, 60 * 1000);


    /*
     * Refresh application statistics as workers complete jobs.
     */

    setInterval(() => {

        if (!document.hidden && initialized) {

            refreshStats();
        }

    }, 30 * 1000);


    /* ========================================================
       INITIALIZE APPLY PAGE
       ======================================================== */

    let initializing = false;

    async function initialize() {

        if (initializing || initialized) return;

        initializing = true;

        showPlaceholder("loading");

        try {

            /*
             * Authenticate before accessing user-specific
             * IndexedDB records.
             */

            const data = await request("/apply/filters");

            if (!data.user_id) {

                throw new Error(
                    "Authenticated user ID is missing."
                );
            }

            user_id = data.user_id;

            savedFilters = cloneFilters(data.filters);

            draftFilters = cloneFilters(data.filters);

            filterOptions = data.options;

            const cachedFilters =
                await getCachedFilters(user_id);

            metadata = await getFeedMetadata(user_id);

            /*
             * Clear jobs if the saved server filters differ
             * from the locally cached filters.
             */

            const matchingCache = Boolean(
                cachedFilters &&
                Array.isArray(cachedFilters.apply_level) &&
                filterKey(cachedFilters) ===
                    filterKey(savedFilters) &&
                metadata?.filter_key ===
                    filterKey(savedFilters)
            );

            if (!matchingCache) {

                await applyDB.transaction(
                    "rw",
                    applyDB.jobs,
                    applyDB.filters,
                    applyDB.feed_metadata,
                    async () => {

                        await clearCachedJobs(user_id);

                        await storeFilters(
                            user_id,
                            savedFilters
                        );

                        await applyDB.feed_metadata.delete(
                            user_id
                        );
                    }
                );

                metadata = null;
            }

            jobs = await getCachedJobs(user_id);

            initialized = true;
            failed = false;

            renderAllFilters();

            subscribeToDatabase();

            renderCurrentJob();

            loadAccount();

            refreshStats();

            loadImageManifest();

            syncPendingSwipes();

            await maintainFeed();

        } catch (error) {

            console.error(
                "Apply initialization error:",
                error
            );

            initialized = false;
            failed = true;

            jobSubscription?.unsubscribe();

            swipeSubscription?.unsubscribe();

            showPlaceholder("error");

            setFilterStatus(
                "Unable to initialize ApplyJo.",
                true
            );

        } finally {

            initializing = false;

            updateFilterButtons();
        }
    }


    /* ========================================================
       START APPLYJO
       ======================================================== */

    initialize();

})();
