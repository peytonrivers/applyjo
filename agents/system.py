import os
import time
import requests
from dotenv import load_dotenv
from agents.lg import complete_application

load_dotenv()

API_URL = "https://api.applyjo.com"
WORKER_API_SECRET = os.getenv("WORKER_API_SECRET")
WORKER_ID = os.getenv("WORKER_ID")

POLL_INTERVAL = 5

headers = {
    "Authorization": f"Bearer {WORKER_API_SECRET}"
}


def get_application():

    response = requests.post(
        f"{API_URL}/worker/claim",
        headers=headers,
        json={
            "worker_id": WORKER_ID
        },
        timeout=30
    )

    if response.status_code == 204:
        return None

    response.raise_for_status()

    return response.json()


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
        timeout=30
    )

    response.raise_for_status()


def system_process():

    while True:

        try:
            application = get_application()

        except requests.RequestException as e:
            print(f"Queue retrieval error: {e}")
            time.sleep(POLL_INTERVAL)
            continue

        if application is None:
            time.sleep(POLL_INTERVAL)
            continue

        user_id = application["user_id"]
        url = application["url"]
        company_name = application["company_name"]
        company_position = application["company_position"]

        print("----------------------------------------------")
        print(f"Worker: {WORKER_ID}")
        print(f"Company: {company_name}")
        print(f"Position: {company_position}")
        print(f"Attempt: {application['attempt_count']}")
        print("----------------------------------------------")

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

        print(f"Application success: {success}")
        print(f"Application error: {error}")

        while True:

            try:

                update_application(
                    application,
                    success=success,
                    error=error
                )

                break

            except requests.RequestException as e:

                print(f"Result update error: {e}")
                time.sleep(POLL_INTERVAL)


if __name__ == "__main__":

    if not WORKER_API_SECRET:
        raise ValueError("Missing WORKER_API_SECRET")

    if not WORKER_ID:
        raise ValueError("Missing WORKER_ID")

    system_process()