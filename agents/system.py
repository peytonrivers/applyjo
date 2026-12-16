import os
import time
import requests
import traceback

from dotenv import load_dotenv

load_dotenv()

from agents.lg import complete_application


# ── Configuration ───────────────────────────────────

API_URL = "https://api.applyjo.com"

WORKER_API_SECRET = os.getenv("WORKER_API_SECRET")
WORKER_ID = os.getenv("WORKER_ID", "worker_1")

POLL_INTERVAL = 5
REQUEST_TIMEOUT = 30

headers = {
    "Authorization": f"Bearer {WORKER_API_SECRET}"
}


# ── Retrieve Application ────────────────────────────

def get_application():

    response = requests.post(
        f"{API_URL}/worker/claim",
        headers=headers,
        json={
            "worker_id": WORKER_ID
        },
        timeout=REQUEST_TIMEOUT
    )

    if response.status_code == 204:
        return None

    response.raise_for_status()

    return response.json()


# ── Update Application Result ───────────────────────

def update_application(application, success, error=None):

    response = requests.post(
        f"{API_URL}/worker/result",
        headers=headers,
        json={
            "user_id": application["user_id"],
            "job_id": application["job_id"],
            "claim_token": application["claim_token"],
            "worker_id": WORKER_ID,
            "success": success,
            "error": error
        },
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    return response.json()


# ── Report Application Result ───────────────────────

def report_application_result(application, success, error):

    while True:

        try:

            result = update_application(
                application=application,
                success=success,
                error=error
            )

            print(f"Database update: {result}")

            return result

        except requests.HTTPError as e:

            status_code = e.response.status_code

            print(f"Result update HTTP error: {e}")

            if 400 <= status_code < 500 and status_code != 429:
                raise

            time.sleep(POLL_INTERVAL)

        except requests.RequestException as e:

            print(f"Result update connection error: {e}")

            time.sleep(POLL_INTERVAL)


# ── Main Worker System ──────────────────────────────

def system_process():

    print("==============================================")
    print("ApplyJo Application Worker Started")
    print(f"Worker ID: {WORKER_ID}")
    print("==============================================")

    while True:

        # Retrieve the next available application

        try:

            application = get_application()

        except requests.HTTPError as e:

            status_code = e.response.status_code

            print(f"Queue retrieval HTTP error: {e}")

            if 400 <= status_code < 500 and status_code != 429:
                raise

            time.sleep(POLL_INTERVAL)
            continue

        except requests.RequestException as e:

            print(f"Queue retrieval connection error: {e}")

            time.sleep(POLL_INTERVAL)
            continue

        # No applications currently available

        if application is None:

            print("No available applications. Waiting...")

            time.sleep(POLL_INTERVAL)
            continue

        # Retrieve application information

        user_id = application["user_id"]
        job_id = application["job_id"]
        url = application["url"]
        company_name = application["company_name"]
        company_position = application["company_position"]
        attempt_count = application["attempt_count"]

        print("==============================================")
        print(f"Worker: {WORKER_ID}")
        print(f"User ID: {user_id}")
        print(f"Job ID: {job_id}")
        print(f"Company: {company_name}")
        print(f"Position: {company_position}")
        print(f"URL: {url}")
        print(f"Attempt: {attempt_count}/3")
        print("==============================================")

        application_start_time = time.monotonic()

        # Execute application

        try:

            final_action = complete_application(
                user_id=user_id,
                url=url,
                company_name=company_name,
                company_position=company_position
            )

            if final_action == "complete":

                success = True
                error = None

            else:

                success = False
                error = f"Final action: {final_action}"

        except Exception as e:

            success = False
            error = f"{type(e).__name__}: {str(e)}"

            traceback.print_exc()

        application_duration = (
            time.monotonic() - application_start_time
        )

        print("==============================================")
        print(f"Application success: {success}")
        print(f"Application error: {error}")
        print(f"Application duration: {application_duration:.2f}s")
        print("==============================================")

        # Report result to FastAPI

        report_application_result(
            application=application,
            success=success,
            error=error
        )

        print("Application result successfully recorded.")
        print("Retrieving next application...")


# ── Launch Worker ───────────────────────────────────

if __name__ == "__main__":

    if not WORKER_API_SECRET:

        raise ValueError(
            "Missing WORKER_API_SECRET in environment variables"
        )

    system_process()