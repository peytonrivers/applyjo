/* ============================================================
   INDEXEDDB CONFIGURATION
   ============================================================ */

const applyDB = new Dexie("ApplyJoDB");

applyDB.version(1).stores({
    jobs: "[user_id+job_id], user_id, received_at",
    filters: "user_id",
    feed_metadata: "user_id",
    pending_swipes: "[user_id+job_id], user_id, swiped_at"
});


/* ============================================================
   CACHE CONFIGURATION
   ============================================================ */

const APPLY_CACHE = Object.freeze({
    INITIAL_BATCH_SIZE: 20,
    REFILL_BATCH_SIZE: 20,
    REFILL_THRESHOLD: 5,
    VALIDATION_AGE: 4 * 60 * 60 * 1000,
    EXPIRATION_AGE: 24 * 60 * 60 * 1000
});

/* ============================================================
   JOB ATTRIBUTE NORMALIZATION
   ============================================================ */

function normalizeJobArray(value) {

    if (Array.isArray(value)) {

        return value;
    }

    if (typeof value === "string" && value.trim()) {

        return [value];
    }

    return [];
}

/* ============================================================
   JOB STORAGE
   ============================================================ */

async function storeJobs(user_id, jobs) {

    const received_at = new Date().toISOString();

    await applyDB.transaction(
        "rw",
        applyDB.jobs,
        applyDB.pending_swipes,
        async () => {

            const pending = await applyDB.pending_swipes
                .where("user_id")
                .equals(user_id)
                .toArray();

            const pendingIDs = new Set(
                pending.map(swipe => swipe.job_id)
            );

            const records = [];

            for (const job of jobs) {

                if (pendingIDs.has(job.job_id)) {
                    continue;
                }

                const existing = await applyDB.jobs.get([
                    user_id,
                    job.job_id
                ]);

                records.push({
                    job_id: job.job_id,
                    user_id,
                    state: normalizeJobArray(job.state),
                    industry: job.industry,
                    niches: normalizeJobArray(job.niches),
                    level: normalizeJobArray(job.level),
                    company_name: job.company_name,
                    company_position: job.company_position,
                    created_at: job.created_at,
                    received_at: existing
                        ? existing.received_at
                        : received_at
                });
            }

            await applyDB.jobs.bulkPut(records);
        }
    );
}


/* ============================================================
   RETRIEVE CACHED JOBS
   ============================================================ */

async function getCachedJobs(user_id) {

    const jobs = await applyDB.jobs
        .where("user_id")
        .equals(user_id)
        .toArray();

    return jobs.map(job => ({

        ...job,

        state: normalizeJobArray(job.state),
        niches: normalizeJobArray(job.niches),
        level: normalizeJobArray(job.level)

    })).sort((a, b) => {

        const dateComparison =
            b.created_at.localeCompare(a.created_at);

        if (dateComparison !== 0) {
            return dateComparison;
        }

        return b.job_id.localeCompare(a.job_id);
    });
}

/* ============================================================
   COUNT CACHED JOBS
   ============================================================ */

async function countCachedJobs(user_id) {

    return applyDB.jobs
        .where("user_id")
        .equals(user_id)
        .count();
}


/* ============================================================
   REMOVE CACHED JOB
   ============================================================ */

async function removeCachedJob(user_id, job_id) {

    await applyDB.jobs.delete([
        user_id,
        job_id
    ]);
}


/* ============================================================
   REMOVE MULTIPLE CACHED JOBS
   ============================================================ */

async function removeCachedJobs(user_id, job_ids) {

    await applyDB.jobs.bulkDelete(
        job_ids.map(job_id => [
            user_id,
            job_id
        ])
    );
}


/* ============================================================
   CLEAR CACHED JOBS
   ============================================================ */

async function clearCachedJobs(user_id) {

    await applyDB.jobs
        .where("user_id")
        .equals(user_id)
        .delete();
}


/* ============================================================
   REPLACE CACHED JOBS
   ============================================================ */

async function replaceCachedJobs(user_id, jobs) {

    await applyDB.transaction(
        "rw",
        applyDB.jobs,
        applyDB.pending_swipes,
        async () => {

            await clearCachedJobs(user_id);

            await storeJobs(user_id, jobs);
        }
    );
}


/* ============================================================
   FILTER STORAGE
   ============================================================ */

async function storeFilters(user_id, filters) {

    await applyDB.filters.put({
        user_id,
        apply_state: filters.apply_state,
        apply_industry: filters.apply_industry,
        apply_niche: filters.apply_niche,
        apply_level: filters.apply_level
    });
}


async function getCachedFilters(user_id) {

    return applyDB.filters.get(user_id);
}


/* ============================================================
   FEED METADATA
   ============================================================ */

async function storeFeedMetadata(user_id, metadata) {

    await applyDB.transaction(
        "rw",
        applyDB.feed_metadata,
        async () => {

            const existing =
                await applyDB.feed_metadata.get(user_id);

            await applyDB.feed_metadata.put({
                ...existing,
                ...metadata,
                user_id
            });
        }
    );
}


async function getFeedMetadata(user_id) {

    return applyDB.feed_metadata.get(user_id);
}


/* ============================================================
   JOB AGE
   ============================================================ */

function getJobAge(job) {

    return Date.now() -
        new Date(job.received_at).getTime();
}


/* ============================================================
   CACHE INSPECTION
   ============================================================ */

async function inspectCachedJobs(user_id) {

    const jobs = await getCachedJobs(user_id);

    const fresh = [];
    const needsValidation = [];
    const expired = [];

    for (const job of jobs) {

        const age = getJobAge(job);

        if (age >= APPLY_CACHE.EXPIRATION_AGE) {

            expired.push(job);

        } else if (age >= APPLY_CACHE.VALIDATION_AGE) {

            needsValidation.push(job);

        } else {

            fresh.push(job);
        }
    }

    return {
        count: jobs.length,
        fresh,
        needsValidation,
        expired
    };
}


/* ============================================================
   RECORD PENDING SWIPE
   ============================================================ */

async function recordPendingSwipe(
    user_id,
    job_id,
    direction
) {

    if (!["left", "right"].includes(direction)) {

        throw new Error("Invalid swipe direction.");
    }

    return applyDB.transaction(
        "rw",
        applyDB.jobs,
        applyDB.pending_swipes,
        async () => {

            const existing =
                await applyDB.pending_swipes.get([
                    user_id,
                    job_id
                ]);

            if (existing) {
                return existing;
            }

            const job = await applyDB.jobs.get([
                user_id,
                job_id
            ]);

            if (!job) {
                throw new Error("Job is not cached.");
            }

            const swipe = {
                user_id,
                job_id,
                direction,
                swiped_at: new Date().toISOString()
            };

            await applyDB.pending_swipes.add(swipe);

            await applyDB.jobs.delete([
                user_id,
                job_id
            ]);

            return swipe;
        }
    );
}


/* ============================================================
   RETRIEVE PENDING SWIPES
   ============================================================ */

async function getPendingSwipes(user_id) {

    const swipes = await applyDB.pending_swipes
        .where("user_id")
        .equals(user_id)
        .toArray();

    return swipes.sort((a, b) =>
        a.swiped_at.localeCompare(b.swiped_at)
    );
}


/* ============================================================
   CONFIRM PROCESSED SWIPE
   ============================================================ */

async function confirmPendingSwipe(user_id, job_id) {

    await applyDB.pending_swipes.delete([
        user_id,
        job_id
    ]);
}


/* ============================================================
   REACTIVE JOB SUBSCRIPTION
   ============================================================ */

function subscribeToJobs(user_id, onChange, onError) {

    return Dexie.liveQuery(async () => {

        return getCachedJobs(user_id);

    }).subscribe({

        next: jobs => {

            onChange(jobs);
        },

        error: error => {

            console.error(
                "IndexedDB subscription error:",
                error
            );

            if (onError) {
                onError(error);
            }
        }
    });
}


/* ============================================================
   REACTIVE PENDING SWIPE SUBSCRIPTION
   ============================================================ */

function subscribeToPendingSwipes(
    user_id,
    onChange,
    onError
) {

    return Dexie.liveQuery(async () => {

        return getPendingSwipes(user_id);

    }).subscribe({

        next: swipes => {

            onChange(swipes);
        },

        error: error => {

            console.error(
                "Pending swipe subscription error:",
                error
            );

            if (onError) {
                onError(error);
            }
        }
    });
}