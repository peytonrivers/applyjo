# trying to not use AI as much as humanly possivle
"""
    1. we are going to start the browser
    2. we are going to go to the page
    3. we are going to look through all the links and find the one with apply
    4. click the link
    5. we are going to wait for everything to load
    6. after everything loads we are going to look for apply manually link
    7. once we click the apply manually we are going to again wait for the new page to load
    8. after everything loads we are going to click the sign in button
    9. that will be the same exact page and now we are going to try to print the spam content
    10. we are going to fill out the email and password and the click sign in
"""

import asyncio
from playwright.async_api import async_playwright, Playwright
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
from playwright.sync_api import TimeoutError
import random
import math
import json
import time
import base64
from datetime import datetime
from agents.state import ApplicationState, MiddlePageDecision, ClickAction, MultipleQuestionItem, MultipleQuestionGrouping, MultipleQuestion, AllElementsItem, AllElementsGrouping, AllElements, CurrentPage, CookiesProcess, DecidePage, ApplyProcess, SignupProcess, FormsAction, PageAction, PageDecision, NewCookiesProcess, AITokens, QuestionProcess, AnswerItem, MarkdownProcess, ReviewMarkdownProcess, CompleteMarkdownProcess, ReviewClickAndViewProcess, FindIcon, ReviewQuestionProcess, SearchProcess, ReviewSearchProcess, CompleteSearchProcess, FindTimeProcess, TextTimeProcess, ReviewTimeProcess, CalendarTimeProcess, ReviewFindTimeProcess, ExtraStepsProcess, SetupSelectProcess, QuickSelectProcess, ReviewQuickProcess, QuickTimeProcess, DropdownProcess, QuickSearchProcess, QuickSearchOptions, CheckUsedEnter, FindResumeProcess, TextTimeProcess, WaitProcess, ReviewWorkdaySearchProcess, VerificationProcess, EmailVerificationProcess, CaptchaVerificationProcess, CloudflareVerificationProcess, ReviewWorkdaySearchProcess, QuickWorkableTimeProcess
import io
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
import numpy as np
import requests
import cv2
import math
import subprocess
import supervision as sv
from database.storage import supabase
from database.database import Session, Users, ApplicationEmail, get_db
from datetime import date, datetime, timezone
from bs4 import BeautifulSoup
from urllib.parse import urlparse

import pyautogui
pyautogui.FAILSAFE = False

from langchain_openai import ChatOpenAI

from langgraph.graph import StateGraph, START, END

graph = StateGraph(ApplicationState)
 

import time
import os
import psutil
from dotenv import load_dotenv
load_dotenv()

memory = psutil.virtual_memory()
openai_key = os.getenv("OPENAI_KEY")

MODEL_NAME = "gpt-5.4-nano"
MODEL_NAME2 = "gpt-6-luna"

llm = ChatOpenAI(model=MODEL_NAME, temperature=0.3, api_key=openai_key)
llm2 = ChatOpenAI(model=MODEL_NAME2, reasoning_effort="high", api_key=openai_key)
llm3 = ChatOpenAI(model=MODEL_NAME2, api_key=openai_key)

structured_llm = llm.with_structured_output(ClickAction, include_raw=True)
multiple_question_llm = llm.with_structured_output(MultipleQuestion, include_raw=True)
all_elements_llm = llm.with_structured_output(AllElements, include_raw=True)
new_cookies_process_llm = llm.with_structured_output(NewCookiesProcess, include_raw=True)
cookies_process_llm2 = llm2.with_structured_output(CookiesProcess, include_raw=True)
decide_page_llm = llm.with_structured_output(DecidePage, include_raw=True)
apply_process_llm = llm2.with_structured_output(ApplyProcess, include_raw=True)
signup_process_llm = llm.with_structured_output(SignupProcess, include_raw=True)
forms_action_llm = llm.with_structured_output(FormsAction, include_raw=True)
question_process_llm2 = llm2.with_structured_output(QuestionProcess, include_raw=True)
review_question_process_llm3 = llm3.with_structured_output(ReviewQuestionProcess, include_raw=True)
markdown_process_llm2 = llm2.with_structured_output(MarkdownProcess, include_raw=True)
review_markdown_process_llm2 = llm2.with_structured_output(ReviewMarkdownProcess, include_raw=True)
complete_markdown_process_llm2 = llm2.with_structured_output(CompleteMarkdownProcess, include_raw=True)
review_click_and_view_process_llm3 = llm3.with_structured_output(ReviewClickAndViewProcess, include_raw=True)
find_icon_process_llm3 = llm3.with_structured_output(FindIcon, include_raw=True)
search_process_llm2 = llm2.with_structured_output(SearchProcess, include_raw=True)
review_search_process_llm2 = llm2.with_structured_output(ReviewSearchProcess, include_raw=True)
complete_search_process_llm2 = llm2.with_structured_output(CompleteSearchProcess, include_raw=True)
find_time_process_llm2 = llm2.with_structured_output(FindTimeProcess, include_raw=True)
review_find_time_process_llm2 = llm2.with_structured_output(ReviewFindTimeProcess, include_raw=True)
text_time_process_llm2 = llm2.with_structured_output(TextTimeProcess, include_raw=True)
review_time_process_llm2 = llm2.with_structured_output(ReviewTimeProcess, include_raw=True)
calendar_time_process_llm2 = llm2.with_structured_output(CalendarTimeProcess, include_raw=True)
extra_steps_process_llm2 = llm2.with_structured_output(ExtraStepsProcess, include_raw=True)
setup_select_process_llm2 = llm2.with_structured_output(SetupSelectProcess, include_raw=True)
quick_select_process_llm2 = llm2.with_structured_output(QuickSelectProcess, include_raw=True)
quick_time_process_llm2 = llm2.with_structured_output(QuickTimeProcess, include_raw=True)
review_quick_process_llm2 = llm2.with_structured_output(ReviewQuickProcess, include_raw=True)
dropdown_process_llm2 = llm2.with_structured_output(DropdownProcess, include_raw=True)
quick_search_process_llm2 = llm2.with_structured_output(QuickSearchProcess, include_raw=True)
quick_search_options_llm2 = llm2.with_structured_output(QuickSearchOptions, include_raw=True)
check_used_enter_llm2 = llm2.with_structured_output(CheckUsedEnter, include_raw=True)
find_resume_process_llm2 = llm2.with_structured_output(FindResumeProcess, include_raw=True)
text_time_process_llm2 = llm2.with_structured_output(TextTimeProcess, include_raw=True)
wait_process_llm2 = llm2.with_structured_output(WaitProcess, include_raw=True)
review_workday_search_process_llm2 = llm2.with_structured_output(ReviewWorkdaySearchProcess, include_raw=True)
verification_process_llm2 = llm2.with_structured_output(VerificationProcess, include_raw=True)
email_verification_process_llm2 = llm2.with_structured_output(EmailVerificationProcess, include_raw=True)
captcha_verification_process_llm2 = llm2.with_structured_output(CaptchaVerificationProcess, include_raw=True)
cloudflare_verification_process_llm2 = llm2.with_structured_output(CloudflareVerificationProcess, include_raw=True)
quick_workable_time_process_llm2 = llm2.with_structured_output(QuickWorkableTimeProcess, include_raw=True)

url = "https://www.allstate.jobs/job/23890328/software-engineering-manager-java-/"
url = "https://www.allstate.jobs/job/23927829/software-engineer-all-levels-/"
url = "https://testing-kohl-psi.vercel.app/"
# url = "https://apply.deloitte.com/en_US/careers/InviteToApply?jobId=350244&source=LinkedIn"
# url = "https://job-boards.greenhouse.io/embed/job_app?token=8003605&for=coinbase&gh_src=wvu4737r1us&gh_jid=8003605"
url = "https://www.steelfab-inc.com/careers/software-developer-intern-charlotte-nc/?careers=Software%20Developer%20Intern%20Charlotte%20Nc&utm_source=ziprecruiter"
url = "https://jobs.intuit.com/job/-/-/27595/100620927520?cid=job_id_click_us_swe-fs-fy27_cn_text_job_int-tm&p_sid=DDYlORb&p_uid=ejALfQGNMq&ss=paid&utm_campaign=&utm_content=pj_board&utm_medium=jobad&utm_source=indeed+organic"
url = "https://talent.lowes.com/us/en/job/JR-02623542/Exploratory-Software-Engineering-Undergrad-Internship-Summer-2027?utm_source=617ZipRecruiterOrganic&cid=01a1f161-40bd-7568-9763-73aaeae1b8fd"
url = "https://www.vanguardjobs.com/job/23948133/college-to-corporate-it-internship-application-development-nc-charlotte-nc/?utm_medium=%22mcloud-jobads%22&utm_campaign=Technology&utm_content=College%20to%20Corporate%20IT%20Internship-Application%20Development%20(NC)&utm_term=182781&source=Corporate_Website"
url = "https://jobs.newellbrands.com/job/Huntersville-2027-Newell-Brands-Intern-Sales-AI-&-Analytics-Developer-Intern-Nort/1431281200/?utm_source=ZipRecruiter&utm_campaign=J2W_ZIP"
url = "https://paypal.eightfold.ai/careers/job/274922982814?source=JobBoardIndeed-Organic"
url = "https://jobs.lever.co/kobie/a6173028-d795-4841-b247-9fb0421b405e?source=remote.com&utm_source=chatgpt.com" #lever
url = "https://job-boards.greenhouse.io/axs/jobs/8566918002?gh_src=xlqafhy22us&utm_source=Indeed&utm_medium=organic&utm_campaign=Indeed" #greenhouse
# url = "https://jobs.ashbyhq.com/render/af5b6699-2e4a-47de-99f7-664baa738190/?utm_source=chatgpt.com" # ashby
url = "https://jobs.smartrecruiters.com/WesternDigital/744000138717897?utm_source=chatgpt.com"
url = "https://edel.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_2001/job/24670"
url = "https://testing-kohl-psi.vercel.app/"
url = "https://apply.appcast.io/jobs/59612638235/applyboard/apply?cs=t87&exch=7t&jg=7aqj&bid=q948nGl57dNhZO5Va2AQmA&sar_id=2bp4qmht&jpos=8&utm_source=chatgpt.com&utm_campaign=chatgpt_jobs&org=true&ccuid=77595988321&_abid=28&ua=4"
url = "https://job-boards.greenhouse.io/striveworks/jobs/8002825003?utm_source=chatgpt.com"
url = "https://visa.wd5.myworkdayjobs.com/en-US/Visa/job/Software-Engineer_REF089009W?utm_source=chatgpt.com"
url = "https://mdtkangaroo.wd108.myworkdayjobs.com/en-US/MiniMedCareers/job/Software-Engineer-II---Mobile-Apps_R-801743?utm_source=chatgpt.com"
url = "https://job-boards.greenhouse.io/reddit/jobs/8415553?utm_source=chatgpt.com"
url = "https://jobs.lever.co/ro/0051c5e2-3ce3-48db-a6ca-3f06322d06c5/apply?utm_source=chatgpt.com"
url = "https://jobs.ashbyhq.com/actcareers/40514b9d-01c4-4a7c-9ab4-5f465866536b?utm_source=chatgpt.com"
url = "https://jobs.smartrecruiters.com/WesternDigital/744000138717897?utm_source=chatgpt.com"
url = "https://jobs.jobvite.com/optimizely/job/o7Xaefwc?utm_source=chatgpt.com"
url = "https://careers-rambus.icims.com/jobs/23131/principal-product-engineer/job"
url = "https://careers.oracle.com/en/sites/jobsearch/jobs/preview/350451/?keyword=software&mode=location"
url = "https://jobs.sap.com/en/jobs/744000160967354/sap-ixp-intern-full-stack-software-engineer/"
url = "https://apply.deloitte.com/en_US/careers/JobDetail/Software-Engineer-Java/372155"
url = "https://www.amazon.jobs/en/jobs/10583973/software-development-engineer?utm_source=chatgpt.com"
url = "https://apply.careers.microsoft.com/careers?utm_source=chatgpt.com&start=0&pid=1970393556867835&sort_by=relevance&filter_profession=software+engineering"
url = "https://boeing.wd1.myworkdayjobs.com/en-US/EXTERNAL_CAREERS/job/Associate-Software-Engineer-Developer_JR2026527316-1?utm_source=chatgpt.com"
url = "https://motorolasolutions.wd5.myworkdayjobs.com/en-US/Careers/job/Chicago-IL/AI-Software-Engineer--Proposal-Tools-_R70918?utm_source=chatgpt.com"
url = "https://motorolasolutions.wd5.myworkdayjobs.com/en-US/Careers/job/Chicago%2C-IL/AI-Software-Engineer--Proposal-Tools-_R70918/apply/applyManually?utm_source=chatgpt.com"
url = "https://alkami.wd12.myworkdayjobs.com/Alkami/job/US-Remote/Sr-Software-Engineer--Activations--MANTL-_JR-000927?utm_source=chatgpt.com"
url = "https://jobs.lever.co/ro/0051c5e2-3ce3-48db-a6ca-3f06322d06c5/apply?utm_source=chatgpt.com"
url = "https://medtronic.wd1.myworkdayjobs.com/en-US/MedtronicCareers/job/Fridley-Minnesota-United-States-of-America/Software-Engineer_R83165-1/apply?utm_source=chatgpt.com"
url = "https://www.google.com/about/careers/applications/jobs/results/78213568838673094-software-engineer-manager-ii-diagnostics-infrastructure?utm_source=chatgpt.com&q=software"
url = "https://careers.epic.com/jobs/softwaredevelopment/?utm_source=chatgpt.com"
url = "https://searchcareers.caci.com/careers?utm_source=chatgpt.com&query=software&start=0&pid=1443152875554&sort_by=relevance"
url = "https://careers.garmin.com/jobs/20524?lang=en-us&utm_source=chatgpt.com"
url = "https://tylertechcareers.ttcportals.com/jobs/18531080-lead-software-engineer?utm_source=chatgpt.com"
url = "https://www.mathworks.com/company/jobs/opportunities/37773-senior-security-assurance-engineer?keywords=&location%5B%5D=US&posting_team_id%5B%5D=7"
url = "https://trimble.wd1.myworkdayjobs.com/TrimbleCareers/job/US---TN-Knoxville/Software-Engineering-Intern_R58120?utm_source=chatgpt.com"
url = "https://cvshealth.wd1.myworkdayjobs.com/en-US/CVS_Health_Careers/job/Innovation---Technology-Internship--Software-Engineering--Data---Intelligence-Summer-2027-Undergrad_R1081114?utm_source=chatgpt.com"

print(url.title)
model_ratios = [["gpt-5.4-nano", 0.20 / 1000000, 1.25 / 1000000, 0.02 / 1000000], ["gpt-5.6-luna", 0.20 / 1000000, 1.20 / 1000000, 0.02 / 1000000], ["gpt-6-luna", 0.10 / 1000000, 0.50 / 1000000, 0.01 / 1000000]]

def ai_token_tracker(new_tokens: dict, model_name: str, state: ApplicationState):
    token_check = False


    for i in range(len(model_ratios)):
        current_model = model_ratios[i]
        current_model_name = current_model[0]
        if model_name == current_model_name:
            input_cost = current_model[1]
            output_cost = current_model[2]
            cached_cost = current_model[3]
            token_check = True
            break
    token_usage = state["token_usage"]
    tracker = token_usage["tracker"] 
    tracker += 1
    print(f"New count: {tracker}")
    input_tokens = token_usage['input_tokens']
    cached_tokens = token_usage["cached_tokens"]
    output_tokens = token_usage["output_tokens"]
    total_cost = token_usage["total_cost"]
    new_input_tokens = new_tokens["input_tokens"]
    new_cached_tokens = new_tokens["input_token_details"]["cache_read"]
    new_cached_tokens_cost = new_cached_tokens * cached_cost
    print(f"new input token details: {new_tokens["input_token_details"]}")
    print(f"new cached tokens: {new_cached_tokens}")
    after_new_input_tokens = new_input_tokens - new_cached_tokens
    new_input_token_cost = after_new_input_tokens * input_cost
    print(new_input_tokens)
    new_output_tokens = new_tokens["output_tokens"]
    print(f"new output tokens: {new_output_tokens}")
    new_output_tokens_cost = new_output_tokens * output_cost
    new_total_cost = new_cached_tokens_cost + new_input_token_cost + new_output_tokens_cost
    print(f"Current iteration cost: ${new_total_cost}")
    input_tokens += after_new_input_tokens
    print(f"Total input tokens: {input_tokens}")
    cached_tokens += new_cached_tokens
    print(f"Total cached tokens: {cached_tokens}")
    output_tokens += new_output_tokens
    print(f"Total output tokens: {output_tokens}")
    total = total_cost + new_total_cost
    state["token_usage"] = {
        "tracker": tracker,
         "input_tokens": input_tokens,
         "cached_tokens": cached_tokens,
         "output_tokens": output_tokens,
         "total_cost": total
    }
    print(f"Total ${total}")
    return state

def refresh_application_emails_process(state: ApplicationState):
    print("Checking for user emails")

    user_id = state["user_id"]
    application_start_time = state["application_start_time"]

    db_generator = get_db()
    db = next(db_generator)

    try:
        results = (
            db.query(
                ApplicationEmail.sender,
                ApplicationEmail.subject,
                ApplicationEmail.body_text,
                ApplicationEmail.links,
                ApplicationEmail.attachments
            )
            .filter(
                ApplicationEmail.user_id == user_id,
                ApplicationEmail.received_at >= application_start_time
            )
            .order_by(
                ApplicationEmail.received_at.desc(),
                ApplicationEmail.email_id.desc()
            )
            .all()
        )

        user_emails = [
            {
                "sender": email.sender,
                "subject": email.subject or "",
                "body_text": email.body_text or "",
                "links": email.links or [],
                "attachments": email.attachments or []
            }
            for email in results
        ]

        state["user_profile"]["user_emails"] = user_emails

        print(f"Total user emails: {len(user_emails)}")

    except Exception as e:
        print(f"Error retrieving user emails: {e}")

    finally:
        db_generator.close()

    return state

def details_process(details: dict):
    print(f"details: {details}")
    new_tokens = details.usage_metadata
    response_metadata = details.response_metadata
    total_model_name = response_metadata["model_name"]
    print(f"total model: {total_model_name}")
    model_name = ""
    dash_count = 0
    for i in range(len(total_model_name)):
        letter = total_model_name[i]
        if letter == "-":
            dash_count += 1
        if dash_count == 3:
            break
        model_name += letter
    return new_tokens, model_name                

def empty_pixel_process(state: ApplicationState):
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)

    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    image = Image.open(io.BytesIO(decoded_bytes)).convert("RGB")

    if image.height > 500:
        image = image.crop((0, 0, image.width, 500))

    full_page_width, full_page_height = image.size

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded_bytes = base64.b64encode(buffer.getvalue()).decode("utf-8")

    do_not_use, boxes_details, fullpage_width, do_not_use_height = omniparser_process(
        encoded_bytes=encoded_bytes,
        state=state
    )

    width = full_page_width
    height = full_page_height

    # Start with all pixels available
    available_pixels = np.ones((height, width), dtype=np.uint8)

    # First remove every banned pixel inside bounding boxes
    for box_detail in boxes_details:
        box = box_detail["bbox"]

        x1 = max(0, round(box[0] * width) - 2)
        y1 = max(0, round(box[1] * height) - 10)
        x2 = min(width, round(box[2] * width) + 2)
        y2 = min(height, round(box[3] * height) + 10)

        available_pixels[y1:y2, x1:x2] = 0

    # No safe pixels remain
    if not np.any(available_pixels):
        return None, None

    # Find distance from each available pixel to nearest banned pixel
    distances = cv2.distanceTransform(
        available_pixels,
        cv2.DIST_L2,
        cv2.DIST_MASK_PRECISE
    )

    # Only consider pixels that were not banned
    distances[available_pixels == 0] = -1

    # Find safest remaining pixel
    page_y, page_x = np.unravel_index(
        np.argmax(distances),
        distances.shape
    )

    page_x = int(page_x)
    page_y = int(page_y)

    print(f"Safest pixel: ({page_x}, {page_y})")
    print(f"Distance from nearest banned pixel: {distances[page_y, page_x]:.2f}")

    return page_x, page_y
    

def coordinates_process(coordinates: list, full_page_width, full_page_height):
    x1 = coordinates[0]
    y1 = coordinates[1]
    x2 = coordinates[2]
    y2 = coordinates[3]
    middle_x = (x1 + x2) / 2
    middle_y = (y1 + y2) / 2
    page_x = (middle_x * full_page_width)
    page_y = (middle_y * full_page_height)
    return page_x, page_y

def cropped_coordinates_process(full_page_height1: int, full_page_height2: int, min_cut_off_height: int, desired_bbox: list[float]):
    if min_cut_off_height is None:
        return desired_bbox
    
    x1, y1, x2, y2 = desired_bbox

    y1_pixel = (y1 * full_page_height2) + min_cut_off_height
    y2_pixel = (y2 * full_page_height2) + min_cut_off_height

    new_bbox = [x1, y1_pixel / full_page_height1, x2, y2_pixel / full_page_height1]

    print(f"Original cropped bbox: {desired_bbox}")
    print(f"Converted bbox: {new_bbox}")
    print(f"Old height: {full_page_height1}")
    print(f"New height: {full_page_height2}")
    print(f"Top crop offset: {min_cut_off_height}")

    return new_bbox

def page_width_and_height_process(state: ApplicationState):
    page = state["current_page"]["page"]
    for i in range(500, 1401, 100):
        page.set_viewport_size({"width": i, "height": 500})
        real_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
        real_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
        if real_height <= 4000 and real_width <= 1400:
            page.set_viewport_size({"width": real_width, "height": real_height})
            print(f"image width: {real_width}")
            print(f"image height: {real_height}")
            return real_width, real_height
    real_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight )}""")
    real_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
    print(f"image width: {real_width}")
    print(f"image height: {real_height}")
    page.set_viewport_size({"width": real_width, "height": real_height})
    return real_width, real_height

def get_active_element(state: ApplicationState, return_element=False):
    page = state["current_page"]["page"]

    # Method 1: Playwright focus locator
    try:
        focused = page.locator(":focus")

        if focused.count() == 1:
            if return_element:
                return focused

            playwright_element = focused.evaluate(
                "(el) => el.outerHTML"
            )

            if playwright_element is not None:
                return playwright_element

    except Exception as e:
        print(f"Playwright focus error: {e}")

    # Method 2: JavaScript document.activeElement
    try:
        javascript_element = page.evaluate_handle("""
            () => {
                let element = document.activeElement;

                while (element && element.shadowRoot &&
                       element.shadowRoot.activeElement) {
                    element = element.shadowRoot.activeElement;
                }

                return element;
            }
        """).as_element()

        if javascript_element is not None:
            if return_element:
                return javascript_element

            return javascript_element.evaluate(
                "(el) => el.outerHTML"
            )

    except Exception as e:
        print(f"JavaScript focus error: {e}")

    return None

def find_active_element(
    page,
    target_id: str = None,
    target_placeholder: str = None,
    target_tag: str = None
):

    # Universal element validation
    def matches_element(element):

        if element is None:
            return False

        details = element.evaluate("""
            element => ({
                id: element.getAttribute("id") || "",
                placeholder: element.getAttribute("placeholder") || "",
                tag: element.tagName.toLowerCase()
            })
        """)
        print(f"details of element: {details}")

        id_match = (
            target_id is not None and
            details["id"] == target_id
        )

        placeholder_match = (
            target_placeholder is not None and
            target_placeholder.lower() in details["placeholder"].lower()
        )

        tag_match = (
            target_tag is None or
            details["tag"] == target_tag.lower()
        )

        return tag_match and (id_match or placeholder_match)

    # --------------------------------------------
    # Path 1: Standard Playwright focus
    # --------------------------------------------
    print("Find active element: Path 1 - Playwright focus")

    try:
        locator = page.locator(":focus")

        for index in range(locator.count()):

            focused = locator.nth(index).element_handle(
                timeout=1000
            )

            if focused is None:
                continue

            try:
                if matches_element(focused):
                    print("Active element found through Path 1")
                    return True, focused

            except Exception as e:
                print(f"Path 1 validation error: {e}")

            focused.dispose()

    except Exception as e:
        print(f"Path 1 focus error: {e}")

    # --------------------------------------------
    # Path 2: Direct JavaScript activeElement
    # --------------------------------------------
    print("Find active element: Path 2 - JavaScript activeElement")

    try:
        handle = page.evaluate_handle("""
            () => document.activeElement
        """)

        focused = handle.as_element()

        try:
            if matches_element(focused):
                print("Active element found through Path 2")
                return True, focused

        except Exception as e:
            print(f"Path 2 validation error: {e}")

        handle.dispose()

    except Exception as e:
        print(f"Path 2 activeElement error: {e}")

    # --------------------------------------------
    # Path 3: All frames and nested Shadow DOM
    # --------------------------------------------
    print("Find active element: Path 3 - Frames and Shadow DOM")

    for frame in page.frames:
        try:
            handle = frame.evaluate_handle("""
                ({
                    target_id,
                    target_placeholder,
                    target_tag,
                    require_focus
                }) => {

                    if (require_focus && !document.hasFocus()) {
                        return null;
                    }

                    let focused = document.activeElement;

                    while (focused) {

                        const id =
                            focused.getAttribute("id") || "";

                        const placeholder =
                            focused.getAttribute("placeholder") || "";

                        const tag =
                            focused.tagName.toLowerCase();

                        const idMatch =
                            target_id !== null &&
                            id === target_id;

                        const placeholderMatch =
                            target_placeholder !== null &&
                            placeholder.toLowerCase().includes(
                                target_placeholder.toLowerCase()
                            );

                        const tagMatch =
                            target_tag === null ||
                            tag === target_tag.toLowerCase();

                        if (
                            tagMatch &&
                            (idMatch || placeholderMatch)
                        ) {
                            return focused;
                        }

                        focused =
                            focused.shadowRoot?.activeElement || null;
                    }

                    return null;
                }
            """, {
                "target_id": target_id,
                "target_placeholder": target_placeholder,
                "target_tag": target_tag,
                "require_focus": frame != page.main_frame
            })

            focused = handle.as_element()

            if focused is not None:
                print("Active element found through Path 3")
                print(f"Frame URL: {frame.url}")
                return True, focused

            handle.dispose()

        except Exception as e:
            print(f"Path 3 frame error: {e}")

    # All detection paths failed
    print("All active element detection paths failed")

    return False, None

def page_loaded(state: ApplicationState):
    page = state["current_page"]["page"]
    for i in range(7):
        time.sleep(3)
        body_text = page.locator("body").inner_text()
        if len(body_text) >= 5:
            return True
    return False

import base64
import io
import time
import uuid

import numpy as np
import pyautogui

from PIL import Image
from playwright.sync_api import Error as PlaywrightError


def reliable_screenshot(page):

    last_error = None

    # ==========================================================
    # PATH 1: NORMAL PLAYWRIGHT SCREENSHOT
    # ==========================================================

    for attempt in range(3):
        try:
            return page.screenshot()

        except PlaywrightError as e:
            last_error = e

            print(f"Screenshot attempt {attempt + 1}/3 failed")
            print(f"Screenshot error: {e}")

            if page.is_closed():
                raise

            if attempt < 2:
                time.sleep(1)

    # ==========================================================
    # BACKUP PREPARATION
    # Only runs after 3 consecutive screenshot failures
    # ==========================================================

    print("Normal screenshot process failed 3 consecutive times")

    def get_geometry():
        return page.evaluate("""() => ({
            x: window.scrollX,
            y: window.scrollY,
            width: window.innerWidth,
            height: window.innerHeight,
            dpr: window.devicePixelRatio,
            screenX: window.screenX,
            screenY: window.screenY,
            outerWidth: window.outerWidth,
            outerHeight: window.outerHeight,
            zoom: window.visualViewport?.scale ?? 1,
            url: window.location.href
        })""")

    geometry = get_geometry()

    expected_width = round(
        geometry["width"] * geometry["dpr"]
    )

    expected_height = round(
        geometry["height"] * geometry["dpr"]
    )

    expected_size = (expected_width, expected_height)

    def validate_screenshot(screenshot):

        image = Image.open(io.BytesIO(screenshot))
        image.load()

        if image.size != expected_size:
            raise ValueError(
                f"Incorrect screenshot dimensions: "
                f"{image.size}, expected {expected_size}"
            )

        if get_geometry() != geometry:
            raise ValueError(
                "Browser geometry changed during screenshot capture"
            )

        return screenshot

    def image_to_bytes(image):
        buffer = io.BytesIO()
        image.convert("RGB").save(buffer, format="PNG")
        return buffer.getvalue()

    # ==========================================================
    # PATH 2: CHROME DEVTOOLS PROTOCOL
    # ==========================================================

    print("Going through CDP screenshot fallback")

    client = None

    try:
        client = page.context.new_cdp_session(page)

        result = client.send(
            "Page.captureScreenshot",
            {
                "format": "png",
                "fromSurface": True,
                "captureBeyondViewport": False
            }
        )

        screenshot = base64.b64decode(result["data"])

        screenshot = validate_screenshot(screenshot)

        print("CDP screenshot successful")

        return screenshot

    except Exception as e:
        last_error = e
        print(f"CDP screenshot failed: {e}")

    finally:
        if client is not None:
            try:
                client.detach()
            except PlaywrightError:
                pass

    # ==========================================================
    # PATH 3: FULL-PAGE SCREENSHOT CROPPED TO VIEWPORT
    # ==========================================================

    print("Going through full-page screenshot fallback")

    try:

        if geometry["zoom"] != 1:
            raise ValueError("Unexpected viewport zoom")

        # Fixed and sticky elements may appear in different
        # positions when capturing full-page screenshots.

        has_fixed_elements = page.evaluate("""() =>
            Array.from(document.querySelectorAll("*")).some(el => {
                const position = getComputedStyle(el).position;

                return (
                    (position === "fixed" || position === "sticky")
                    && el.getClientRects().length > 0
                );
            })
        """)

        if has_fixed_elements:
            raise ValueError(
                "Fixed or sticky elements could affect coordinates"
            )

        screenshot = page.screenshot(full_page=True)

        image = Image.open(io.BytesIO(screenshot))

        dpr = geometry["dpr"]

        left = round(geometry["x"] * dpr)
        top = round(geometry["y"] * dpr)

        right = left + expected_width
        bottom = top + expected_height

        if (
            left < 0
            or top < 0
            or right > image.width
            or bottom > image.height
        ):
            raise ValueError("Invalid viewport crop dimensions")

        image = image.crop((left, top, right, bottom))

        screenshot = image_to_bytes(image)

        screenshot = validate_screenshot(screenshot)

        print("Full-page screenshot fallback successful")

        return screenshot

    except Exception as e:
        last_error = e
        print(f"Full-page screenshot fallback failed: {e}")

    # ==========================================================
    # PATH 4: PYAUTOGUI SCREENSHOT
    # ==========================================================

    print("Going through PyAutoGUI screenshot fallback")

    marker_id = f"applyjo-screenshot-{uuid.uuid4().hex}"

    try:

        if geometry["zoom"] != 1:
            raise ValueError("Unexpected viewport zoom")

        page.bring_to_front()

        # Temporarily create four colored markers inside the
        # viewport so we can locate its exact screen boundaries.

        markers = page.evaluate("""(markerId) => {

            const width = window.innerWidth;
            const height = window.innerHeight;

            const colors = [
                [241, 19, 173],
                [17, 237, 139],
                [29, 83, 243],
                [247, 181, 23]
            ];

            const positions = [
                [24, 24],
                [width - 40, 24],
                [24, height - 40],
                [width - 40, height - 40]
            ];

            const container = document.createElement("div");

            container.id = markerId;

            container.style.cssText = `
                all: initial;
                position: fixed;
                top: 0;
                left: 0;
                width: 0;
                height: 0;
                z-index: 2147483647;
                pointer-events: none;
            `;

            document.documentElement.appendChild(container);

            return positions.map(([x, y], index) => {

                const marker = document.createElement("div");

                marker.style.cssText = `
                    all: initial;
                    position: absolute;
                    left: ${x}px;
                    top: ${y}px;
                    width: 16px;
                    height: 16px;
                    background-color: rgb(${colors[index].join(",")});
                    pointer-events: none;
                `;

                container.appendChild(marker);

                const rect = marker.getBoundingClientRect();

                return {
                    color: colors[index],
                    x: rect.left + rect.width / 2,
                    y: rect.top + rect.height / 2
                };
            });

        }""", marker_id)

        try:

            page.wait_for_timeout(250)

            calibration_image = pyautogui.screenshot().convert("RGB")

            pixels = np.asarray(
                calibration_image,
                dtype=np.int16
            )

            screen_points = []
            browser_points = []

            for marker in markers:

                color = np.array(
                    marker["color"],
                    dtype=np.int16
                )

                mask = np.all(
                    np.abs(pixels - color) <= 12,
                    axis=2
                )

                ys, xs = np.where(mask)

                if len(xs) == 0:
                    raise ValueError(
                        "Unable to locate browser calibration marker"
                    )

                marker_width = xs.max() - xs.min() + 1
                marker_height = ys.max() - ys.min() + 1

                coverage = len(xs) / (
                    marker_width * marker_height
                )

                if coverage < 0.80:
                    raise ValueError(
                        "Ambiguous browser calibration marker"
                    )

                screen_points.append([
                    (xs.min() + xs.max() + 1) / 2,
                    (ys.min() + ys.max() + 1) / 2
                ])

                browser_points.append([
                    marker["x"],
                    marker["y"]
                ])

            screen_points = np.array(screen_points)
            browser_points = np.array(browser_points)

            # Determine the relationship between browser CSS
            # coordinates and physical screen pixels.

            scale_x, offset_x = np.linalg.lstsq(
                np.column_stack([
                    browser_points[:, 0],
                    np.ones(4)
                ]),
                screen_points[:, 0],
                rcond=None
            )[0]

            scale_y, offset_y = np.linalg.lstsq(
                np.column_stack([
                    browser_points[:, 1],
                    np.ones(4)
                ]),
                screen_points[:, 1],
                rcond=None
            )[0]

            if scale_x <= 0 or scale_y <= 0:
                raise ValueError("Invalid screen scaling")

            if abs(scale_x - scale_y) > 0.03 * max(
                scale_x, scale_y
            ):
                raise ValueError("Inconsistent screen scaling")

            predicted_points = (
                browser_points * [scale_x, scale_y]
                + [offset_x, offset_y]
            )

            if np.max(
                np.abs(predicted_points - screen_points)
            ) > 2:
                raise ValueError(
                    "Browser coordinate calibration failed"
                )

            left = round(offset_x)
            top = round(offset_y)

            right = round(
                offset_x + geometry["width"] * scale_x
            )

            bottom = round(
                offset_y + geometry["height"] * scale_y
            )

        finally:

            # Always remove the temporary calibration markers.

            page.evaluate("""(markerId) => {
                document.getElementById(markerId)?.remove();
            }""", marker_id)

        page.wait_for_timeout(250)

        if not page.evaluate("() => document.hasFocus()"):
            raise ValueError("Browser is not focused")

        # Capture the actual page without the markers.

        image = pyautogui.screenshot().convert("RGB")

        if image.size != calibration_image.size:
            raise ValueError("Screen dimensions changed")

        if (
            left < 0
            or top < 0
            or right > image.width
            or bottom > image.height
        ):
            raise ValueError("Browser viewport is outside the screen")

        image = image.crop((left, top, right, bottom))

        # Normalize to the dimensions Playwright would return.

        if image.size != expected_size:
            image = image.resize(
                expected_size,
                Image.Resampling.LANCZOS
            )

        screenshot = image_to_bytes(image)

        screenshot = validate_screenshot(screenshot)

        print("PyAutoGUI screenshot successful")

        return screenshot

    except Exception as e:
        last_error = e
        print(f"PyAutoGUI screenshot failed: {e}")

    finally:

        # Additional cleanup in case calibration failed early.

        try:
            page.evaluate("""(markerId) => {
                document.getElementById(markerId)?.remove();
            }""", marker_id)

        except PlaywrightError:
            pass

    # ==========================================================
    # ALL SCREENSHOT METHODS FAILED
    # ==========================================================

    print("CRITICAL: All screenshot methods failed")

    raise RuntimeError(
        "Unable to capture a reliable browser screenshot"
    ) from last_error

def screenshot_process(state: ApplicationState, viewport=False):

    page = state["current_page"]["page"]

    print(page)

    page.wait_for_load_state("load")

    page_loaded(state=state)

    print(f"viewport: {viewport}")
    print("----------------------------------------------")

    if viewport:

        print("going through viewport------------------------------------------------------------------------------------------")

        full_page_width, full_page_height = page_width_and_height_process(
            state=state
        )

    else:

        full_page_width = page.evaluate("""() => {
            return Math.max(
                document.body.scrollWidth,
                document.documentElement.scrollWidth,
                document.body.offsetWidth,
                document.documentElement.offsetWidth,
                document.body.clientWidth,
                document.documentElement.clientWidth
            );
        }""")

        full_page_height = page.evaluate("""() => {
            return Math.max(
                document.body.scrollHeight,
                document.documentElement.scrollHeight,
                document.body.offsetHeight,
                document.documentElement.offsetHeight,
                document.body.clientHeight,
                document.documentElement.clientHeight
            );
        }""")

    print(f"full page width: {full_page_width}")
    print(f"full page height: {full_page_height}")

    screenshot = reliable_screenshot(page)

    encoded_bytes = base64.b64encode(screenshot).decode("utf-8")

    decoded_bytes = base64.b64decode(
        encoded_bytes.encode("utf-8")
    )

    image = Image.open(
        io.BytesIO(decoded_bytes)
    ).convert("RGB")

    print(f"Total AI calls: {state['total_ai_calls']}")
    print(f"Total OmniParser calls: {state['total_omniparser_calls']}")

    return encoded_bytes, full_page_width, full_page_height
"""
def omniparser_process(state: ApplicationState, encoded_bytes=None, full_page_width=None, full_page_height=None):
    page = state["current_page"]["page"]
    if not encoded_bytes:"""
        # full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
"""encoded_bytes, full_page_width, full_page_height = screenshot_process(state)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    image_width, image_height = image.size
    print(f"image pixel height: {image_height}")
    data = {"image_input": encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
    response = requests.post("http://127.0.0.1:8000/image_process", json=data)
    state["total_omniparser_calls"] += 1
    print(f"total omniparser calls: {state['total_omniparser_calls']}")
    response_data = response.json()
    encoded_bytes = response_data["encoded_bytes"]
    boxes_details = response_data["boxes_details"]"""
    # full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
    # return encoded_bytes, boxes_details, full_page_width, full_page_height


class BoxAnnotator:
    def __init__(self, text_scale=0.8, text_padding=5, text_thickness=2, thickness=1, avoid_overlap=True):
        self.text_scale = text_scale
        self.text_padding = text_padding
        self.text_thickness = text_thickness
        self.thickness = thickness
        self.avoid_overlap = avoid_overlap

    def annotate(self, scene: np.ndarray, detections, labels=None, image_size=None):
        annotated_frame = scene.copy()
        height, width = annotated_frame.shape[:2]

        if image_size is not None:
            width, height = image_size

        boxes = detections.xyxy.astype(int)

        if labels is None:
            labels = [str(i) for i in range(len(boxes))]

        color = (65, 65, 255)  # Red in OpenCV BGR format
        font = cv2.FONT_HERSHEY_SIMPLEX

        for i, (x1, y1, x2, y2) in enumerate(boxes):
            x1 = max(0, min(int(x1), width - 1))
            y1 = max(0, min(int(y1), height - 1))
            x2 = max(0, min(int(x2), width - 1))
            y2 = max(0, min(int(y2), height - 1))

            if x2 <= x1 or y2 <= y1:
                continue

            # Draw thin red bounding box.
            cv2.rectangle(
                annotated_frame,
                (x1, y1),
                (x2, y2),
                color,
                self.thickness
            )

            label = str(labels[i])

            # Use small labels like the original OmniParser.
            font_scale = 0.3
            font_thickness = 1

            (text_width, text_height), baseline = cv2.getTextSize(
                label,
                font,
                font_scale,
                font_thickness
            )

            padding = 2
            label_width = text_width + padding * 2
            label_height = text_height + padding * 2

            # Default: top-left, just above the box.
            label_x = x1
            label_y = y1 - label_height

            # If too close to the top, put label inside.
            if label_y < 0:
                label_y = y1

            # Keep label inside the image horizontally.
            if label_x + label_width > width:
                label_x = max(0, width - label_width)

            # Try alternative positions if the label
            # overlaps another detection.
            if self.avoid_overlap:
                positions = [
                    (label_x, label_y),
                    (x1, y1),
                    (x2, y1),
                    (x1, y2)
                ]

                for candidate_x, candidate_y in positions:
                    candidate_x = int(candidate_x)
                    candidate_y = int(candidate_y)

                    lx1 = candidate_x
                    ly1 = candidate_y
                    lx2 = lx1 + label_width
                    ly2 = ly1 + label_height

                    if lx1 < 0 or ly1 < 0 or lx2 > width or ly2 > height:
                        continue

                    overlaps = False

                    for j, (bx1, by1, bx2, by2) in enumerate(boxes):
                        if j == i:
                            continue

                        intersection_width = max(
                            0,
                            min(lx2, bx2) - max(lx1, bx1)
                        )

                        intersection_height = max(
                            0,
                            min(ly2, by2) - max(ly1, by1)
                        )

                        intersection_area = intersection_width * intersection_height
                        label_area = label_width * label_height

                        if label_area > 0 and intersection_area / label_area > 0.3:
                            overlaps = True
                            break

                    if not overlaps:
                        label_x = candidate_x
                        label_y = candidate_y
                        break

            # Draw red label background.
            cv2.rectangle(
                annotated_frame,
                (label_x, label_y),
                (label_x + label_width, label_y + label_height),
                color,
                cv2.FILLED
            )

            # Draw white number.
            cv2.putText(
                annotated_frame,
                label,
                (label_x + padding, label_y + padding + text_height),
                font,
                font_scale,
                (255, 255, 255),
                font_thickness,
                cv2.LINE_AA
            )

        return annotated_frame




def omniparser_process(state: ApplicationState, viewport=False, encoded_bytes=None, full_page_width=None, full_page_height=None):
    page = state["current_page"]["page"]

    if not encoded_bytes:
        encoded_bytes, full_page_width, full_page_height = screenshot_process(
            state,
            viewport=viewport
        )

    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    image = Image.open(io.BytesIO(decoded_bytes)).convert("RGB")

    image_width, image_height = image.size
    if image_height <= 1000:
        encoded_bytes, boxes_details = expand_image(encoded_bytes=encoded_bytes, state=state)
        if full_page_width is None or full_page_height is None:
            full_page_width = image_width
            full_page_height = image_height
        return encoded_bytes, boxes_details, full_page_width, full_page_height

    max_height = 3000
    all_boxes_details = []

    # STEP 1: Calculate chunk boundaries.
    chunks = []

    if image_height <= max_height:
        chunks.append((0, image_height))

    else:
        start_y = 0

        # Continue splitting into 3000px chunks until
        # the remaining height is 6000px or less.
        while image_height - start_y > max_height * 2:
            end_y = start_y + max_height
            chunks.append((start_y, end_y))
            start_y = end_y

        # Split the final remaining height into two equal chunks.
        remaining_height = image_height - start_y
        middle_y = start_y + remaining_height // 2

        chunks.append((start_y, middle_y))
        chunks.append((middle_y, image_height))

    # STEP 2: Process each chunk through OmniParser.
    for l, (start_y, end_y) in enumerate(chunks):

        cropped_image = image.crop(
            (0, start_y, image_width, end_y)
        )

        cropped_width, cropped_height = cropped_image.size

        buffer = io.BytesIO()
        cropped_image.save(buffer, format="PNG")

        cropped_encoded_bytes = base64.b64encode(
            buffer.getvalue()
        ).decode("utf-8")

        data = {
            "image_input": cropped_encoded_bytes,
            "box_threshold": 0.05,
            "iou_threshold": 0.10,
            "use_paddleocr": False,
            "imgsz": 640
        }

        response = requests.post(
            "http://127.0.0.1:8000/image_process",
            json=data,
            timeout=180
        )

        state["total_omniparser_calls"] += 1
        print(
            f"total omniparser calls: "
            f"{state['total_omniparser_calls']}"
        )

        response.raise_for_status()

        response_data = response.json()
        if len(response_data) > 0:
            chunk_boxes_details = response_data["boxes_details"]
        else:
            chunk_boxes_details = []

        # STEP 3: Convert chunk coordinates to full-image coordinates.
        for box in chunk_boxes_details:
            box = box.copy()

            x1, y1, x2, y2 = box["bbox"]

            box["bbox"] = [
                (x1 * cropped_width) / image_width,
                (y1 * cropped_height + start_y) / image_height,
                (x2 * cropped_width) / image_width,
                (y2 * cropped_height + start_y) / image_height
            ]

            # Remove any old ID field.
            box.pop("id", None)

            all_boxes_details.append(box)

    # STEP 4: Sort all elements globally by Y, then X.
    all_boxes_details.sort(
        key=lambda box: (
            box["bbox"][1],
            box["bbox"][0]
        )
    )

    # STEP 5: Renumber the actual icon field sequentially.
    for index, box in enumerate(all_boxes_details):
        box["icon"] = index

    # STEP 6: Verify that icons are sequential and unique.
    icons = [box["icon"] for box in all_boxes_details]

    assert icons == list(range(len(all_boxes_details))), (
        "OmniParser icon numbering is not sequential."
    )

    # STEP 7: Prepare bounding boxes and labels.
    # The labels use the NEW icon values.
    xyxy = []
    labels = []

    for box in all_boxes_details:
        x1, y1, x2, y2 = box["bbox"]

        xyxy.append([
            x1 * image_width,
            y1 * image_height,
            x2 * image_width,
            y2 * image_height
        ])

        labels.append(str(box["icon"]))

    # STEP 8: Draw bounding boxes after sorting and renumbering.
    annotated_frame = np.asarray(image).copy()

    if xyxy:
        detections = sv.Detections(
            xyxy=np.asarray(xyxy, dtype=np.float32)
        )

        box_annotator = BoxAnnotator(
            text_scale=0.2,
            text_padding=2,
            text_thickness=2,
            thickness=1,
            avoid_overlap=True
        )

        annotated_frame = box_annotator.annotate(
            scene=annotated_frame,
            detections=detections,
            labels=labels,
            image_size=(image_width, image_height)
        )

    # STEP 9: Encode the annotated screenshot.
    annotated_image = Image.fromarray(annotated_frame)

    output_buffer = io.BytesIO()
    annotated_image.save(output_buffer, format="PNG")

    annotated_encoded_bytes = base64.b64encode(
        output_buffer.getvalue()
    ).decode("utf-8")

    # STEP 10: Return full-image dimensions.
    full_page_width = image_width
    full_page_height = image_height

    return annotated_encoded_bytes, all_boxes_details, full_page_width, full_page_height

def boxes_only_process(encoded_bytes: str, boxes_details: list[dict]):
    coordinates = []
    if len(boxes_details) == 0:
        return encoded_bytes
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        coordinates.append(current_box["bbox"])
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    width, height = image.size
    arr = np.array(image)
    column_remove = list(range(width))
    row_remove = list(range(height))
    for l in range(len(coordinates)):
        box = coordinates[l]
        x1, y1 = (round(box[0] * width), round(box[1] * height))
        x2, y2 = (round(box[2] * width), round(box[3] * height))
        temp_column = list(range(x1-2, x2+2))
        temp_row = list(range(y1-10, y2+10))
        for column in temp_column:
            if column in column_remove:
                column_remove.remove(column)
        for row in temp_row:
            if row in row_remove:
                row_remove.remove(row)
    arr = np.delete(arr, column_remove, axis=1)
    arr = np.delete(arr, row_remove, axis=0)
    new_image = Image.fromarray(arr)
    new_image_buffer = io.BytesIO()
    new_image.save(new_image_buffer, format="PNG")
    new_image_bytes = new_image_buffer.getvalue()
    encoded_bytes = base64.b64encode(new_image_bytes).decode("utf-8")
    return encoded_bytes


def decide_page(state: ApplicationState):
    page = state["current_page"]["page"]
    context = state["context"]
    # encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state, viewport=True)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()
    # state = refresh_application_emails_process(state=state)

    exit = "4. exit - You choose this page if there the url isn't active and there's no apply/forms/verification/forms and the page isn't blank , (this should almost never be used)."
    promt = "1. apply - You choose this page if we need to click apply now, apply manually to start the application, or for cookies."
    body_text = page.locator("body").inner_text() or ""
    prompt = f"""Your an AI Application Helper and your job is to decide what page this is.
    Look at the Image, the page elements, and the body text to determine what page this is.

    Body Text: {body_text}

    Page Elements Format:
    [icon, type, coordinates, content]

    You have to determine what type of page we are looking at.

    Check if you can apply for one singular job, just because there is multiple jobs doesn't mean we have to exit. (Always see if there is a singular apply for the job)

    1. forms - If it is not wait or complete choose forms also if it is a verification choose forms.
    2. wait - if the page is blank with pertty much no text.
    3. exit - You choose this page if there the url isn't active and there's no apply/forms/verification/forms and the page isn't blank , (this should almost never be used)."
    4. complete - If the application is the complete and fully submitted please mark this as complete so we can tell the user that his application is fully submitted.

    If cookies are present always choose the cookies option.
    """
    start_time = time.perf_counter()
    response = decide_page_llm.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{encoded_bytes}"
                    }
                }
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    print(f"Decide page time: {time.perf_counter() - start_time} seconds")
    print(f"decide page: {response}")
    details = response["raw"]
    print(f"details: {details}")
    decision = response["parsed"]
    new_tokens, model_name = details_process(details=details)
    action = decision["action"]
    action_reason = decision["action_reason"]
    if action == "exit":
        state["leaving_reason"] = action_reason
    elif action == "wait":
        wait_tracker = state["wait_tracker"]
        wait_tracker += 1
        state["wait_tracker"] = wait_tracker
    state["action"] = action

    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    total_cost = state["token_usage"]["total_cost"]
    if total_cost > 0.10:
        state["action"] = "exit"
        state["leaving_reason"] = f"The cost extended above $0.10 at the decide page process with the total being ${total_cost}"

    print(f"AI Tokens: {new_tokens}")
    print(f"AI details: {details}")
    print(f"AI decision: {decision}")
    print(f"decide page memory pecent: {memory.percent}%")
    # state = refresh_application_emails_process(state=state)
    return state

def decide_routing(state: ApplicationState):
    action = state["action"]
    total_cost = state["token_usage"]["total_cost"]
    if total_cost > 0.10:
        print("it came from routing")
        state["leaving_reason"] = "total cost greater than $0.10"
        return "exit"
    print(f"Decide routing action: {action}")
    if action == "apply":
        state["wait_tracker"] = 0
        return "apply"
    elif action == "cookies":
        state["wait_tracker"] = 0
        return "cookies"
    elif action == "signup":
        state["wait_tracker"] = 0
        return "signup"
    elif action == "forms":
        state["wait_tracker"] = 0
        return "forms"
    elif action == "application":
        state["wait_tracker"] = 0
        return "application"
    elif action == "verification":
        state["wait_tracker"] = 0
        return "verification"
    elif action == "wait":
        wait_tracker = state["wait_tracker"]
        print(f"wait tracker: {wait_tracker}")
        if wait_tracker >= 3:
            state["leaving_reason"] = "Wait tracker hit 3."
            return "exit"
        return "wait"
    elif action == "complete":
        state["leaving_reason"] = "The application is complete."
        return "complete"
    else:
        # Fallback for "error" or any unexpected value
        return "exit" 

def signup_routing(state: ApplicationState):
    signup_action = state.get("signup_action")
    if signup_action == "max_tries":
        return "max_tries"
    elif signup_action == "different_page":
        return "different_page"
    elif signup_action == "new_form":
        return "new_form"
    elif signup_action == "complete":
        return "complete"
    elif signup_action == "total_cost":
        return "total_cost"
    else:
        return "decide_page"

def wait_process(state: ApplicationState):
    page = state["current_page"]["page"]
    print(f"page: {page}")
    print("we are in the wait process")
    time.sleep(30)
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    prompt = f"""
You're an AI Applicant Helper in the Wait Process.

We have just waited 30 seconds to wait for the page loaded.

IF you see error or pretty much just a blank page with little to no content or there is an error code

return {{action: exit, reason: whatever your reason}}

If you see that the there is content loaded on the page then return something like this

return {{action: continue, reason: whatever your reason}}
"""
    response = wait_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"wait process answer: {answer}")
    action = answer.get("action")
    reason = answer.get("reason")
    if action == "exit":
        state["wait_action"] = "exit"
        state["leaving_reason"] = reason or "The page would not load"
    else:
        state["wait_action"] = "continue"
    time.sleep(1)
    return state

def wait_routing(state: ApplicationState):
    wait_action = state.get("wait_action")
    if wait_action == "exit":
        return "exit"
    else:
        return "continue"
def cookies_process(state: ApplicationState):
    page = state["current_page"]["page"]
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state, viewport=True)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        content = current_box["content"]
        page_elements.append([icon, box_type, content])

    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()
    body_text = page.locator("body") or ""
    prompt = f"""
You are an AI Applicant Helper.

Your job is to examine the screenshot and the detected interface elements, then identify the single icon that accepts or confirms the website's cookie consent prompt.

You will receive:
1. A screenshot of the webpage.
2. Detected interface elements in `boxes_details`.

Use BOTH the screenshot and `Page Elements` and body text to make your decision.

Page Elements Format:
[icon, type, content]

PAGE ELEMENTS
{page_elements}

Body Text: {body_text}

INSTRUCTIONS

- Select exactly one icon.
- Only select an element that belongs to a cookie consent banner, cookie popup, privacy popup, or consent-management dialog.
- Prefer the option that accepts all cookies or allows the user to continue without opening additional settings.
- Use nearby text and the visual layout to determine whether a button belongs to the cookie prompt.
- A generic button such as "Continue," "Yes," or "OK" should only be selected when the surrounding context clearly relates to cookies or privacy consent.
- Look for something to accept the cookies.
- Do not select buttons from the job application, account creation form, navigation bar, advertisements, or unrelated popups.
- Do not select links that only open the cookie policy or privacy policy.
- Do not select "Manage Preferences," "Cookie Settings," or "Customize" when a direct acceptance option is available.
- Do not select the close icon when an acceptance button is available.
- Do not guess when no cookie consent control is visible.
- If you can't see a yes or no or something similar inside the cookies, try and find an exit icon for the cookies.

anything that you think based on the picture and boxes is how we accept the cookies!!!

Example 1:
{{
icon: 37,

reason: We clicked to accept the cookies
}}

Example if no cookies are present:
{{
icon: None,
reason: there are no cookies on the entire page
}}
"""

    ai_response = cookies_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                ]}])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = ai_response["raw"]
    new_tokens, model_name = details_process(details=details)
    print(f"new tokens: {new_tokens}")
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    total_cost = state["token_usage"]["total_cost"]
    if total_cost > 0.10:
        state["action"] = "exit"
        state["leaving_reason"] = f"The cost extended above $0.10 at the cookies page process with the total being ${total_cost}"
    answer = ai_response["parsed"]
    print(f"AI Decision: {answer}")
    icon = answer.get("icon")
    reason = answer.get("reason")
    if icon is None or icon < 0 or len(boxes_details) == 0 or icon >= len(boxes_details):
        return state
    context = state.get("context")
    page_count = len(context.pages)
    new_answer = ["click", icon]
    current_box = boxes_details[icon]
    state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    return state


def cookies_action(icon: int, boxes_details: json, full_page_width: int, full_page_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    clickable_item = boxes_details[icon]
    coordinates = clickable_item["bbox"]
    x1 = coordinates[0]
    y1 = coordinates[1]
    x2 = coordinates[2]
    y2 = coordinates[3]
    middle_x = (x1 + x2) / 2
    middle_y = (y1 + y2) / 2
    page_x = (middle_x * full_page_width)
    page_y = (middle_y * full_page_height)
    try:
        with page.expect_popup() as new_page:
            page.mouse.click(page_x, page_y)
        new_page.wait_for_load_state("domcontentloaded")
        new_page = new_page.value
        url = new_page.url
        state["current_page"] = {
            "page": new_page,
            "url": url
        }
        time.sleep(5)
    except Exception:
        page.wait_for_load_state("domcontentloaded")
        time.sleep(5)
    return state


def apply_process(state: ApplicationState):
    print(f"Apply process checkpoint 1")
    page = state["current_page"]["page"]
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state, viewport=True)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()
    body_text = page.locator("body") or ""
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, coordinates, content])
    prompt = f"""
You are an AI Applicant Helper.

Your goal is to start or continue the job application process.

You will receive:
1. A screenshot of the webpage.
2. The detected interface elements in Page Elements.

Use the screenshot, and Page Elements to determine which icon should be clicked.

Page Elements Format:
[icon, coordinates, content]

PAGE ELEMENTS
{page_elements}

INSTRUCTIONS

- Find the single best icon that advances the user into the application.
- Always prefer applying directly on the employer's website.
- Always choose "apply manually" or something that you have to manually input your application.
- If there are cookies in the way click the cookies first.

Highest priority button text includes:
- Apply Manually
- Continue Application
- Continue
- Resume Application
- Finish Application
- Start Application
- Apply Now
- Apply
- Begin Application
- Start

Example Output 1:
{{
icon: 17,
reason: whatever your reason
}}


Example Output 2:
{{
icon: None,
reason: whatever your reason
}}
"""
    response = apply_process_llm.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                ]}])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    answer = response["parsed"]
    print(f"applyjo process answer: {answer}")
    new_tokens, model_name = details_process(details=details)
    print(f"new tokens: {new_tokens}")
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    total_cost = state["token_usage"]["total_cost"]
    if total_cost > 0.10:
        state["action"] = "exit"
        state["leaving_reason"] = f"The cost extended above $0.10 at the apply page process with the total being ${total_cost}"
    icon = answer.get("icon")
    if not icon:
        return state
    state = apply_action(icon=icon, boxes_details=boxes_details, full_page_width=full_page_width, full_page_height=full_page_height, state=state)
    return state
    
def apply_action(icon: int, boxes_details: json, full_page_width: int, full_page_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    clickable_item = boxes_details[icon]
    coordinates = clickable_item["bbox"]
    x1 = coordinates[0]
    y1 = coordinates[1]
    x2 = coordinates[2]
    y2 = coordinates[3]
    middle_x = (x1 + x2) / 2
    middle_y = (y1 + y2) / 2
    print(f"full page width: {full_page_width}")
    print(f"full page height: {full_page_height}")
    page_x = (middle_x * full_page_width)
    page_y = (middle_y * full_page_height)
    print(f"Clickable item: {clickable_item}")
    print(f"Coordinates: {coordinates}")
    print(f"Playwright coordinates x: {page_x}, y: {page_y}")
    try:
        with page.expect_popup() as new_page:
            page.mouse.click(page_x, page_y)
        print(f"old page: {page}")
        new_page = new_page.value
        print(f"new page: {new_page}")
        new_page.wait_for_load_state("domcontentloaded")
        url = new_page.url
        print(f"old current page: {state["current_page"]}")
        state["current_page"] = {
            "page": new_page,
            "url": url
        }
        print(f"new current page: {state["current_page"]}")
        time.sleep(5)
    except Exception:
        page.wait_for_load_state("domcontentloaded")
        time.sleep(5)
    return state

# The marking to where to put the old signup process

# The marking to where the new signup process
def answser_question_process(state: ApplicationState):
    page = state["current_page"]["page"]
    all_boxes = []
    full_text = page.locator("body").inner_text()

    body_text = " ".join(full_text.split()[:100])
    all_text = [body_text]
    all_reasons = []

    previous_answers = []
    previous_encoded_bytes = ""

    for attempt in range(5):
        encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state, viewport=True)
        encoded_bytes2, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
        decoded_bytes2 = base64.b64decode(encoded_bytes2.encode("utf-8"))
        buffer = io.BytesIO(decoded_bytes2)
        image = Image.open(buffer)
        image.show()
        page_elements = []
        # state = refresh_application_emails_process(state=state)
        for i in range(len(boxes_details)):
            current_box = boxes_details[i]
            icon = current_box["icon"]
            bbox = current_box["bbox"]
            coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
            box_type = current_box["type"]
            content = current_box["content"]
            page_elements.append([icon, coordinates, content])
    
        body_text = page.locator("body").inner_text() or ""
        # print(f"page elements: {page_elements}")
        prompt = f"""
You are completing a job application form using the user's profile and the visible page.
You need to look at the images to think logically on how to answer the questions and deal with errors.
Just think of your self as a master in filling out applications and do the things that would make you the best auto applier for the user.

GOAL
- Correctly answer every required question.
- Fix visible validation errors.
- If a question is answered leave unchanged unl
- Use the user's profile first and reasonable inference when necessary.
- Return an action for every relevant visible question.
- Use the input/option icon, not the question-label icon, when possible.

ACTIONS
verification: If there needs to do some captcha/cloudflare anything to prove you are real (not verify the email).
skip: No change needed or question should be skipped.
fill: Fill an empty input. Requires action_text + icon. (don't use fill for time questions)
delete: Clear incorrect/unwanted text (only meant for text). Requires icon.
delete_and_click: Delete an incorrect/unwanted option (only for options). Requires icon.
delete_and_fill: Delete text and fill it in with new text.
click: Select/unselect an immediately answerable option. Requires icon. (do not click this for applyr or cookies, use submit for those)
upload_resume: Resume upload field. Requires icon.
upload_cover_letter: Cover-letter upload field. Requires icon.
extra_steps: we use this for time questions, dropdown questions, or when we need to search to answer the question. Requires icon + Current Question with guidance between (search, dropdown, time).
click_and_view: Click only when it reveals additional fields/questions that must be completed. Requires icon + question.
save: we use this to click and save an entry
submit: Finalize or advance the completed page/section or submit application (you should always have except in rare situations like there is not submit/advance/continue icon on the page). Requires icon. (use this for applyr, use submit action for apply).
cookies: Should be used to accept cookies. Requires icon.
exit: If the application asks for the users social security immediately answer with exit so we can leave the application.
go_to: Open a URL in a new page to verify an email or continue the application. Requires URL + icon (-1 if not needed).
previous_page: Return to the previous open page if needed to continue the application. No icon required.

IMPORTANT
- Use click for visible choices such as radio buttons and checkboxes.
- Use markdown for dropdown/select-style controls.
- Use click_and_view only when clicking reveals additional information that must be handled.
- Always Have the submit action.
- Do not list any elements you skip.
- Use delete or delete and fill if one of the inputted answers is incorrect.
- You need to look at the images to think logically on how to answer the questions and deal with errors.

Look at Previous answers to help with error handling and to not keep making the same mistakes in answering the same questions the same way multiple times (more than 2).
[{previous_answers}]

Page Elements format
[icon, coordinates, content]

PAGE ELEMENTS
{page_elements}

Body Text:
{body_text}

ITEMS ELEMENTS

skip: [action, reason]

fill: [action, icon, action_text, reason]

delete: [action, icon, reason]

delete_and_click: [action, icon, reason]

delete_and_fill: [action, icon, action_text, reason]

click: [action, icon, reason]

upload_resume: [action, icon, reason]

upload_cover_letter: [action, icon, reason]

extra_steps: [action, icon, current_question, reason]

click_and_view: [action, icon, current_question, reason]

save: [action, icon, reason]

submit: [action, icon, reason]

cookies: [action, icon, reason]

go_to: [action, url, icon (-1 if not needed)]

previous_page: [action]


ACTIONS

Example:

items: [["verification", "Verify your email"], ["skip"], ["fill", 28, {state["user_profile"]["email"]}], ["delete", 5] ["delete_and_fill", 75, "{state["user_profile"]["country"]}], ["delete_and_click", 76, "Get rid of unwanted"], ["click", 32], ["upload_resume", 50], ["upload_cover_letter", 52], ["extra_steps", 20, "What skills do you have"] ["click_and_view", 22, "Add More Work Experience"], ["save", 88], ["submit", 30], ["cookies", 50]]
error: yes there was an error on checking a box and I handled it by clicking a box to fix it.

Current Attempt on Page: {attempt}

USER PROFILE
User Profile: {state["user_profile"]}
"""
        if attempt == 4:
            prompt = f"""
You are completing a job application form using the user's profile and the visible page.
You need to look at the images to think logically on how to answer the questions and deal with errors.
Just think of your self as a master in filling out applications and do the things that would make you the best auto applier for the user.

Context: 
- You are aon the very last attempt of the Answer Question Process, and if you don't get it right that means we will have to exit the application.
- Look at the body text, previous answers, images, and everything you can to make sure you answer the question correctly, this is very important, look at every part of the page make sure you didn't mis some question, or needed to click some box or anything.

GOAL
- Correctly answer every required question.
- Fix visible validation errors.
- If a question is answered leave unchanged unl
- Use the user's profile first and reasonable inference when necessary.
- Return an action for every relevant visible question.
- Use the input/option icon, not the question-label icon, when possible.

ACTIONS
verification: if there is any verification question that needs to be answered, use this action and provide the answer in the reason field. (this is only for verification questions)
skip: No change needed or question should be skipped.
fill: Fill an empty input. Requires action_text + icon. (don't use fill for time questions)
delete: Clear incorrect/unwanted text. Requires icon.
delete_and_fill: Delete text and fill it in with new text.
click: Select/unselect an immediately answerable option. Requires icon.
upload_resume: Resume upload field. Requires icon.
upload_cover_letter: Cover-letter upload field. Requires icon.
extra_steps: we use this for time questions, dropdown questions, or when we need to search to answer the question. Requires icon + Current Question with guidance between (search, dropdown, time).
click_and_view: Click only when it reveals additional fields/questions that must be completed. Requires icon + question.
submit: Finalize or advance the completed page/section or submit application (you should always have except in rare situations like there is not submit/advance/continue icon on the page). Requires icon.
cookies: Should be used to accept cookies. Requires icon.
exit: If the application asks for the users social security immediately answer with exit so we can leave the application.

IMPORTANT
- Use click for visible choices such as radio buttons and checkboxes.
- Use markdown for dropdown/select-style controls.
- Use click_and_view only when clicking reveals additional information that must be handled.
- Always Have the submit action.
- Do not list any elements you skip.
- Use delete or delete and fill if one of the inputted answers is incorrect.
- You need to look at the images to think logically on how to answer the questions and deal with errors.

Look at Previous answers to help with error handling and to not keep making the same mistakes in answering the same questions the same way multiple times (more than 2).
[{previous_answers}]

Page Elements format
[icon, coordinates, content]

PAGE ELEMENTS
{page_elements}

Body Text:
{body_text}

ITEMS ELEMENTS

verification: [action, reason]

skip: [action, reason]

fill: [action, icon, action_text, reason]

delete: [action, icon, reason]

delete_and_click: [action, icon, reason]

delete_and_fill: [action, icon, action_text, reason]

click: [action, icon, reason]

upload_resume: [action, icon, reason]

upload_cover_letter: [action, icon, reason]

extra_steps: [action, icon, current_question, reason]

click_and_view: [action, icon, current_question, reason]

submit: [action, icon, reason]

ACTIONS

Example:

items: [["verification", "Verify your email"], ["skip"], ["fill", 28, {state["user_profile"]["email"]}], ["delete", 5] ["delete_and_fill", 75, "{state["user_profile"]["country"]}], ["delete_and_click", 76, "Get rid of unwanted"], ["click", 32], ["upload_resume", 50], ["upload_cover_letter", 52], ["extra_steps", 20, "What skills do you have"] ["click_and_view", 22, "Add More Work Experience"], ["submit", 30]]
error: yes there was an error on checking a box and I handled it by clicking a box to fix it.

Current Attempt on Page: {attempt}

USER PROFILE
User Profile: {state["user_profile"]}
"""
        
        start_time = time.perf_counter()
        response = question_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes2}"}}
                ]
            }
        ])
        state["total_ai_calls"] += 1
        print(f"total ai calls: {state['total_ai_calls']}")
        state["total_ai_calls"] += 1
        print(f"Answer question time: {time.perf_counter() - start_time} seconds")
        details = response["raw"]
        print(f"details: {details}")
        new_tokens, model_name = details_process(details=details)
        print(f"new tokens: {new_tokens}")
        state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
        total_cost = state["token_usage"]["total_cost"]
        if total_cost > 0.10:
            state["action"] = "exit"
            state["leaving_reason"] = f"The cost extended above $0.10 at the signup page process with the total being ${total_cost}"
        answers = response["parsed"]
        ai_answers = answers["items"]
        previous_answers.append(ai_answers)
        print(f"AI Answers: {ai_answers}")
        context = state.get("context")
        page_count = len(context.pages)
        state = action_process(ai_answers=ai_answers, boxes_details=boxes_details, state=state, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count)
        # state = refresh_application_emails_process(state=state)
        state, decision, all_reasons, previous_encoded_bytes = review_answer_question_process(state=state, all_text=all_text, all_reasons=all_reasons, previous_encoded_bytes=previous_encoded_bytes)
        if len(all_text) > 3:
            del all_text[-1]
        if decision == "same_form":
            continue
        elif decision == "new_form":
            state["signup_action"] = "new_form"
            return state
        elif decision == "different_page":
            state["signup_action"] = "different_page"
            return state
        elif decision == "complete":
            state["signup_action"] = "complete"
            return state
        elif decision == "total_cost":
            state["signup_action"] = "total_cost"
            return state

    state["signup_action"] = "max_tries"
    state["leaving_reason"] = "Max tries for the forms process"
    return state

def review_answer_question_process(state: ApplicationState, all_text: list[str], all_reasons: list[str], previous_encoded_bytes: str):
    time.sleep(4.5)
    # state = refresh_application_emails_process(state=state)
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state, viewport=True)
    do_not_use, boxes_details, full_page_width, full_page_height = omniparser_process(encoded_bytes=encoded_bytes, state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    image.show()
    user_emails = state["user_profile"]["user_emails"] or []

    if len(previous_encoded_bytes) > 1:
        # ── Crop Previous Image ────────────────────────
        previous_decoded_bytes = base64.b64decode(previous_encoded_bytes.encode("utf-8"))
        previous_buffer = io.BytesIO(previous_decoded_bytes)
        previous_image = Image.open(previous_buffer)

        previous_image = previous_image.crop((
            0,
            0,
            previous_image.width,
            min(1000, previous_image.height)
        ))

        previous_cropped_buffer = io.BytesIO()
        previous_image.save(previous_cropped_buffer, format="PNG")
        previous_cropped_encoded_bytes = base64.b64encode(
            previous_cropped_buffer.getvalue()
        ).decode("utf-8")

    full_text = page.locator("body").inner_text()

    body_text = " ".join(full_text.split()[:100])
    all_text.append(body_text)
    print(f"all reasons: {all_reasons}")
    prompt = f"""
Your an AI Applicant helper and your job is to look at the two different lists of body text and determine.
1. same_form - They body text and images are asking us the same questions.
2. new_form - They are asking us different question for the application.
3. different_page - This new page text is not questions and are something different.
4. complete - If you see a message or look within the photo and see that the application is complete and fully submitted mark this as complete.

same_form doesn't mean we are in the same application by the way, we will/should always be in the same application process, but we need to know when the page is different or the same.

Look at the image(s) to determine if the application is fully complete and submitted.

Old Page Text: {all_text[0]}

New Page Text: {all_text[1]}

All reasons for choosing a type of form/page so far: {all_reasons}
Ex 1:
{{decision: same_form, reason: your reason}}

You need to also to look at the user's email's text.
If we have a email from the current job application that indicates we have completed the job application then we should exit.
Make sure we only complete if we have the completition from the company from the company OR if the image/text indicates that the job application is completed.


User's Emails: {user_emails}

Ex 1:
{{decision: same_form, action: click, icon: 12, reason: your reason}}

Ex 2:
{{decision: new_form, reason: your reason}}

Ex 3:
{{decision: different_page, reason: your reason}}

Ex 4:
{{decision: complete, reason: your reason}}
"""
    if len(previous_encoded_bytes) > 1:
        response = review_question_process_llm3.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{previous_cropped_encoded_bytes}"}},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                ]
            }
        ])
    else:
        response = review_question_process_llm3.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                ]
            }
        ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    print(f"new tokens: {new_tokens}")
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    total_cost = state["token_usage"]["total_cost"]
    if total_cost > 0.10:
        state["signup_action"] = "total_cost"
        state["leaving_reason"] = f"The cost extended above $0.10 at the review signup page process with the total being ${total_cost}"

    answers = response["parsed"]
    print(f"Review Answers: {answers}")
    decision = answers.get("decision")
    reason = answers.get("reason")
    if decision == "complete":
        state["signup_action"] = "complete"
        state["leaving_reason"] = reason

    previous_encoded_bytes = encoded_bytes

    total_cost = state["token_usage"]["total_cost"]
    if total_cost >= 0.10:
        state["leaving_reason"] = "Total cost greater than $0.10"
        state["signup_action"] = "total_cost"
        return state, "total_cost", all_reasons, previous_encoded_bytes

    verification_action = answers.get("verification_action")
    if verification_action == "exit":
        state["signup_action"] = "exit"

    all_reasons.append(reason)
    # state = refresh_application_emails_process(state=state)
    return state, decision, all_reasons, previous_encoded_bytes

def action_process(ai_answers: list[list], boxes_details: list[dict], state: ApplicationState, full_page_width: int, full_page_height: int, process=None, page_count=None):
    page = state["current_page"]["page"]

    # Remove answers without a valid action
    ai_answers = [
        answer for answer in ai_answers
        if answer
        and isinstance(answer[0], str)
        and answer[0].strip()
    ]

    # Exit immediately before performing any actions
    for answer in ai_answers:
        if answer[0].strip().lower() == "exit":
            print("EXIT: Application requires sensitive information")
            return state

    if "paylocity" in page.url.lower():
        ai_answers.sort(key=lambda x: {
            "cookies": 0,
            "upload_resume": 1,
            "upload_cover_letter": 2,
            "extra_steps": 2,
            "fill": 3,
            "delete_and_fill": 4,
            "delete": 5,
            "delete_and_click": 6,
            "click": 7,
            "verification": 8,
            "save": 11,
            "click_and_view": 12,
            "add_more": 13,
            "submit": 14,
            "go_to": 15,
            "previous_page": 16
        }.get(x[0].lower(), 999))
    else:
        ai_answers.sort(key=lambda x: {
            "cookies": 0,
            "skip": 1,
            "fill": 2,
            "delete_and_fill": 3,
            "delete": 4,
            "delete_and_click": 6,
            "click": 7,
            "extra_steps": 8,
            "upload_resume": 9,
            "upload_cover_letter": 10,
            "save": 11,
            "click_and_view": 12,
            "add_more": 13,
            "verification": 14,
            "submit": 15,
            "go_to": 16,
            "previous_page": 17
        }.get(x[0].lower(), 999))

    click_and_view_count = 0

    print(f"ai answers: {ai_answers}")

    for current_answer in ai_answers:
        print(f"current answer: {current_answer}")

        action = current_answer[0] if current_answer else None

        if action == "click_and_view":
            click_and_view_count += 1

    state["click_and_view_count"] = click_and_view_count
    state["current_click_and_view_count"] = 0

    for current_answer in ai_answers:

        action = current_answer[0] if current_answer else None

        if not action or action == "skip":
            continue

        icon = current_answer[1] if len(current_answer) > 1 else None

        if not icon:
            continue

        if type(icon) == int and icon >= 0:
            current_box = boxes_details[icon]
        else:
            current_box = -1

        state = execute_action(
            current_answer=current_answer,
            current_box=current_box,
            state=state,
            full_page_width=full_page_width,
            full_page_height=full_page_height,
            process=process,
            click_and_view_count=click_and_view_count,
            page_count=page_count
        )

    return state

def check_file_popup(state: ApplicationState) -> bool:
    page = state["current_page"]["page"]

    time.sleep(5)

    detected = False

    for frame in page.frames:
        file_popup = frame.evaluate("""
            () => {
                const checks = window.filePopupChecks || {};

                const detected = (
                    checks.direct_click === true ||
                    checks.programmatic_click === true ||
                    checks.show_picker === true ||
                    checks.show_open_file_picker === true
                );

                // Reset checks for the next upload
                for (const key in checks) {
                    checks[key] = false;
                }

                return detected;
            }
        """)

        if file_popup:
            detected = True

    return detected

def verification_process(current_answer: list, state: ApplicationState):
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    do_not_use, boxes_details, full_page_width, full_page_height = omniparser_process(encoded_bytes=encoded_bytes, state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    prompt = f""""
You're an AI Applicant Helper in the Verification Process.

Your first job is to look at the current answer and the image and determine what type of verification this is.

5 Types of Verification
1. email - This is when the user needs to verify their email address by clicking a link in an email sent to them.
2. phone - This is when the user needs to verify their phone number by entering a code sent to them via SMS or a phone call.
3. captcha - This is when the user needs to complete a captcha challenge to prove they are not a bot.
4. cloudflare - This is when the user needs to complete a cloudflare challenge to prove they are not a bot.
5. None - This is when we are not able to determine the type of verification from the current answer and the image.

Look at the current answer and the image to determine what type of verification this is.
Current Question: {current_answer}

Example Response 1:
{{
verification_action: email
We are verifying the user's email address by clicking a link in an email sent to them.
}}

Example Response 2:
{{
verification_action: phone
We are verifying the user's phone number by entering a code sent to them via SMS or a phone call.
}}

Example Response 3:
{{
verification_action: captcha
We are completing a captcha challenge to prove we are not a bot.
}}

Example Response 4:
{{
verification_action: cloudflare
We are completing a cloudflare challenge to prove we are not a bot.
}}

Example Response 4:
{{
verification_action: None
We are not able to determine the type of verification from the current answer and the image.
}}
"""
    response = verification_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"verification answer: {answer}")
    verification_type = answer.get("verification_action")
    if verification_type == "email":
        state = email_verification_process(current_answer=current_answer, state=state)
    elif verification_type == "phone":
        state["action"] = "exit"
        state["leaving_reason"] = "We are not able to verify the user's phone number"
    elif verification_type == "captcha":
        state = captcha_verification_process(current_answer=current_answer, state=state)
    elif verification_type == "cloudflare":
        state = cloudflare_verification_process(current_answer=current_answer, state=state)
    elif verification_type == "None" or verification_type is None:
        state["action"] = "exit"
        state["leaving_reason"] = "We are not able to determine the type of verification"
    return state

def email_verification_process(current_answer: list, state: ApplicationState):
    # Implement the email verification process here
    prompt = f"""
You're an AI Applicant Helper in the Email Verification Process.
You're job is to determine if we need to enter a code from the user's email to verify their email address or if we need to click a link in the user's email to verify their email address.
Current Question: {current_answer}

If it is a link verification, return the action as "click_link", with the link for us to click in the user's email.
If it is a code verification, return the action as "enter_code", with the code for us to enter in the verification field.

You will look at the user's email and the current answer to determine what type of verification this is.

Only look at the current job emails and ignore the rest of them.

Company Name: {state["company_name"]}
User's Emails: {state["user_emails"]}

Example Response 1:
{{
action: click_link,
link: "https://example.com/verify?token=abc123"
We are clicking the link in the user's email to verify their email address.
}}

Example Response 2:
{{
action: enter_code,
code: "123456"
We are entering the code from the user's email to verify their email address.
}}
"""
    response = email_verification_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"email verification answer: {answer}")
    action = answer.get("action")
    if action == "click_link":
        link = answer.get("link")
        if link:
            state = click_email_link(link=link, state=state)
    elif action == "enter_code":
        code = answer.get("code")
        if code:
            state = enter_verification_code(code=code, state=state)
    return state

def captcha_verification_process(current_answer: list, state: ApplicationState):
    prompt = """
You're an AI Applicant Helper in the CAPTCHA Verification Process.

Your job is to identify what type of CAPTCHA or verification challenge
is currently displayed on the page.

First, examine the screenshot and determine which of the following
CAPTCHA types is present:

1. reCAPTCHA v2
2. reCAPTCHA v2 Invisible
3. reCAPTCHA v3
4. reCAPTCHA v2 Enterprise
5. reCAPTCHA v3 Enterprise
6. Cloudflare Turnstile
7. Cloudflare Challenge
8. AWS WAF CAPTCHA
9. AWS WAF Image CAPTCHA
10. GeeTest v3
11. GeeTest v4
12. MTCaptcha
13. DataDome Slider
14. ImageToText CAPTCHA
15. Rotation CAPTCHA
16. hCaptcha
17. hCaptcha Enterprise
18. hCaptcha Invisible
19. hCaptcha Checkbox
20. hCaptcha Slider
21. hCaptcha Image Selection
22. hCaptcha Audio Challenge
23. hCaptcha Math Challenge
24. hCaptcha Text Challenge
25. hCaptcha Video Challenge
26. hCaptcha Puzzle Challenge
27. hCaptcha Drag-and-Drop Challenge
28. hCaptcha Logic Challenge
29. hCaptcha Slider Puzzle
30. None

Example Response 1:
{{
captcha_type: "reCAPTCHA v2"
reason: We have identified the CAPTCHA as reCAPTCHA v2.
}}

Example Response 2:
{{
captcha_type: "hCaptcha"
reason: We have identified the CAPTCHA as hCaptcha.
}}

Example Response 3:
{{
captcha_type: None
reason: We are unable to identify the CAPTCHA type from the provided information.
}}


"""
    response = captcha_verification_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"captcha verification answer: {answer}")
    captcha_type = answer.get("captcha_type")
    if captcha_type is not None or captcha_type != "None":
        state = handle_captcha(captcha_type=captcha_type, state=state)
    return state

def cloudflare_verification_process(current_answer: list, state: ApplicationState):
    prompt = """
You're an AI Applicant Helper in the Cloudflare Verification Process.
Your job is to identify what type of Cloudflare challenge is currently displayed on the page.

First, examine the screenshot and determine which of the following Cloudflare challenge types is present:
1. Cloudflare Turnstile
2. Cloudflare Challenge

Example Response 1:
{{
cloudflare_action: "Cloudflare Turnstile"
reason: We have identified the Cloudflare challenge as a Turnstile.
}}

Example Response 2:
{{
cloudflare_action: "Cloudflare Challenge"
reason: We have identified the Cloudflare challenge as a standard challenge.
}}

Example Response 3:
{{
cloudflare_type: None
reason: We are unable to identify the Cloudflare challenge type from the provided information.
}}

"""
    response = cloudflare_verification_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"cloudflare verification answer: {answer}")
    cloudflare_action = answer.get("cloudflare_action")
    if cloudflare_action is not None or cloudflare_action != "None":
        state = handle_cloudflare(cloudflare_action=cloudflare_action, state=state)
    return state

def find_resume_process(current_answer: list, state: ApplicationState):
    page = state["current_page"]["page"]
    full_page_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
    pyautogui_image = pyautogui.screenshot(region=(10, 40, full_page_width, 910))
    buffer = io.BytesIO()
    pyautogui_image.save(buffer, format="PNG")
    pyautogui_bytes = buffer.getvalue()
    pyautogui_encoded_bytes = base64.b64encode(pyautogui_bytes).decode("utf-8")
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, content])

    prompt = f"""
You're an AI Applicant Helper in the Find Resume Process.

You're job is to find the icon that will click to upload resume specifically to upload the resume using file/finder and not anything else.

Look at the Page Elements and image to find the icon to choose.

Current Question: {current_answer}

PAGE ELEMENTS:

[icon, type, coordinates, content]

Page Elements: {page_elements}

Example Response 1:

{{

action: click,

icon: 12

We are clicking the icon that will choose to upload the resume for file.

}}

Example Response 2:

{{

action: exit,

icon; -1

There is no upload resume icon on the page

}}

Example Response 3:
{{
action: complete,
icon: -1

There is already a file popup in the second image.
}}

"""
    response = find_resume_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{pyautogui_encoded_bytes}"}}
            ]
        }
    ])
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"find resume answer: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    if action == "exit":
        page_x, page_y = empty_pixel_process(state=state)
        if page_x is not None and page_y is not None:
            page.mouse.click(page_x, page_y)
        return False, state
    if action == "click":
        if icon is not None and icon != -1 and icon < len(boxes_details) and len(boxes_details) != 0:
            context = state.get("context")
            page_count = len(context.pages)
            new_answer = ["click", icon]
            current_box = boxes_details[icon]
            state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, process=True, state=state)
            return True, state
    if action == "complete":
        return True, state
    return False, state

def find_cover_letter_process(current_answer: list, state: ApplicationState):
    page = state["current_page"]

    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, content])

    prompt = f"""
You're an AI Applicant Helper in the Find Cover Letter Process.

You're job is to find the icon that will click to upload cover letter specifically to upload the cover letter using file/finder and not anything else.

Look at the Page Elements and image to find the icon to choose.

Current Question: {current_answer}

PAGE ELEMENTS:

[icon, type, coordinates, content]

Page Elements: {page_elements}

Example Response 1:

{{

action: click,

icon: 12

We are clicking the icon that will choose to upload the cover letter for file.

}}

Example Response 2:

{{

action: exit,

icon; -1

There is no upload cover letter icon on the page

}}

"""
    response = find_resume_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"find cover letter answer: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    if action == "exit":
        page_x, page_y = empty_pixel_process(state=state)
        if page_x is not None and page_y is not None:
            page.mouse.click(page_x, page_y)
        return False, state
    if action == "click":
        if icon is not None and icon != -1 and icon < len(boxes_details) and len(boxes_details) != 0:
            context = state.get("context")
            page_count = len(context.pages)
            new_answer = ["click", icon]
            current_box = boxes_details[icon]
            state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, process=True, state=state)
            return True, state
    return False, state

def retrieve_user_file(user_id, folder):

    if not user_id:
        raise ValueError("Missing user_id")

    bucket = supabase.storage.from_("user-files")

    folder_path = f"{user_id}/{folder}"

    files = bucket.list(folder_path)

    valid_files = [
        file["name"]
        for file in files
        if file.get("name")
        and file["name"].lower().endswith((".pdf", ".docx"))
    ]

    if not valid_files:
        raise FileNotFoundError(
            f"No valid document found in {folder_path}"
        )

    if len(valid_files) > 1:
        raise ValueError(
            f"Multiple documents found in {folder_path}"
        )

    file_name = valid_files[0]

    file_path = f"{folder_path}/{file_name}"

    file_bytes = bucket.download(file_path)

    print(f"Retrieved document: {file_path}")

    return file_bytes, file_name

def upload_resume_process(current_answer: list, state: ApplicationState):
    complete = check_file_popup(state=state)
    print(f"check file popup: {complete}")

    if not complete:
        complete, state = find_resume_process(
            current_answer=current_answer,
            state=state
        )

    if not complete:
        return state

    user_id = state.get("user_id")

    application_path = "/Users/peytonrivers/application"

    try:
        resume_bytes, file_name = retrieve_user_file(
            user_id=user_id,
            folder="resume"
        )

        full_path = os.path.join(application_path, file_name)

    except Exception as e:
        print(f"Resume retrieval failed: {e}")
        time.sleep(5)
        pyautogui.press("esc")
        return state

    os.makedirs(application_path, exist_ok=True)

    with open(full_path, "wb") as f:
        f.write(resume_bytes)

    time.sleep(0.1)

    upload_prompt = 'tell application "Finder" to set target to front window of folder "application" of home'

    run = subprocess.run(["osascript", "-e", upload_prompt])

    time.sleep(1)

    pyautogui.press("right")
    time.sleep(0.5)

    pyautogui.press("right")
    time.sleep(0.5)

    pyautogui.press("enter")
    time.sleep(1)

    run = subprocess.run(["rm", full_path], capture_output=True)

    time.sleep(5)
    pyautogui.press("esc")

    return state

def upload_cover_letter_process(current_answer: list, state: ApplicationState):
    complete = check_file_popup(state=state)

    if not complete:
        complete, state = find_cover_letter_process(
            current_answer=current_answer,
            state=state
        )

    if not complete:
        return state

    user_id = state.get("user_id")

    application_path = "/Users/peytonrivers/application"

    try:
        cover_letter_bytes, file_name = retrieve_user_file(
            user_id=user_id,
            folder="cover-letter"
        )

        full_path = os.path.join(application_path, file_name)

    except Exception as e:
        print(f"Cover letter retrieval failed: {e}")
        pyautogui.press("esc")
        return state

    os.makedirs(application_path, exist_ok=True)

    with open(full_path, "wb") as f:
        f.write(cover_letter_bytes)

    time.sleep(0.1)

    upload_prompt = 'tell application "Finder" to set target to front window of folder "application" of home'

    run = subprocess.run(["osascript", "-e", upload_prompt])

    time.sleep(1)

    pyautogui.press("right")
    time.sleep(0.5)

    pyautogui.press("right")
    time.sleep(0.5)

    pyautogui.press("enter")
    time.sleep(1)

    run = subprocess.run(["rm", full_path], capture_output=True)

    time.sleep(5)
    pyautogui.press("esc")

    return state

def find_icon(current_answer: dict, state: ApplicationState, viewport=False):
    page = state["current_page"]["page"]
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state, viewport=viewport)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4),]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, content])
    prompt = f"""
You are an AI Applicant helper and will be helping us find the icon from the current_answer.
Look at the boxes_details to determine the icon we will be clicking.

Often times you will be in the forms process so looking at the the action type will help you determine what element we are looking for, think logically to find the icon we are looking for.

current_answer: {current_answer}

PAGE ELEMENTS FORMAT
[icon, type, coordinates, content]

Page elements: {page_elements}

If the icon for the current question isn't on the page you need to do one of two things.
1. Click the exit icon
2. If there is no exit icon then return -1 for the icon and the exit for action

Example output 1:
{{
action: click
icon: 48

we are clicking the icon of the current question.
}}

Example output 2:
{{
action: click
icon: 8

The current question isn't on the page and there is an exit icon so we are clicking that to exit
}}

Example output 3:
{{
action: exit
icon -1

The current question isn't on the screen, there is no exit icon, so we are clicking the exit icon.
}}

"""
    response = find_icon_process_llm3.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    print(f"new tokens: {new_tokens}")
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    total_cost = state["token_usage"]["total_cost"]
    if total_cost > 0.10:
        state["action"] = "exit"
        state["leaving_reason"] = f"The cost extended above $0.10 at the find icon page process with the total being ${total_cost}"
    answer = response["parsed"]
    print(f"find icon answer: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    if icon is None:
        return None, None, None, state
    if action == "exit":
        page_x, page_y = empty_pixel_process(state=state)
    current_box = boxes_details[icon]
    coordinates = current_box["bbox"]
    page_x, page_y = coordinates_process(coordinates=coordinates, full_page_width=full_page_width, full_page_height=full_page_height)
    return encoded_bytes, page_x, page_y, state

def execute_action(current_answer: list, current_box: dict, full_page_width: int, full_page_height: int, page_count: int, state: ApplicationState, process=None, click_and_view_count=None, ai_answers=None):
    page = state["current_page"]["page"]
    context = state.get("context")
    page_count = len(context.pages)
    action = current_answer[0] if len(current_answer ) > 0 else None
    print(f"current answer: {current_answer}")
    if not action or action == "skip":
        return state
    if action not in ("arrow", "go_to", "previous_page"):
        icon = current_answer[1] if len(current_answer ) > 1 else None
        if icon is None or not isinstance(icon, int):
            return state
        if icon >= 0:
            coordinates = current_box.get("bbox")
            page_x, page_y = coordinates_process(coordinates=coordinates, full_page_width=full_page_width, full_page_height=full_page_height)
            print(f"page_x: {page_x}, page_y: {page_y}")
    context = state.get("context")

    if action == "verification":
        complete, state = verification_process(current_answer=current_answer, state=state)
        if not complete:
            state["verification_action"] = "exit"
            state["leaving_reason"] = "We are not able to complete the verification process"

    elif action == "go_to":
        print("Going through go_to action")

        url = current_answer[1] if len(current_answer) > 1 else None
        icon = current_answer[2] if len(current_answer) > 2 else -1

        if not isinstance(url, str):
            return state

        parsed_url = urlparse(url)
        if parsed_url.scheme not in ("http", "https") or not parsed_url.hostname:
            return state

        if not isinstance(icon, int) or icon < -1:
            return state

        if icon >= 0:
            coordinates = current_box.get("bbox") if current_box else None
            if not coordinates:
                return state
            page_x, page_y = coordinates_process(
                coordinates=coordinates,
                full_page_width=full_page_width,
                full_page_height=full_page_height
            )
            page.mouse.click(page_x, page_y)
            time.sleep(0.5)

        new_page = context.new_page()
        try:
            new_page.goto(url, wait_until="domcontentloaded")
            new_page.bring_to_front()
            state["current_page"] = {
                "page": new_page,
                "url": new_page.url
            }
            page_count = len(context.pages)
            print(f"New page count: {page_count}")
        except Exception as e:
            print(f"Error during go_to action: {type(e).__name__}")
            new_page.close()
        time.sleep(2)
        return state

    elif action == "previous_page":
        print("Going through previous_page action")
        all_pages = context.pages

        if page not in all_pages:
            return state

        current_index = all_pages.index(page)
        if current_index > 0:
            previous_page = all_pages[current_index - 1]
            previous_page.bring_to_front()
            state["current_page"] = {
                "page": previous_page,
                "url": previous_page.url
            }
            page_count = len(context.pages)
            print(f"Page count: {page_count}")

        return state

    elif action == "fill":
        action_text = current_answer[2] if len(current_answer ) > 2 else None
        if not action_text:
            action_text = ""
        for i in range(500):
            page.keyboard.press("ArrowRight")
        for i in range(500):
            page.keyboard.press("Backspace")
        page.mouse.click(page_x, page_y)
        time.sleep(0.01)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        time.sleep(0.01)
        encoded_bytes, old_page_width, old_page_height = screenshot_process(state=state)
        do_not_use_bytes, boxes_details, do_not_use1, do_not_use2 = omniparser_process(state=state)
        complete, state = shortcut_process(current_answer=current_answer, old_encoded_bytes=encoded_bytes, old_boxes_details=boxes_details, old_page_height=old_page_height, cut_off_height=page_y, state=state)
        if not complete:
            page.keyboard.type(action_text)
            time.sleep(0.01)
            white_x, white_y = None, None
            if process is None:
                white_x, white_y = empty_pixel_process(state=state)
            if (white_x is not None and white_y is not None and math.isfinite(white_x) and math.isfinite(white_y)):
                page.mouse.click(white_x, white_y)
    elif action == "delete":
        page.mouse.click(page_x, page_y)
        time.sleep(0.1)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        time.sleep(1)
        for i in range(500):
            page.keyboard.press("ArrowRight")
        for i in range(500):
            page.keyboard.press("Backspace")
    elif action == "delete_and_fill":
        action_text = current_answer[2] if len(current_answer ) > 2 else None
        if not action_text:
            action_text = ""
        page.mouse.click(page_x, page_y)
        time.sleep(0.01)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        time.sleep(0.01)
        for i in range(500):
            page.keyboard.press("ArrowRight")
            time.sleep(0.01)
        for i in range(500):
            page.keyboard.press("Backspace")
            time.sleep(0.01)
        encoded_bytes, old_page_width, old_page_height = screenshot_process(state=state)
        do_not_use_bytes, boxes_details, do_not_use1, do_not_use2 = omniparser_process(state=state)
        complete, state = shortcut_process(current_answer=current_answer, old_encoded_bytes=encoded_bytes, old_boxes_details=boxes_details, old_page_height=old_page_height, cut_off_height=page_y, state=state)
        if not complete:
            page.keyboard.type(action_text)
            time.sleep(0.01)
            white_x, white_y = None, None
            if process is None:
                white_x, white_y = empty_pixel_process(state=state)
            if (white_x is not None and white_y is not None and math.isfinite(white_x) and math.isfinite(white_y)):
                page.mouse.click(white_x, white_y)
                time.sleep(0.1)
                new_page_count = len(context.pages)
                if new_page_count > page_count:
                    all_pages = context.pages
                    all_pages[-1].close()
    elif action == "click" or action == "save" or action =="delete_and_click":
        page.mouse.click(page_x, page_y)
        time.sleep(0.1)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        white_x, white_y = None, None
        if process is None:
            white_x, white_y = empty_pixel_process(state=state)
        if (white_x is not None and white_y is not None and math.isfinite(white_x) and math.isfinite(white_y)):
            page.mouse.click(white_x, white_y)
            time.sleep(0.1)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()

    elif action == "arrow":
        current_option = current_answer[1]
        desired_option = current_answer[2]
        if current_option is not None and desired_option is not None:
            option_difference = desired_option - current_option
            if option_difference == 0:
                time.sleep(0.5)
                pyautogui.hotkey("enter")

            elif option_difference > 0:
                for i in range(option_difference):
                    pyautogui.hotkey("down")                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              
                    time.sleep(0.1)
                time.sleep(0.5)
                pyautogui.hotkey("down")
            else:
                for i in range(abs(option_difference)):
                    pyautogui.hotkey("up")
                    time.sleep(0.1)
                time.sleep(0.5)
                pyautogui.hotkey("enter")

    elif action == "white_pixel":
        white_x, white_y = empty_pixel_process(state=state)
        if (white_x is not None and white_y is not None and math.isfinite(white_x) and math.isfinite(white_y)):
            page.mouse.click(white_x, white_y)
        pyautogui.moveTo(0, 0)
    elif action == "extra_steps":
        pyautogui.moveTo(0, 0)
        current_question = current_answer[2] if len(current_answer ) > 2 else None
        old_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight); }""")
        if old_page_height != full_page_height:
            print("used find icon for time")
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
        page.mouse.click(page_x, page_y)
        before_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
        before_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
        for i in range(500):
            page.keyboard.press("ArrowRight")
        for i in range(500):
            page.keyboard.press("Backspace")
        encoded_bytes, old_page_width, old_page_height = screenshot_process(state=state)
        do_not_use_bytes, boxes_details, do_not_use1, do_not_use2 = omniparser_process(state=state)
        complete, state = shortcut_process(current_answer=current_answer, old_encoded_bytes=encoded_bytes, old_boxes_details=boxes_details, old_page_height=old_page_height, cut_off_height=page_y, state=state)
        if not complete:
            white_x, white_y = empty_pixel_process(state=state)
            if white_x is not None and white_y is not None:
                page.mouse.click(white_x, white_y)
                after_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
                after_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
                if before_height != after_height or before_width != after_width:
                    print(f"used find icon after white x and white y")
                    encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
                    page.mouse.click(page_x, page_y)
            old_encoded_bytes, old_page_width, old_page_height = screenshot_process(state=state)
            do_not_use_bytes, old_boxes_details, do_not_use1, do_not_use2 = omniparser_process(encoded_bytes=old_encoded_bytes, state=state)
            page.mouse.click(page_x, page_y)
            time.sleep(1)
            pyautogui.hotkey("down")
            encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
            new_page_count = len(context.pages)
            if new_page_count > page_count:
                all_pages = context.pages
                all_pages[-1].close()
            state = extra_steps_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_width=old_page_width, old_page_height=old_page_height, page_x=page_x, page_y=page_y, cut_off_height=page_y, state=state)
    elif action == "time":
        current_question = current_answer[2] if len(current_answer ) > 2 else None
        current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
        if current_height != full_page_height:
            print("used find icon for time")
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
        page.mouse.click(page_x, page_y)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        state = time_process(current_question=current_question, full_page_width=current_height, page_x=page_x, page_y=page_y, state=state)
    elif action == "exit":
        page.mouse.click(page_x, page_y)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            page_difference = new_page_count - page_count
            for i in range(page_difference):
                all_pages = context.pages
                all_pages[-1].close()

    elif action == "upload_resume":
        pyautogui.moveTo(0, 0)
        current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")

        if current_height != full_page_height:
            print("used find icon for upload resume")
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)

        if (page_x is not None and page_y is not None and math.isfinite(page_x) and math.isfinite(page_y)):
            page.mouse.click(page_x, page_y)

            new_page_count = len(context.pages)
            if new_page_count > page_count:
                all_pages = context.pages
                all_pages[-1].close()

            state = upload_resume_process(current_answer=current_answer, state=state)

    elif action == "upload_cover_letter":
        pyautogui.moveTo(0, 0)
        current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")

        if current_height != full_page_height:
            print("used find icon for upload cover letter")
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)

        if (page_x is not None and page_y is not None and math.isfinite(page_x) and math.isfinite(page_y)):
            page.mouse.click(page_x, page_y)

            new_page_count = len(context.pages)
            if new_page_count > page_count:
                all_pages = context.pages
                all_pages[-1].close()

            state = upload_cover_letter_process(current_answer=current_answer, state=state)
    elif action == "markdown":
        pyautogui.moveTo(0, 0)
        time.sleep(1)
        current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
        if current_height != full_page_height:
            print("used find icon for markdown")
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
        page.mouse.click(page_x, page_y)
        time.sleep(0.1)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        time.sleep(1)
        pyautogui.press("down")
        time.sleep(3)
        state = markdown_process(current_answer=current_answer, ai_answers=ai_answers, state=state)
        time.sleep(5)
    elif action == "click_and_view":
        if len(current_answer) > 2:
            current_question = current_answer[2]
            click_and_view_questions = state.get("click_and_view_questions") or []
            click_and_view_questions.append(current_question)
            state["click_and_view_questions"] = click_and_view_questions
        current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
        if current_height == full_page_height:
            print("height is equal in click and view")
        if current_height != full_page_height:
            print("used find icon for click and view")
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
        page.mouse.click(page_x, page_y)
        time.sleep(0.1)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        current_click_and_view_count = state.get("current_click_and_view_count")
        print(f"current click and view count: {current_click_and_view_count}")
        if current_click_and_view_count:
            current_click_and_view_count += 1
        else:
            current_click_and_view_count = 1
        state["current_click_and_view_count"] = current_click_and_view_count
        print(f"new click and view count: {current_click_and_view_count}")
        if click_and_view_count and click_and_view_count == current_click_and_view_count:
            print("sending to click and view process")
            current_questions = state.get("click_and_view_questions") or []
            state = click_and_view_process(current_questions=current_questions,state=state)
    elif action == "search":
        pyautogui.moveTo(0, 0)
        page.mouse.click(page_x, page_y)
        current_question = current_answer[2]
        all_text = current_answer[-1]
        current_text = all_text[0]
        for i in range(1000):
            page.keyboard.press("Backspace")
        page.keyboard.type(current_text)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        state = search_process(all_text=all_text, current_question=current_question, ai_answers=ai_answers, state=state)
    elif action == "add_more":
        current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
        if current_height != full_page_height:
            print("used find icon for add more")
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
        page.mouse.click(page_x, page_y)
        time.sleep(0.1)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()
        white_x, white_y = empty_pixel_process(state=state)
        if (white_x is not None and white_y is not None and math.isfinite(white_x) and math.isfinite(white_y)):
            page.mouse.click(white_x, white_y)
            time.sleep(0.1)
        new_page_count = len(context.pages)
        if new_page_count > page_count:
            all_pages = context.pages
            all_pages[-1].close()     
    elif action == "submit" or action == "cookies":
        try:
            current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.documentElement.scrollHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
            if current_height == full_page_height:
                print("height is equal in the submit action")
            if current_height != full_page_height:
                print("used find icon for submit")
                encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state, viewport=True)
            with page.expect_popup() as new_page:
                page.mouse.click(page_x, page_y)
            new_page = new_page.value
            new_page.wait_for_load_state("domcontentloaded")
            url = new_page.url
            state["current_page"] = {
                "page": new_page,
                "url": url
            }
            time.sleep(5)
            return state
        except Exception:
            page.wait_for_load_state("domcontentloaded")
            time.sleep(5)
            return state
    time.sleep(1)
    print(f"all pages: {context.pages}")
    new_page_count = len(context.pages)
    print(f"page count: {page_count}")
    print(f"new page count: {new_page_count}")
    delete_count = new_page_count - page_count
    print(f"delete count: {delete_count}")
    if delete_count != 0:
        while new_page_count > page_count:
            all_pages = context.pages
            print(f"all pages: {all_pages}")
            all_pages[-1].close()
            time.sleep(0.5)
            print(f"new all pages: {context.pages}")
            new_page_count = len(context.pages)
    return state

def row_change(matrix_image1, matrix_image2):
    for i in range(len(matrix_image1)):
        matrix_width1 = matrix_image1[i]
        matrix_width2 = matrix_image2[i]
        for l in range(len(matrix_width1)):
            elem1 = matrix_width1[l]
            elem2 = matrix_width2[l]
            for j in range(len(elem1)):
                num1 = elem1[j]
                num2 = elem2[j]
                if num1 != num2:
                    print(f"Row: {i+1}")
                    print(elem1)
                    print(elem2)
                    return i+1
    return None

def pixel_image_cropping(encoded_bytes1: str, encoded_bytes2: str, full_page_width=None, top_height1=None, bottom_height1=None, top_height2=None, bottom_height2=None):

    decoded_bytes = base64.b64decode(encoded_bytes1.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image1 = Image.open(buffer)
    image1_width, image1_height = image1.size
    image1_matrix = np.array(image1)

    decoded_bytes = base64.b64decode(encoded_bytes2.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image2 = Image.open(buffer)
    image2_width, image2_height = image2.size
    image2_matrix = np.array(image2)

    if full_page_width is None:
        full_page_width = image2_width

    # FULL IMAGE PIXEL COMPARISON

    if top_height1 is None:

        cut_off_top_height = None
        cut_off_bottom_height = None

        comparison_height = min(image1_height, image2_height)

        for i in range(comparison_height):
            image1_row = image1_matrix[i]
            image2_row = image2_matrix[i]

            if not np.array_equal(image1_row, image2_row):
                cut_off_top_height = i
                break

        for i in range(comparison_height - 1, -1, -1):
            image1_row = image1_matrix[i]
            image2_row = image2_matrix[i]

            if not np.array_equal(image1_row, image2_row):
                cut_off_bottom_height = i + 1
                break

        if cut_off_top_height is None or cut_off_bottom_height is None:
            return encoded_bytes2, None, None

    # BOUNDING BOX ANCHOR PIXEL COMPARISON

    else:

        cut_off_top_height = top_height2
        cut_off_bottom_height = bottom_height2

        if any(
            value is None
            for value in (
                top_height1,
                top_height2,
                bottom_height1,
                bottom_height2
            )
        ):
            return encoded_bytes2, None, None

        top_steps = min(
            image1_height - top_height1,
            image2_height - top_height2
        )

        for offset in range(top_steps):
            image1_row = image1_matrix[top_height1 + offset]
            image2_row = image2_matrix[top_height2 + offset]

            if not np.array_equal(image1_row, image2_row):
                cut_off_top_height = top_height2 + offset
                break

        bottom_steps = min(
            bottom_height1 + 1,
            bottom_height2 + 1
        )

        for offset in range(bottom_steps):
            image1_row = image1_matrix[bottom_height1 - offset]
            image2_row = image2_matrix[bottom_height2 - offset]

            if not np.array_equal(image1_row, image2_row):
                cut_off_bottom_height = bottom_height2 - offset + 1
                break

    cut_off_top_height = max(0, min(image2_height, cut_off_top_height))
    cut_off_bottom_height = max(0, min(image2_height, cut_off_bottom_height))

    if cut_off_top_height >= cut_off_bottom_height:
        return encoded_bytes2, None, None

    cropped_image = image2.crop((0, cut_off_top_height, min(full_page_width, image2_width), cut_off_bottom_height))

    buffer = io.BytesIO()
    cropped_image.save(buffer, format="PNG")

    decoded_bytes = buffer.getvalue()
    encoded_bytes = base64.b64encode(decoded_bytes).decode("utf-8")

    return encoded_bytes, cut_off_top_height, cut_off_bottom_height


def cropped_image_process(encoded_bytes1: str, encoded_bytes2: str, boxes_details1: list[dict], boxes_details2: list[dict], cut_off_height: int, full_page_width: int, old_page_height: int, state: ApplicationState):
    decoded_bytes = base64.b64decode(encoded_bytes1.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image1 = Image.open(buffer)
    image1_width, image1_height = image1.size
    image1_matrix = np.array(image1)

    decoded_bytes = base64.b64decode(encoded_bytes2.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image2 = Image.open(buffer)
    image2_width, image2_height = image2.size
    image2_matrix = np.array(image2)

    page = state["current_page"]["page"]

    current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
    if current_height != old_page_height:

        above_list1 = []
        below_list1 = []
        above_list2 = []
        below_list2 = []

        for i in range(len(boxes_details1)):
            current_box = boxes_details1[i]
            content = current_box["content"]
            bbox = current_box["bbox"]

            current_box_height = old_page_height * (
                (bbox[1] + bbox[3]) / 2
            )

            if current_box_height > cut_off_height:
                below_list1.append([current_box_height, content, current_box])
            else:
                above_list1.append([current_box_height, content, current_box])

        for l in range(len(boxes_details2)):
            current_box = boxes_details2[l]
            content = current_box["content"]
            bbox = current_box["bbox"]

            current_box_height = current_height * ((bbox[1] + bbox[3]) / 2)

            if current_box_height > cut_off_height:
                below_list2.append([current_box_height, content, current_box])
            else:
                above_list2.append([current_box_height, content, current_box])

        below_list1.sort(key=lambda x: x[0])
        below_list2.sort(key=lambda x: x[0])
        above_list1.sort(key=lambda x: x[0], reverse=True)
        above_list2.sort(key=lambda x: x[0], reverse=True)

        top_height1 = None
        top_height2 = None
        bottom_height1 = None
        bottom_height2 = None

        top_finished = False
        bottom_finished = False

        # TOP BOUNDING BOX MATCHING

        for i in range(len(above_list1)):
            if top_finished:
                break

            first_content = above_list1[i][1]

            for l in range(len(above_list2)):
                if top_finished:
                    break

                second_content = above_list2[l][1]

                if first_content == second_content:
                    first_box = above_list1[i][2]
                    second_box = above_list2[l][2]

                    temp_top_height1 = round(image1_height * ((first_box["bbox"][1] + first_box["bbox"][3]) / 2))

                    temp_top_height2 = round(image2_height * ((second_box["bbox"][1] + second_box["bbox"][3]) / 2))

                    temp_top_height1 = max(0, min(image1_height - 1, temp_top_height1))
                    temp_top_height2 = max(0, min(image2_height - 1, temp_top_height2))

                    first_row = image1_matrix[temp_top_height1]
                    second_row = image2_matrix[temp_top_height2]

                    if np.array_equal(first_row, second_row):
                        top_height1 = temp_top_height1
                        top_height2 = temp_top_height2
                        top_finished = True
                        break

                    start = max(0, temp_top_height2 - 5)
                    end = min(image2_height, temp_top_height2 + 6)

                    for j in range(start, end):
                        second_row = image2_matrix[j]

                        if np.array_equal(first_row, second_row):
                            top_height1 = temp_top_height1
                            top_height2 = j
                            top_finished = True
                            break

        # BOTTOM BOUNDING BOX MATCHING

        for i in range(len(below_list1)):
            if bottom_finished:
                break

            first_content = below_list1[i][1]

            for l in range(len(below_list2)):
                if bottom_finished:
                    break

                second_content = below_list2[l][1]

                if first_content == second_content:
                    first_box = below_list1[i][2]
                    second_box = below_list2[l][2]

                    temp_bottom_height1 = round(image1_height * ((first_box["bbox"][1] + first_box["bbox"][3]) / 2))

                    temp_bottom_height2 = round(image2_height * ((second_box["bbox"][1] + second_box["bbox"][3]) / 2))

                    temp_bottom_height1 = max(0, min(image1_height - 1, temp_bottom_height1))

                    temp_bottom_height2 = max(0, min(image2_height - 1, temp_bottom_height2))

                    first_row = image1_matrix[temp_bottom_height1]
                    second_row = image2_matrix[temp_bottom_height2]

                    if np.array_equal(first_row, second_row):
                        bottom_height1 = temp_bottom_height1
                        bottom_height2 = temp_bottom_height2
                        bottom_finished = True
                        break

                    start = max(0, temp_bottom_height2 - 5)
                    end = min(image2_height, temp_bottom_height2 + 6)

                    for j in range(start, end):
                        second_row = image2_matrix[j]

                        if np.array_equal(first_row, second_row):
                            bottom_height1 = temp_bottom_height1
                            bottom_height2 = j
                            bottom_finished = True
                            break

        # CALL PIXEL IMAGE CROPPING WITH MATCHED ANCHORS

        if (top_finished and bottom_finished and top_height1 < bottom_height1 and top_height2 < bottom_height2):
            return pixel_image_cropping(
                encoded_bytes1=encoded_bytes1,
                encoded_bytes2=encoded_bytes2,
                full_page_width=full_page_width,
                top_height1=top_height1,
                bottom_height1=bottom_height1,
                top_height2=top_height2,
                bottom_height2=bottom_height2
            )

        # FALLBACK WHEN BOUNDING BOX MATCHING FAILS

        return pixel_image_cropping(
            encoded_bytes1=encoded_bytes1,
            encoded_bytes2=encoded_bytes2,
            full_page_width=full_page_width
        )

    else:
        print("going through pixel process normally")

        return pixel_image_cropping(
            encoded_bytes1=encoded_bytes1,
            encoded_bytes2=encoded_bytes2,
            full_page_width=full_page_width
        )

def compare_pixel(encoded_bytes1: str, encoded_bytes2: str):
    decoded_bytes1 = base64.b64decode(encoded_bytes1.encode("utf-8"))
    buffer1 = io.BytesIO(decoded_bytes1)
    image1 = Image.open(buffer1).convert("RGB")
    image1_width, image1_height = image1.size

    decoded_bytes2 = base64.b64decode(encoded_bytes2.encode("utf-8"))
    buffer2 = io.BytesIO(decoded_bytes2)
    image2 = Image.open(buffer2).convert("RGB")
    image2_width, image2_height = image2.size

    if image1_width != image2_width or image1_height != image2_height:
        return False

    image1_array = np.array(image1)
    image2_array = np.array(image2)

    return bool(np.array_equal(image1_array, image2_array))


def expand_image(encoded_bytes: str, state: ApplicationState):
    # STEP 1: Decode and preserve the original image.
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    original_image = Image.open(io.BytesIO(decoded_bytes)).convert("RGB")

    width, height = original_image.size

    left_padding = 0
    top_padding = 0

    expanded_width = max(1500, width)
    expanded_height = max(100, height)

    # STEP 2: Expand the image if necessary.
    if width < 2000 or height < 300:
        background_color = original_image.getpixel((0, height // 2))

        left_padding = (expanded_width - width) // 2
        top_padding = (expanded_height - height) // 2

        expanded_image = Image.new(
            "RGB",
            (expanded_width, expanded_height),
            background_color
        )

        expanded_image.paste(
            original_image,
            (left_padding, top_padding)
        )

        buffer = io.BytesIO()
        expanded_image.save(buffer, format="PNG")

        processing_encoded_bytes = base64.b64encode(
            buffer.getvalue()
        ).decode("utf-8")

    else:
        processing_encoded_bytes = encoded_bytes

    # STEP 3: Send the expanded image to OmniParser.
    data = {
        "image_input": processing_encoded_bytes,
        "box_threshold": 0.05,
        "iou_threshold": 0.10,
        "use_paddleocr": True,
        "imgsz": 640
    }

    response = requests.post(
        "http://127.0.0.1:8000/image_process",
        json=data,
        timeout=180
    )

    state["total_omniparser_calls"] += 1

    print(
        f"total omniparser calls: "
        f"{state['total_omniparser_calls']}"
    )

    response.raise_for_status()

    response_data = response.json()
    boxes_details = response_data["boxes_details"]

    # STEP 4: Restore bounding boxes to original image coordinates.
    restored_boxes_details = []

    for box in boxes_details:
        box = box.copy()

        if "bbox" not in box:
            continue

        x1, y1, x2, y2 = box["bbox"]

        # Convert normalized expanded-image coordinates
        # back to normalized original-image coordinates.
        x1 = (x1 * expanded_width - left_padding) / width
        y1 = (y1 * expanded_height - top_padding) / height
        x2 = (x2 * expanded_width - left_padding) / width
        y2 = (y2 * expanded_height - top_padding) / height

        # Clip coordinates to original image boundaries.
        x1 = max(0.0, min(1.0, x1))
        y1 = max(0.0, min(1.0, y1))
        x2 = max(0.0, min(1.0, x2))
        y2 = max(0.0, min(1.0, y2))

        # Skip boxes entirely outside the original image.
        if x2 <= x1 or y2 <= y1:
            continue

        box["bbox"] = [x1, y1, x2, y2]

        # Remove any old ID field.
        box.pop("id", None)

        restored_boxes_details.append(box)

    # STEP 5: Sort all elements globally by Y, then X.
    restored_boxes_details.sort(
        key=lambda box: (
            box["bbox"][1],
            box["bbox"][0]
        )
    )

    # STEP 6: Renumber the actual icon field sequentially.
    for index, box in enumerate(restored_boxes_details):
        box["icon"] = index

    # STEP 7: Verify sequential icon numbering.
    icons = [
        box["icon"]
        for box in restored_boxes_details
    ]

    assert icons == list(range(len(restored_boxes_details))), (
        "OmniParser icon numbering is not sequential."
    )

    # STEP 8: Prepare bounding boxes and labels.
    xyxy = []
    labels = []

    for box in restored_boxes_details:
        x1, y1, x2, y2 = box["bbox"]

        xyxy.append([
            x1 * width,
            y1 * height,
            x2 * width,
            y2 * height
        ])

        labels.append(str(box["icon"]))

    # STEP 9: Draw bounding boxes on the ORIGINAL image.
    annotated_frame = np.asarray(original_image).copy()

    if xyxy:
        detections = sv.Detections(
            xyxy=np.asarray(xyxy, dtype=np.float32)
        )

        box_annotator = BoxAnnotator(
            text_scale=0.2,
            text_padding=2,
            text_thickness=2,
            thickness=1,
            avoid_overlap=True
        )

        annotated_frame = box_annotator.annotate(
            scene=annotated_frame,
            detections=detections,
            labels=labels,
            image_size=(width, height)
        )

    # STEP 10: Encode the annotated original image.
    annotated_image = Image.fromarray(annotated_frame)

    output_buffer = io.BytesIO()
    annotated_image.save(output_buffer, format="PNG")

    annotated_encoded_bytes = base64.b64encode(
        output_buffer.getvalue()
    ).decode("utf-8")

    # STEP 11: Return the annotated image and restored boxes.
    return annotated_encoded_bytes, restored_boxes_details

def check_search_options(old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, cropped_encoded_bytes: str, old_cropped_boxes_details: list[dict], list_text: list[str], state: ApplicationState):
    page = state["current_page"]["page"]

    if not list_text:
        return False, [], state

    def combine_text(boxes_details, search_text):
        search_text = normalize_text(search_text)

        reorganized_elements = sorted(boxes_details, key=lambda current_box: (current_box["bbox"][0], current_box["bbox"][1]))

        combined_text = ""

        for current_box in reorganized_elements:
            content = normalize_text(current_box["content"])

            if not content:
                continue

            combined_text += content

        if search_text:
            combined_text = combined_text.replace(search_text, "", 1)

        return combined_text

    def replace_search_text(text):
        page.keyboard.press("ControlOrMeta+A")
        page.keyboard.press("Backspace")

        if text:
            page.keyboard.type(text)

    original_text = combine_text(boxes_details=old_cropped_boxes_details, search_text="")

    search_options = [list_text[0], "ca"] + [
        text for text in list_text[1:]
        if text.lower() != "ca"
    ]

    for i in range(len(search_options)):
        current_search = search_options[i]

        print(f"Checking search option: {current_search}")

        if page.is_closed():
            print("Page closed during check_search_options.")

            remaining_options = [
                text for text in search_options[i:]
                if text.lower() != "ca"
            ]

            return False, remaining_options, state

        encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)

        if full_page_height == old_page_height:
            cropped_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(encoded_bytes1=old_encoded_bytes, encoded_bytes2=encoded_bytes)
        else:
            do_not_use_bytes, current_boxes_details, full_page_width, full_page_height = omniparser_process(state=state)

            cropped_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(encoded_bytes1=old_encoded_bytes, boxes_details1=old_boxes_details, encoded_bytes2=encoded_bytes, boxes_details2=current_boxes_details, cut_off_height=cut_off_height, full_page_width=full_page_width, old_page_height=old_page_height, state=state)

        expanded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(encoded_bytes=cropped_bytes, state=state)

        current_text = combine_text(boxes_details=boxes_details, search_text=current_search)

        if not compare_text(text1=original_text, text2=current_text):
            print(f"Search options changed for: {current_search}")

            remaining_options = [
                text for text in search_options[i:]
                if text.lower() != "ca"
            ]

            if current_search.lower() == "ca":
                if remaining_options:
                    replace_search_text(remaining_options[0])
                else:
                    replace_search_text("")

            return False, remaining_options, state

        if i < len(search_options) - 1:
            replace_search_text(search_options[i + 1])

    replace_search_text(list_text[0])
    time.sleep(0.1)
    print("used enter inside check search options")
    page.keyboard.press("Enter")

    print("Search options check completed.")

    return True, [], state

def check_used_enter_search_options(
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    cropped_encoded_bytes: str,
    old_cropped_boxes_details: list[dict],
    list_text: list[str],
    state: ApplicationState,
    backup_options: bool = False
):
    page = state["current_page"]["page"]

    if not list_text:
        return False, True, [], state

    def combine_text(boxes_details, search_text=None):
        reorganized_elements = sorted(
            boxes_details,
            key=lambda current_box: (
                current_box["bbox"][0],
                current_box["bbox"][1]
            )
        )

        combined_text = ""

        for current_box in reorganized_elements:
            content = normalize_text(current_box["content"])

            if not content:
                continue

            combined_text += content

        if search_text:
            search_text = normalize_text(search_text)
            combined_text = combined_text.replace(search_text, "", 1)

        return combined_text

    def replace_search_text(text):
        page.keyboard.press("ControlOrMeta+A")
        page.keyboard.press("Backspace")

        if text:
            page.keyboard.type(text)

    def get_remaining_options(start_index):
        return [
            text for text in list_text[start_index:]
            if text.lower() != "ca"
        ]

    def get_cropped_boxes():
        encoded_bytes, full_page_width, full_page_height = (
            screenshot_process(state=state)
        )

        if full_page_height == old_page_height:
            cropped_bytes, min_cut_off_height, max_cut_off_height = (
                pixel_image_cropping(
                    encoded_bytes1=old_encoded_bytes,
                    encoded_bytes2=encoded_bytes
                )
            )

        else:
            (
                do_not_use_bytes,
                current_boxes_details,
                full_page_width,
                full_page_height
            ) = omniparser_process(state=state)

            cropped_bytes, min_cut_off_height, max_cut_off_height = (
                cropped_image_process(
                    encoded_bytes1=old_encoded_bytes,
                    boxes_details1=old_boxes_details,
                    encoded_bytes2=encoded_bytes,
                    boxes_details2=current_boxes_details,
                    cut_off_height=cut_off_height,
                    full_page_width=full_page_width,
                    old_page_height=old_page_height,
                    state=state
                )
            )

        expanded_bytes, boxes_details, _, _ = omniparser_process(
            encoded_bytes=cropped_bytes,
            state=state
        )

        return boxes_details

    original_text = combine_text(
        boxes_details=old_cropped_boxes_details
    )

    used_enter = True

    start_index = 0 if backup_options else 1

    remaining_options = get_remaining_options(start_index)

    # First check "ca" by automatically pressing Enter.
    search_text = "ca"

    print(f"Checking search option with Enter: {search_text}")

    replace_search_text(search_text)
    time.sleep(0.1)

    page.keyboard.press("Enter")
    time.sleep(0.1)

    boxes_details = get_cropped_boxes()

    combined_text = combine_text(
        boxes_details=boxes_details
    )

    # Verify that "ca" successfully appeared.
    if normalize_text(search_text) not in combined_text:
        print("Search text 'ca' did not appear.")
        return False, False, remaining_options, state

    current_text = combine_text(
        boxes_details=boxes_details,
        search_text=search_text
    )

    # Check if options appeared after pressing Enter with "ca".
    if not compare_text(
        text1=original_text,
        text2=current_text
    ):
        print(f"Search options appeared with Enter: {search_text}")

        # Remove "ca" and enter the next available search.
        if remaining_options:
            replace_search_text(remaining_options[0])
            time.sleep(0.1)
            page.keyboard.press("Enter")
            time.sleep(0.1)
        else:
            replace_search_text("")

        return True, True, remaining_options, state

    # Continue the normal alternating search process.
    for i in range(start_index, len(list_text)):
        search_text = list_text[i]

        if search_text.lower() == "ca":
            continue

        print(f"Checking search option: {search_text}")

        # Type the next search.
        replace_search_text(search_text)
        time.sleep(0.1)

        # Check the page before pressing Enter.
        boxes_details = get_cropped_boxes()

        combined_text = combine_text(
            boxes_details=boxes_details
        )

        # Verify that the search was successfully typed.
        if normalize_text(search_text) not in combined_text:
            print(f"Search text did not appear: {search_text}")

            remaining_options = get_remaining_options(i)

            return False, False, remaining_options, state

        current_text = combine_text(
            boxes_details=boxes_details,
            search_text=search_text
        )

        # Check if options appeared without pressing Enter.
        if not compare_text(
            text1=original_text,
            text2=current_text
        ):
            print(f"Search options appeared without Enter: {search_text}")

            remaining_options = get_remaining_options(i)

            return True, False, remaining_options, state

        # Press Enter and check again.
        page.keyboard.press("Enter")
        time.sleep(0.1)

        boxes_details = get_cropped_boxes()

        current_text = combine_text(
            boxes_details=boxes_details,
            search_text=search_text
        )

        # Check if options appeared after pressing Enter.
        if not compare_text(
            text1=original_text,
            text2=current_text
        ):
            print(f"Search options appeared with Enter: {search_text}")

            remaining_options = get_remaining_options(i)

            return True, True, remaining_options, state

    # Restore the original search.
    replace_search_text(list_text[0])
    time.sleep(0.1)
    page.keyboard.press("Enter")

    print("No search options appeared.")

    return False, used_enter, [], state

def check_used_enter(
    current_answer: list,
    list_text: list[str],
    before_text: str,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]

    if len(list_text) == 0:
        return False, False, [], state

    encoded_bytes, full_page_width, full_page_height = screenshot_process(
        state=state
    )

    if full_page_height == old_page_height:

        print("used pixel image cropping inside of check used enter")

        encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
            encoded_bytes1=old_encoded_bytes,
            encoded_bytes2=encoded_bytes
        )

    else:

        print("used cropped image process inside of check used enter")

        do_not_use, boxes_details, full_page_width1, full_page_height1 = omniparser_process(
            encoded_bytes=encoded_bytes,
            state=state
        )

        encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(
            encoded_bytes1=old_encoded_bytes,
            boxes_details1=old_boxes_details,
            old_page_height=old_page_height,
            encoded_bytes2=encoded_bytes,
            boxes_details2=boxes_details,
            cut_off_height=cut_off_height,
            full_page_width=full_page_width,
            state=state
        )

    encoded_bytes, boxes_details, full_page_width2, full_page_height2 = omniparser_process(
        encoded_bytes=encoded_bytes,
        state=state
    )
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    image.show()

    page.keyboard.press("Enter")
    time.sleep(4)

    encoded_bytes2, full_page_width, full_page_height = screenshot_process(
        state=state
    )

    if full_page_height == old_page_height:

        print("used pixel image cropping inside of check used enter")

        encoded_bytes2, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
            encoded_bytes1=old_encoded_bytes,
            encoded_bytes2=encoded_bytes2
        )

    else:

        print("used cropped image process inside of check used enter")

        do_not_use, boxes_details, full_page_width1, full_page_height1 = omniparser_process(
            encoded_bytes=encoded_bytes2,
            state=state
        )

        encoded_bytes2, min_cut_off_height, max_cut_off_height = cropped_image_process(
            encoded_bytes1=old_encoded_bytes,
            boxes_details1=old_boxes_details,
            old_page_height=old_page_height,
            encoded_bytes2=encoded_bytes2,
            boxes_details2=boxes_details,
            cut_off_height=cut_off_height,
            full_page_width=full_page_width,
            state=state
        )

    encoded_bytes2, boxes_details, full_page_width2, full_page_height2 = omniparser_process(
        encoded_bytes=encoded_bytes2,
        state=state
    )
    decoded_bytes = base64.b64decode(encoded_bytes2.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    image.show()

    page_elements = []

    for i in range(len(boxes_details)):

        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]

        coordinates = [
            round(bbox[0], 4),
            round(bbox[1], 4),
            round(bbox[2], 4),
            round(bbox[3], 4)
        ]

        content = current_box["content"]

        page_elements.append([
            icon,
            box_type,
            coordinates,
            content
        ])

    body_text = page.locator("body").inner_text() or ""

    prompt = f"""
You're an AI Applicant Helper in the check used enter process.

Your job is to determine whether pressing Enter is a valid way
to search for options inside of the current question.

You will only be looking at the current question and no other
questions.

Current Question: {current_answer}

List of Searches: {list_text}

Original Search Text: {list_text[0]}

Page Elements Format:
[icon, type, coordinates, content]

Page Elements: {page_elements}

Before Text: {before_text}

Current Text: {body_text}

You have 6 goals:

1. Determine whether pressing Enter caused an error.
2. Determine whether pressing Enter automatically selected
   an option instead of searching.
3. Determine if options/dropdown options are shown in image 1.
4. Determine if options/dropdown options are shown in image 2.
3. Determine whether valid dropdown options are currently shown.
4. Find the icon that will allow us to enter our search text again.


OPTIONS SHOWN SUBPROCESS:

1. Look at Image 1 and see if the current question has options/dropdown options
- If they do have options/dropdown options mark that image1_options as True
- If they do not have options/dropdown options mark image1_options as False

2. Look at Image 2 and see if the current question has options/dropdown options
- If they do have options/dropdown options mark that image2_options as True
- If they do not have options/dropdown options mark image2_options as False


ERROR DETECTION SUBPROCESS:

1. Look at the Before Text and Current Text.

2. Determine whether pressing Enter caused a new validation
   error for the current question.

3. If the same error was already present in the Before Text,
   do not consider it a new error.

4. If a new error appeared in the Current Text that was not
   present in the Before Text, mark caused_error as True.

5. Do not consider errors from unrelated questions.


AUTOMATIC SELECTION SUBPROCESS:

1. We originally entered the following text:

   {list_text[0]}

2. Look at the screenshot and Page Elements to determine
   whether the original search text is still inside of the
   search input.

3. Sometimes pressing Enter automatically selects the first
   available dropdown option instead of performing a search.

4. If pressing Enter automatically selected an option, mark
   caused_error as True and options_shown as False.

5. Signs that an option was automatically selected include:

   - The original search text was replaced by a selected option.
   - The search input is now empty and a selected option appeared.
   - A selected item, tag, chip, or value appeared.

1. Determine whether actual selectable dropdown options
   are currently shown for the current question.

2. Do not confuse any of the following with dropdown options:

   - The original search text inside of the input.
   - Previously selected answers.
   - Placeholder text.
   - Search instructions.
   - Loading indicators.
   - No results found messages.
   - Validation errors.
   - Options belonging to other questions.
   - Text elsewhere on the page.

3. If valid dropdown options are shown and the original
   search text is still inside of the search input,
   mark options_shown as True.

4. If no valid dropdown options are shown, mark
   options_shown as False.

5. If caused_error is True, options_shown must be False.

6. Do not mark options_shown as True simply because
   additional text appeared on the page.

7. If you cannot confirm that the original search text
   remains inside of the search input, do not mark
   options_shown as True.


SEARCH INPUT RECOVERY SUBPROCESS:

1. If options_shown is False, always find the icon that will
   allow us to enter the search text again, regardless of
   whether caused_error is True or False.

2. If an option was automatically selected, find the
   appropriate search input or control that will allow
   us to search again.

3. Only choose an icon belonging to the current question.

4. Do not choose a dropdown option.

5. Do not choose an unrelated question.

6. If the search input is still available and can be
   clicked, return the icon of the search input, even
   if the search input is already focused.

7. If the search input is closed, return the icon that
   will reopen the search input.

8. If there is no appropriate icon available, return -1.

9. If options_shown is True, return -1 for the icon.

10. If caused_error is True, we will use the icon to click
    the search input and reenter the original search text.
    We will not press Enter after reentering the text.

11. If options_shown is False and caused_error is False,
    we will use the icon to click the search input and
    enter the next search text inside of the List of Searches.
    We will then press Enter.

12. If options_shown is False and caused_error is False
    and there are no more searches inside of the List of
    Searches, we will enter the first backup search and
    then press Enter.

13. We will use the delete_and_fill action to click the
    icon and enter the appropriate search text.

14. Your job is only to find the correct icon. Python will
    determine which search text needs to be entered and
    whether we need to press Enter.


BACKUP SEARCHES SUBPROCESS:

1. If options_shown is True, return an empty list for
   backup_searches.

2. If options_shown is False, look at the Current Question,
   List of Searches, and User Profile to determine alternative
   searches.

3. All backup searches must contain exactly ONE WORD.

4. If the List of Searches contains one item, provide two
   alternative backup searches when possible.

5. If the List of Searches contains multiple items, provide
   one alternative search for each item.

6. Do not return searches that have already been attempted.

7. Do not return unrelated searches.


Good Examples:

[Carolina, Charlotte]

[Python, Java, SQL]


Bad Examples:

[North Carolina, University of Charlotte]

[Software Engineering, Computer Science]


EXAMPLE RESPONSE 1:

{{
    "options_shown": True,
    "caused_error": False,
    "backup_searches": [],
    "icon": -1,
    "reason": "The original search text is still inside of the
    search input and valid dropdown options are shown. Pressing
    Enter successfully performed a search."
}}


EXAMPLE RESPONSE 2:

{{
    "options_shown": False,
    "caused_error": False,
    "backup_searches": ["Charlotte", "Carolina"],
    image1_options: False,
    image2_options: True,
    "icon": 12,
    "reason": "The original search text is still inside of the
    search input but no selectable dropdown options appeared.
    No new validation errors were caused. Icon 12 will allow
    us to enter the next search text and press Enter."
}}


EXAMPLE RESPONSE 3:

{{
    "options_shown": False,
    "caused_error": True,
    "backup_searches": ["Charlotte", "Carolina"],
    image1_options: False,
    image2_options: True
    "icon": 12,
    "reason": "Pressing Enter caused a new validation error
    that was not present in the Before Text. Icon 12 will
    allow us to reenter the original search text without
    pressing Enter."
}}


EXAMPLE RESPONSE 4:

{{
    "options_shown": False,
    "caused_error": True,
    "backup_searches": ["Charlotte", "Carolina"],e
    image1_options: False,
    image2_options: True,
    "icon": 8,
    "reason": "Pressing Enter automatically selected a dropdown
    option. The original search text is no longer inside of
    the editable search input. Icon 8 will allow us to reenter
    the original search text without pressing Enter."
}}


EXAMPLE RESPONSE 5:

{{
    "options_shown": False,
    "caused_error": True,
    "backup_searches": ["Python", "Programming"],
    "icon": 14,
    "reason": "Pressing Enter automatically selected a skill
    and created a selected skill tag. Although additional
    dropdown options are visible, the original search text
    is no longer inside of the search input. Icon 14 will
    allow us to reenter the original search text without
    pressing Enter."
}}


USER PROFILE
User Profile: {state["user_profile"]}
"""

    response = check_used_enter_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{encoded_bytes}"
                    }
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{encoded_bytes2}"
                    }
                }
            ]
        }
    ])

    state["total_ai_calls"] += 1

    details = response["raw"]

    new_tokens, model_name = details_process(
        details=details
    )

    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )

    answer = response["parsed"]

    print(f"check used enter answer: {answer}")

    image1_options = answer.get("image1_options", False)
    image2_options = answer.get("image2_options", False)
    caused_error = answer.get("caused_error", False)
    backup_searches = answer.get("backup_searches") or []
    icon = answer.get("icon", -1)

    if image1_options or image2_options:
        backup_searches = []

    if not image2_options:

        action_text = None

        if image1_options:

            if list_text:
                action_text = list_text[0]

                print(f"Reentering original search text: {action_text}")

        elif not image1_options:

            if len(list_text) > 1:

                action_text = list_text[1]

                print(f"No options shown, entering next search text: {action_text}")

            elif len(backup_searches) > 0:

                action_text = backup_searches[0]

                print(f"No remaining searches, entering first backup search: {action_text}")

            else:

                print("No remaining search text or backup searches available")

        if action_text is not None:

            action_complete = False

            # Path 1: Check if the provided icon is valid
            if (
                isinstance(icon, int)
                and not isinstance(icon, bool)
                and 0 <= icon < len(boxes_details)
                and "bbox" in boxes_details[icon]
            ):

                context = state.get("context")
                page_count = len(context.pages)

                new_answer = ["delete_and_fill", icon, action_text]

                current_box = boxes_details[icon].copy()
                current_bbox = current_box["bbox"]

                if min_cut_off_height is None or max_cut_off_height is None:

                    desired_box = current_bbox

                else:

                    new_page_height = max_cut_off_height - min_cut_off_height

                    desired_box = cropped_coordinates_process(
                        min_cut_off_height=min_cut_off_height,
                        full_page_height1=full_page_height,
                        full_page_height2=new_page_height,
                        desired_bbox=current_bbox
                    )

                current_box["bbox"] = desired_box

                print(f"Executing delete_and_fill: {new_answer}")

                state = execute_action(
                    current_answer=new_answer,
                    current_box=current_box,
                    full_page_width=full_page_width,
                    full_page_height=full_page_height,
                    page_count=page_count,
                    process=True,
                    state=state
                )

                action_complete = True

            # Path 2: Find icon if the provided icon is invalid
            else:

                print(f"Invalid icon provided: {icon}")
                print("Going through find icon process")

                found_icon, page_x, page_y, state = find_icon(
                    current_answer=current_answer,
                    state=state
                )

                if page_x is not None and page_y is not None:

                    page = state["current_page"]["page"]

                    page.mouse.click(page_x, page_y)

                    page.keyboard.press("ControlOrMeta+a")
                    page.keyboard.press("Backspace")
                    page.keyboard.type(action_text)

                    action_complete = True

                else:

                    print("Find icon process failed")

            if action_complete:

                time.sleep(1)

                if not image1_options and not caused_error:

                    print(f"Pressing Enter for search text: {action_text}")

                    page.keyboard.press("Enter")

                    time.sleep(1)

    print(f"image1 options: {image1_options}")
    print(f"image2 options: {image2_options}")
    print(f"Caused error: {caused_error}")
    print(f"Backup searches: {backup_searches}")

    return image1_options, image2_options, caused_error, backup_searches, state

def quick_select_process(current_answer: dict, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    active_element = None
    has_type = False

    # Check the main page and all iframes
    for frame in page.frames:
        try:
            has_focus = frame.evaluate("() => document.hasFocus()")

            if not has_focus:
                continue

            focused = frame.locator("select:focus")

            if focused.count() == 1:
                active_element = focused
                has_type = True
                break

        except Exception as e:
            print(f"Quick select focus error: {e}")

    # Second method: JavaScript active element detection
    if not has_type:
        for frame in page.frames:
            try:
                has_type = frame.evaluate("""
                    () => {
                        if (!document.hasFocus()) {
                            return false;
                        }

                        let element = document.activeElement;

                        while (element?.shadowRoot?.activeElement) {
                            element = element.shadowRoot.activeElement;
                        }

                        return element?.tagName.toLowerCase() === "select";
                    }
                """)

                if has_type:
                    focused = frame.locator("select:focus")

                    if focused.count() == 1:
                        active_element = focused
                        break

                    has_type = False

            except Exception as e:
                print(f"Quick select JavaScript focus error: {e}")

    if not has_type or active_element is None:
        return False, state

    total_options = active_element.locator("option").all_text_contents()

    total = []

    for i in range(len(total_options)):
        option_text = total_options[i]

        # Jobvite-specific placeholder filtering
        if "jobvite.com" in page.url:
            if option_text == "Select your location of residence and language":
                option_text = ""
                current_answer.append("This question is mandatory and can not be answered with None")

        total.append({"option": i, "option_text": option_text})

    print(f"total options: {total}")

    if not total_options:
        return False, state

    print(f"total options: {total_options}")
    prompt = f"""

You're an AI Applicant helper in the quick select process.

You're job is to look at the current question, the options available, and the USER PROFILE to answer the question to the best of your ability.
 
 Current Question: {current_answer}
 
 Every option: {total}

Example response 1: {{desired_option: 8, reason: whatever your reason}}

Example response 2: {{desired_option: None, reason: whatever your reason}}
 
USER PROFILE
User Profile: {state["user_profile"]}

"""

    response = quick_select_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                }
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)

    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)

    answer = response["parsed"]
    print(f"quick select process answer: {answer}")
    desired_option = answer.get("desired_option")

    if not isinstance(desired_option, int) or isinstance(desired_option, bool) or desired_option < 0 or desired_option >= len(total_options):
        return False, state

    if active_element.locator("option").nth(desired_option).is_disabled():
        return False, state

    desired_text = total_options[desired_option].strip()

    try:
        active_element.select_option(index=desired_option)
    except Exception:
        print(f"exception happened in quick select process")
        return False, state

    complete, state = review_quick_process(current_answer=current_answer, desired_text=desired_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    return complete, state

def adaptive_select_process(current_answer: dict, total_options: list[str], old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    total = []
    for i in range(len(total_options)):
        total.append({"option": i, "option_text": total_options[i]})

    prompt = f"""

You're an AI Applicant helper in the quick select process.

You're job is to look at the current question, the options available, and the USER PROFILE to answer the question to the best of your ability.
 
 Current Question: {current_answer}
 
 Every option: {total_options}

Example response 1: {{desired_option: 8}}

Example response 2: {{desired_option: None}}
 
USER PROFILE
User Profile: {state["user_profile"]}

"""

    response = quick_select_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                }
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)

    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)

    answer = response["parsed"]
    print(f"adaptive select answer: {answer}")
    desired_option = answer.get("desired_option")
    return desired_option, state

def quick_workable_time_process(current_answer: dict, placeholder: str, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    prompt = f"""
You're an AI Applicant Helper in the quick workable time process.
Here is the Current Question: {current_answer}
Here is the placeholder: {placeholder}

You're job is to look at the current Current Question, placeholder, anad the User Profile to answer the current question with the format that the placeholder.
Only response to the parts that needs to be answered based on the placeholder.

day: int | None
month: int | None
year: int | None

Example 1:
{{
day: None
month: 12
year: 2026

The placeholder showcases MM/YYYY so we are responding with month and year
}}

Example 2:
{{
day: 31
month: 10
year: 2028

The placeholder showcases DD/MM/YYYY so we need to response in all 3 sections in day, month, and year. 
}}

Example 3:
{{
day: None
month: None
year: 2029

The placeholder showcases YYYY so we need to only respond to the year section
}}

User Profile: {state["user_profile"]}
""" 
    response = quick_workable_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"quick workable time answer: {answer}")
    day = answer.get("day")
    month = answer.get("month")
    year = answer.get("year")

def quick_workable_time_process(
    current_answer: dict,
    placeholder: str,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]

    active_element = None
    detection_path = None
    placeholder = None

    # Path 1: Playwright focus
    for frame in page.frames:
        try:
            element = frame.locator("input:focus").first

            if element.count() == 0:
                continue

            current_placeholder = (
                element.get_attribute("placeholder", timeout=1000) or ""
            )

            if "yyyy" in current_placeholder.lower():
                active_element = element.element_handle(timeout=1000)
                placeholder = current_placeholder
                detection_path = "focus"
                break

        except Exception as e:
            print(f"Workable focus error: {e}")

    # Path 2: JavaScript document.activeElement
    if active_element is None:
        for frame in page.frames:
            try:
                element = frame.evaluate_handle("""
                    () => {
                        if (!document.hasFocus()) {
                            return null;
                        }

                        let element = document.activeElement;

                        while (element?.shadowRoot?.activeElement) {
                            element = element.shadowRoot.activeElement;
                        }

                        if (element?.tagName !== "INPUT") {
                            return null;
                        }

                        const placeholder =
                            element.getAttribute("placeholder") || "";

                        if (!placeholder.toLowerCase().includes("yyyy")) {
                            return null;
                        }

                        return element;
                    }
                """).as_element()

                if element is not None:
                    active_element = element
                    placeholder = element.get_attribute("placeholder")
                    detection_path = "activeElement"
                    break

            except Exception as e:
                print(f"Workable activeElement error: {e}")

    # Path 3: JavaScript querySelector
    if active_element is None:
        for frame in page.frames:
            try:
                element = frame.evaluate_handle("""
                    () => {
                        if (!document.hasFocus()) {
                            return null;
                        }

                        const element = document.querySelector("input:focus");

                        if (!element) {
                            return null;
                        }

                        const placeholder =
                            element.getAttribute("placeholder") || "";

                        if (!placeholder.toLowerCase().includes("yyyy")) {
                            return null;
                        }

                        return element;
                    }
                """).as_element()

                if element is not None:
                    active_element = element
                    placeholder = element.get_attribute("placeholder")
                    detection_path = "querySelector"
                    break

            except Exception as e:
                print(f"Workable querySelector error: {e}")

    # All three detection paths failed
    if active_element is None:
        print("Workable time element not found")
        return False, state

    element_id = active_element.get_attribute("id")

    print(f"Workable detection path: {detection_path}")
    print(f"Workable element ID: {element_id}")
    print(f"Workable placeholder: {placeholder}")

    prompt = f"""
You're an AI Applicant Helper in the quick workable time process.
Here is the Current Question: {current_answer}
Here is the placeholder: {placeholder}

You're job is to look at the current Current Question, placeholder, anad the User Profile to answer the current question with the format that the placeholder.
Only response to the parts that needs to be answered based on the placeholder.

day: int | None
month: int | None
year: int | None

Example 1:
{{
day: None
month: 12
year: 2026

The placeholder showcases MM/YYYY so we are responding with month and year
}}

Example 2:
{{
day: 31
month: 10
year: 2028

The placeholder showcases DD/MM/YYYY so we need to response in all 3 sections in day, month, and year. 
}}

Example 3:
{{
day: None
month: None
year: 2029

The placeholder showcases YYYY so we need to only respond to the year section
}}

User Profile: {state["user_profile"]}
"""
    response = quick_workable_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])

    details = response["raw"]

    new_tokens, model_name = details_process(details=details)

    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )

    answer = response["parsed"]

    print(f"quick workable time answer: {answer}")

    day = answer.get("day")
    month = answer.get("month")
    year = answer.get("year")

    # Format the answer based on the placeholder
    formatted_answer = placeholder.upper()

    if "YYYY" in formatted_answer:
        if year is None:
            return False, state

        formatted_answer = formatted_answer.replace(
            "YYYY", f"{year:04d}"
        )

    if "MM" in formatted_answer:
        if month is None:
            return False, state

        formatted_answer = formatted_answer.replace(
            "MM", f"{month:02d}"
        )

    if "DD" in formatted_answer:
        if day is None:
            return False, state

        formatted_answer = formatted_answer.replace(
            "DD", f"{day:02d}"
        )

    print(f"Workable formatted answer: {formatted_answer}")

    # Fill through the successful detection path
    try:
        if detection_path == "focus":
            active_element.fill(
                formatted_answer,
                timeout=2000
            )

            complete = (
                active_element.input_value() == formatted_answer
            )

            if complete:
                return True, state

        # JavaScript path or fallback if fill did not work
        complete = active_element.evaluate("""
            (element, value) => {
                if (!element.isConnected) {
                    return false;
                }

                element.value = value;

                element.dispatchEvent(
                    new Event("input", { bubbles: true })
                );

                element.dispatchEvent(
                    new Event("change", { bubbles: true })
                );

                return element.value === value;
            }
        """, formatted_answer)

        print(f"Workable time complete: {complete}")

        return complete, state

    except Exception as e:
        print(f"Workable time input error: {e}")
        return False, state

def quick_workable_time_process(
    current_answer: dict,
    placeholder: str,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]

    # Find the desired active element
    success, active_element = find_active_element(
        page=page,
        target_placeholder="YYYY",
        target_tag="input"
    )

    if not success:
        print("Workable time element not found")
        return False, state

    try:
        placeholder = active_element.get_attribute("placeholder")
        element_id = active_element.get_attribute("id")

        print(f"Workable element ID: {element_id}")
        print(f"Workable placeholder: {placeholder}")

        if not placeholder:
            return False, state

        prompt = f"""
You're an AI Applicant Helper in the quick workable time process.
Here is the Current Question: {current_answer}
Here is the placeholder: {placeholder}

You're job is to look at the current Current Question, placeholder, anad the User Profile to answer the current question with the format that the placeholder.
Only response to the parts that needs to be answered based on the placeholder.

day: int | None
month: int | None
year: int | None

Example 1:
{{
day: None
month: 12
year: 2026

The placeholder showcases MM/YYYY so we are responding with month and year
}}

Example 2:
{{
day: 31
month: 10
year: 2028

The placeholder showcases DD/MM/YYYY so we need to response in all 3 sections in day, month, and year. 
}}

Example 3:
{{
day: None
month: None
year: 2029

The placeholder showcases YYYY so we need to only respond to the year section
}}

User Profile: {state["user_profile"]}
"""
        response = quick_workable_time_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt}
                ]
            }
        ])

        details = response["raw"]

        new_tokens, model_name = details_process(
            details=details
        )

        state = ai_token_tracker(
            new_tokens=new_tokens,
            model_name=model_name,
            state=state
        )

        answer = response["parsed"]

        print(f"quick workable time answer: {answer}")

        day = answer.get("day")
        month = answer.get("month")
        year = answer.get("year")

        # Format the answer based on the placeholder
        formatted_answer = placeholder.upper()

        if "YYYY" in formatted_answer:
            if year is None:
                return False, state

            formatted_answer = formatted_answer.replace(
                "YYYY", f"{year:04d}"
            )

        if "MM" in formatted_answer:
            if month is None:
                return False, state

            formatted_answer = formatted_answer.replace(
                "MM", f"{month:02d}"
            )

        if "DD" in formatted_answer:
            if day is None:
                return False, state

            formatted_answer = formatted_answer.replace(
                "DD", f"{day:02d}"
            )

        print(f"Workable formatted answer: {formatted_answer}")

        # Path 1: Playwright fill
        try:
            active_element.fill(
                formatted_answer,
                timeout=2000
            )

            complete = (
                active_element.input_value() == formatted_answer
            )

            if complete:
                print("Workable time complete through fill: True")
                return True, state

        except Exception as e:
            print(f"Workable fill error: {e}")

        # Path 2: JavaScript fallback
        try:
            complete = active_element.evaluate("""
                (element, value) => {

                    if (!element.isConnected) {
                        return false;
                    }

                    element.value = value;

                    element.dispatchEvent(
                        new Event("input", { bubbles: true })
                    );

                    element.dispatchEvent(
                        new Event("change", { bubbles: true })
                    );

                    return element.value === value;
                }
            """, formatted_answer)

            print(f"Workable time complete: {complete}")

            return complete, state

        except Exception as e:
            print(f"Workable time input error: {e}")
            return False, state

    finally:
        active_element.dispose()

def quick_bamboohr_dropdown_process(
    current_answer: dict,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]

    dropdown_details = None
    dropdown_frame = None

    # 1. Detect dropdown and retrieve all options
    for frame in page.frames:
        try:
            details = frame.evaluate("""
                () => {
                    let element = document.activeElement;
                    let detectionPath = "activeElement";

                    // Path 1: Active element
                    if (
                        element?.getAttribute("aria-haspopup") !== "listbox" ||
                        element?.getAttribute("aria-expanded") !== "true"
                    ) {
                        // Path 2: Expanded dropdown button
                        const buttons = Array.from(
                            document.querySelectorAll(
                                'button[aria-haspopup="listbox"][aria-expanded="true"]'
                            )
                        ).filter(
                            button => button.getClientRects().length > 0
                        );

                        if (buttons.length !== 1) {
                            return null;
                        }

                        element = buttons[0];
                        detectionPath = "expandedButton";
                    }

                    if (!element) {
                        return null;
                    }

                    const menuId =
                        element.getAttribute("aria-controls") ||
                        element.getAttribute("data-menu-id");

                    if (!menuId) {
                        return null;
                    }

                    const menu = document.getElementById(menuId);

                    if (!menu) {
                        return null;
                    }

                    const options = Array.from(
                        menu.querySelectorAll('[role="option"]')
                    ).filter(option =>
                        option.id &&
                        option.getAttribute("aria-disabled") !== "true"
                    ).map(option => ({
                        id: option.id,
                        text: option.innerText.trim()
                    }));

                    if (options.length === 0) {
                        return null;
                    }

                    return {
                        detection_path: detectionPath,
                        question: element.getAttribute("aria-label"),
                        menu_id: menuId,
                        options: options
                    };
                }
            """)

            if details is not None:
                dropdown_details = details
                dropdown_frame = frame
                break

        except Exception as e:
            print(f"BambooHR dropdown detection error: {e}")

    # No dropdown found
    if dropdown_details is None:
        print("BambooHR dropdown not found")
        return False, state

    menu_id = dropdown_details["menu_id"]
    options = dropdown_details["options"]

    print(f"BambooHR detection path: {dropdown_details['detection_path']}")
    print(f"BambooHR menu ID: {menu_id}")
    print(f"BambooHR question: {dropdown_details['question']}")
    print(f"BambooHR total options: {len(options)}")

    # Extract option text for adaptive select process
    total_options = [
        option["text"] for option in options
    ]

    print(f"BambooHR options: {total_options}")

    # 2. Call adaptive select process
    desired_option, state = adaptive_select_process(
        current_answer=current_answer,
        total_options=total_options,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    # Validate desired option index
    if (
        desired_option is None or
        type(desired_option) is not int or
        desired_option < 0 or
        desired_option >= len(options)
    ):
        print(f"Invalid BambooHR desired option: {desired_option}")
        return False, state

    selected_option = options[desired_option]

    option_id = selected_option["id"]
    option_text = selected_option["text"]

    print(f"BambooHR desired option index: {desired_option}")
    print(f"BambooHR desired option ID: {option_id}")
    print(f"BambooHR desired option text: {option_text}")

    # 3. Choose option
    try:
        clicked = dropdown_frame.evaluate("""
            ({menuId, optionId, optionText}) => {
                const menu = document.getElementById(menuId);

                if (!menu) {
                    return false;
                }

                const option = Array.from(
                    menu.querySelectorAll('[role="option"]')
                ).find(element =>
                    element.id === optionId &&
                    element.innerText.trim() === optionText
                );

                if (
                    !option ||
                    option.getAttribute("aria-disabled") === "true"
                ) {
                    return false;
                }

                option.click();

                return true;
            }
        """, {
            "menuId": menu_id,
            "optionId": option_id,
            "optionText": option_text
        })

        if not clicked:
            print("BambooHR option could not be clicked")
            return False, state

        # Verify the selected option
        dropdown_frame.wait_for_function("""
            ({menuId, optionText}) => {
                const button = Array.from(
                    document.querySelectorAll('button[data-menu-id]')
                ).find(element =>
                    element.getAttribute("data-menu-id") === menuId
                );

                if (!button) {
                    return false;
                }

                const selectedValue = button.querySelector(
                    ".fab-SelectToggle__content"
                )?.innerText.trim();

                return (
                    selectedValue === optionText &&
                    button.getAttribute("aria-expanded") === "false"
                );
            }
        """, arg={
            "menuId": menu_id,
            "optionText": option_text
        }, timeout=3000)

        print(f"BambooHR successfully selected: {option_text}")

        return True, state

    except Exception as e:
        print(f"BambooHR dropdown selection error: {e}")
        return False, state

def quick_rippling_dropdown_process(
    current_answer: dict,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]

    dropdown_details = None
    dropdown_frame = None

    for frame in page.frames:
        try:
            debug_details = frame.evaluate("""
                () => {
                    const active = document.activeElement;

                    return {
                        active_element: active?.outerHTML,

                        expanded_elements: Array.from(
                            document.querySelectorAll(
                                '[aria-expanded="true"]'
                            )
                        ).map(element => element.outerHTML),

                        comboboxes: Array.from(
                            document.querySelectorAll(
                                '[role="combobox"]'
                            )
                        ).map(element => ({
                            id: element.id,
                            tag: element.tagName,
                            expanded: element.getAttribute("aria-expanded"),
                            controls: element.getAttribute("aria-controls"),
                            data_input: element.getAttribute("data-input")
                        })),

                        listboxes: Array.from(
                            document.querySelectorAll(
                                '[role="listbox"], [data-testid="menuList"]'
                            )
                        ).map(menu => ({
                            id: menu.id,
                            tag: menu.tagName,
                            busy: menu.getAttribute("aria-busy"),
                            search_state: menu.getAttribute("data-search-state"),
                            expected_count: menu.getAttribute("data-count"),
                            multiselect: menu.getAttribute("aria-multiselectable"),

                            options: Array.from(
                                menu.querySelectorAll('[role="option"]')
                            ).map(option => ({
                                id: option.id,
                                text: option.innerText.trim(),
                                selectable: option.getAttribute("data-selectable"),
                                disabled: option.getAttribute("aria-disabled")
                            }))
                        }))
                    };
                }
            """)

            print("-------- RIPPLING DEBUG --------")

            for key, value in debug_details.items():
                print(f"{key}: {value}")

            print("--------------------------------")

        except Exception as e:
            print(f"Rippling debug error: {e}")

    # 1. Detect dropdown and retrieve options
    for frame in page.frames:
        try:
            details = frame.evaluate("""
                () => {
                    let element = document.activeElement;
                    let detectionPath = "activeElement";

                    // Path 1: Active element
                    if (
                        element?.getAttribute("role") !== "combobox" ||
                        element?.getAttribute("aria-expanded") !== "true"
                    ) {
                        // Path 2: Expanded combobox
                        const elements = Array.from(
                            document.querySelectorAll(
                                '[role="combobox"][aria-expanded="true"]'
                            )
                        ).filter(
                            element => element.getClientRects().length > 0
                        );

                        if (elements.length !== 1) {
                            return null;
                        }

                        element = elements[0];
                        detectionPath = "expandedCombobox";
                    }

                    const inputId = element.id;
                    const menuId = element.getAttribute("aria-controls");

                    if (!inputId || !menuId) {
                        return null;
                    }

                    const menu = document.getElementById(menuId);

                    if (!menu) {
                        return null;
                    }

                    // Make sure the dropdown has finished loading
                    if (
                        menu.getAttribute("aria-busy") === "true" ||
                        (
                            menu.hasAttribute("data-search-state") &&
                            menu.getAttribute("data-search-state") !== "settled"
                        )
                    ) {
                        return null;
                    }

                    // Only handle single-select dropdowns
                    if (
                        menu.getAttribute("aria-multiselectable") === "true"
                    ) {
                        return null;
                    }

                    const allOptions = Array.from(
                        menu.querySelectorAll('[role="option"]')
                    );

                    // Make sure all options are available
                    const expectedCount = menu.getAttribute("data-count");

                    if (
                        expectedCount !== null &&
                        Number(expectedCount) !== allOptions.length
                    ) {
                        return null;
                    }

                    const options = allOptions.filter(option =>
                        option.id &&
                        option.getAttribute("data-selectable") === "true" &&
                        option.getAttribute("aria-disabled") !== "true"
                    ).map(option => ({
                        id: option.id,
                        index: option.getAttribute("data-idx"),
                        text: (
                            option.querySelector(
                                '[data-testid="menuListLabel"]'
                            )?.innerText || option.innerText
                        ).trim()
                    }));

                    if (options.length === 0) {
                        return null;
                    }

                    return {
                        detection_path: detectionPath,
                        input_id: inputId,
                        menu_id: menuId,
                        options: options
                    };
                }
            """)

            if details is not None:
                dropdown_details = details
                dropdown_frame = frame
                break

        except Exception as e:
            print(f"Rippling dropdown detection error: {e}")

    # No valid dropdown found
    if dropdown_details is None:
        print("Rippling dropdown not found")
        return False, state

    input_id = dropdown_details["input_id"]
    menu_id = dropdown_details["menu_id"]
    options = dropdown_details["options"]

    print(f"Rippling detection path: {dropdown_details['detection_path']}")
    print(f"Rippling input ID: {input_id}")
    print(f"Rippling menu ID: {menu_id}")
    print(f"Rippling total options: {len(options)}")

    total_options = [
        option["text"] for option in options
    ]

    print(f"Rippling options: {total_options}")

    # 2. Call adaptive select process
    desired_option, state = adaptive_select_process(
        current_answer=current_answer,
        total_options=total_options,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    # Validate the returned option index
    if (
        desired_option is None or
        type(desired_option) is not int or
        desired_option < 0 or
        desired_option >= len(options)
    ):
        print(f"Invalid Rippling desired option: {desired_option}")
        return False, state

    selected_option = options[desired_option]

    option_id = selected_option["id"]
    option_text = selected_option["text"]

    print(f"Rippling desired option: {desired_option}")
    print(f"Rippling desired option ID: {option_id}")
    print(f"Rippling desired option text: {option_text}")

    # 3. Choose option
    try:
        clicked = dropdown_frame.evaluate("""
            ({inputId, menuId, optionId, optionText}) => {
                const input = document.getElementById(inputId);
                const menu = document.getElementById(menuId);
                const option = document.getElementById(optionId);

                if (!input || !menu || !option) {
                    return false;
                }

                if (
                    input.getAttribute("aria-expanded") !== "true" ||
                    input.getAttribute("aria-controls") !== menuId
                ) {
                    return false;
                }

                if (
                    !menu.contains(option) ||
                    option.getAttribute("role") !== "option" ||
                    option.getAttribute("aria-disabled") === "true" ||
                    option.getAttribute("data-selectable") !== "true"
                ) {
                    return false;
                }

                const currentText = (
                    option.querySelector(
                        '[data-testid="menuListLabel"]'
                    )?.innerText || option.innerText
                ).trim();

                if (currentText !== optionText) {
                    return false;
                }

                option.click();

                return true;
            }
        """, {
            "inputId": input_id,
            "menuId": menu_id,
            "optionId": option_id,
            "optionText": option_text
        })

        if not clicked:
            print("Rippling option could not be clicked")
            return False, state

        print(f"Rippling option clicked: {option_text}")

        # 4. Verify successful selection
        dropdown_frame.wait_for_function("""
            ({inputId, optionText}) => {
                const input = document.getElementById(inputId);

                if (!input) {
                    return false;
                }

                let selectedText = "";

                // Searchable input dropdown
                if (input.tagName === "INPUT") {
                    selectedText = input.value.trim();
                }

                // Standard div dropdown
                else if (input.tagName === "DIV") {
                    selectedText = input.innerText.trim();
                }

                else {
                    return false;
                }

                return (
                    selectedText === optionText &&
                    input.getAttribute("aria-expanded") === "false"
                );
            }
        """, arg={
            "inputId": input_id,
            "optionText": option_text
        }, timeout=3000)

        print(f"Rippling successfully selected: {option_text}")

        return True, state

    except Exception as e:
        print(f"Rippling dropdown selection error: {e}")
        return False, state

def quick_rippling_select_process(current_answer: dict, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    # First method: Find the active element through Playwright.
    active_element = page.locator(":focus")
    has_type = False

    check_script = """
    (element) => {
        return element.matches('[role="combobox"]')
            || !!element.closest('[role="combobox"]');
    }
    """

    if active_element.count() == 1:
        has_type = active_element.evaluate(check_script)

    # Second method: Find the deeply focused element.
    if not has_type:
        focus_script = """
        () => {
            let active = document.activeElement;

            while (active?.shadowRoot?.activeElement) {
                active = active.shadowRoot.activeElement;
            }

            return active;
        }
        """

        active_element = page.evaluate_handle(focus_script).as_element()

        if active_element:
            has_type = active_element.evaluate(check_script)

    if not has_type:
        return False, state

    # Wait for the dropdown options to load.
    time.sleep(5)

    # Retrieve options from the dropdown associated with the active element.
    dropdown_script = """
    (element) => {
        const dropdown = element.matches('[role="combobox"]')
            ? element
            : element.closest('[role="combobox"]');

        if (!dropdown || dropdown.getAttribute("aria-expanded") !== "true") {
            return null;
        }

        const resultsId = dropdown.getAttribute("aria-controls");

        if (!resultsId) return null;

        const results = document.getElementById(resultsId);

        if (!results) return null;

        const options = [...results.querySelectorAll('li[role="option"]')]
            .filter(option => option.getAttribute("aria-disabled") !== "true")
            .map(option => ({
                index: option.getAttribute("data-idx"),
                text: option.textContent.trim(),
                id: option.id
            }));

        return {
            results_id: resultsId,
            options: options
        };
    }
    """

    dropdown_details = active_element.evaluate(dropdown_script)

    if not dropdown_details:
        return False, state

    results_id = dropdown_details["results_id"]
    options = dropdown_details["options"]

    if not options:
        return False, state

    total_options = [option["text"] for option in options]

    # Let the LLM choose the desired option.
    desired_option, state = adaptive_select_process(current_answer=current_answer, total_options=total_options, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    if desired_option is None:
        return False, state

    try:
        desired_option = int(desired_option)
    except (TypeError, ValueError):
        return False, state

    if not 0 <= desired_option < len(options):
        return False, state

    selected_option = options[desired_option]
    desired_text = selected_option["text"]
    option_id = selected_option["id"]

    # Click the selected option using JavaScript.
    clicked = page.evaluate("""
    ({resultsId, optionId, desiredText}) => {
        const results = document.getElementById(resultsId);
        const option = document.getElementById(optionId);

        if (!results || !option || !results.contains(option)) return false;
        if (option.textContent.trim() !== desiredText) return false;
        if (option.getAttribute("aria-disabled") === "true") return false;

        option.click();
        return true;
    }
    """, {"resultsId": results_id, "optionId": option_id, "desiredText": desired_text})

    if not clicked:
        return False, state

    # Review the selected answer.
    complete, state = review_quick_process(current_answer=current_answer, desired_text=desired_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    return complete, state

def quick_paylocity_dropdown_process(
    current_answer: dict,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]

    dropdown_details = None
    dropdown_frame = None

    # 1. Detect dropdown and retrieve options
    for frame in page.frames:
        try:
            details = frame.evaluate("""
                () => {
                    let element = document.activeElement;
                    let detectionPath = "activeElement";

                    // Path 1: Active element
                    if (
                        element?.getAttribute("role") !== "combobox" ||
                        !element.classList.contains("rw-dropdownlist") ||
                        !element.hasAttribute("aria-owns")
                    ) {
                        // Path 2: Expanded combobox
                        const elements = Array.from(
                            document.querySelectorAll(
                                '[role="combobox"]' +
                                '[aria-owns]' +
                                '[aria-expanded="true"]' +
                                '.rw-dropdownlist'
                            )
                        ).filter(
                            element => element.getClientRects().length > 0
                        );

                        if (elements.length !== 1) {
                            return null;
                        }

                        element = elements[0];
                        detectionPath = "expandedCombobox";
                    }

                    // Make sure the dropdown is usable
                    if (
                        element.getAttribute("aria-disabled") === "true" ||
                        element.getAttribute("aria-readonly") === "true" ||
                        element.getAttribute("aria-busy") === "true"
                    ) {
                        return null;
                    }

                    const inputId = element.id;
                    const menuId = element.getAttribute("aria-owns");

                    if (!inputId || !menuId) {
                        return null;
                    }

                    const menu = document.getElementById(menuId);

                    if (
                        !menu ||
                        menu.getAttribute("role") !== "listbox" ||
                        menu.getAttribute("aria-multiselectable") === "true"
                    ) {
                        return null;
                    }

                    // Retrieve all valid options
                    const options = Array.from(
                        menu.querySelectorAll('[role="option"]')
                    ).filter(option =>
                        option.id &&
                        option.textContent.trim() !== "--" &&
                        option.textContent.trim() !== "" &&
                        option.getAttribute("aria-disabled") !== "true"
                    ).map((option, index) => ({
                        index: index,
                        id: option.id,
                        text: option.textContent.trim()
                    }));

                    if (options.length === 0) {
                        return null;
                    }

                    return {
                        detection_path: detectionPath,
                        input_id: inputId,
                        menu_id: menuId,
                        question: element.getAttribute("data-for"),
                        expanded: element.getAttribute("aria-expanded"),
                        options: options
                    };
                }
            """)

            if details is not None:
                dropdown_details = details
                dropdown_frame = frame
                break

        except Exception as e:
            print(f"Recruiting dropdown detection error: {e}")

    # No valid dropdown found
    if dropdown_details is None:
        print("Recruiting dropdown not found")
        return False, state

    input_id = dropdown_details["input_id"]
    menu_id = dropdown_details["menu_id"]
    options = dropdown_details["options"]

    print(f"Recruiting detection path: {dropdown_details['detection_path']}")
    print(f"Recruiting input ID: {input_id}")
    print(f"Recruiting menu ID: {menu_id}")
    print(f"Recruiting question: {dropdown_details['question']}")
    print(f"Recruiting expanded: {dropdown_details['expanded']}")
    print(f"Recruiting total options: {len(options)}")

    total_options = [
        option["text"] for option in options
    ]

    print(f"Recruiting options: {total_options}")

    # 2. Call adaptive select process
    desired_option, state = adaptive_select_process(
        current_answer=current_answer,
        total_options=total_options,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    # Validate the returned option index
    if (
        desired_option is None or
        type(desired_option) is not int or
        desired_option < 0 or
        desired_option >= len(options)
    ):
        print(f"Invalid Recruiting desired option: {desired_option}")
        return False, state

    selected_option = options[desired_option]

    option_id = selected_option["id"]
    option_text = selected_option["text"]

    print(f"Recruiting desired option: {desired_option}")
    print(f"Recruiting desired option ID: {option_id}")
    print(f"Recruiting desired option text: {option_text}")

    try:

        # 3. Open dropdown if it is closed
        opened = dropdown_frame.evaluate("""
            ({inputId, menuId}) => {
                const element = document.getElementById(inputId);

                if (!element) {
                    return false;
                }

                if (
                    element.getAttribute("aria-owns") !== menuId ||
                    element.getAttribute("aria-disabled") === "true" ||
                    element.getAttribute("aria-readonly") === "true"
                ) {
                    return false;
                }

                if (element.getAttribute("aria-expanded") === "true") {
                    return true;
                }

                const picker = element.querySelector(
                    ".rw-dropdownlist-picker"
                );

                if (!picker) {
                    return false;
                }

                picker.click();

                return true;
            }
        """, {
            "inputId": input_id,
            "menuId": menu_id
        })

        if not opened:
            print("Recruiting dropdown could not be opened")
            return False, state

        # Wait for dropdown to finish opening
        dropdown_frame.wait_for_function("""
            ({inputId, menuId}) => {
                const element = document.getElementById(inputId);
                const menu = document.getElementById(menuId);

                if (!element || !menu) {
                    return false;
                }

                return (
                    element.getAttribute("aria-expanded") === "true" &&
                    menu.getAttribute("aria-hidden") !== "true" &&
                    element.getAttribute("aria-busy") !== "true"
                );
            }
        """, arg={
            "inputId": input_id,
            "menuId": menu_id
        }, timeout=3000)

        # 4. Choose desired option
        clicked = dropdown_frame.evaluate("""
            ({inputId, menuId, optionId, optionText}) => {
                const element = document.getElementById(inputId);
                const menu = document.getElementById(menuId);
                const option = document.getElementById(optionId);

                if (!element || !menu || !option) {
                    return false;
                }

                if (
                    element.getAttribute("aria-expanded") !== "true" ||
                    element.getAttribute("aria-owns") !== menuId
                ) {
                    return false;
                }

                if (
                    !menu.contains(option) ||
                    option.getAttribute("role") !== "option" ||
                    option.getAttribute("aria-disabled") === "true"
                ) {
                    return false;
                }

                const currentText = option.textContent.trim();

                if (currentText !== optionText) {
                    return false;
                }

                option.click();

                return true;
            }
        """, {
            "inputId": input_id,
            "menuId": menu_id,
            "optionId": option_id,
            "optionText": option_text
        })

        if not clicked:
            print("Recruiting option could not be clicked")
            return False, state

        print(f"Recruiting option clicked: {option_text}")

        # 5. Verify successful selection
        dropdown_frame.wait_for_function("""
            ({inputId, optionText}) => {
                const element = document.getElementById(inputId);

                if (!element) {
                    return false;
                }

                const selectedText = element.querySelector(
                    ".rw-input"
                )?.textContent.trim();

                return (
                    selectedText === optionText &&
                    element.getAttribute("aria-expanded") === "false"
                );
            }
        """, arg={
            "inputId": input_id,
            "optionText": option_text
        }, timeout=3000)

        print(f"Recruiting successfully selected: {option_text}")

        return True, state

    except Exception as e:
        print(f"Recruiting dropdown selection error: {e}")
        return False, state

def review_workday_search_process(
    current_answer: list,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):

    time.sleep(3)
    print("Going through review Workday search process")

    page = state["current_page"]["page"]

    context = state.get("context")
    page_count = len(context.pages)

    encoded_bytes, full_page_width, full_page_height = screenshot_process(
        state=state
    )

    if full_page_height == old_page_height:

        encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
            encoded_bytes1=old_encoded_bytes,
            encoded_bytes2=encoded_bytes
        )

    else:

        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(
            state=state
        )

        encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(
            encoded_bytes1=old_encoded_bytes,
            boxes_details1=old_boxes_details,
            encoded_bytes2=encoded_bytes,
            boxes_details2=boxes_details,
            full_page_width=full_page_width,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

    encoded_bytes, boxes_details, do_not_use, do_not_use1 = omniparser_process(
        encoded_bytes=encoded_bytes,
        state=state
    )

    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()

    page_elements = []

    for i in range(len(boxes_details)):

        current_box = boxes_details[i]

        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]

        coordinates = [
            round(bbox[0], 4),
            round(bbox[1], 4),
            round(bbox[2], 4),
            round(bbox[3], 4)
        ]

        content = current_box["content"]

        page_elements.append([
            icon,
            box_type,
            coordinates,
            content
        ])

        prompt = f"""

You're an AI Applicant Helper reviewing a Workday search question.

Current Question: {current_answer}

Page Elements Format:
[icon, type, coordinates, content]

Page Elements: {page_elements}

You will only be looking at the Current Question on the image.

If the current question has dropdown options, then find the option that bests answers the current question and you must return an option in the format {{"multiple_pages": True, "icon": 12, "complete": False}}.

If the current question doesn't have dropdown options, and it has an answer inputted for the current question then you can return {{"multiple_pages": False, "icon": None, "complete": True}}.

If the current question doesn't have dropdown options, and it doesn't have an answer inputted for the current question then you can return {{"multiple_pages": False, "icon": None, "complete": False}}.

If we are picking the icon, always pick the icon that best answers the current question and not the one that reopens it.

Look at the current question and the user profile to determine the best answer if we clicking an icon.

Make sure the option you are clicking isn't some tiny option, make sure it is a valid option and you aren't clicking some back button. Basically use common sense to make sure you are clicking an actual option.

Example 1: Dropdown options are visible.
{{
    "multiple_pages": True,
    "icon": 12,
    "complete": true

I clicked the dropdown option that bests answers the current question based off the user profile
}}

Example 2: No dropdown options are visible.

{{
    "multiple_pages": False,
    "icon": None,
    "complete": True
}}

Example 3: No dropdown options are visible and no answer is inputted.
{{
    "multiple_pages": False,
    "icon": None,
    "complete": False
}}


USER PROFILE
User Profile: {state["user_profile"]}
"""

    response = review_workday_search_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{encoded_bytes}"
                    }
                }
            ]
        }
    ])

    state["total_ai_calls"] += 1

    print(f"total ai calls: {state['total_ai_calls']}")

    details = response["raw"]

    new_tokens, model_name = details_process(
        details=details
    )

    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )
    answer = response["parsed"]

    print(f"Review Workday search answer: {answer}")

    if not isinstance(answer, dict):

        return False, state

    multiple_pages = answer.get("multiple_pages")
    icon = answer.get("icon")
    complete = answer.get("complete")

    print(f"Workday multiple pages: {multiple_pages}")
    print(f"Workday search icon: {icon}")
    print(f"Workday search complete: {complete}")

    if multiple_pages is True:

        valid_icon = (
            isinstance(icon, int)
            and not isinstance(icon, bool)
            and 0 <= icon < len(boxes_details)
        )

        if valid_icon:

            if boxes_details[icon]["icon"] != icon:

                print("Workday search icon does not match box index")

                valid_icon = False

        if valid_icon:

            current_box = boxes_details[icon].copy()

            current_bbox = current_box["bbox"]

            if min_cut_off_height is None or max_cut_off_height is None:

                new_page_height = full_page_height
                min_cut_off_height = 0

            else:

                new_page_height = (
                    max_cut_off_height - min_cut_off_height
                )

            if new_page_height <= 0:

                print("Invalid Workday cropped page height")

                valid_icon = False

            else:

                try:

                    desired_bbox = cropped_coordinates_process(
                        min_cut_off_height=min_cut_off_height,
                        full_page_height1=full_page_height,
                        full_page_height2=new_page_height,
                        desired_bbox=current_bbox
                    )

                    if desired_bbox is None or len(desired_bbox) != 4:

                        valid_icon = False

                    else:

                        current_box["bbox"] = desired_bbox

                except Exception as error:

                    print(f"Workday coordinate error: {error}")

                    valid_icon = False

        clicked_option = False

        if valid_icon:

            try:

                state = execute_action(
                    current_answer=["click", icon],
                    current_box=current_box,
                    full_page_width=full_page_width,
                    full_page_height=full_page_height,
                    page_count=page_count,
                    process=True,
                    state=state
                )

                print(f"Clicked final Workday dropdown option: {icon}")

                clicked_option = True

            except Exception as error:

                print(f"Workday dropdown option click failed: {error}")

        if not clicked_option:

            print("Invalid Workday dropdown option icon")
            print("Going through find_icon")

            new_current_answer = current_answer.copy()

            new_current_answer.append(
                "Find the dropdown option that best answers the current question"
            )

            encoded_bytes, page_x, page_y, state = find_icon(
                current_answer=new_current_answer,
                state=state
            )

            print(f"Workday option coordinates: {page_x}, {page_y}")

            if page_x is None or page_y is None:

                print("Could not find Workday dropdown option")

                return False, state

            page = state["current_page"]["page"]

            page.mouse.click(page_x, page_y)

            time.sleep(0.1)

            print("Clicked Workday dropdown option using find_icon")

            clicked_option = True

        if clicked_option:

            time.sleep(0.1)

            encoded_bytes, full_page_width, full_page_height = screenshot_process(
                state=state
            )

            context = state.get("context")
            page_count = len(context.pages)

            state = execute_action(
                current_answer=["white_pixel", -1],
                current_box=-1,
                full_page_width=full_page_width,
                full_page_height=full_page_height,
                page_count=page_count,
                state=state
            )

            print("Review Workday search process complete: True")

            return True, state

    if multiple_pages is False and complete is True:

        state = execute_action(
            current_answer=["white_pixel", -1],
            current_box=-1,
            full_page_width=full_page_width,
            full_page_height=full_page_height,
            page_count=page_count,
            state=state
        )

        print("Review Workday search process complete: True")

        return True, state

    print("Review Workday search process complete: False")

    return False, state

def review_workday_search_process(
    current_answer: list,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    active_frame,
    multiselect_id: str,
    state: ApplicationState
):

    print("Going through review Workday search process")

    time.sleep(0.5)

    # Retrieve options without checking the active element.

    try:

        options = active_frame.evaluate("""
            (multiselectId) => {

                const containers = Array.from(
                    document.querySelectorAll(
                        '[data-automation-id="promptLeafNode"]'
                    )
                ).filter(element =>

                    element.getAttribute(
                        "data-uxi-multiselect-id"
                    ) === multiselectId

                );

                return containers.filter(element => {

                    const rect = element.getBoundingClientRect();
                    const style = window.getComputedStyle(element);

                    return (
                        rect.width > 0 &&
                        rect.height > 0 &&
                        style.display !== "none" &&
                        style.visibility !== "hidden"
                    );

                }).map(element => {

                    const option = element.querySelector(
                        '[data-automation-id="promptOption"]'
                    );

                    return {

                        id: option?.id,

                        text:
                            option?.getAttribute("data-automation-label") ||
                            option?.textContent.trim(),

                        checkbox:
                            element.querySelector(
                                'input[type="checkbox"]'
                            ) !== null,

                        radio:
                            element.querySelector(
                                'input[type="radio"]'
                            ) !== null,

                        expandable:
                            element.getAttribute(
                                "data-uxi-multiselectlistitem-type"
                            ) === "2" ||

                            element.getAttribute(
                                "data-uxi-multiselectlistitem-hassidecharm"
                            ) === "true",

                        selected:
                            element.getAttribute(
                                "data-uxi-multiselectlistitem-isselected"
                            ) === "true"

                    };

                }).filter(option =>

                    option.id &&
                    option.text &&
                    (
                        option.checkbox ||
                        option.radio ||
                        option.expandable
                    )

                );

            }
        """, multiselect_id)

    except Exception as error:

        print(f"Workday review option retrieval failed: {error}")

        return False, state

    print(f"Workday review options retrieved: {len(options)}")

    for index, option in enumerate(options):

        print(f"Review option {index}: {option['text']}")

    # No additional options are available.

    if not options:

        print("No additional Workday options available")
        print("Review Workday search process complete: True")

        return True, state

    # Additional options are available.

    total_options = [
        option["text"]
        for option in options
    ]

    print(f"Workday review total options: {total_options}")

    new_current_answer = current_answer.copy()

    new_current_answer.append(
        "These are the remaining dropdown options for the current "
        "question. You must choose the best available option that "
        "truthfully answers the current question."
    )

    desired_option, state = adaptive_quick_select_process(
        current_answer=new_current_answer,
        current_search="",
        total_options=total_options,
        state=state
    )

    print(f"Workday review desired option: {desired_option}")

    if (
        not isinstance(desired_option, int)
        or isinstance(desired_option, bool)
        or desired_option < 0
        or desired_option >= len(options)
    ):

        print("Invalid Workday review desired option")

        return False, state

    desired_text = options[desired_option]["text"]

    print(f"Workday review desired text: {desired_text}")

    # Tell review_quick_process to click the exact desired option.

    new_current_answer = current_answer.copy()

    new_current_answer.append(
        f"The desired dropdown option is '{desired_text}'. "
        f"Click the dropdown option '{desired_text}' to answer "
        "the current question. Do not click the search input, "
        "back arrow, or any other dropdown option."
    )

    complete, state = review_quick_process(
        current_answer=new_current_answer,
        desired_text=desired_text,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    print(f"Review Workday search process complete: {complete}")

    return complete, state

def quick_workday_select_process(current_answer: dict, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    active_element = page.locator(":focus")
    has_type = False

    if active_element.count() == 1:
        tag_name = active_element.evaluate("(element) => element.tagName.toLowerCase()")
        haspopup = active_element.get_attribute("aria-haspopup")
        has_type = tag_name == "button" and haspopup == "listbox"

    if not has_type:
        active_element = page.evaluate_handle("document.activeElement").as_element()

        if active_element:
            tag_name = active_element.evaluate("(element) => element.tagName.toLowerCase()")
            haspopup = active_element.get_attribute("aria-haspopup")
            has_type = tag_name == "button" and haspopup == "listbox"

    if has_type:
        listbox_id = active_element.get_attribute("aria-controls")

        if listbox_id:
            listbox = page.locator(f'[role="listbox"][id="{listbox_id}"]:visible')
        else:
            listbox = page.locator('[role="listbox"]:visible')

        if listbox.count() != 1:
            return False, state

        option_locator = listbox.locator('[role="option"]')
        options = [option.strip() for option in option_locator.all_text_contents()]

        if not options:
            return False, state

    else:
        return False, state

    prompt = f"""
You're an AI Applicant helper in the quick workdays select prompt.

You're job is to look at the current question, the options, and the User Profile to determine out desired option.

Current Question: {current_answer}

Options: {options}

Example Output 1: {{option: 2}}

Example Output 2: {{option: None}}

USER PROFILE
User Profile: {state["user_profile"]}
"""

    response = quick_select_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)

    answer = response["parsed"]
    desired_option = answer.get("option")

    if not isinstance(desired_option, int) or isinstance(desired_option, bool) or desired_option < 0 or desired_option >= len(options):
        return False, state

    desired_text = options[desired_option]

    if not desired_text:
        return False, state

    try:
        selected_option = option_locator.nth(desired_option)

        if not selected_option.is_visible() or selected_option.get_attribute("aria-disabled") == "true":
            return False, state

        selected_option.click(timeout=3000)

    except Exception:
        return False, state

    complete, state = review_quick_process(current_answer=current_answer, desired_text=desired_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    return complete, state

def quick_workday_dropdown_process(current_answer: list, state: ApplicationState):

    page = state["current_page"]["page"]

    print("Starting quick Workday dropdown process")
    print(f"Current answer: {current_answer}")

    active_frame = None
    dropdown_details = None

    # Detect the active dropdown button or listbox.

    dropdown_script = """
    () => {

        if (!document.hasFocus()) {
            return null;
        }

        let active = document.activeElement;

        while (active?.shadowRoot?.activeElement) {
            active = active.shadowRoot.activeElement;
        }

        if (!active) {
            return null;
        }

        let button = null;
        let listbox = null;

        // First method: Active element is the dropdown button.

        button = active.closest(
            'button[aria-haspopup="listbox"]'
        );

        if (button) {

            const listboxId = button.getAttribute("aria-controls");

            if (listboxId) {
                listbox = button.getRootNode().getElementById(listboxId);
            }
        }

        // Second method: Active element is the listbox
        // or an element inside the listbox.

        if (!listbox) {

            listbox = active.closest('ul[role="listbox"]');

            if (listbox && listbox.id) {

                const buttons = Array.from(
                    listbox.getRootNode().querySelectorAll(
                        'button[aria-haspopup="listbox"]'
                    )
                ).filter(element =>
                    element.getAttribute("aria-controls") === listbox.id
                );

                if (buttons.length === 1) {
                    button = buttons[0];
                }
            }
        }

        if (!button || !listbox || !button.id || !listbox.id) {
            return null;
        }

        if (
            !listbox.matches('ul[role="listbox"]') ||
            button.getAttribute("aria-expanded") === "false" ||
            listbox.getClientRects().length === 0
        ) {
            return null;
        }

        return {
            button_id: button.id,
            listbox_id: listbox.id
        };
    }
    """

    # Search through every frame.

    for frame in page.frames:

        try:

            details = frame.evaluate(dropdown_script)

            if details is not None:

                dropdown_details = details
                active_frame = frame

                print("Compatible Workday dropdown found")

                break

        except Exception as e:
            print(f"Workday dropdown detection error: {e}")

    if dropdown_details is None or active_frame is None:

        print("No compatible Workday dropdown found")

        return False, state

    button_id = dropdown_details["button_id"]
    listbox_id = dropdown_details["listbox_id"]

    print(f"Workday active frame URL: {active_frame.url}")
    print(f"Workday button ID: {button_id}")
    print(f"Workday listbox ID: {listbox_id}")

    # Retrieve all selectable options.
    # Do not limit retrieval to options visible in the scrolling area.

    options_script = """
    (listboxId) => {

        const listbox = document.getElementById(listboxId);

        if (!listbox) {
            return [];
        }

        return Array.from(
            listbox.querySelectorAll('li[role="option"]')
        ).filter(option =>

            option.closest('[role="listbox"]') === listbox
            && option.getAttribute("aria-disabled") !== "true"
            && !option.hasAttribute("disabled")
            && option.getAttribute("data-value")
            && option.id !== "select-one"
            && option.textContent.trim()

        ).map((option, index) => ({

            index: index,
            id: option.id,
            value: option.getAttribute("data-value"),
            text: option.textContent.trim()

        }));
    }
    """

    try:

        options = active_frame.evaluate(
            options_script,
            listbox_id
        )

    except Exception as e:

        print(f"Workday dropdown option retrieval error: {e}")

        return False, state

    total_options = [
        option["text"] for option in options
    ]

    print(f"Workday total options count: {len(total_options)}")
    print(f"Workday total options: {total_options}")

    # Only continue if there are at least two selectable options.

    if len(total_options) <= 1:

        print("Workday dropdown has one or fewer options")

        return False, state

    # Require the AI to choose one of the available options.

    select_current_answer = current_answer.copy()

    select_current_answer.append(
        "You must choose exactly one of the available options. "
        "Choose the option that best and truthfully answers "
        "the current question based on the USER PROFILE. "
        "If an exact match is unavailable, choose the closest "
        "appropriate equivalent. Do not return None if a "
        "valid answer is available."
    )

    desired_option, state = adaptive_quick_select_process(
        current_answer=select_current_answer,
        current_search="",
        total_options=total_options,
        state=state
    )

    print(f"Workday desired option: {desired_option}")

    # Validate the desired option index.

    if (
        not isinstance(desired_option, int)
        or isinstance(desired_option, bool)
        or not 0 <= desired_option < len(options)
    ):

        print("Invalid Workday desired option")

        return False, state

    selected_option = options[desired_option]

    desired_text = selected_option["text"]
    option_id = selected_option["id"]
    option_value = selected_option["value"]

    print(f"Workday selected option: {selected_option}")
    print(f"Workday desired text: {desired_text}")
    print(f"Workday option ID: {option_id}")
    print(f"Workday option value: {option_value}")

    # Select the desired option using its ID.

    try:

        clicked = active_frame.evaluate("""
            ({listboxId, optionId, optionValue, desiredText}) => {

                const listbox = document.getElementById(listboxId);

                if (!listbox) {
                    return false;
                }

                const option = document.getElementById(optionId);

                if (!option || !listbox.contains(option)) {
                    return false;
                }

                if (!option.matches('li[role="option"]')) {
                    return false;
                }

                if (option.textContent.trim() !== desiredText) {
                    return false;
                }

                if (
                    option.getAttribute("data-value") !== optionValue
                    || option.getAttribute("aria-disabled") === "true"
                    || option.hasAttribute("disabled")
                ) {
                    return false;
                }

                option.scrollIntoView({
                    block: "nearest",
                    inline: "nearest"
                });

                option.click();

                return true;
            }
        """, {
            "listboxId": listbox_id,
            "optionId": option_id,
            "optionValue": option_value,
            "desiredText": desired_text
        })

    except Exception as e:

        print(f"Workday dropdown option click error: {e}")

        return False, state

    print(f"Workday dropdown option clicked: {clicked}")

    if not clicked:

        print("Failed to click Workday dropdown option")

        return False, state

    # Verify that Workday registered the selected option.

    try:

        active_frame.wait_for_function("""
            ({buttonId, desiredText, optionValue}) => {

                const button = document.getElementById(buttonId);

                if (!button) {
                    return false;
                }

                const actualText = button.textContent.trim();
                const actualValue = button.value;

                return actualText === desiredText
                    && actualValue === optionValue;
            }
        """, arg={
            "buttonId": button_id,
            "desiredText": desired_text,
            "optionValue": option_value
        }, timeout=3000)

    except Exception as e:

        print(f"Workday dropdown selection verification error: {e}")

        return False, state

    print("Workday dropdown selection successfully verified")

    # Execute the white pixel action.

    encoded_bytes, full_page_width, full_page_height = screenshot_process(
        state=state
    )

    context = state.get("context")
    page_count = len(context.pages)

    state = execute_action(
        current_answer=["white_pixel", -1],
        current_box=-1,
        full_page_width=full_page_width,
        full_page_height=full_page_height,
        page_count=page_count,
        state=state
    )

    print("Workday dropdown process complete: True")

    return True, state

def quick_workday_time_process(current_answer: list, state: ApplicationState):

    page = state["current_page"]["page"]

    print("Starting quick Workday time process")
    print(f"Current answer: {current_answer}")

    active_element = None
    active_frame = None

    # Detect the active Workday date element.

    for frame in page.frames:

        try:

            element = frame.evaluate_handle("""
                () => {

                    if (!document.hasFocus()) {
                        return null;
                    }

                    let active = document.activeElement;

                    while (active?.shadowRoot?.activeElement) {
                        active = active.shadowRoot.activeElement;
                    }

                    if (!active) {
                        return null;
                    }

                    const has_type =
                        active.tagName.toLowerCase() === "input" &&
                        active.getAttribute("role") === "spinbutton" &&
                        [
                            "dateSectionMonth-input",
                            "dateSectionDay-input",
                            "dateSectionYear-input"
                        ].includes(
                            active.getAttribute("data-automation-id")
                        );

                    if (!has_type) {
                        return null;
                    }

                    return active;
                }
            """).as_element()

            if element is not None:

                active_element = element
                active_frame = frame

                break

        except Exception as e:

            print(f"Workday time active element error: {e}")

    if active_element is None or active_frame is None:

        print("No compatible Workday time element found")

        return False, state

    print(f"Workday time active element: {active_element}")
    print(f"Workday time active frame: {active_frame.url}")

    # Extract the unique date question ID and determine
    # which date segments exist.

    try:

        date_details = active_element.evaluate("""
            (active) => {

                const active_id = active.id;

                if (
                    !/-dateSection(Month|Day|Year)-input$/.test(active_id)
                ) {
                    return null;
                }

                const date_id = active_id.replace(
                    /-dateSection(Month|Day|Year)-input$/,
                    ""
                );

                if (!date_id) {
                    return null;
                }

                const root = active.getRootNode();

                const segments = {};

                for (const segment of ["Month", "Day", "Year"]) {

                    const id =
                        `${date_id}-dateSection${segment}-input`;

                    const elements = root.querySelectorAll(
                        `#${CSS.escape(id)}`
                    );

                    // Prevent duplicate IDs.

                    if (elements.length > 1) {
                        return null;
                    }

                    const element = elements[0] || null;

                    if (element) {

                        if (
                            element.tagName.toLowerCase() !== "input" ||
                            element.getAttribute("role") !== "spinbutton" ||
                            element.getAttribute("data-automation-id")
                                !== `dateSection${segment}-input`
                        ) {
                            return null;
                        }
                    }

                    segments[segment.toLowerCase()] = !!element;
                }

                return {

                    date_id: date_id,

                    month_id:
                        `${date_id}-dateSectionMonth-input`,

                    day_id:
                        `${date_id}-dateSectionDay-input`,

                    year_id:
                        `${date_id}-dateSectionYear-input`,

                    has_month: segments.month,
                    has_day: segments.day,
                    has_year: segments.year
                };
            }
        """)

        # Save the root so we can retrieve the same date
        # elements even if Workday changes the active element.

        date_root = active_element.evaluate_handle(
            "(active) => active.getRootNode()"
        )

    except Exception as e:

        print(f"Workday time date detection error: {e}")

        return False, state

    if date_details is None:

        print("Could not retrieve Workday date details")

        return False, state

    date_id = date_details["date_id"]

    month_id = date_details["month_id"]
    day_id = date_details["day_id"]
    year_id = date_details["year_id"]

    has_month = date_details["has_month"]
    has_day = date_details["has_day"]
    has_year = date_details["has_year"]

    print(f"Workday date ID: {date_id}")

    print(f"Workday month ID: {month_id}")
    print(f"Workday day ID: {day_id}")
    print(f"Workday year ID: {year_id}")

    print(f"Workday has month: {has_month}")
    print(f"Workday has day: {has_day}")
    print(f"Workday has year: {has_year}")

    # Validate the detected date segments.

    if not has_year:

        print("Workday date does not have a year segment")

        return False, state

    if has_day and not has_month:

        print("Invalid Workday date segment combination")

        return False, state

    # Retrieve the desired date using our adaptive AI function.

    try:

        day, month, year, state = adaptive_quick_time_process(
            current_answer=current_answer,
            state=state
        )

        # Validate the returned calendar date.

        datetime(year, month, day)

    except Exception as e:

        print(f"Workday adaptive time process error: {e}")

        return False, state

    print(f"Workday desired day: {day}")
    print(f"Workday desired month: {month}")
    print(f"Workday desired year: {year}")

    # Format the desired values.

    desired_month = str(month).zfill(2)
    desired_day = str(day).zfill(2)
    desired_year = str(year).zfill(4)

    # Build the list of segments that actually need filling.

    desired_segments = []

    if has_month:

        desired_segments.append({
            "id": month_id,
            "segment": "Month",
            "value": desired_month
        })

    if has_day:

        desired_segments.append({
            "id": day_id,
            "segment": "Day",
            "value": desired_day
        })

    if has_year:

        desired_segments.append({
            "id": year_id,
            "segment": "Year",
            "value": desired_year
        })

    print(f"Workday desired segments: {desired_segments}")

    # Input the date using the same JavaScript logic
    # that worked in our console tests.

    try:

        complete = active_frame.evaluate("""
            async ({root, segments}) => {

                const setter = Object.getOwnPropertyDescriptor(
                    HTMLInputElement.prototype,
                    "value"
                ).set;

                // Make sure every required segment is available
                // before modifying any values.

                for (const segment of segments) {

                    const elements = root.querySelectorAll(
                        `#${CSS.escape(segment.id)}`
                    );

                    if (elements.length !== 1) {
                        return false;
                    }

                    const element = elements[0];

                    if (
                        !element.isConnected ||
                        element.disabled ||
                        element.readOnly ||
                        element.getAttribute("aria-disabled") === "true"
                    ) {
                        return false;
                    }
                }

                // Fill each required date segment independently.

                for (const segment of segments) {

                    const elements = root.querySelectorAll(
                        `#${CSS.escape(segment.id)}`
                    );

                    if (elements.length !== 1) {
                        return false;
                    }

                    const element = elements[0];

                    if (
                        !element.isConnected ||
                        element.disabled ||
                        element.readOnly ||
                        element.getAttribute("aria-disabled") === "true"
                    ) {
                        return false;
                    }

                    element.focus();

                    setter.call(element, segment.value);

                    element.dispatchEvent(
                        new Event("input", {
                            bubbles: true
                        })
                    );

                    element.dispatchEvent(
                        new Event("change", {
                            bubbles: true
                        })
                    );

                    await new Promise(
                        resolve => setTimeout(resolve, 100)
                    );

                    console.log(
                        `Workday entered ${segment.segment}:`,
                        segment.value
                    );
                }

                // Remove focus so Workday commits the date.

                root.activeElement?.blur();

                await new Promise(
                    resolve => setTimeout(resolve, 100)
                );

                // Verify every required date segment.

                for (const segment of segments) {

                    const elements = root.querySelectorAll(
                        `#${CSS.escape(segment.id)}`
                    );

                    if (elements.length !== 1) {
                        return false;
                    }

                    const element = elements[0];

                    const actual_value = element.value.trim();

                    if (
                        !actual_value ||
                        Number(actual_value) !== Number(segment.value)
                    ) {

                        console.log(
                            `Workday ${segment.segment} verification failed`
                        );

                        return false;
                    }

                    console.log(
                        `Workday ${segment.segment} verified:`,
                        actual_value
                    );
                }

                return true;
            }
        """, {
            "root": date_root,
            "segments": desired_segments
        })

    except Exception as e:

        print(f"Workday time input error: {e}")

        return False, state

    print(f"Workday time input complete: {complete}")

    if not complete:

        print("Workday time verification failed")

        return False, state

    # Execute the white pixel action.

    encoded_bytes, full_page_width, full_page_height = screenshot_process(
        state=state
    )

    context = state.get("context")

    page_count = len(context.pages)

    state = execute_action(
        current_answer=["white_pixel", -1],
        current_box=-1,
        full_page_width=full_page_width,
        full_page_height=full_page_height,
        page_count=page_count,
        state=state
    )

    print("Workday quick time process complete: True")

    return True, state

def quick_workday_select_or_search_process(
    current_answer: list,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):

    print("Going through quick Workday select or search process")
    print(f"Current answer: {current_answer}")

    page = state["current_page"]["page"]

    def get_workday_search_element():

        print("Retrieving active Workday search element")

        for frame in page.frames:

            try:

                active_element = frame.evaluate_handle("""
                    () => {

                        if (!document.hasFocus()) return null;

                        let active = document.activeElement;

                        while (active?.shadowRoot?.activeElement) {

                            active = active.shadowRoot.activeElement;

                        }

                        if (!active) return null;

                        if (
                            active.tagName.toLowerCase() === "input" &&
                            active.getAttribute("data-automation-id") === "searchBox" &&
                            active.getAttribute("data-uxi-widget-type") === "selectinput"
                        ) {

                            return active;

                        }

                        return null;

                    }
                """).as_element()

                if active_element is not None:

                    print("Compatible Workday search element found")

                    return active_element, frame

            except Exception as error:

                print(f"Workday active element detection error: {error}")

                continue

        print("No compatible Workday search element found")

        return None, None

    # --------------------------------------------------
    # DETECT INITIAL ACTIVE SEARCH ELEMENT
    # --------------------------------------------------

    active_element, active_frame = get_workday_search_element()

    if active_element is None:

        print("WORKDAY FAILED: No active search element")

        return False, state

    print(f"Active element: {active_element}")
    print(f"Active frame: {active_frame}")

    print("Active element HTML:")
    print(active_element.evaluate("(el) => el.outerHTML"))

    # --------------------------------------------------
    # RETRIEVE MULTISELECT ID
    # --------------------------------------------------

    multiselect_id = active_element.get_attribute(
        "data-uxi-multiselect-id"
    )

    print(f"Active multiselect ID: {repr(multiselect_id)}")

    if not multiselect_id:

        print("Active multiselect ID is empty")
        print("Checking original Workday search input")

        search_elements = active_frame.locator(
            'input[data-automation-id="searchBox"]'
            '[data-uxi-widget-type="selectinput"]'
            '[data-uxi-multiselect-id]:not([data-uxi-multiselect-id=""])'
        )

        valid_elements = []

        print(f"Search inputs with valid IDs: {search_elements.count()}")

        for i in range(search_elements.count()):

            element = search_elements.nth(i)

            element_id = element.get_attribute("id")

            element_multiselect_id = element.get_attribute(
                "data-uxi-multiselect-id"
            )

            visible = element.is_visible()

            print(f"Checking search input {i}")
            print(f"Input ID: {element_id}")
            print(f"Multiselect ID: {element_multiselect_id}")
            print(f"Visible: {visible}")

            if visible:

                valid_elements.append(element)

        print(f"Valid visible search elements: {len(valid_elements)}")

        if len(valid_elements) != 1:

            print("WORKDAY FAILED: Could not identify unique original search input")

            return False, state

        original_element = valid_elements[0]

        multiselect_id = original_element.get_attribute(
            "data-uxi-multiselect-id"
        )

        print(f"Recovered multiselect ID: {repr(multiselect_id)}")

    if not multiselect_id:

        print("WORKDAY FAILED: No valid multiselect ID found")

        return False, state

    print(f"Final multiselect ID: {multiselect_id}")
    print("Workday multiselect ID detection successful")

    # --------------------------------------------------
    # JAVASCRIPT OPTION RETRIEVAL
    # --------------------------------------------------

    options_script = """
        (multiselectId) => {

            const containers = Array.from(
                document.querySelectorAll(
                    '[data-automation-id="promptLeafNode"]'
                )
            ).filter(element =>

                element.getAttribute(
                    "data-uxi-multiselect-id"
                ) === multiselectId

            );

            return containers.filter(element => {

                const rect = element.getBoundingClientRect();
                const style = window.getComputedStyle(element);

                return (
                    rect.width > 0 &&
                    rect.height > 0 &&
                    style.display !== "none" &&
                    style.visibility !== "hidden"
                );

            }).map(element => {

                const option = element.querySelector(
                    '[data-automation-id="promptOption"]'
                );

                return {

                    id: option?.id,

                    text:
                        option?.getAttribute("data-automation-label") ||
                        option?.textContent.trim(),

                    checkbox:
                        element.querySelector(
                            'input[type="checkbox"]'
                        ) !== null,

                    radio:
                        element.querySelector(
                            'input[type="radio"]'
                        ) !== null,

                    expandable:
                        element.getAttribute(
                            "data-uxi-multiselectlistitem-type"
                        ) === "2" ||

                        element.getAttribute(
                            "data-uxi-multiselectlistitem-hassidecharm"
                        ) === "true",

                    selected:
                        element.getAttribute(
                            "data-uxi-multiselectlistitem-isselected"
                        ) === "true"

                };

            }).filter(option =>

                option.id &&
                option.text &&
                (
                    option.checkbox ||
                    option.radio ||
                    option.expandable
                )

            );

        }
    """

    # --------------------------------------------------
    # JAVASCRIPT OPTION CLICK
    # --------------------------------------------------

    click_option_script = """
        ({optionId, multiselectId, desiredText}) => {

            const option = document.getElementById(optionId);

            if (!option) return false;

            const container = option.closest(
                '[data-automation-id="promptLeafNode"]'
            );

            if (!container) return false;

            if (
                container.getAttribute(
                    "data-uxi-multiselect-id"
                ) !== multiselectId
            ) {

                return false;

            }

            const currentText =
                option.getAttribute("data-automation-label") ||
                option.textContent.trim();

            if (currentText !== desiredText) {

                return false;

            }

            option.click();

            return true;

        }
    """

    def get_options():

        try:

            options = active_frame.evaluate(
                options_script,
                multiselect_id
            )

            print(f"Retrieved Workday options: {len(options)}")

            for index, option in enumerate(options):

                print(
                    f"Option {index}: {option['text']} | "
                    f"Checkbox: {option['checkbox']} | "
                    f"Radio: {option['radio']} | "
                    f"Expandable: {option['expandable']} | "
                    f"Selected: {option['selected']}"
                )

            return options

        except Exception as error:

            print(f"Workday option retrieval failed: {error}")

            return []

    def click_option(option):

        print(f"Attempting to click Workday option: {option['text']}")

        try:

            clicked = active_frame.evaluate(
                click_option_script,
                {
                    "optionId": option["id"],
                    "multiselectId": multiselect_id,
                    "desiredText": option["text"]
                }
            )

            print(f"Workday option click successful: {clicked}")

            return clicked

        except Exception as error:

            print(f"Workday option click failed: {error}")

            return False

    def valid_option_index(desired_option, options):

        return (
            isinstance(desired_option, int)
            and not isinstance(desired_option, bool)
            and 0 <= desired_option < len(options)
        )

    # --------------------------------------------------
    # RETRIEVE SEARCH INPUT
    # --------------------------------------------------

    def get_search_input():

        focused_element, focused_frame = get_workday_search_element()

        if (
            focused_element is not None
            and focused_frame == active_frame
        ):

            focused_id = focused_element.get_attribute(
                "data-uxi-multiselect-id"
            )

            print(f"Focused search input UUID: {repr(focused_id)}")

            if not focused_id or focused_id == multiselect_id:

                print("Using currently focused Workday search input")

                return focused_element

        search_inputs = active_frame.locator(
            '[data-automation-id="searchBox"]'
            f'[data-uxi-multiselect-id="{multiselect_id}"]'
        )

        if search_inputs.count() != 1:

            print("Could not retrieve original Workday search input")

            return None

        print("Using original Workday search input")

        return search_inputs.first

    def enter_search(search_text):

        print(f"Entering Workday search: {search_text}")

        search_input = get_search_input()

        if search_input is None:

            return False

        try:

            search_input.click()

            search_input.fill(search_text)

            time.sleep(0.5)

            search_input.press("Enter")

            time.sleep(4)

            print("Workday search entered successfully")

            return True

        except Exception as error:

            print(f"Workday search failed: {error}")

            return False

    # --------------------------------------------------
    # RETRIEVE INITIAL OPTIONS
    # --------------------------------------------------

    time.sleep(1)

    initial_options = get_options()

    print(f"Workday initial options: {initial_options}")

    single_selection = len(initial_options) > 1

    if initial_options:

        if all(
            option["checkbox"]
            for option in initial_options
        ):

            single_selection = False

    print(f"Workday single selection: {single_selection}")

    incorrect_searches = []

    selected_options = []

    selection_complete = False

    # --------------------------------------------------
    # SINGLE SELECTION SEARCH
    # --------------------------------------------------

    if single_selection:

        print("Going through Workday single selection search")

        new_current_answer = current_answer.copy()

        new_current_answer.append(
            "This question requires one final answer. "
            "Return three alternative search terms that have "
            "the highest likelihood of finding the correct answer. "
            "These are backup searches for the same answer, "
            "not separate answers."
        )

        list_text, state = quick_search_process(
            current_answer=new_current_answer,
            incorrect_searches=incorrect_searches,
            allowed_multiple_searches=True,
            state=state
        )

        print(f"Workday single selection searches: {list_text}")

        if not list_text:

            return False, state

        for search_text in list_text[:3]:

            search_text = str(search_text).strip()

            if not search_text:

                continue

            if search_text.lower() in incorrect_searches:

                continue

            incorrect_searches.append(
                search_text.lower()
            )

            print(f"Workday search text: {search_text}")

            if not enter_search(search_text):

                continue

            options = get_options()

            total_options = [
                option["text"]
                for option in options
            ]

            print(f"Workday search options: {total_options}")

            if not total_options:

                print("No options found for current search")

                continue

            desired_option, state = adaptive_quick_select_process(
                current_answer=current_answer,
                current_search=search_text,
                total_options=total_options,
                state=state
            )

            print(f"Workday desired option: {desired_option}")

            if not valid_option_index(
                desired_option,
                options
            ):

                print("No valid option selected. Trying backup search.")

                continue

            selected_option = options[desired_option]

            if not click_option(selected_option):

                continue

            selected_options.append(
                selected_option["text"]
            )

            print(f"Selected Workday option: {selected_option['text']}")

            selection_complete = True

            break

    # --------------------------------------------------
    # MULTIPLE SELECTION SEARCH
    # --------------------------------------------------

    else:

        print("Going through Workday multiple selection search")

        new_current_answer = current_answer.copy()

        new_current_answer.append(
            "This question allows multiple answers. "
            "Return the individual search terms for each answer "
            "that should truthfully be selected based on "
            "the user profile."
        )

        list_text, state = quick_search_process(
            current_answer=new_current_answer,
            incorrect_searches=incorrect_searches,
            allowed_multiple_searches=True,
            state=state
        )

        print(f"Workday multiple selection searches: {list_text}")

        if not list_text:

            return False, state

        for search_text in list_text:

            search_text = str(search_text).strip()

            if not search_text:

                continue

            if search_text.lower() in incorrect_searches:

                continue

            incorrect_searches.append(
                search_text.lower()
            )

            print(f"Workday search text: {search_text}")

            if not enter_search(search_text):

                continue

            options = get_options()

            total_options = [
                option["text"]
                for option in options
            ]

            print(f"Workday search options: {total_options}")

            if not total_options:

                continue

            desired_option, state = adaptive_quick_select_process(
                current_answer=current_answer,
                current_search=search_text,
                total_options=total_options,
                state=state
            )

            if not valid_option_index(
                desired_option,
                options
            ):

                print("No valid Workday option selected")

                continue

            selected_option = options[desired_option]

            if selected_option["text"] in selected_options:

                print("Workday option already processed")

                continue

            if selected_option["selected"]:

                print("Workday option already selected")

                selected_options.append(
                    selected_option["text"]
                )

                continue

            if not click_option(selected_option):

                continue

            selected_options.append(
                selected_option["text"]
            )

            print(f"Selected Workday option: {selected_option['text']}")

            time.sleep(1)

        selection_complete = len(selected_options) > 0

    # --------------------------------------------------
    # CHECK INITIAL SELECTION
    # --------------------------------------------------

    print(f"Workday selected options: {selected_options}")
    print(f"Workday initial selection complete: {selection_complete}")

    if not selection_complete:

        print("Workday initial selection failed")

        return False, state

    # --------------------------------------------------
    # CHECK FOR ADDITIONAL OPTIONS
    # --------------------------------------------------

    time.sleep(0.5)

    print("Checking for additional Workday options")
    print(f"Using original multiselect ID: {multiselect_id}")

    complete, state = review_workday_search_process(
        current_answer=current_answer,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        active_frame=active_frame,
        multiselect_id=multiselect_id,
        state=state
    )

    print(f"Quick Workday select or search process complete: {complete}")

    return complete, state

def quick_greenhouse_dropdown_process(
    current_answer: dict,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    print("Going through quick Greenhouse dropdown process")

    page = state["current_page"]["page"]

    dropdown_details = None
    dropdown_frame = None

    # 1. Find active Greenhouse dropdown and retrieve options
    for frame in page.frames:
        try:
            details = frame.evaluate("""
                () => {
                    const element = document.activeElement;

                    if (
                        !element ||
                        element.getAttribute("role") !== "combobox" ||
                        !element.classList.contains("select__input") ||
                        element.getAttribute("aria-expanded") !== "true"
                    ) {
                        return null;
                    }

                    const inputId = element.id;
                    const menuId = element.getAttribute("aria-controls");

                    if (!inputId || !menuId) {
                        return null;
                    }

                    const menu = document.getElementById(menuId);

                    if (!menu) {
                        return null;
                    }

                    const options = Array.from(
                        menu.querySelectorAll('[role="option"]')
                    ).filter(option =>
                        option.id &&
                        option.textContent.trim() !== "" &&
                        option.getAttribute("aria-disabled") !== "true"
                    ).map((option, index) => ({
                        index: index,
                        id: option.id,
                        text: option.textContent.trim()
                    }));

                    if (options.length === 0) {
                        return null;
                    }

                    return {
                        input_id: inputId,
                        menu_id: menuId,
                        options: options
                    };
                }
            """)

            if details:
                dropdown_details = details
                dropdown_frame = frame
                break

        except Exception as e:
            print(f"Greenhouse dropdown detection error: {e}")
            continue

    if dropdown_details is None or dropdown_frame is None:
        print("Greenhouse active dropdown not found or closed")
        return False, state

    input_id = dropdown_details["input_id"]
    options = dropdown_details["options"]

    print(f"Greenhouse dropdown details: {dropdown_details}")

    # 2. Create total_options for adaptive_select_process
    total_options = [
        option["text"]
        for option in options
    ]

    print(f"Greenhouse total options: {total_options}")

    # 3. Determine desired option
    desired_option, state = adaptive_select_process(
        current_answer=current_answer,
        total_options=total_options,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    print(f"Greenhouse desired option: {desired_option}")

    # 4. Validate desired option
    if (
        desired_option is None or
        type(desired_option) is not int or
        desired_option < 0 or
        desired_option >= len(options)
    ):
        print("Invalid Greenhouse desired option")
        return False, state

    selected_option = options[desired_option]

    print(f"Greenhouse selected option: {selected_option}")

    # 5. Retrieve fresh dropdown options and click desired option
    try:
        selection_result = dropdown_frame.evaluate("""
            ({input_id, selected_text}) => {

                const element = document.getElementById(input_id);

                if (
                    !element ||
                    element.getAttribute("aria-expanded") !== "true"
                ) {
                    return {
                        success: false,
                        reason: "Dropdown closed during AI call"
                    };
                }

                const menuId = element.getAttribute("aria-controls");

                const menu = menuId
                    ? document.getElementById(menuId)
                    : null;

                if (!menu) {
                    return {
                        success: false,
                        reason: "Dropdown listbox no longer exists"
                    };
                }

                const options = Array.from(
                    menu.querySelectorAll('[role="option"]')
                ).filter(option =>
                    option.id &&
                    option.textContent.trim() !== "" &&
                    option.getAttribute("aria-disabled") !== "true"
                );

                const matchingOptions = options.filter(option =>
                    option.textContent.trim() === selected_text
                );

                if (matchingOptions.length !== 1) {
                    return {
                        success: false,
                        reason: "Desired option missing or ambiguous"
                    };
                }

                const option = matchingOptions[0];

                const optionId = option.id;
                const optionText = option.textContent.trim();

                option.click();

                return {
                    success: true,
                    option_id: optionId,
                    option_text: optionText
                };
            }
        """, {
            "input_id": input_id,
            "selected_text": selected_option["text"]
        })

        if not selection_result or not selection_result["success"]:
            print(f"Greenhouse selection failed: {selection_result}")
            return False, state

        print(
            f"Greenhouse clicked option ID: "
            f"{selection_result['option_id']}"
        )

        print(
            f"Greenhouse clicked option text: "
            f"{selection_result['option_text']}"
        )

    except Exception as e:
        print(f"Greenhouse dropdown selection error: {e}")
        return False, state

    # 6. Verify successful selection
    try:
        dropdown_frame.wait_for_function("""
            ({input_id, selected_text}) => {

                const element = document.getElementById(input_id);

                if (!element) {
                    return false;
                }

                const container = element.closest(".select__control");

                if (!container) {
                    return false;
                }

                const selectedValues = Array.from(
                    container.querySelectorAll(
                        ".select__single-value, .select__multi-value__label"
                    )
                ).map(element =>
                    element.textContent.trim()
                );

                return selectedValues.includes(selected_text);
            }
        """, arg={
            "input_id": input_id,
            "selected_text": selected_option["text"]
        }, timeout=2000)

        print(
            f"Greenhouse successfully selected: "
            f"{selected_option['text']}"
        )

        return True, state

    except Exception as e:
        print(f"Greenhouse selection verification failed: {e}")
        return False, state

def quick_oracle_dropdown_process(
    current_answer: dict,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    print("Going through quick Oracle dropdown process")

    page = state["current_page"]["page"]

    dropdown_details = None
    dropdown_frame = None

    # 1. Find active Oracle dropdown and retrieve options
    for frame in page.frames:
        try:
            details = frame.evaluate("""
                () => {
                    const element = document.activeElement;

                    if (
                        !element ||
                        element.getAttribute("role") !== "combobox" ||
                        !element.classList.contains("cx-select-input") ||
                        element.getAttribute("aria-expanded") !== "true"
                    ) {
                        return null;
                    }

                    const inputId = element.id;
                    const menuId = element.getAttribute("aria-controls");

                    if (!inputId || !menuId) {
                        return null;
                    }

                    const menu = document.getElementById(menuId);

                    if (!menu) {
                        return null;
                    }

                    const options = Array.from(
                        menu.querySelectorAll('[role="gridcell"]')
                    ).filter(option =>
                        option.id &&
                        option.textContent.trim() !== "" &&
                        option.getAttribute("aria-disabled") !== "true"
                    ).map((option, index) => ({
                        index: index,
                        id: option.id,
                        text: option.textContent.trim()
                    }));

                    if (options.length === 0) {
                        return null;
                    }

                    return {
                        input_id: inputId,
                        menu_id: menuId,
                        options: options
                    };
                }
            """)

            if details:
                dropdown_details = details
                dropdown_frame = frame
                break

        except Exception as e:
            print(f"Oracle dropdown detection error: {e}")
            continue

    if dropdown_details is None or dropdown_frame is None:
        print("Oracle active dropdown not found or closed")
        return False, state

    input_id = dropdown_details["input_id"]
    options = dropdown_details["options"]

    print(f"Oracle input ID: {input_id}")
    print(f"Oracle total available options: {len(options)}")

    # 2. Create total_options for adaptive_select_process
    total_options = [
        option["text"]
        for option in options
    ]

    print(f"Oracle total options: {total_options}")

    # 3. Determine desired option
    desired_option, state = adaptive_select_process(
        current_answer=current_answer,
        total_options=total_options,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    print(f"Oracle desired option: {desired_option}")

    # 4. Validate desired option
    if (
        desired_option is None or
        type(desired_option) is not int or
        desired_option < 0 or
        desired_option >= len(options)
    ):
        print("Invalid Oracle desired option")
        return False, state

    selected_option = options[desired_option]

    print(f"Oracle selected option: {selected_option}")

    # 5. Retrieve fresh dropdown options and click desired option
    try:
        selection_result = dropdown_frame.evaluate("""
            ({input_id, selected_text}) => {

                const element = document.getElementById(input_id);

                if (
                    !element ||
                    element.getAttribute("aria-expanded") !== "true"
                ) {
                    return {
                        success: false,
                        reason: "Dropdown closed during AI call"
                    };
                }

                const menuId = element.getAttribute("aria-controls");

                const menu = menuId
                    ? document.getElementById(menuId)
                    : null;

                if (!menu) {
                    return {
                        success: false,
                        reason: "Dropdown menu no longer exists"
                    };
                }

                const options = Array.from(
                    menu.querySelectorAll('[role="gridcell"]')
                ).filter(option =>
                    option.id &&
                    option.textContent.trim() !== "" &&
                    option.getAttribute("aria-disabled") !== "true"
                );

                const matchingOptions = options.filter(option =>
                    option.textContent.trim() === selected_text
                );

                if (matchingOptions.length !== 1) {
                    return {
                        success: false,
                        reason: "Desired option missing or ambiguous"
                    };
                }

                const option = matchingOptions[0];

                const optionId = option.id;
                const optionText = option.textContent.trim();

                // Capture input details before clicking
                const beforeClick = {
                    value: element.value,
                    expanded: element.getAttribute("aria-expanded"),
                    focused: document.activeElement === element
                };

                option.click();

                // Retrieve fresh input after clicking
                const updatedElement = document.getElementById(input_id);

                const afterClick = {
                    found: !!updatedElement,
                    value: updatedElement?.value,
                    expanded: updatedElement?.getAttribute("aria-expanded"),
                    focused: document.activeElement === updatedElement,
                    html: updatedElement?.outerHTML
                };

                return {
                    success: true,
                    option_id: optionId,
                    option_text: optionText,
                    before_click: beforeClick,
                    after_click: afterClick
                };
            }
        """, {
            "input_id": input_id,
            "selected_text": selected_option["text"]
        })

        if not selection_result or not selection_result["success"]:
            print(f"Oracle selection failed: {selection_result}")
            return False, state

        print(
            f"Oracle clicked option ID: "
            f"{selection_result['option_id']}"
        )

        print(
            f"Oracle clicked option text: "
            f"{selection_result['option_text']}"
        )

        print(
            f"Oracle before click: "
            f"{selection_result['before_click']}"
        )

        print(
            f"Oracle after click: "
            f"{selection_result['after_click']}"
        )

    except Exception as e:
        print(f"Oracle dropdown selection error: {e}")
        return False, state

    # 6. Verify successful selection
    try:
        dropdown_frame.wait_for_function("""
            ({input_id, selected_text}) => {

                const element = document.getElementById(input_id);

                if (!element) {
                    return false;
                }

                const selectedValue = element.value?.trim();

                // Special verification for phone country codes
                if (input_id.startsWith("country-codes-dropdown")) {

                    const expectedCode = selected_text.match(
                        /^[+][0-9]+/
                    )?.[0];

                    if (!expectedCode) {
                        return false;
                    }

                    return (
                        selectedValue === expectedCode &&
                        element.getAttribute("aria-expanded") === "false"
                    );
                }

                // Standard Oracle dropdown verification
                return selectedValue === selected_text;
            }
        """, arg={
            "input_id": input_id,
            "selected_text": selected_option["text"]
        }, timeout=2000)

        if input_id.startswith("country-codes-dropdown"):
            print("Oracle country calling code verified")

        print(
            f"Oracle successfully selected: "
            f"{selected_option['text']}"
        )

        return True, state

    except Exception as e:
        print(f"Oracle selection verification failed: {e}")
        return False, state

def quick_time_process(
    current_answer: list,
    date_type: str,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]

    active_element = None
    date_type = None

    for frame in page.frames:
        try:
            element = frame.evaluate_handle("""
                () => {
                    if (!document.hasFocus()) {
                        return null;
                    }

                    let element = document.activeElement;

                    while (element?.shadowRoot?.activeElement) {
                        element = element.shadowRoot.activeElement;
                    }

                    if (!element) {
                        return null;
                    }

                    const tagName = element.tagName.toLowerCase();

                    if (["iframe", "frame", "body", "html"].includes(tagName)) {
                        return null;
                    }

                    const inputType = element.getAttribute("type");

                    if (tagName !== "input" || !["date", "month"].includes(inputType)) {
                        return null;
                    }

                    return element;
                }
            """).as_element()

            if element is not None:
                active_element = element
                date_type = active_element.get_attribute("type")
                break

        except Exception as e:
            print(f"Quick time active element error: {e}")

    if active_element is None or date_type not in ["date", "month"]:
        return False, state

    print(f"Quick time active element: {active_element}")
    print(f"Quick time date type: {date_type}")

    prompt = f"""

You're an AI Applicant Helper in the quick time Process.

You're goal in the quick time process is to look at the current question, input type, and user profile to answer the question.


Example response 1

{{

year: 2029,

month: 8,

day: 30

}}

Example response 2

{{

year: 1998,

month: 12,

day: None

}}

Current Question: {current_answer}

Date type: {date_type}

USER PROFILE
User Profile: {state["user_profile"]}

"""

    response = quick_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                }
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)

    answer = response["parsed"]
    print(f"quick time answer: {answer}")

    year = answer.get("year")
    month = answer.get("month")
    day = answer.get("day")

    if year is None or month is None:
        return False, state

    try:
        year = int(year)
        month = int(month)

        if date_type == "date":
            if day is None:
                return False, state

            day = int(day)
            desired_text = datetime(year, month, day).strftime("%Y-%m-%d")

        elif date_type == "month":
            desired_text = datetime(year, month, 1).strftime("%Y-%m")

    except (ValueError, TypeError, OverflowError):
        return False, state

    try:
        active_element.fill(desired_text)
    except Exception:
        print("active element filling didn't work")
        return False, state

    complete, state = review_quick_process(current_answer=current_answer, desired_text=desired_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    return complete, state

def adaptive_quick_time_process(current_answer: dict, date_type: str, state: ApplicationState):
    page = state["current_page"]
    prompt = f"""
You're an AI Applicant Helper in the adaptive quick time process.

You will look at the current question, the date_type, and the USER Profile to answer the question.

Current Question: {current_answer}

Date Type: {date_type}

If the date type is year your example response format will be this.

{{
year: 2028
}}

If the date type is month your example response format will be this.

{{
year: 2024
month: 10
}}

If the date type is day your example response format will be this.

{{
year: 2007
month: 14
day: 29
}}

USER PROFILE
User Profile: {state["user_profile"]}
"""
    response = quick_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    details = response["raw"]
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    year = answer.get("year")
    month = answer.get("month")
    day = answer.get("day")
    return year, month, day, state
    

def quick_search_process(current_answer: dict, incorrect_searches: list, allowed_multiple_searches: bool, state: ApplicationState):
    page = state["current_page"]["page"]

    prompt = f"""
You're an AI Applicant in the quick search process.

You're job is to look at the current Question and the USER PROFILE to answer the Current question with a list of text as the response

You will also look at the list of incorrect searches so far and then see if we are allowed to give multiple searches or not.


Current Question: {current_answer}

Allowed Multiple Searches: {allowed_multiple_searches}

Incorrect Searches: {incorrect_searches}

Example Response 1: {{list_text: [state]}}

IF we should have multiple searches and we are allowed then you can do something like this.
Make sure your searches only include one word and not multiple for earch search.
5, It should be only one one searches, Carolina and not North Carolina (only wone word), Ex: [Carolina, Wyoming, Mexico].
Bad Search: [North Carolina, Now Wyoming, New Mexico]
Example Response 2: {{list_text: [skill 1, skill 2, skill 10]}}

USER PROFILE
User Profile: {state["user_profile"]}
"""
    response = quick_search_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"quick search answer: {answer}")
    list_text = answer.get("list_text")
    return list_text, state

def adaptive_quick_select_process(current_answer: list, current_search: str, total_options: list[str], state: ApplicationState):

    total = []

    for i in range(len(total_options)):
        total.append({
            "option": i,
            "option_text": total_options[i]
        })

    print(f"Total options: {total}")

    if not total_options:
        return None, state

    prompt = f"""

You're an AI Applicant Helper in the adaptive quick select process.

Your job is to look at the current question, current search,
the available options, and the USER PROFILE to answer
the current question to the best of your ability.

Current Question: {current_answer}

Current Search: {current_search}

Every Option: {total}

Choose the option that correctly answers the current question
based on the USER PROFILE and the current search.

If the current search is empty, choose the option based on
the current question and USER PROFILE.

If none of the available options are even remotely close to the current search or match the intended search, return None

Follow any additional selection instructions provided
in the Current Question, while keeping the answer truthful.

Example Response 1:

{{desired_option: 8, reason: whatever your reason}}

Example Response 2:

{{desired_option: None, reason: whatever your reason}}

USER PROFILE
User Profile: {state["user_profile"]}

"""

    response = quick_select_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])

    state["total_ai_calls"] += 1

    print(f"total ai calls: {state['total_ai_calls']}")

    details = response["raw"]

    new_tokens, model_name = details_process(
        details=details
    )

    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )

    answer = response["parsed"]

    desired_option = answer.get("desired_option")

    print(f"Adaptive Quick Select Answer: {answer}")

    if desired_option is None:
        return None, state

    if (
        not isinstance(desired_option, int)
        or isinstance(desired_option, bool)
        or not 0 <= desired_option < len(total_options)
    ):
        return None, state

    return desired_option, state

def quick_smart_recruiters_select_or_search_process(current_answer: dict, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    active_element = page.locator(":focus")
    has_type = False

    if active_element.count() == 1:
        tag_name = active_element.evaluate("(element) => element.tagName.toLowerCase()")
        input_type = active_element.get_attribute("type")
        role = active_element.get_attribute("role")
        aria_autocomplete = active_element.get_attribute("aria-autocomplete")
        aria_haspopup = active_element.get_attribute("aria-haspopup")
        has_type = tag_name == "input" and input_type == "text" and role == "combobox" and aria_autocomplete in ["list", "both"] and aria_haspopup == "listbox"

    if not has_type:
        active_element = page.evaluate_handle("document.activeElement").as_element()

        if active_element:
            tag_name = active_element.evaluate("(element) => element.tagName.toLowerCase()")
            input_type = active_element.get_attribute("type")
            role = active_element.get_attribute("role")
            aria_autocomplete = active_element.get_attribute("aria-autocomplete")
            aria_haspopup = active_element.get_attribute("aria-haspopup")
            has_type = tag_name == "input" and input_type == "text" and role == "combobox" and aria_autocomplete in ["list", "both"] and aria_haspopup == "listbox"

    if not has_type:
        return False, state

    dropdown_script = """
    (element) => {
        let current = element;

        while (current) {
            if (current.tagName?.toLowerCase() === "spl-dropdown") {
                return current;
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return null;
    }
    """

    dropdown_handle = active_element.evaluate_handle(dropdown_script)
    dropdown = dropdown_handle.as_element()

    if not dropdown:
        return False, state

    option_script = """
    (element) => {
        function findOptions(root) {
            let options = [...root.querySelectorAll("spl-select-option")];

            for (const child of root.querySelectorAll("*")) {
                if (child.shadowRoot) {
                    options.push(...findOptions(child.shadowRoot));
                }
            }

            return options;
        }

        return findOptions(element).map((option, index) => ({
            index: index,
            value: option.getAttribute("value"),
            text: option.textContent.trim(),
            disabled: option.hasAttribute("disabled")
        }));
    }
    """

    click_script = """
    (element, desiredIndex) => {
        function findOptions(root) {
            let options = [...root.querySelectorAll("spl-select-option")];

            for (const child of root.querySelectorAll("*")) {
                if (child.shadowRoot) {
                    options.push(...findOptions(child.shadowRoot));
                }
            }

            return options;
        }

        const options = findOptions(element);
        const option = options[desiredIndex];

        if (!option || option.hasAttribute("disabled")) {
            return false;
        }

        option.click();
        return true;
    }
    """

    def get_options():
        all_options = dropdown.evaluate(option_script)
        return [option for option in all_options if option["value"] != "#spl-custom-option" and option["text"] and not option["disabled"]]

    options = get_options()
    incorrect_searches = []

    for attempt in range(3):
        if options:
            break

        list_text, state = quick_search_process(current_answer=current_answer, incorrect_searches=incorrect_searches, allowed_multiple_searches=False, state=state)

        if not isinstance(list_text, list) or len(list_text) != 1:
            return False, state

        search_text = str(list_text[0]).strip()

        if not search_text or search_text.lower() in [str(search).lower() for search in incorrect_searches]:
            return False, state

        active_element.fill("")
        page.keyboard.type(search_text)
        page.wait_for_timeout(500)

        options = get_options()

        if not options:
            incorrect_searches.append(search_text)

    if not options:
        return False, state

    total_options = [option["text"] for option in options]

    desired_option, state = adaptive_select_process(current_answer=current_answer, total_options=total_options, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    if not isinstance(desired_option, int) or isinstance(desired_option, bool) or not 0 <= desired_option < len(options):
        return False, state

    desired_text = options[desired_option]["text"]
    desired_index = options[desired_option]["index"]

    clicked = dropdown.evaluate(click_script, desired_index)

    if not clicked:
        return False, state

    complete, state = review_quick_process(current_answer=current_answer, desired_text=desired_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    return complete, state

def adaptive_quick_time_process(current_answer: list, state: ApplicationState):

    prompt = f"""

You're an AI Applicant Helper in the adaptive quick time process.

Your goal in the adaptive quick time process is to look at the
current question and USER PROFILE to determine the correct date
that answers the question.

You MUST always return a valid day, month, and year.

Never return None for any date component.

Even if the question only requires a month and year, or only a
year, you must still return all three date components.

If the exact day is unknown, use the first day of the month.

If the exact month is unknown, use January.

Use the USER PROFILE to determine the correct year.
If the exact year is unavailable, use the most reasonable
estimate based on the available information.

Make sure the returned date is a valid calendar date.

Example response 1

{{
    year: 2029,
    month: 8,
    day: 30
}}

Example response 2

{{
    year: 1998,
    month: 12,
    day: 1
}}

Example response 3

{{
    year: 2025,
    month: 1,
    day: 1
}}

Current Question: {current_answer}

USER PROFILE
User Profile: {state["user_profile"]}

"""

    response = quick_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                }
            ]
        }
    ])

    state["total_ai_calls"] += 1

    print(f"total ai calls: {state['total_ai_calls']}")

    details = response["raw"]

    new_tokens, model_name = details_process(details=details)

    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )

    answer = response["parsed"]

    print(f"Adaptive quick time answer: {answer}")

    year = int(answer["year"])
    month = int(answer["month"])
    day = int(answer["day"])

    # Validate the calendar date.
    datetime(year, month, day)

    print(f"Adaptive quick time day: {day}")
    print(f"Adaptive quick time month: {month}")
    print(f"Adaptive quick time year: {year}")

    return day, month, year, state

from datetime import date

def quick_smart_recruiters_time_process(current_answer: list, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    # First method: Playwright focused element.
    active_element = page.locator(":focus")
    has_type = False

    check_script = """
    (element) => {
        return element.tagName.toLowerCase() === "input"
            && element.type === "text"
            && element.hasAttribute("data-input")
            && element.classList.contains("flatpickr-input")
            && element.getAttribute("aria-haspopup") === "grid";
    }
    """

    if active_element.count() == 1:
        has_type = active_element.evaluate(check_script)

    # Second method: Deep focus through Shadow DOM.
    if not has_type:
        focus_script = """
        () => {
            let active = document.activeElement;

            while (active?.shadowRoot?.activeElement) {
                active = active.shadowRoot.activeElement;
            }

            return active;
        }
        """

        active_element = page.evaluate_handle(focus_script).as_element()

        if active_element:
            has_type = active_element.evaluate(check_script)

    if not has_type:
        return False, state

    # Locate the Flatpickr instance and inspect its configuration.
    flatpickr_script = """
    (element) => {
        let current = element;

        while (current) {
            if (current._flatpickr) {
                const fp = current._flatpickr;

                return {
                    found: true,
                    date_format: fp.config.dateFormat,
                    alt_format: fp.config.altFormat,
                    enable_time: fp.config.enableTime,
                    month_picker: !!fp.config.plugins?.some(plugin => String(plugin).includes("monthSelect"))
                };
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return {found: false};
    }
    """

    flatpickr_details = active_element.evaluate(flatpickr_script)

    if not flatpickr_details["found"]:
        return False, state

    # Determine which date components the field expects.
    date_format = flatpickr_details.get("date_format") or ""
    alt_format = flatpickr_details.get("alt_format") or ""

    if flatpickr_details.get("month_picker"):
        date_type = "month"
    elif "d" in date_format or "j" in date_format:
        date_type = "day"
    elif any(token in date_format for token in ["m", "n", "M", "F"]):
        date_type = "month"
    elif "Y" in date_format or "y" in date_format:
        date_type = "year"
    elif "d" in alt_format or "j" in alt_format:
        date_type = "day"
    else:
        date_type = "month"

    # Ask the LLM to determine the appropriate date.
    year, month, day, state = adaptive_quick_time_process(current_answer=current_answer, date_type=date_type, state=state)

    # Validate and construct a complete date for Flatpickr.
    try:
        year = int(year)

        if date_type == "year":
            month = 1
            day = 1

        elif date_type == "month":
            month = int(month)
            day = 1

        else:
            month = int(month)
            day = int(day)

        selected_date = date(year, month, day)
        date_value = selected_date.strftime("%Y-%m-%d")

    except (TypeError, ValueError, OverflowError):
        return False, state

    # Set the date using the Flatpickr instance.
    set_date_script = """
    (element, dateValue) => {
        let current = element;

        while (current) {
            if (current._flatpickr) {
                const fp = current._flatpickr;

                fp.setDate(dateValue, true, "Y-m-d");

                return {
                    success: fp.selectedDates.length > 0,
                    value: element.value
                };
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return {success: false, value: null};
    }
    """

    result = active_element.evaluate(set_date_script, date_value)

    if not result["success"]:
        return False, state

    # Once the date is set, immediately review and return.
    complete, state = review_quick_process(current_answer=current_answer, desired_text=result["value"], old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)

    return complete, state

def get_smart_recruiters_options(dropdown):
    option_script = """
    (element) => {
        function findOptions(root) {
            let options = [...root.querySelectorAll("spl-select-option")];

            if (root.shadowRoot) {
                options.push(...findOptions(root.shadowRoot));
            }

            for (const child of root.querySelectorAll("*")) {
                if (child.shadowRoot) {
                    options.push(...findOptions(child.shadowRoot));
                }
            }

            return options;
        }

        return findOptions(element).map((option, index) => ({
            index: index,
            value: option.getAttribute("value"),
            text: option.textContent.trim(),
            disabled: option.hasAttribute("disabled"),
            is_custom: option.getAttribute("value") === "#spl-custom-option"
        }));
    }
    """

    all_options = dropdown.evaluate(option_script)

    options = [
        option for option in all_options
        if option["text"] and not option["disabled"]
    ]

    return options

def click_smart_recruiters_option(dropdown, desired_option: dict):
    click_script = """
    (element, desiredOption) => {
        function findOptions(root) {
            let options = [...root.querySelectorAll("spl-select-option")];

            if (root.shadowRoot) {
                options.push(...findOptions(root.shadowRoot));
            }

            for (const child of root.querySelectorAll("*")) {
                if (child.shadowRoot) {
                    options.push(...findOptions(child.shadowRoot));
                }
            }

            return options;
        }

        const options = findOptions(element);

        const option = options.find(option =>
            option.getAttribute("value") === desiredOption.value
            && option.textContent.trim() === desiredOption.text
            && !option.hasAttribute("disabled")
        );

        if (!option) {
            return false;
        }

        option.click();

        return true;
    }
    """

    clicked = dropdown.evaluate(click_script, desired_option)

    return clicked

def quick_smart_recruiters_restricted_search_process(current_answer: list, active_element, dropdown, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    incorrect_searches = []

    search_answer = current_answer.copy()

    search_answer.append(
        "If we are searching for a university this must be the exact "
        "university name of what it is in real life, the search restrictions "
        "are very specific for SmartRecruiters."
    )

    options = [
        option for option in get_smart_recruiters_options(dropdown)
        if not option["is_custom"]
    ]

    selected_option = None

    # Check the options that are already available
    if options:
        total_options = [option["text"] for option in options]

        print(f"SmartRecruiters Initial Options: {total_options}")

        desired_option, state = adaptive_select_process(
            current_answer=current_answer,
            total_options=total_options,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

        if (
            isinstance(desired_option, int)
            and not isinstance(desired_option, bool)
            and desired_option >= 0
            and desired_option < len(options)
        ):
            selected_option = options[desired_option]

    # Search for additional options if no suitable option was found
    for attempt in range(3):
        if selected_option is not None:
            break

        print(f"SmartRecruiters Search Attempt: {attempt + 1}")

        list_text, state = quick_search_process(
            current_answer=search_answer,
            incorrect_searches=incorrect_searches,
            allowed_multiple_searches=False,
            state=state
        )

        if not isinstance(list_text, list) or len(list_text) != 1:
            return False, state

        search_text = str(list_text[0]).strip()

        if not search_text or search_text.lower() in [
            str(search).lower() for search in incorrect_searches
        ]:
            return False, state

        print(f"SmartRecruiters Search Text: {search_text}")

        active_element.fill("")
        page.keyboard.type(search_text)
        page.wait_for_timeout(500)

        options = [
            option for option in get_smart_recruiters_options(dropdown)
            if not option["is_custom"]
        ]

        if not options:
            print("No SmartRecruiters options found")

            incorrect_searches.append(search_text)
            continue

        total_options = [option["text"] for option in options]

        print(f"SmartRecruiters Total Options: {total_options}")

        desired_option, state = adaptive_select_process(
            current_answer=current_answer,
            total_options=total_options,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

        print(f"SmartRecruiters Desired Option: {desired_option}")

        if (
            not isinstance(desired_option, int)
            or isinstance(desired_option, bool)
            or desired_option < 0
            or desired_option >= len(options)
        ):
            print("No suitable SmartRecruiters option found")

            incorrect_searches.append(search_text)
            continue

        selected_option = options[desired_option]
        break

    if selected_option is None:
        print("SmartRecruiters restricted search failed")
        return False, state

    desired_text = selected_option["text"]

    print(f"SmartRecruiters Selected Option: {desired_text}")

    clicked = click_smart_recruiters_option(
        dropdown=dropdown,
        desired_option=selected_option
    )

    if not clicked:
        return False, state

    complete, state = review_quick_process(
        current_answer=current_answer,
        desired_text=desired_text,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    return complete, state

def quick_smart_recruiters_custom_search_process(current_answer: list, active_element, dropdown, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    search_answer = current_answer.copy()

    search_answer.append(
        "This SmartRecruiters search field allows custom values. "
        "Return the entire exact answer that should be entered into "
        "the current question. Do not return a partial search term, "
        "abbreviation, shortened answer, or alternative search query. "
        "The text you return may be selected directly as the final answer. "
        "If the question asks for a university, return the complete "
        "official university name."
    )

    list_text, state = quick_search_process(
        current_answer=search_answer,
        incorrect_searches=[],
        allowed_multiple_searches=False,
        state=state
    )

    if not isinstance(list_text, list) or len(list_text) != 1:
        return False, state

    search_text = str(list_text[0]).strip()

    if not search_text:
        return False, state

    print(f"SmartRecruiters Custom Search Text: {search_text}")

    active_element.click()
    active_element.fill("")
    page.keyboard.type(search_text)

    page.wait_for_timeout(1000)

    normalized_search_text = " ".join(search_text.split()).casefold()

    selected_option = None

    dropdown_script = """
    (element) => {
        let current = element;

        while (current) {
            if (current.tagName?.toLowerCase() === "spl-dropdown") {
                return current;
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return null;
    }
    """

    for attempt in range(5):
        print(f"SmartRecruiters Custom Option Attempt: {attempt + 1}")

        active_element = page.evaluate_handle("""
            () => {
                let active = document.activeElement;

                while (active?.shadowRoot?.activeElement) {
                    active = active.shadowRoot.activeElement;
                }

                return active;
            }
        """).as_element()

        if active_element is None:
            return False, state

        current_value = active_element.evaluate(
            "(element) => element.value"
        )

        print(f"SmartRecruiters Current Input Value: {current_value}")

        if not isinstance(current_value, str):
            return False, state

        normalized_current_value = " ".join(
            current_value.split()
        ).casefold()

        if normalized_current_value != normalized_search_text:
            print("SmartRecruiters input does not match desired text")
            return False, state

        dropdown_handle = active_element.evaluate_handle(dropdown_script)
        dropdown = dropdown_handle.as_element()

        if not dropdown:
            print("SmartRecruiters dropdown not found")
            return False, state

        options = get_smart_recruiters_options(dropdown)

        print(f"SmartRecruiters All Options: {options}")

        exact_option = None
        custom_option = None

        for option in options:
            normalized_option_text = " ".join(
                option["text"].split()
            ).casefold()

            normalized_option_value = " ".join(
                str(option.get("value") or "").split()
            ).casefold()

            if option["is_custom"]:
                if normalized_option_text == normalized_search_text:
                    custom_option = option

                continue

            if (
                normalized_option_value == normalized_search_text
                or normalized_option_text == normalized_search_text
            ):
                exact_option = option
                break

        if exact_option is not None:
            print("Found exact suggested SmartRecruiters option")

            selected_option = exact_option
            break

        if custom_option is not None:
            print("Using custom SmartRecruiters option")

            selected_option = custom_option
            break

        if attempt < 4:
            page.wait_for_timeout(500)

    if selected_option is None:
        print("No exact suggested or custom SmartRecruiters option found")
        return False, state

    print(f"SmartRecruiters Selected Option: {selected_option}")

    clicked = click_smart_recruiters_option(
        dropdown=dropdown,
        desired_option=selected_option
    )

    if not clicked:
        print("Failed to click SmartRecruiters option")
        return False, state

    page.wait_for_timeout(500)

    complete, state = review_quick_process(
        current_answer=current_answer,
        desired_text=search_text,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    return complete, state

def quick_smart_recruiters_select_or_search_process(current_answer: list, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    active_element = page.locator(":focus")
    has_type = False

    check_script = """
    (element) => {
        return element.tagName.toLowerCase() === "input"
            && element.type === "text"
            && element.getAttribute("role") === "combobox"
            && ["list", "both"].includes(element.getAttribute("aria-autocomplete"))
            && element.getAttribute("aria-haspopup") === "listbox";
    }
    """

    if active_element.count() == 1:
        has_type = active_element.evaluate(check_script)

    if not has_type:
        focus_script = """
        () => {
            let active = document.activeElement;

            while (active?.shadowRoot?.activeElement) {
                active = active.shadowRoot.activeElement;
            }

            return active;
        }
        """

        active_element = page.evaluate_handle(focus_script).as_element()

        if active_element:
            has_type = active_element.evaluate(check_script)

    if not has_type:
        return False, state

    dropdown_script = """
    (element) => {
        let current = element;

        while (current) {
            if (current.tagName?.toLowerCase() === "spl-dropdown") {
                return current;
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return null;
    }
    """

    dropdown_handle = active_element.evaluate_handle(dropdown_script)
    dropdown = dropdown_handle.as_element()

    if not dropdown:
        return False, state

    custom_values_script = """
    (element) => {
        let current = element;

        while (current) {
            if (current.tagName?.toLowerCase() === "spl-autocomplete") {
                return current.hasAttribute("allowcustomvalues");
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return false;
    }
    """

    allow_custom_values = active_element.evaluate(custom_values_script)

    print(f"SmartRecruiters Allow Custom Values: {allow_custom_values}")

    if allow_custom_values:
        print("Going through SmartRecruiters custom quick search process")

        complete, state = quick_smart_recruiters_custom_search_process(
            current_answer=current_answer,
            active_element=active_element,
            dropdown=dropdown,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

    else:
        print("Going through SmartRecruiters restricted quick search process")

        complete, state = quick_smart_recruiters_restricted_search_process(
            current_answer=current_answer,
            active_element=active_element,
            dropdown=dropdown,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

    return complete, state
from datetime import date


def quick_smart_recruiters_time_process(current_answer: list, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    active_element = page.locator(":focus")
    has_type = False

    check_script = """
    (element) => {
        return element.tagName.toLowerCase() === "input"
            && element.type === "text"
            && element.hasAttribute("data-input")
            && element.classList.contains("flatpickr-input")
            && element.getAttribute("aria-haspopup") === "grid";
    }
    """

    if active_element.count() == 1:
        has_type = active_element.evaluate(check_script)

    if not has_type:
        focus_script = """
        () => {
            let active = document.activeElement;

            while (active?.shadowRoot?.activeElement) {
                active = active.shadowRoot.activeElement;
            }

            return active;
        }
        """

        active_element = page.evaluate_handle(focus_script).as_element()

        if active_element:
            has_type = active_element.evaluate(check_script)

    if not has_type:
        return False, state

    flatpickr_script = """
    (element) => {
        let current = element;

        while (current) {
            if (current._flatpickr) {
                return true;
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return false;
    }
    """

    has_flatpickr = active_element.evaluate(flatpickr_script)

    if not has_flatpickr:
        return False, state

    date_type = "day"

    year, month, day, state = adaptive_quick_time_process(
        current_answer=current_answer,
        date_type=date_type,
        state=state
    )

    try:
        year = int(year)
        month = int(month)
        day = int(day)

        selected_date = date(year, month, day)
        date_value = selected_date.strftime("%Y-%m-%d")

    except (TypeError, ValueError, OverflowError):
        return False, state

    print(f"SmartRecruiters desired date: {date_value}")

    set_date_script = """
    (element, dateValue) => {
        let current = element;

        while (current) {
            if (current._flatpickr) {
                const fp = current._flatpickr;

                fp.setDate(dateValue, true, "Y-m-d");

                return {
                    success: fp.selectedDates.length > 0
                        && fp.formatDate(fp.selectedDates[0], "Y-m-d") === dateValue,
                    value: element.value
                };
            }

            current = current.parentElement || current.getRootNode()?.host;
        }

        return {success: false, value: null};
    }
    """

    result = active_element.evaluate(set_date_script, date_value)

    if not result["success"]:
        return False, state

    print(f"SmartRecruiters entered date: {result['value']}")

    complete, state = review_quick_process(
        current_answer=current_answer,
        desired_text=date_value,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    return complete, state

def adaptive_quick_icims_select_process(current_answer: list, total_options: list[str], incorrect_searches: list, searchable: bool, state: ApplicationState):
    page = state["current_page"]["page"]
    prompt = f"""
You're an AI Applicant Helper in the adaptive quick select process.

You will look at the current question, total options, and user profile, and need to determine if any of the options answer the question based on the user profile.

Current Question: {current_answer}

total_options: {total_options}

Incorrect Searches: {incorrect_searches}

Searchable: {searchable}

If any of the options answer the question based off the user profile you will return something like this or if Searchable is False then we must choose one of the options that best answer the question.

Ex: {{desired_option: 20}}

If none of the options answer the current question then we need to search for our own option.

The search must be one word that has the best chance at finding it in a search based process.

Also look at the incorrect searches to make sure you don't search the same thing again.

Ex: {{list_text: [skill 10]}}

USER PROFILE
User Profile: {state["user_profile"]}
"""
    response = quick_select_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    desired_option = answer.get("desired_option")
    list_text = answer.get("list_text")
    return desired_option, list_text, state

def adaptive_quick_icims_select_process(current_answer: list, total_options: list[str], incorrect_searches: list, searchable: bool, state: ApplicationState):

    total = []

    for i in range(len(total_options)):
        total.append({
            "option": i,
            "option_text": total_options[i]
        })

    print("Starting adaptive quick iCIMS select process")
    print(f"Adaptive iCIMS current question: {current_answer}")
    print(f"Adaptive iCIMS total options: {total}")
    print(f"Adaptive iCIMS incorrect searches: {incorrect_searches}")
    print(f"Adaptive iCIMS searchable: {searchable}")

    prompt = f"""
You're an AI Applicant Helper in the adaptive quick iCIMS select process.

You will look at the current question, total options, and user profile,
and determine whether any of the available options correctly answer
the current question based on the user profile.

Current Question: {current_answer}

Total Options: {total}

Incorrect Searches: {incorrect_searches}

Searchable: {searchable}

IMPORTANT:

The available options may represent only a limited subset of all
possible dropdown options.

For example, the dropdown may initially display only the first
25 options even though hundreds of options are available.

Do not assume that the desired option does not exist simply because
it is missing from Total Options.

OPTION SELECTION:

1. Determine the correct answer based on the current question
   and user profile.

2. If an available option correctly answers the current question,
   return its exact zero-based option index.

3. Use the provided option number. Do not create your own index.

4. If Searchable is True and the correct option is not available,
   generate a search term to find the correct option.

5. Never select an incorrect option simply because the correct
   option is not currently displayed.

6. If Searchable is False, select the available option that best
   truthfully answers the question. If no suitable option exists,
   return null for desired_option and an empty list_text.

SEARCH INSTRUCTIONS:

1. Only search if Searchable is True.

2. The search must be one word that has the highest probability
   of finding the desired option.

3. Prefer a distinctive word from the desired answer.

4. Look at Incorrect Searches and never repeat a previous search.

5. If previous searches were unsuccessful, try a different word
   that could retrieve the desired option.

6. If no options are currently available, you may still generate
   a search term if Searchable is True.

7. Return only one search term at a time.

8. Do not return both a desired option and a search term.

SEARCH EXAMPLES:

Desired Answer: North Carolina
Available Options: Alabama through Michigan
Incorrect Searches: []
Desired Search: north

Desired Answer: North Carolina
Incorrect Searches: ["north"]
Desired Search: carolina

Desired Answer: Computer Science
Incorrect Searches: []
Desired Search: computer

Desired Answer: Computer Science
Incorrect Searches: ["computer"]
Desired Search: science

Desired Answer: University of North Carolina at Charlotte
Incorrect Searches: []
Desired Search: charlotte

Desired Answer: University of North Carolina at Charlotte
Incorrect Searches: ["charlotte"]
Desired Search: carolina

EXAMPLE RESPONSES:

Example Response 1 - Correct option is available:

{{"desired_option": 20, "list_text": []}}

Example Response 2 - Correct option is not available and searching is allowed:

{{"desired_option": null, "list_text": ["north"]}}

Example Response 3 - Previous search was unsuccessful:

{{"desired_option": null, "list_text": ["carolina"]}}

Example Response 4 - No suitable option or search is available:

{{"desired_option": null, "list_text": []}}

USER PROFILE
User Profile: {state["user_profile"]}
"""

    response = quick_select_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])

    state["total_ai_calls"] += 1

    print(f"total ai calls: {state['total_ai_calls']}")

    details = response["raw"]

    new_tokens, model_name = details_process(
        details=details
    )

    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )

    answer = response["parsed"]

    print(f"Adaptive iCIMS parsed answer: {answer}")

    desired_option = answer.get("desired_option")
    list_text = answer.get("list_text")

    print(f"Adaptive iCIMS desired option: {desired_option}")
    print(f"Adaptive iCIMS list text: {list_text}")

    return desired_option, list_text, state

def quick_icimis_select_or_search_process(current_answer: list, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    print("Starting quick iCIMS select or search process")
    print(f"Current answer: {current_answer}")

    active_element = None
    active_frame = None
    has_type = False

    check_script = """
    (element) => {
        return element.matches("input.dropdown-search, span.dropdown-text, .dropdown-container, .icimsDropdown, .dropdown-results, li.dropdown-result")
            || !!element.closest(".dropdown-container, .icimsDropdown, .dropdown-results");
    }
    """

    # First method: Find the focused element through Playwright.
    for frame in page.frames:
        try:
            if not frame.evaluate("() => document.hasFocus()"):
                continue

            focused = frame.locator(":focus")

            if focused.count() == 1:
                has_type = focused.evaluate(check_script)

                if has_type:
                    active_element = focused
                    active_frame = frame
                    print("iCIMS active element found through Playwright")
                    break

        except Exception as e:
            print(f"iCIMS Playwright focus error: {e}")

    # Second method: Find the deeply focused element.
    if not has_type:
        focus_script = """
        () => {
            if (!document.hasFocus()) {
                return null;
            }

            let active = document.activeElement;

            while (active?.shadowRoot?.activeElement) {
                active = active.shadowRoot.activeElement;
            }

            return active;
        }
        """

        for frame in page.frames:
            try:
                focused = frame.evaluate_handle(focus_script).as_element()

                if focused is not None:
                    has_type = focused.evaluate(check_script)

                    if has_type:
                        active_element = focused
                        active_frame = frame
                        print("iCIMS active element found through JavaScript")
                        break

            except Exception as e:
                print(f"iCIMS JavaScript focus error: {e}")

    print(f"iCIMS has type: {has_type}")

    if not has_type or active_element is None or active_frame is None:
        print("No compatible iCIMS active element found")
        return False, state

    print(f"iCIMS active frame URL: {active_frame.url}")

    # Find the currently visible iCIMS dropdown.
    dropdown_script = """
    (element) => {
        const isVisible = (el) => {
            if (!el) return false;

            const style = getComputedStyle(el);

            return el.getClientRects().length > 0
                && style.visibility !== "hidden"
                && style.display !== "none";
        };

        const visibleResults = [
            ...document.querySelectorAll("ul.dropdown-results")
        ].filter(isVisible);

        let results = null;

        // First method: Find results using aria-controls.
        const controls = element.getAttribute("aria-controls");

        if (controls) {
            const controlled = document.getElementById(controls);

            if (
                controlled &&
                controlled.matches("ul.dropdown-results") &&
                isVisible(controlled)
            ) {
                results = controlled;
            }
        }

        // Second method: Check if active element is inside results.
        if (!results) {
            const closestResults = element.closest("ul.dropdown-results");

            if (isVisible(closestResults)) {
                results = closestResults;
            }
        }

        // Third method: Find results inside dropdown container.
        if (!results) {
            const container = element.closest(
                ".dropdown-container, .icimsDropdown"
            );

            if (container) {
                const containerResults = [
                    ...container.querySelectorAll("ul.dropdown-results")
                ].filter(isVisible);

                if (containerResults.length === 1) {
                    results = containerResults[0];
                }
            }
        }

        // Fourth method: Use the only visible dropdown.
        if (!results && visibleResults.length === 1) {
            results = visibleResults[0];
        }

        if (!results || !results.id) {
            return null;
        }

        const searchInput = [
            ...document.querySelectorAll("input.dropdown-search")
        ].find(input => {
            return input.getAttribute("aria-controls") === results.id
                && isVisible(input)
                && !input.disabled
                && !input.readOnly;
        });

        return {
            results_id: results.id,
            searchable: !!searchInput
        };
    }
    """

    try:
        dropdown_details = active_element.evaluate(dropdown_script)

    except Exception as e:
        print(f"iCIMS dropdown detection error: {e}")
        return False, state

    print(f"iCIMS dropdown details: {dropdown_details}")

    if not dropdown_details:
        print("No compatible visible iCIMS dropdown found")
        return False, state

    results_id = dropdown_details["results_id"]
    searchable = dropdown_details["searchable"]

    print(f"iCIMS results ID: {results_id}")
    print(f"iCIMS searchable: {searchable}")

    # Retrieve all selectable DOM options.
    # Do not limit retrieval to visible options.
    options_script = """
    (resultsId) => {
        const results = document.getElementById(resultsId);

        if (!results) return [];

        return [
            ...results.querySelectorAll(
                "li.dropdown-result.result-selectable"
            )
        ]
        .filter(element => {
            return element.getAttribute("aria-disabled") !== "true"
                && element.textContent.trim() !== "";
        })
        .map(element => ({
            text: element.textContent.trim(),
            id: element.id
        }));
    }
    """

    # Additional dropdown information for debugging.
    dropdown_debug_script = """
    (resultsId) => {
        const results = document.getElementById(resultsId);

        if (!results) return null;

        return {
            total_children: results.children.length,
            total_li: results.querySelectorAll("li").length,
            total_selectable: results.querySelectorAll(
                "li.dropdown-result.result-selectable"
            ).length,
            scroll_height: results.scrollHeight,
            client_height: results.clientHeight,
            scroll_top: results.scrollTop,
            scrollable: results.scrollHeight > results.clientHeight
        };
    }
    """

    incorrect_searches = []

    # Initial evaluation + maximum of 3 searches.
    for attempt in range(4):

        print(f"iCIMS attempt: {attempt + 1}/4")
        print(f"iCIMS incorrect searches: {incorrect_searches}")

        if attempt == 0:
            time.sleep(5)

        try:
            options = active_frame.evaluate(
                options_script,
                results_id
            )

            dropdown_debug = active_frame.evaluate(
                dropdown_debug_script,
                results_id
            )

        except Exception as e:
            print(f"iCIMS option retrieval error: {e}")
            return False, state

        total_options = [option["text"] for option in options]

        print(f"iCIMS dropdown debug: {dropdown_debug}")
        print(f"iCIMS total options count: {len(total_options)}")
        print(f"iCIMS total options: {total_options}")

        if not total_options and not searchable:
            print("No options available and dropdown is not searchable")
            return False, state

        desired_option, list_text, state = adaptive_quick_icims_select_process(
            current_answer=current_answer,
            total_options=total_options,
            incorrect_searches=incorrect_searches,
            searchable=searchable,
            state=state
        )

        print(f"iCIMS desired option: {desired_option}")
        print(f"iCIMS list text: {list_text}")

        # Select one of the available options.
        if desired_option is not None:

            if isinstance(desired_option, bool):
                print("Invalid iCIMS desired option")
                return False, state

            try:
                if isinstance(desired_option, float) and not desired_option.is_integer():
                    return False, state

                desired_option = int(desired_option)

            except (TypeError, ValueError):
                print("Could not convert desired option to integer")
                return False, state

            if not 0 <= desired_option < len(options):
                print(f"iCIMS desired option out of range: {desired_option}")
                return False, state

            selected_option = options[desired_option]
            desired_text = selected_option["text"]
            option_id = selected_option["id"]

            print(f"iCIMS selected option: {selected_option}")
            print(f"iCIMS desired text: {desired_text}")
            print(f"iCIMS option ID: {option_id}")

            if not desired_text:
                print("iCIMS desired text is empty")
                return False, state

            try:
                clicked = active_frame.evaluate("""
                    ({resultsId, optionId, desiredText, desiredIndex}) => {
                        const results = document.getElementById(resultsId);

                        if (!results) return false;

                        const options = [
                            ...results.querySelectorAll(
                                "li.dropdown-result.result-selectable"
                            )
                        ].filter(element => {
                            return element.getAttribute("aria-disabled") !== "true"
                                && element.textContent.trim() !== "";
                        });

                        let option = null;

                        // First method: Select using the option ID.
                        if (optionId) {
                            option = document.getElementById(optionId);

                            if (!options.includes(option)) {
                                option = null;
                            }
                        }

                        // Second method: Select using the option index.
                        if (!option) {
                            option = options[desiredIndex];
                        }

                        if (!option || !results.contains(option)) {
                            return false;
                        }

                        if (option.textContent.trim() !== desiredText) {
                            return false;
                        }

                        // Bring the option into view.
                        option.scrollIntoView({
                            block: "nearest",
                            inline: "nearest"
                        });

                        const style = getComputedStyle(option);

                        if (
                            option.getClientRects().length === 0 ||
                            style.visibility === "hidden" ||
                            style.display === "none"
                        ) {
                            return false;
                        }

                        option.click();

                        return true;
                    }
                """, {
                    "resultsId": results_id,
                    "optionId": option_id,
                    "desiredText": desired_text,
                    "desiredIndex": desired_option
                })

            except Exception as e:
                print(f"iCIMS option click error: {e}")
                return False, state

            print(f"iCIMS option clicked: {clicked}")

            if not clicked:
                print("Failed to click iCIMS desired option")
                return False, state

            print("Going through iCIMS review quick process")

            complete, state = review_quick_process(
                current_answer=current_answer,
                desired_text=desired_text,
                old_encoded_bytes=old_encoded_bytes,
                old_boxes_details=old_boxes_details,
                old_page_height=old_page_height,
                cut_off_height=cut_off_height,
                state=state
            )

            print(f"iCIMS quick process complete: {complete}")

            return complete, state

        # Stop if searching is unavailable.
        if not searchable:
            print("iCIMS dropdown is not searchable")
            return False, state

        # Stop if all 3 searches have been used.
        if attempt == 3:
            print("iCIMS maximum search attempts reached")
            return False, state

        if not isinstance(list_text, list) or not list_text:
            print("No valid iCIMS search text returned")
            return False, state

        if not isinstance(list_text[0], str):
            print("Invalid iCIMS search text type")
            return False, state

        search_text = list_text[0].strip().lower()

        print(f"iCIMS desired search text: {search_text}")

        if not search_text:
            print("iCIMS search text is empty")
            return False, state

        if search_text in incorrect_searches:
            print(f"iCIMS search already attempted: {search_text}")
            return False, state

        # Find the search input associated with the dropdown.
        try:
            search_input = active_frame.locator(
                "input.dropdown-search:visible"
            )

            desired_search_input = None

            print(f"iCIMS visible search inputs: {search_input.count()}")

            for i in range(search_input.count()):
                current_input = search_input.nth(i)

                controls = current_input.get_attribute("aria-controls")

                print(f"iCIMS search input {i} controls: {controls}")

                if controls == results_id:
                    desired_search_input = current_input
                    break

            if desired_search_input is None:
                print("Could not locate associated iCIMS search input")
                return False, state

            if not desired_search_input.is_editable():
                print("iCIMS search input is not editable")
                return False, state

            print("Found associated iCIMS search input")

            before_text = desired_search_input.input_value()

            print(f"iCIMS previous search text: {before_text}")
            print(f"iCIMS options before search: {total_options}")

            # Focus the actual search input.
            desired_search_input.click(timeout=3000)

            # Clear the current search.
            desired_search_input.press("ControlOrMeta+a")
            desired_search_input.press("Backspace")

            cleared_text = desired_search_input.input_value()

            print(f"iCIMS search after clearing: {cleared_text}")

            if cleared_text:
                print("iCIMS keyboard clearing failed, using fill")
                desired_search_input.fill("", timeout=3000)

            if desired_search_input.input_value():
                print("Could not clear iCIMS search input")
                return False, state

            # Enter search through individual keyboard events.
            desired_search_input.press_sequentially(
                search_text,
                delay=100,
                timeout=5000
            )

            entered_text = desired_search_input.input_value()

            print(f"iCIMS desired search text: {search_text}")
            print(f"iCIMS actual entered text: {entered_text}")

            if entered_text.strip().lower() != search_text:
                print("iCIMS search text verification failed")
                return False, state

            # Wait for iCIMS to update the dropdown.
            print("Waiting for iCIMS search results")

            time.sleep(5)

            new_options = active_frame.evaluate(
                options_script,
                results_id
            )

            new_total_options = [
                option["text"] for option in new_options
            ]

            print(f"iCIMS options after search: {new_total_options}")
            print(f"iCIMS new options count: {len(new_total_options)}")

            options_changed = new_total_options != total_options

            print(f"iCIMS search changed options: {options_changed}")

            # Give delayed search results additional time.
            if not options_changed:
                print("iCIMS results unchanged, waiting an additional 3 seconds")

                time.sleep(3)

                new_options = active_frame.evaluate(
                    options_script,
                    results_id
                )

                new_total_options = [
                    option["text"] for option in new_options
                ]

                options_changed = new_total_options != total_options

                print(f"iCIMS delayed options: {new_total_options}")
                print(f"iCIMS delayed options count: {len(new_total_options)}")
                print(f"iCIMS delayed options changed: {options_changed}")

            if not options_changed:
                print("WARNING: iCIMS search did not change dropdown results")

            if not new_total_options:
                print("iCIMS search returned no options")

        except Exception as e:
            print(f"iCIMS search input error: {e}")
            return False, state

        incorrect_searches.append(search_text)

        print(f"iCIMS updated incorrect searches: {incorrect_searches}")

    print("iCIMS quick process complete: False")

    return False, state

def quick_icims_select_process(current_answer: list, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    print("Starting quick iCIMS select process")
    print(f"Current answer: {current_answer}")

    active_frame = None
    dropdown_details = None

    # Find the active iCIMS dropdown and its associated options.
    dropdown_script = """
    () => {
        if (!document.hasFocus()) {
            return null;
        }

        let active = document.activeElement;

        while (active?.shadowRoot?.activeElement) {
            active = active.shadowRoot.activeElement;
        }

        if (!active) return null;

        const dropdown = active.closest(
            'a.dropdown-select[role="combobox"]'
        );

        if (!dropdown) return null;

        if (dropdown.getAttribute("aria-expanded") !== "true") {
            return null;
        }

        const dropdownId = dropdown.id;

        if (!dropdownId.endsWith("_icimsDropdown")) {
            return null;
        }

        const baseId = dropdownId.replace(/_icimsDropdown$/, "");
        const optionPrefix = `result-selectable_${baseId}_`;

        const allOptions = [
            ...document.querySelectorAll(
                'li.dropdown-result.result-selectable[role="option"]'
            )
        ];

        const matchingOptions = allOptions.filter(option => {
            return option.id.startsWith(optionPrefix);
        });

        if (!matchingOptions.length) {
            return null;
        }

        // Determine whether this dropdown has a search input.
        const results = matchingOptions[0].closest("ul")
            || matchingOptions[0].parentElement;

        const searchable = [
            ...document.querySelectorAll("input.dropdown-search")
        ].some(input => {
            const style = getComputedStyle(input);

            return results
                && results.id
                && input.getAttribute("aria-controls") === results.id
                && input.getClientRects().length > 0
                && style.visibility !== "hidden"
                && style.display !== "none"
                && !input.disabled
                && !input.readOnly;
        });

        const options = matchingOptions
            .filter(option => {
                return option.getAttribute("aria-disabled") !== "true"
                    && option.getAttribute("dropdown-index") !== "-1"
                    && option.textContent.trim() !== "";
            })
            .map(option => ({
                id: option.id,
                text: option.textContent.trim(),
                dropdown_index: option.getAttribute("dropdown-index")
            }));

        return {
            dropdown_id: dropdownId,
            base_id: baseId,
            option_prefix: optionPrefix,
            all_options_count: allOptions.length,
            searchable: searchable,
            options: options
        };
    }
    """

    # Check the main page and all iframes.
    for frame in page.frames:
        try:
            details = frame.evaluate(dropdown_script)

            if details is not None:
                active_frame = frame
                dropdown_details = details
                break

        except Exception as e:
            print(f"Quick iCIMS select detection error: {e}")

    if active_frame is None or dropdown_details is None:
        print("No compatible iCIMS select dropdown found")
        return False, state

    print(f"iCIMS active frame URL: {active_frame.url}")
    print(f"iCIMS dropdown ID: {dropdown_details['dropdown_id']}")
    print(f"iCIMS base ID: {dropdown_details['base_id']}")
    print(f"iCIMS option prefix: {dropdown_details['option_prefix']}")
    print(f"iCIMS all DOM options count: {dropdown_details['all_options_count']}")
    print(f"iCIMS searchable: {dropdown_details['searchable']}")

    # Searchable dropdowns should go through the other iCIMS process.
    if dropdown_details["searchable"]:
        print("iCIMS dropdown is searchable, exiting select process")
        return False, state

    dropdown_id = dropdown_details["dropdown_id"]
    option_prefix = dropdown_details["option_prefix"]
    options = dropdown_details["options"]

    total_options = [option["text"] for option in options]

    print(f"iCIMS total options count: {len(total_options)}")
    print(f"iCIMS total options: {total_options}")
    print(f"iCIMS option details: {options}")

    if not total_options:
        print("No selectable iCIMS options found")
        return False, state

    # Determine the desired option.
    desired_option, list_text, state = adaptive_quick_icims_select_process(
        current_answer=current_answer,
        total_options=total_options,
        incorrect_searches=[],
        searchable=False,
        state=state
    )

    print(f"iCIMS desired option: {desired_option}")
    print(f"iCIMS list text: {list_text}")

    if desired_option is None:
        print("No suitable iCIMS option found")
        return False, state

    if isinstance(desired_option, bool):
        print("Invalid iCIMS desired option")
        return False, state

    try:
        if isinstance(desired_option, float) and not desired_option.is_integer():
            print("Invalid iCIMS desired option index")
            return False, state

        desired_option = int(desired_option)

    except (TypeError, ValueError):
        print("Could not convert iCIMS desired option to integer")
        return False, state

    if not 0 <= desired_option < len(options):
        print(f"iCIMS desired option out of range: {desired_option}")
        return False, state

    selected_option = options[desired_option]

    desired_text = selected_option["text"]
    option_id = selected_option["id"]
    dropdown_index = selected_option["dropdown_index"]

    print(f"iCIMS selected option: {selected_option}")
    print(f"iCIMS desired text: {desired_text}")
    print(f"iCIMS option ID: {option_id}")
    print(f"iCIMS dropdown index: {dropdown_index}")

    # Click the desired option using the tested ID-matching logic.
    click_script = """
    ({dropdownId, optionPrefix, optionId, desiredText, desiredIndex}) => {
        const dropdown = document.getElementById(dropdownId);

        if (!dropdown) return false;

        if (dropdown.getAttribute("aria-expanded") !== "true") {
            return false;
        }

        const options = [
            ...document.querySelectorAll(
                'li.dropdown-result.result-selectable[role="option"]'
            )
        ].filter(option => {
            return option.id.startsWith(optionPrefix)
                && option.getAttribute("aria-disabled") !== "true"
                && option.getAttribute("dropdown-index") !== "-1"
                && option.textContent.trim() !== "";
        });

        // First method: Find the exact option ID.
        let selectedOption = document.getElementById(optionId);

        if (!options.includes(selectedOption)) {
            selectedOption = null;
        }

        // Second method: Find the option using its array index.
        if (!selectedOption) {
            selectedOption = options[desiredIndex];
        }

        if (!selectedOption) {
            return false;
        }

        // Verify that the option belongs to the correct dropdown.
        if (!selectedOption.id.startsWith(optionPrefix)) {
            return false;
        }

        // Verify that the option text has not changed.
        if (selectedOption.textContent.trim() !== desiredText) {
            return false;
        }

        selectedOption.scrollIntoView({
            block: "nearest",
            inline: "nearest"
        });

        const style = getComputedStyle(selectedOption);

        if (
            selectedOption.getClientRects().length === 0 ||
            style.visibility === "hidden" ||
            style.display === "none"
        ) {
            return false;
        }

        selectedOption.click();

        return true;
    }
    """

    try:
        clicked = active_frame.evaluate(
            click_script,
            {
                "dropdownId": dropdown_id,
                "optionPrefix": option_prefix,
                "optionId": option_id,
                "desiredText": desired_text,
                "desiredIndex": desired_option
            }
        )

    except Exception as e:
        print(f"iCIMS select click error: {e}")
        return False, state

    print(f"iCIMS option clicked: {clicked}")

    if not clicked:
        print("Could not click desired iCIMS option")
        return False, state

    print("Going through iCIMS review quick process")

    complete, state = review_quick_process(
        current_answer=current_answer,
        desired_text=desired_text,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    print(f"Quick iCIMS select process complete: {complete}")

    return complete, state

def review_quick_process(current_answer: list, desired_text: str, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]

    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()

    if full_page_height == old_page_height:
        print("used pixel image cropping in review quick process")

        encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
            encoded_bytes1=old_encoded_bytes,
            encoded_bytes2=encoded_bytes
        )

    else:
        print("used cropped image process in review quick process")

        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)

        encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(
            encoded_bytes1=old_encoded_bytes,
            boxes_details1=old_boxes_details,
            encoded_bytes2=encoded_bytes,
            boxes_details2=boxes_details,
            cut_off_height=cut_off_height,
            full_page_width=full_page_width,
            old_page_height=old_page_height,
            state=state
        )

    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()

    """encoded_bytes, boxes_details, do_not_use1, do_not_use2 = omniparser_process(
        encoded_bytes=encoded_bytes,
        state=state
    )

    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()

    comparison_page_width2, comparison_page_height2 = image.size

    encoded_bytes = boxes_only_process(
        encoded_bytes=encoded_bytes,
        boxes_details=boxes_details
    )

    page_elements = []

    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]

        page_elements.append([icon, box_type, coordinates, content])"""

    prompt = f"""

You're an AI Applicant Helper in the review quick process.

Current Question: {current_answer}

Desired Answer: {desired_text}

You have to look at the current question and its answer. If there is no answer or the answer is incorrect compared to the desired text, stop and return.
- {{"action": null, "complete": false}}

If the answer is correctly answered follow this subprocess.

{{"action": "white_pixel", "icon": -1, "complete": true}}

"""

    response = review_quick_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{encoded_bytes}"
                    }
                }
            ]
        }
    ])

    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")

    details = response["raw"]
    new_tokens, model_name = details_process(details=details)

    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )

    answer = response["parsed"]
    print(f"review quick answer: {answer}")

    action = answer.get("action")
    icon = answer.get("icon")
    complete = answer.get("complete")

    if not action or not complete:
        return False, state

    context = state.get("context")
    page_count = len(context.pages)

    if action == "white_pixel":
        state = execute_action(
            current_answer=["white_pixel", -1],
            current_box=-1,
            full_page_width=full_page_width,
            full_page_height=full_page_height,
            page_count=page_count,
            state=state
        )

        return True, state

    if action == "click":
        if (
            not isinstance(icon, int)
            or isinstance(icon, bool)
            or icon < 0
            or icon >= len(boxes_details)
        ):
            return False, state

        print("used exit icon in review quick process")

        new_answer = ["click", icon]

        current_box = boxes_details[icon].copy()
        current_bbox = current_box["bbox"]

        if min_cut_off_height is None or max_cut_off_height is None:
            desired_box = current_bbox

        else:
            new_page_height = max_cut_off_height - min_cut_off_height

            desired_box = cropped_coordinates_process(
                min_cut_off_height=min_cut_off_height,
                full_page_height1=full_page_height,
                full_page_height2=new_page_height,
                desired_bbox=current_bbox
            )

        current_box["bbox"] = desired_box

        state = execute_action(
            current_answer=new_answer,
            current_box=current_box,
            full_page_width=full_page_width,
            full_page_height=full_page_height,
            page_count=page_count,
            state=state
        )

        return True, state

    return False, state

def workday_select_options(state: ApplicationState):
    page = state["current_page"]["page"]
    active_element = page.locator(":focus")

    if active_element.count() != 1:
        return []

    tag_name = active_element.evaluate("(element) => element.tagName.toLowerCase()")
    haspopup = active_element.get_attribute("aria-haspopup")

    if tag_name == "button" and haspopup == "listbox":
        listbox_id = active_element.get_attribute("aria-controls")

        if listbox_id:
            listbox = page.locator(f'[role="listbox"][id="{listbox_id}"]:visible')
        else:
            listbox = page.locator('[role="listbox"]:visible')

        if listbox.count() != 1:
            return []

        options = listbox.locator('[role="option"]').all_text_contents()

        return [option.strip() for option in options if option.strip()]

    return []

def shortcut_process(current_answer: list, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    url = page.url.lower()

    complete = False
    select_tag = False
    date_type = None

    # Get active element details
    active_element_details = None
    screenshot = page.screenshot()
    buffer = io.BytesIO(screenshot)
    image = Image.open(buffer)
    # image.show()

    for frame in page.frames:
        try:
            details = frame.evaluate("""
                () => {
                    if (!document.hasFocus()) {
                        return null;
                    }

                    let element = document.activeElement;

                    while (element?.shadowRoot?.activeElement) {
                        element = element.shadowRoot.activeElement;
                    }

                    if (!element) {
                        return null;
                    }

                    const tagName = element.tagName.toLowerCase();

                    if (["iframe", "frame", "body", "html"].includes(tagName)) {
                        return null;
                    }

                    return {
                        tag_name: tagName,
                        input_type: element.getAttribute("type")
                    };
                }
            """)

            if details is not None:
                active_element_details = details
                break

        except Exception as e:
            print(f"Shortcut active element error: {e}")

    print(f"Active element in shortcut: {active_element_details}")

    # Check universal HTML shortcuts
    if active_element_details is not None:
        tag_name = active_element_details.get("tag_name")
        input_type = active_element_details.get("input_type")

        select_tag = tag_name == "select"

        if tag_name == "input" and input_type in ["date", "month"]:
            date_type = input_type

    print(f"Shortcut select tag: {select_tag}")
    print(f"Shortcut date type: {date_type}")

    # Continue with existing quick processes
    if select_tag:
        print("Going through quick select process")

        complete, state = quick_select_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

        if complete:
            print("quick select worked")
            return complete, state

    # Universal time process
    if date_type is not None:
        print("Going through quick time process")

        complete, state = quick_time_process(
            current_answer=current_answer,
            date_type=date_type,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

        if complete:
            state = exit_process(current_answer=current_answer, state=state)
            print("quick time worked")
            return complete, state

    # Workday
    if "workday" in url:

        print("Going through quick Workday time process")

        complete, state = quick_workday_time_process(
            current_answer=current_answer,
            state=state
        )

        if complete:
            print("quick workday worked")
            return complete, state

        print("Going through quick Workday dropdown process")

        complete, state = quick_workday_dropdown_process(
            current_answer=current_answer,
            state=state
        )

        if complete:
            print("quick workday worked")
            return complete, state

        print("Going through quick Workday select or search process")

        """complete, state = quick_workday_select_or_search_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state)
        if complete:
            return complete, state"""
    # Greenhouse
    elif "greenhouse" in url:
        print("Going through quick Greenhouse select process")

        complete, state = quick_greenhouse_dropdown_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )
        if complete:
            print("greenhouse shortcut complete")
            return complete, state

    # Rippling
    elif "rippling" in url:
        print("Going through quick Rippling dropdown process")

        complete, state = quick_rippling_dropdown_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

    # SmartRecruiters
    elif "smartrecruiters" in url:
        print("Going through quick SmartRecruiters time process")

        complete, state = quick_smart_recruiters_time_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

        if complete:
            print("quick smart recruiters worked")
            return complete, state

        print("Going through quick SmartRecruiters select or search process")

        complete, state = quick_smart_recruiters_select_or_search_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )
        if complete:
            print("quick smart recruiters worked")
            return complete, state

    # iCIMS
    elif "icims" in url:
        print("Going through quick iCIMS select process")

        complete, state = quick_icims_select_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

        if complete:
            print("quick icimis worked")
            return complete, state


        complete, state = quick_icimis_select_or_search_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )
        if complete:
            print("quick icimis worked")
            return complete, state
    elif "workable" in url:
        print("Going through quick Workable time process")

        complete, state = quick_workable_time_process(
            current_answer=current_answer,
            placeholder=None,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )

        if complete:
            print("quick workable worked")
            return complete, state
    elif "bamboohr" in url:
        print("Going through quick bamboohr time process")

        complete, state = quick_bamboohr_dropdown_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )
        if complete:
            context = state.get("context")
            page_count = len(context.pages)
            full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
            full_page_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
            state = execute_action(current_answer=["white_pixel", -1], current_box=-1, full_page_height=full_page_height, full_page_width=full_page_width, page_count=page_count, state=state)
            print("quick bamboo worked")
            return complete, state

    elif "paylocity" in url:
        print("going through quick paylocity dropdown process")
        complete, state = quick_paylocity_dropdown_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )
        if complete:
            print("paylocity shortcut complete")
            context = state.get("context")
            page_count = len(context.pages)
            full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
            full_page_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
            state = execute_action(current_answer=["white_pixel", -1], current_box=-1, full_page_height=full_page_height, full_page_width=full_page_width, page_count=page_count, state=state)
            print("quick paylocity worked")
            return complete, state

    elif "oracle" in url:
        print("going through quick oracle dropdown process")
        complete, state = quick_oracle_dropdown_process(
            current_answer=current_answer,
            old_encoded_bytes=old_encoded_bytes,
            old_boxes_details=old_boxes_details,
            old_page_height=old_page_height,
            cut_off_height=cut_off_height,
            state=state
        )
        if complete:
            print("oracle shortcut complete")
            return complete, state

    print(f"Shortcut Process Complete: {complete}")

    return complete, state

def extra_steps_process(current_answer: list, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_width: int, old_page_height: int, cut_off_height: int, page_x: int, page_y: int, state: ApplicationState):
    page = state["current_page"]["page"]
    complete, state = shortcut_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
    if complete:
        return state
    print("------------------------------------------------------------------------------------------------------------")
    time.sleep(5)
    pyautogui_image = pyautogui.screenshot(region=(10, 40, old_page_width, 910))
    pyautogui_image.show()
    buffer = io.BytesIO()
    pyautogui_image.save(buffer, format="PNG")
    pyautogui_bytes = buffer.getvalue()
    encoded_bytes = base64.b64encode(pyautogui_bytes).decode("utf-8")
    data = {"image_input": encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
    response = requests.post("http://127.0.0.1:8000/image_process", json=data)
    state["total_omniparser_calls"] += 1
    print(f"total omniparser calls: {state['total_omniparser_calls']}")
    data = response.json()
    pyautogui_encoded_bytes = data["encoded_bytes"]
    boxes_details = data["boxes_details"]
    pyautogui_encoded_bytes = boxes_only_process(encoded_bytes=pyautogui_encoded_bytes, boxes_details=boxes_details)
    do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    desired = boxes_details[4]
    bbox = desired["bbox"]
    page_x, page_y = coordinates_process(coordinates=bbox, full_page_width=full_page_width, full_page_height=full_page_height)
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
    screenshot = page.screenshot()
    buffer = io.BytesIO(screenshot)
    image = Image.open(buffer)
    if current_height == old_page_height:
        print("used pixel image cropping in extra steps")
        encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(encoded_bytes1=old_encoded_bytes, encoded_bytes2=encoded_bytes)
    else:
        print("used cropped image process in extra steps")
        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
        encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(encoded_bytes1=old_encoded_bytes, boxes_details1=old_boxes_details, encoded_bytes2=encoded_bytes, boxes_details2=boxes_details, cut_off_height=cut_off_height, full_page_width=full_page_width, old_page_height=old_page_height, state=state)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()
    encoded_bytes, boxes_details, do_not_use1, do_not_use2 = omniparser_process(encoded_bytes=encoded_bytes, state=state)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()
    comparison_page_width2, comparison_page_height2 = image.size
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    page_elements = []
    print(f"old cropped boxes details: {boxes_details}")
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 0), round(bbox[1], 0), round(bbox[2], 0), round(bbox[3], 0)]
        content = current_box["content"]
        page_elements.append([icon, coordinates, content])
    body_text = page.locator("body").inner_text() or ""
    prompt = f"""
You're an AI Applicant in the Extra Step Process with only looking at the current question.

You will only be looking at the current question during this process.

Current Question + guidance to answering the question: {current_answer}
Answer these questions with the logic and common sense.

PAGE ELEMENTS FORMAT
[icon, coordinates, content]

Page Elements: {page_elements}

For any icon clicking you will use the page elements from image1 to answer.

Body Text: {body_text}

You will Follow the Extra Steps Process to complete this question.

Extra Steps Process

1. First you need to determine what type of action we will be taking and the options you have are, dropdown, search, and time.
    - dropdown: if you see options/dropdown options for the current question that means we might be using dropdown unless we need to search for the answer else it is certainly a dropdown action.
    - Search: If you need to search for something and there are no dropdown options or no dropdown options with your answer and there are a lot of options and it can not be a time question.
    - Time: If you see for the current question that there is no dropdown and it is a time question we will be using the time action.

How to handle each action.

How to Handle dropdown Action:
1. First look at the body text and the image and find all the options for the current question
2. Determine if you can click the option you want to click look at the page elements in image 1. If you can stop and return something like this.
    - You need to find the right icon to click, then list the current_option (usually the highlighted option in the photo or it's just the first option/dropdown option), desired_option, total_options, current_text, and desired_text, determine if image1 has options, determine if image2 has options, and what is the exact current question.
    - Ex: {{action: dropdown, dropdown_type: click, icon: 19, current_option: 5, desired_option: 8, total_options: 10, current_text: maybe, desired_text: yes, image1: True, image2: False, current_question: What state are you from?}}
3. If you can't click the icon that is available then you need to find the current_option that we are on in the image, then find the option number that we want to go to, return something like this.
    - You need to find the current_option (usually the highlighted option in the photo or it's just the first option/dropdown option), the desired_option, the total_options available, the first_text (the first option), and the desired_text, determine if image1 has options, determine if image2 has options, and what is the exact current question.
    - To find all the current options you need to look at the body text.
    - Ex: {{action: dropdown, dropdown_type: arrow, current_option: 12, desired_option: 5, total_options: 24, current_text: Alabama, desired_text: example, image1: True, image2: True, current_question: What city are you from?}}

How to Handle the search Action:
1. First look at the current question and the USER PROFILE and decide what is the best way to answer this, with the highest likelihood that a suggestion pops up for the answer.
2. Some Search Action will need a list of answers and some will just need one individual answer. Your job is to look at the current question and the USER PROFILE to be able to determine if it is a single word type of response or is it multiple single word responses need to be inputed, you also need to find the exact current question.
3. Also give us the icon that we will be clicking to input the answer, and the list of answers that we will be inputing.
4. The list_text should be one word text(s) that gives us the highest likelihood of finding the answer in a search process. 
5, It should be only one one searches, Carolina and not North Carolina (only wone word), Ex: [Carolina, Wyoming, Mexico].
    - Ex 1: {{action: search, icon: 12, list_text: [college], current_question: What university did you attend?, we chose icon 12 to click to enter the current}}
    - Ex 2: {{action: search, icon: -1, list_text: [skill 1, skill 2, skill 3], current_question: What skills do you have?, reason: We chose icon -1 because the current question is not on the page.}}

How to Handle the time Action:
If the Time has dropdown options, go back up to the dropdown subprocess and choose that.
If the time has a calendar popup is the only time you follow the calendar process.

Do not choose the Time action if it doesn't have a calendar popup.
1. First look at the current question and the format for the question and then the USER PROFILE and determine what the desired_date should be.
2. Determine how many arrows to the left do we need to be to be at the farthest point to the left of the current question look at which part is highlighted to see how far we need to move left.
3. Next determine which images have or don't have the calendar popup (not a little icon), image1 and image2 can both be true and false
4. The desired_date must be in numbers format and should match the format the question is asking for,
5. You need to find the exact current question.
    - day format ex: {{action: time, desired_date: 08/25/26, left_arrow: 0, image1: True, image2: False, current_question: When could you start working at this job?, there is a calendar popup in image1 and not image 2, we were highlighted on the far left side so we move 0 to the left.}}
    - month format ex: {{action: time, desired_date: 08/26, left_arrow: 2, image1: False, image2: False, current_question: When will you graduate college?, there is no calendar popup in both image1 and image2, we were highlighted on the far right side and need to move 2 left to get to the far left side.}}
    - Year format ex: {{action: time, desired_date: 2026, left_arrow: 1, image1: True, image2: True, current_question: When did you start your first job?}}

Actions Descriptions

dropdown - When the current question has options and we don't need to search/input any text always choose the dropdown option.

search - When the current question has no options and is not a time question choose the search search action.

time - You only choose the time action when you see Time AND a CALENDAR Popup.

USER PROFILE
User Profile: {state["user_profile"]}
"""

    response = extra_steps_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{pyautogui_encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"extra steps answer: {answer}")
    action = answer.get("action")
    action_type = answer.get("action_type")
    icon = answer.get("icon")
    current_option = answer.get("current_option")
    desired_option = answer.get("desired_option")
    total_options = answer.get("total_options")
    first_text = answer.get("first_text")
    desired_text = answer.get("desired_text")
    list_text = answer.get("list_text")
    desired_date = answer.get("desired_date")
    left_arrow = answer.get("left_arrow")
    image1 = answer.get("image1")
    image2 = answer.get("image2")
    current_question = answer.get("current_question")
    if current_question is not None:
        current_answer[-1] = current_question
    print(f"current answer in extra steps: {current_answer}")
    if action == "dropdown":
        if action_type == "arrow":
            print("going to arrow process")
            print(f"current_option: {current_option}, desired_option: {desired_option}")
            if current_option is not None and desired_option is not None:
                print("made it to the real arrow")
                new_answer = ["arrow", current_option, desired_option]
                page_count = len(state.get("context").pages)
                state = execute_action(current_answer=new_answer, current_box=-1, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
        if action_type == "click":
            context = state.get("context")
            page_count = len(context.pages)
            new_answer = ["click", icon]
            if icon is not None and icon != -1 and icon < len(boxes_details) and len(boxes_details) != 0:
                current_box = boxes_details[icon]
                current_bbox = current_box["bbox"]
                if min_cut_off_height is None or max_cut_off_height is None:
                    new_page_height = full_page_height
                else:
                    new_page_height = max_cut_off_height - min_cut_off_height
                desired_box = cropped_coordinates_process(min_cut_off_height=min_cut_off_height, full_page_height1=full_page_height, full_page_height2=new_page_height, desired_bbox=current_bbox)
                current_box["bbox"] = desired_box
                middle_x, middle_y = coordinates_process(coordinates=desired_box, full_page_width=full_page_width, full_page_height=full_page_height)
                state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, process=True, state=state)
        print("going to dropdown process")
        state = dropdown_process(current_answer=current_answer, previous_action=action_type, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, page_x=page_x, page_y=page_y, first_text=first_text, desired_text=desired_text, desired_option=desired_option, total_options=total_options, image1=image1, image2=image2, state=state)
        if action_type == "search":
            if icon is not None and icon != -1 and icon < len(boxes_details) and len(boxes_details) != 0:
                print("used icon in extra steps search action")
                context = state.get("context")
                page_count = len(context.pages)
                new_answer = ["click", icon]
                current_box = boxes_details[icon]
                current_bbox = current_box["bbox"]
                if min_cut_off_height is None or max_cut_off_height is None:
                    new_page_height = full_page_height
                else:
                    new_page_height = max_cut_off_height - min_cut_off_height
                desired_box = cropped_coordinates_process(min_cut_off_height=min_cut_off_height, full_page_height1=full_page_height, full_page_height2=new_page_height, desired_bbox=current_bbox)
                current_box["bbox"] = desired_box
                middle_x, middle_y = coordinates_process(coordinates=desired_box, full_page_width=full_page_width, full_page_height=full_page_height)
                state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, process=True, state=state)
            else:
                print("used find icon in extra steps")
                encoded_bytes, new_x, new_y,state = find_icon(current_answer=current_answer, state=state)
                if (new_x is not None and new_y is not None):
                    page_x = new_x
                    page_y = new_y
                    page.mouse.click(page_x, page_y)
                else:
                    page.mouse.click(page_x, page_y)
                
            state = search_process(current_answer=current_answer, list_text=list_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, old_x=page_x, old_y=page_y, old_cropped_boxes_details=boxes_details, state=state)
        if action_type == "time":
            url = page.url.lower()
            if "rippling" in url or "paylocity" in url:
                page.keyboard.press("ArrowLeft")
                page.keyboard.press("ArrowLeft")
    
            if (image1 == False or image1 is None) and (image2 == False or image2 is None):
                state = text_time_process(current_answer=current_answer, desired_date=desired_date, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
            else:
                state = text_time_process(current_answer=current_answer, desired_date=desired_date, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
                # state = time_process(current_answer=current_answer, desired_date=desired_date, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, full_page_width=full_page_width, page_x=page_x, page_y=page_y, image1=image1, image2=image2, state=state)
    elif action == "search":
        if icon is not None and icon >= 0 and icon < len(boxes_details) and len(boxes_details) != 0:
            print("used icon in extra steps search action")
            context = state.get("context")
            page_count = len(context.pages)
            new_answer = ["click", icon]
            current_box = boxes_details[icon]
            current_bbox = current_box["bbox"]
            if min_cut_off_height is None or max_cut_off_height is None:
                new_page_height = full_page_height
            else:
                new_page_height = max_cut_off_height - min_cut_off_height
            desired_box = cropped_coordinates_process(min_cut_off_height=min_cut_off_height, full_page_height1=full_page_height, full_page_height2=new_page_height, desired_bbox=current_bbox)
            current_box["bbox"] = desired_box
            middle_x, middle_y = coordinates_process(coordinates=desired_box, full_page_width=full_page_width, full_page_height=full_page_height)
            state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, process=True, state=state)
        else:
            print("used find icon in extra steps")
            encoded_bytes, new_x, new_y,state = find_icon(current_answer=current_answer, state=state)
            if (new_x is not None and new_y is not None):
                page_x = new_x
                page_y = new_y
                page.mouse.click(page_x, page_y)
            else:
                page.mouse.click(page_x, page_y)
            
        state = search_process(current_answer=current_answer, list_text=list_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, old_x=page_x, old_y=page_y, old_cropped_boxes_details=boxes_details, state=state)
    elif action == "time":
        print("Going to time process")
        url = page.url.lower()
        if "rippling" in url:
            page.keyboard.press("ArrowLeft")
            page.keyboard.press("ArrowLeft")

        if left_arrow is not None and left_arrow > 0:
            for i in range(left_arrow):
                page.keyboard.press("ArrowLeft")

        if desired_date is not None:
            page.keyboard.type(str(desired_date))

        if (image1 == False or image1 is None) and (image2 == False or image2 is None):
            state = text_time_process(current_answer=current_answer, desired_date=desired_date, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
        else:
            state = text_time_process(current_answer=current_answer, desired_date=desired_date, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
            # state = time_process(current_answer=current_answer, desired_date=desired_date, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, full_page_width=full_page_width, page_x=page_x, page_y=page_y, image1=image1, image2=image2, state=state)
    return state

def extra_steps_action(current_answer: list, full_page_width: int, full_page_height: int, state: ApplicationState, boxes_details=None):
    page = state["current_page"]["page"]
    encoded_bytes, boxes_details = expand_image(encoded_bytes=encoded_bytes)
    context = state.get("context")
    page_count = len(context.pages)
    action = current_answer[0]
    if action == "dropdown":
        action_type = current_answer[1]
        if action_type == "click":
            icon = current_answer[2]
            current_box = boxes_details[icon]
            current_answer = [action_type, icon]
            print("markdown action in extra steps")
            state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
            state = dropdown_process()
            return state
        else:
            current_answer
    elif action == "search":
        print("search action in extra steps")
    elif action == "time":
        print("time action in extra steps")

def normalize_text(content: str):
    if isinstance(content, str):
        return "".join(char.lower() for char in content if char.isalnum())
    else:
        ""

def compare_text(text1: str, text2: str, max_difference: int = 3) -> bool:
    text1 = normalize_text(text1)
    text2 = normalize_text(text2)

    if abs(len(text1) - len(text2)) > max_difference:
        return False

    previous = list(range(len(text2) + 1))

    for i, char1 in enumerate(text1, 1):
        current = [i]

        for j, char2 in enumerate(text2, 1):
            cost = 0 if char1 == char2 else 1

            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + cost
            ))

        if min(current) > max_difference:
            return False

        previous = current

    return previous[-1] <= max_difference

def setup_scroll_process(current_answer: list[str], old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, first_text: str, cut_off_height: int, state: ApplicationState):
    page = state["current_page"]["page"]
    first_text = normalize_text(first_text)
    current_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight); }""")
    """decoded_bytes = base64.b64decode(old_encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    image.show()"""
    print("-----------------------------------------------------------------------------------------------")
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    if current_height == old_page_height:
        print("went down pixel route")
        encoded_bytes1, min_cut_height, max_cut_height = pixel_image_cropping(encoded_bytes1=old_encoded_bytes, encoded_bytes2=encoded_bytes)
    else:
        print("went down cropped route")
        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
        encoded_bytes1, min_cut_height, max_cut_height = cropped_image_process(encoded_bytes1=old_encoded_bytes, boxes_details1=old_boxes_details, encoded_bytes2=encoded_bytes, boxes_details2=boxes_details, cut_off_height=cut_off_height, full_page_width=full_page_width, old_page_height=old_page_height, state=state)
    encoded_bytes, boxes_details, do_not_use, do_not_use2 = omniparser_process(encoded_bytes=encoded_bytes1, state=state)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    # image.show()
    print("-----------------------------------------------------------------------------------------------")
    time.sleep(10)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        current_icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([current_icon, box_type, coordinates, content])
    print(f"page elements: {page_elements}")
    print(f"first text in setup: {first_text}")
    prompt = f"""
You're an AI Applicant helper and your job is to look at the image and the page elements to find the first option for the current question.
Look at the image and find the current question.

Current Question: {current_answer}

If there are options open for the current question then do no have the action be no_icon.

no_icon: when there are no options/dropdown options for the current question
icon: when there are options/dropdown options for the current questions

We are looking for either the first text or the first option for the current question

First Text: {first_text}

There is a world for the current question there are no options available and we would also return this.
- Return this: {{action: no_icon, icon: None, reason: whatever your reason is}}

Page Elements Format
[icon, type, coordinates, content]

Page Elements: {page_elements}

Example Output 1:
{{action: get_icon, "icon": [1], reason: whatever your reason is}}

Example Output 2:
{{action: get_icon, "icon": [3, 8, 10], reason: whatever your reason is}}
"""
    response = setup_select_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}
                }
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(
        new_tokens=new_tokens,
        model_name=model_name,
        state=state
    )
    first_text = ""
    answer = response["parsed"]
    print(f"setup scroll answer: {answer}")
    action = answer.get("action")
    if action == "no_icon":
        print("returnin none for a bunch of items")
        return None, None, None, None, None, None, None, None, action, state
    icon = answer.get("icon")
    if not icon:
        return None, None, None, None, None, None, None, None, action, state
    for i in range(len(icon)):
        current_icon = icon[i]
        current_box = boxes_details[current_icon]
        content = current_box["content"]
        content = normalize_text(content)
        first_text += content

    current_box = boxes_details[icon[-1]]
    zero_coordinate = min(boxes_details[i]["bbox"][0] for i in icon)
    width_pixel = zero_coordinate * full_page_width
    safe_x = [math.floor(width_pixel)-3, math.ceil(width_pixel)+3]
    third_coordinate = max(boxes_details[i]["bbox"][3] for i in icon)
    safe_elements = []
    banned_options = []
    first_option = boxes_details[icon[0]]
    safe_y_axis = min(boxes_details[i]["bbox"][1] for i in icon)
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        current_zero_coordinate = current_box["bbox"][0]
        current_width_pixel = current_zero_coordinate * full_page_width
        content = current_box["content"]
        if content is not None:
            content = normalize_text(content)
            if current_width_pixel >= safe_x[0] and current_width_pixel <= safe_x[1]:
                current_third_coordinate = current_box["bbox"][3]
                if current_third_coordinate < safe_y_axis:
                    banned_options.append(content)
                else:
                    safe_elements.append(current_box)
            else:
                banned_options.append(content)

    closest_elements = []
    for i in range(len(safe_elements)):
        current_box = safe_elements[i]
        if current_box["bbox"][1] > third_coordinate:
            closest_elements.append(current_box)
    closest_elements.sort(key=lambda current_box: current_box["bbox"][1])
    if not closest_elements:
        print("returning none due to there not being a close element")
        return None, None, None, None, None, None, None, None, "no_icon", state
    closest_element = closest_elements[0]
    image_height = max_cut_height - min_cut_height
    scrolling = abs((closest_element["bbox"][1] - third_coordinate)) * image_height
    safe_y = [math.floor(scrolling)-3, math.ceil(scrolling)+3]
    options = []

    first_x_coord = (
        min(boxes_details[i]["bbox"][0] for i in icon)
        + max(boxes_details[i]["bbox"][2] for i in icon)
    ) / 2 * full_page_width

    first_y_coord = (
        min(boxes_details[i]["bbox"][1] for i in icon)
        + max(boxes_details[i]["bbox"][3] for i in icon)
    ) / 2 * image_height + min_cut_height
    print(f"safe_x: {safe_x}, safe_y: {safe_y}, scrolling: {scrolling}, options: {options}, banned options: {banned_options}, first text: {first_text}, first_x_coord: {first_x_coord}, first_y_coord: {first_y_coord}, action: {action}")
    return safe_x, safe_y, scrolling, options, banned_options, first_text, first_x_coord, first_y_coord, action, state

def complete_scroll_process(old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, safe_x: list[int], safe_y: list[int], scrolling: float, options: list, banned_options: list[str], first_text: str, first_x_coord: int, first_y_coord: int, desired_text: str, total_options: int, desired_option: int, move_down: bool, state: ApplicationState):
    page = state["current_page"]["page"]
    comparison_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")

    if old_page_height == full_page_height:
        encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(encoded_bytes1=old_encoded_bytes, encoded_bytes2=comparison_bytes)
    else:
        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
        encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(encoded_bytes1=old_encoded_bytes, boxes_details1=old_boxes_details, encoded_bytes2=comparison_bytes, boxes_details2=boxes_details, cut_off_height=cut_off_height, old_page_height=old_page_height, full_page_width=full_page_width, state=state)
    
    encoded_bytes, boxes_details, do_not_use, do_not_use2 = omniparser_process(encoded_bytes=encoded_bytes, state=state)
    desired_text = normalize_text(desired_text)
    first_text = normalize_text(first_text)
    banned_options = [normalize_text(content) for content in banned_options]

    reorganized_elements = []
    image_height = max_cut_off_height - min_cut_off_height
    for i in range(len(boxes_details)):
        current_box = boxes_details[i].copy()
        print(f"current box content: {current_box["content"]}")
        current_x_axis = current_box["bbox"][0] * full_page_width

        if current_x_axis < safe_x[0] or current_x_axis > safe_x[1]:
            continue
        
        content = normalize_text(current_box["content"])

        if not content or content in banned_options:
            continue
        print("got through both filters")
        current_box["content"] = content
        if content == desired_text:
            current_x = (current_box["bbox"][0] + current_box["bbox"][2]) / 2
            current_y = (current_box["bbox"][1] + current_box["bbox"][3]) / 2

            current_x *= full_page_width
            current_y = (image_height * current_y) + min_cut_off_height
            print("we are clicking with current text = desired text")
            print(f"current element: {current_box}")
            print(f"complete x: {current_x}, complete y: {current_y}")
            page.mouse.click(current_x, current_y)

            return True, options, comparison_bytes, state
        reorganized_elements.append(current_box)

    reorganized_elements.sort(key=lambda current_box: current_box["bbox"][1])

    combined_elements = []

    if reorganized_elements:
        combined_elements.append(reorganized_elements[0])

        for i in range(1, len(reorganized_elements)):
            current_box = reorganized_elements[i]
            recent_box = combined_elements[-1]

            current_content = current_box["content"]
            recent_content = recent_box["content"]

            recent_y_axis = recent_box["bbox"][3]
            current_y_axis = current_box["bbox"][1]

            y_axis_difference = (current_y_axis - recent_y_axis) * image_height

            if y_axis_difference > safe_y[1]:
                break

            elif y_axis_difference >= safe_y[0]:
                combined_elements.append(current_box)

            else:
                content = recent_content + current_content

                zero_coordinate = min(current_box["bbox"][0], recent_box["bbox"][0])
                first_coordinate = min(current_box["bbox"][1], recent_box["bbox"][1])
                second_coordinate = max(current_box["bbox"][2], recent_box["bbox"][2])
                third_coordinate = max(current_box["bbox"][3], recent_box["bbox"][3])

                bbox = [zero_coordinate, first_coordinate, second_coordinate, third_coordinate]

                data = {
                    "icon": recent_box["icon"],
                    "type": "text",
                    "bbox": bbox,
                    "content": content,
                }

                combined_elements[-1] = data

    while combined_elements:
        current_content = combined_elements[0]["content"]

        if any(
            current_content == old_box["content"]
            or current_content in old_box["content"]
            for old_box in options
        ):
            combined_elements.pop(0)
        else:
            break
    # Only remove the final element from the new scan.
    if combined_elements:
        last_element = combined_elements[-1]
        last_content = normalize_text(last_element["content"])

        if last_content != desired_text and len(options) + len(combined_elements) < total_options:
            combined_elements.pop()
            
    # Keep all previous options and append the new ones.
    old_options_length = len(options)
    if len(combined_elements) > 0:
        options.extend(combined_elements)

    # First check for an exact text match.
    for i in range(old_options_length, len(options)):
        current_element = options[i]
        current_text = normalize_text(current_element["content"])

        if current_text == desired_text:
            current_x = (current_element["bbox"][0] + current_element["bbox"][2]) / 2
            current_y = (current_element["bbox"][1] + current_element["bbox"][3]) / 2

            current_x *= full_page_width
            current_y = (image_height * current_y) + min_cut_off_height
            print("we are clicking with current text = desired text")
            print(f"current element: {current_element}")
            page.mouse.click(current_x, current_y)

            return True, options, comparison_bytes, state
        if i == desired_option:
            desired_option_correct = compare_text(text1=desired_text, text2=current_text)
            if desired_option_correct:
                current_x = (current_element["bbox"][0] + current_element["bbox"][2]) / 2
                current_y = (current_element["bbox"][1] + current_element["bbox"][3]) / 2

                current_x *= full_page_width
                current_y = (image_height * current_y) + min_cut_off_height
                print("we are clicking because i == desired option")
                print(f"current element: {current_element}")
                page.mouse.click(current_x, current_y)

                return True, options, comparison_bytes, state

    if len(combined_elements) > 0:
        print("used last element in the combined elements")
        first_element = combined_elements[0]
        last_element = combined_elements[-1]

        first_x = (first_element["bbox"][0] + first_element["bbox"][2]) / 2
        first_y = (first_element["bbox"][1] + first_element["bbox"][3]) / 2

        last_x = (last_element["bbox"][0] + last_element["bbox"][2]) / 2
        last_y = (last_element["bbox"][1] + last_element["bbox"][3]) / 2

        current_x = ((first_x + last_x) / 2) * full_page_width
        current_y = ((first_y + last_y) / 2) * image_height + min_cut_off_height

        page.mouse.move(current_x, current_y)
        """elif len(options) > 0:
        last_element = options[-1]
        print(f"last element: {last_element}")
        last_x = (last_element["bbox"][0] + last_element["bbox"][2]) / 2
        last_y = (last_element["bbox"][1] + last_element["bbox"][3]) / 2
        page.mouse.move(last_x, last_y"""
    else:
        print("used first element")
        page.mouse.move(first_x_coord, first_y_coord)
    if move_down == True:
        page.mouse.wheel(0, scrolling * 3)
    else:
        page.mouse.wheel(0, -(scrolling * 3))
    print(f"combined elements: {combined_elements}")
    return False, options, comparison_bytes, state    


def scroll_process(current_answer: dict, old_encoded_bytes: str, old_boxes_details: list[dict], old_x: int, old_y: int, old_page_width: int, old_page_height: int, cut_off_height: int, first_text: str, desired_text: str, total_options: int, desired_option: int, move_down: bool, state: ApplicationState):
    page = state["current_page"]["page"]
    print("pre setup")
    print(f"scrol first text: {first_text}")
    safe_x, safe_y, scrolling, options, banned_options, new_first_text, first_x_coord, first_y_coord, action, state = setup_scroll_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, first_text=first_text, state=state)
    print("got through set up")
    if action == "no_icon" or not action or safe_x is None:
        current_height = page.evaluate("""() => { return Math.max(document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight)}""")
        if current_height == old_page_height:
            page.mouse.click(old_x, old_y)
        else:
            page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
            page.mouse.click(page_x, page_y)
        safe_x, safe_y, scrolling, options, banned_options, new_first_text, first_x_coord, first_y_coord, action, state = setup_scroll_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, first_text=first_text, state=state)
        if action == "no_icon" or not action:
            return state

    same_bytes_tracker = 0
    old_bytes = []
    for i in range(total_options * 3):
        print(f"we are iteration: {i} of the complete scroll process")
        complete, options, new_encoded_bytes, state = complete_scroll_process(old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, safe_x=safe_x, safe_y=safe_y, scrolling=scrolling, options=options, banned_options=banned_options, first_text=new_first_text, first_x_coord=first_x_coord, first_y_coord=first_y_coord, desired_text=desired_text, total_options=total_options, desired_option=desired_option, move_down=move_down, state=state)
        if complete:
            break
        if i == 0:
            old_bytes.append(new_encoded_bytes)
            continue
        else:
            comparison_byte = old_bytes[-1]
            if compare_pixel(encoded_bytes1=comparison_byte, encoded_bytes2=new_encoded_bytes):
                same_bytes_tracker += 1
            else:
                same_bytes_tracker = 0
            if same_bytes_tracker >= 2:
                print("same page twice and we need to leave")
                break
            old_bytes.append(new_encoded_bytes)
    return state

def time_process(current_answer: str, desired_date: str, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, full_page_width: int, page_x: int, page_y: int, image1: bool, image2: bool, state: ApplicationState):
    page = state["current_page"]["page"]
    complete, state = shortcut_process(current_answer=current_answer, state=state)
    if complete:
        return state
    """state, desired_date, image1, image2 = text_time_process(current_question=current_question, full_page_width=full_page_width, state=state)
    has_type = False
    active_element = page.locator(":focus")
    print(f"active element 1st: {active_element}")
    if active_element.count() > 0:
        has_type = active_element.get_attribute("type") in ["date", "month"]
    if not has_type:
        active_element = page.evaluate_handle("document.activeElement")"""
        # has_type = page.evaluate("""() => ["date", "month"].includes(document.activeElement?.getAttribute("type"))""")
    """active_element = active_element.as_element()

    if has_type:
        print(f"active element: {active_element}")
        try:
            desired_date = datetime.strptime(desired_date, "%m/%d/%Y").strftime("%Y-%m-%d")
        except ValueError:
            try:
                desired_date = datetime.strptime(desired_date, "%m/%Y").strftime("%Y-%m")
            except ValueError:
                desired_date = datetime.strptime(desired_date, "%Y").strftime("%Y")
        try:
            active_element.fill(desired_date)
        except Exception:
            print("active element filling didn't work")"""
    
    previous_attempt = False
    for attempt in range(4):
        state, image1, image2, page_x, page_y, previous_attempt, complete = calendar_time_process(current_answer=current_answer, desired_date=desired_date, image1=image1, image2=image2, full_page_width=full_page_width, page_x=page_x, page_y=page_y, current_attempt=attempt, previous_attempt=previous_attempt, state=state)
        if complete:
            break
    current_answer = ["white_pixel", -1]
    context = state.get("context")
    page_count = len(context.pages)
    state = execute_action(current_answer=current_answer, current_box=-1, full_page_width=full_page_width, full_page_height=600, page_count=page_count, state=state)
    return state

def find_time_process(current_question: str, desired_date: str, state: ApplicationState):
    page = state["current_page"]["page"]
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, coordinates, content])
    prompt = f"""
Your job is to the look at the current question, 1st determine if the current question is answered correctly with the Desired Date.

If current question is answered correctly stop and return {{action: None, complete: True}}

If the question is not answered correctly you will look at the current question and click the icon that is the calendar icon or the text space to fill out the question.

Current Question: {current_question}

Desired Date: {desired_date}

Only look at the current 

Look at the page elements and give us the icon that we can click to possibly open up the current question with it being sorted in order.

Look at Page Elements and the image to help find your icon.


PAGE ELEMENTS FORMAT
[icon, type, coordinates, content]

Page Elements: {page_elements}

Action
click - we will always choose click for our action, this clicks the icon.

Example output 1
{{
action: None
complete: True

The current question matches the desired date and we should return complete.
}}

Example output 2
{{
action: "click"
icon: 12
complete: False

The icon that I picked was the calendar icon.
}}

Example output 3
{{
action: "click"
icon: 48
complete: False

The icon that I picked was the box/text input for the current question.
}}
"""
    response = find_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"find time process answer: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    complete = answer.get("complete")
    if complete:
        return state, 0, 0, complete
    current_answer = [action, icon]
    current_box = boxes_details[icon]
    bbox = current_box["bbox"]
    coordinates = [bbox[0], bbox[1], bbox[2], bbox[3]]
    full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
    context = state.get("context")
    page_count = len(context.pages)
    page_x, page_y = coordinates_process(coordinates=coordinates, full_page_width=full_page_width, full_page_height=full_page_height)
    state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    return state, page_x, page_y, complete

def review_find_time_process(current_question: str, full_page_width: int, page_x: int, page_y: int, state: ApplicationState):
    page = state["current_page"]["page"]
    pyautogui_image = pyautogui.screenshot(region=(10, 40, full_page_width, 910))
    buffer = io.BytesIO()
    pyautogui_image.save(buffer, format="PNG")
    pyautogui_bytes = buffer.getvalue()
    encoded_bytes = base64.b64encode(pyautogui_bytes).decode("utf-8")
    data = {"image_input": encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
    response = requests.post("http://127.0.0.1:8000/image_process", json=data)
    state["total_omniparser_calls"] += 1
    print(f"total omniparser calls: {state['total_omniparser_calls']}")
    data = response.json()
    pyautogui_encoded_bytes = data["encoded_bytes"]
    boxes_details = data["boxes_details"]
    pyautogui_encoded_bytes = boxes_only_process(encoded_bytes=pyautogui_encoded_bytes, boxes_details=boxes_details)
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)

    image2_elements = ""
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinate = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        image2_elements += f"{icon}, {box_type}, {coordinate}, {content}\n"

    prompt = f"""
You are an AI Applicant Helper in the Review Find Time Process.

Here are your responsibilities:

1. See if image1 has a calendar popup.
2. See if image2 has a calendar popup.
3. If both images have no calendar popup, look at past attempts and your current page elements to determine what icon to click within image2.

If both image1 and image2 don't have any calendar popup, look at image2 and Image2 Elements to find the icon to click to open the calendar for the current question.

Current Question: {current_question}

Image2 Elements Format:
[icon, type, coordinates, content]

Image2 Elements: {image2_elements}

Action Explanation:
click - We will click the icon that you choose from image2.

Example Output 1:

{{
    "image1": True,
    "image2": False
}}

Image1 had a calendar popup but image2 did not.

Example Output 2:

{{
    "image1": False,
    "image2": True
}}

Image2 had a calendar popup but image1 did not.

Example Output 3:

{{
    "action": "click",
    "icon": 74,
    "image1": False,
    "image2": False
}}

Image1 and image2 did not have a calendar popup.

We click icon 74 within image2 of the current question because it was the calendar icon for the current question.

Always choose action click for action in this type of output.
"""
    response = review_find_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{pyautogui_encoded_bytes}"}},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"review find time answer: {answer}")
    action = answer.get("answer")
    icon = answer.get("icon")
    image1 = answer.get("image1")
    image2 = answer.get("image2")
    if image1 or image2:
        return state, image1, image2, page_x, page_y
    current_answer = [action, icon]
    current_box = boxes_details[icon]
    bbox = current_box["bbox"]
    coordinates = [bbox[0], bbox[1], bbox[2], bbox[3]]
    full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
    context = state.get("context")
    page_count = len(context.pages)
    page_x, page_y = coordinates_process(coordinates=coordinates, full_page_width=full_page_width, full_page_height=full_page_height)
    state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    return state, image1, image2, page_x, page_y


def text_time_process(current_question: str, full_page_width: int, state: ApplicationState):
    page = state["current_page"]["page"]
    pyautogui_image = pyautogui.screenshot(region=(10, 40, full_page_width, 910))
    buffer = io.BytesIO()
    pyautogui_image.save(buffer, format="PNG")
    pyautogui_bytes = buffer.getvalue()
    encoded_bytes = base64.b64encode(pyautogui_bytes).decode("utf-8")
    data = {"image_input": encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
    response = requests.post("http://127.0.0.1:8000/image_process", json=data)
    state["total_omniparser_calls"] += 1
    print(f"total omniparser calls: {state['total_omniparser_calls']}")
    data = response.json()
    pyautogui_encoded_bytes = data["encoded_bytes"]
    boxes_details = data["boxes_details"]
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    """decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)
    image.show()"""

    prompt = f"""
You're an AI Applicant in the Fill time with text process.

Steps to Fill out the time process

current question: {current_question}

You will only be looking at the current question this entire time and will ignore every other question.

Fill current question: {current_question} Time Process.
1. Find the Current Question we are on and only look at the current question.
2. Find what position we are highlighted in the current question.
3. Look at the highlighted text within the current question and determine how many moves left we need to be to be at the left-most position in the time text.
4. Answer the current question by using the USER PROFILE

Response Template
- action: This tells us what action we are going to use to fill this text
- left_arrow: This tells us how many arrows left we need to move to be at the left most postion
- text: This is the exact text we will enter to answer the current question by looking at the USER PROFILE. Always answer in numbers format

Example output 1

{{
    "action": "fill",
    "left_arrow": 2,
    "text": "08/21/2026"

We need to move two positions left to be at the left most position. I answered the current question with the user profile and entered the text in the format the current question wants us to give us in.

always answers text in numbers format.
}}

Example output 2

{{
    "action": "fill",
    "left_arrow": 0,
    "text": "09/2026"

We are currently at the left most position so we need to move 0 spots left. I answered the question exactly with the text that needed to be inputted in the format of the response guidance.

always answers text in numbers format.
}}

USER PROFILE
User Profile: {state["user_profile"]}
"""
    
    prompt = f"""
You're an AI Applicant Helper in the Text Time Process.

You have 4 responsibilities.

1. Answer the question.
2. Determine how many arrow keys we need to move to the left to be at the farthest left point on the current question. Look at what's highlighted within the current question.
3. Determine if image 1 has a calendar popup.
4. Determine if image 2 has a calendar popup.

Current Question: {current_question}

IMPORTANT

- Look at the current question to determine if we need to answer with the year, month & year, or day, month & year.
- Look at the User Profile to answer the question.
- Look at the images to determine how many arrow keys we need to move to the left to be at the farthest left point of the current question.
- Always choose the action of "fill".
- Always have the date be in numbers format.

Example 1

{{
    "action": "fill",
    "desired_date": "08/13/2026",
    "left_arrow": 1,
    "image1": True,
    "image2": False
}}

We answer the question with 08/13/2026 because they are looking for month, day, and year. We need to move one arrow to the left to be at the farthest point to the left to fill in the text. Image 1 has a calendar popup but Image 2 does not have a calendar popup.

Example 2

{{
    "action": "fill",
    "desired_date": "08/2028",
    "left_arrow": 0,
    "image1": False,
    "image2": True
}}

We answered the current question with month and year because that's all the current question is asking for. We are already at the farthest point to the left to answer the question. Image 1 does not have a calendar popup but image 2 does have a calendar popup.

USER PROFILE
User Profile: {state["user_profile"]}
"""

    response = text_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{pyautogui_encoded_bytes}"}},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"time text answers: {answer}")
    action = answer.get("action")
    desired_date = answer.get("desired_date")
    left_arrow = answer.get("left_arrow")
    image1 = answer.get("image1")
    image2 = answer.get("image2")
    if action:
        for i in range(left_arrow):
            pyautogui.hotkey("left")
        page.keyboard.type(desired_date)
    return state, desired_date, image1, image2

def text_time_process(
    current_answer: list,
    desired_date: str,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):
    page = state["current_page"]["page"]
    context = state.get("context")
    page_count = len(context.pages)

    previous_answers = []

    for i in range(4):

        print(f"Text Time Process Attempt: {i + 1}")

        body_text = page.locator("body").inner_text() or ""

        encoded_bytes, full_page_width1, full_page_height1 = screenshot_process(
            state=state
        )

        if old_page_height == full_page_height1:

            encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
                encoded_bytes1=old_encoded_bytes,
                encoded_bytes2=encoded_bytes
            )

        else:

            encoded_bytes, boxes_details, full_page_width1, full_page_height1 = omniparser_process(
                state=state
            )

            encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(
                encoded_bytes1=old_encoded_bytes,
                boxes_details1=old_boxes_details,
                encoded_bytes2=encoded_bytes,
                boxes_details2=boxes_details,
                cut_off_height=cut_off_height,
                full_page_width=full_page_width1,
                old_page_height=old_page_height,
                state=state
            )

        if encoded_bytes is None or min_cut_off_height is None or max_cut_off_height is None:

            encoded_bytes, full_page_width1, full_page_height1 = screenshot_process(
                state=state
            )

            min_cut_off_height = 0
            max_cut_off_height = full_page_height1

        encoded_bytes, boxes_details, full_page_width2, full_page_height2 = omniparser_process(
            encoded_bytes=encoded_bytes,
            state=state
        )

        decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
        buffer = io.BytesIO(decoded_bytes)
        image = Image.open(buffer)
        # image.show()

        page_elements = [
            [
                box["icon"],
                box["type"],
                [round(v, 4) for v in box["bbox"]],
                box.get("content")
            ]
            for box in boxes_details
        ]

        prompt = f"""
    You're an AI Applicant Helper in the Text Time Process.

    You will only be looking at the current question.
    You will have to determine what type of action we will use and then answer the extra details that come with that action.
    You will also have your previous answers to the time question to help you understand the context.

    You will Follow the Text Time Process to answer the current question.

    Current Question: {current_answer}

    Desired Date: {desired_date}

    Look at the Previous Answers to help not make the same mistakes.
    previous answers: {previous_answers}

    Body Text: {body_text}

    Page Elements Format:
    [icon, type, coordinates, content]

    Page Elements: {page_elements}

    Text Time choices
    1. white_pixel - use this when the current question is answered correctly and there is no exit icon.
    2. click - use this when you need to click something.
    3. text - use this when you need to enter text to answer the current time question.

    Text Time Process:
    1. First find the current question in the photo.

    2. If the current question's answer is the desired date, stop and follow this subprocess.

    - If there are other questions on the screen or there is no exit icon stop and return something like this.
    - Ex: {{action: white_pixel, icon: -1, complete: True}}
    - If there is some type of exit icon that is needed to click to leave the current question then return something like this.
    - Ex: {{action: click, icon: 8, complete: True}}

    3. If we are able to enter text into the current question follow this subprocess.

    - Determine the calendar_type based on what the current question requires.
        - day: The current question requires a day, month, and year.
        - month: The current question requires a month and year.
        - year: The current question only requires a year.
        - None: The calendar type cannot be determined.

    - Determine if the text is spaced out or not.
        - The text is only spaced out if there is a huge gap between month and date, if you see a / between the two then that means they are not spaced out.
        - If we are able to enter the entire date by separating the day, month, and year with a /, spaced_out is False.

    - Regardless of whether spaced_out is True or False, look at which part of the date is currently highlighted and determine how many times we need to move left to get to the first part of the date.
        - If the current question is MM / YYYY and the MM is highlighted, move_left is 0.
        - If the current question is MM / YYYY and the YYYY is highlighted, move_left is 1.
        - If the current question is MM / DD / YYYY and the MM is highlighted, move_left is 0.
        - If the current question is MM / DD / YYYY and the DD is highlighted, move_left is 1.
        - If the current question is MM / DD / YYYY and the YYYY is highlighted, move_left is 2.
        - If the current question only requires a year, move_left is 0.
        - If the date input is already at the first part of the date, move_left is 0.

    - We will always move left the number of times specified in move_left before entering any text.

    - If spaced_out is True, we will enter each part of the date individually and press the right arrow between each part of the date.
        - If calendar_type is month, move_left is 1, and date_order is [month, year], we will move left once, enter the month, move right once, and enter the year.
        - If calendar_type is day, move_left is 2, and date_order is [month, day, year], we will move left twice, enter the month, move right once, enter the day, move right once, and enter the year.
        - If calendar_type is year, we will only enter the year.
        - We will not press the right arrow after entering the final part of the date.

    - If spaced_out is False, we will move left the number of times specified in move_left and then enter the entire date using / to separate each part of the date.
        - Ex: 08/2025
        - Ex: 08/06/2025
        - Ex: 2025
        - Ex: 2025-08-10
        - Ex: 2025-12

    - Determine the order of the day, month, and year based on the current question.
    - Look at the Desired Date to determine the day, month, and year that need to be entered.
    - If the current question does not require a day or month, return None for the parts that are not required.

    - Return something like this.

    - Ex: {{action: text, calendar_type: month, move_left: 1, spaced_out: True, date_order: [month, year], day: None, month: 8, year: 2025, complete: False, reason: The year is highlighted so we need to move left once, enter the month, move right once, and enter the year.}}

    - Ex: {{action: text, calendar_type: day, move_left: 2, spaced_out: True, date_order: [month, day, year], day: 6, month: 8, year: 2025, complete: False, reason: The year is highlighted so we need to move left twice, enter the month, move right, enter the day, move right, and enter the year.}}

    - Ex: {{action: text, calendar_type: day, move_left: 0, spaced_out: False, date_order: [month, day, year], day: 6, month: 8, year: 2025, complete: False, reason: We are able to enter the entire date by separating the month, day, and year with a /.}}

    - Ex: {{action: text, calendar_type: month, move_left: 1, spaced_out: False, date_order: [month, year], day: None, month: 8, year: 2025, complete: False, reason: We need to move left once before entering the entire date using a /.}}

    - Ex: {{action: text, calendar_type: year, move_left: 0, spaced_out: False, date_order: [year], day: None, month: None, year: 2025, complete: False, reason: The current question only requires a year so we will enter 2025.}}

    - Look at the Previous Answers to determine if we previously entered text incorrectly and what we need to do differently to answer the current question. Your reason helps future answers.

    4. If we are not currently able to enter text into the current question follow this route.

    - Find the icon that is going to allow us to enter text into the current question.
    - If multiple date segments are available to click, prioritize clicking the first part of the date.
    - If no part of the current date input is focused, click the date input before attempting to enter text.
    - Do not click the calendar icon, we are strictly answering the current question through text.
    - Ex: {{action: click, icon: 20, complete: False, reason: We need to click the month portion of the current question to enter text.}}

    Only focus on the current question and make sure we are entering the Desired Date into the correct date input.
    Do not confuse the From and To date inputs.
    Do not mark complete as True just because we previously entered text. Look at the current question to determine if the date was entered correctly.
"""

        response = text_time_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{encoded_bytes}"
                        }
                    }
                ]
            }
        ])

        state["total_ai_calls"] += 1

        print(f"total ai calls: {state['total_ai_calls']}")

        details = response["raw"]

        new_tokens, model_name = details_process(
            details=details
        )

        state = ai_token_tracker(
            new_tokens=new_tokens,
            model_name=model_name,
            state=state
        )

        answer = response["parsed"]

        print(f"Text Time Answer: {answer}")

        previous_answers.append(answer)

        action = answer.get("action")
        icon = answer.get("icon")
        calendar_type = answer.get("calendar_type")
        move_left = answer.get("move_left")
        spaced_out = answer.get("spaced_out")
        date_order = answer.get("date_order")
        day = answer.get("day")
        month = answer.get("month")
        year = answer.get("year")
        complete = answer.get("complete")

        if complete == True:

            if action == "click":

                if icon is not None and icon >= 0 and icon < len(boxes_details):

                    current_answer1 = [action, icon]

                    current_box = boxes_details[icon].copy()

                    desired_bbox = cropped_coordinates_process(
                        full_page_height1=full_page_height1,
                        full_page_height2=full_page_height2,
                        min_cut_off_height=min_cut_off_height,
                        desired_bbox=current_box["bbox"]
                    )

                    current_box["bbox"] = desired_bbox

                    state = execute_action(
                        current_answer=current_answer1,
                        current_box=current_box,
                        full_page_width=full_page_width1,
                        full_page_height=full_page_height1,
                        page_count=page_count,
                        state=state
                    )

                else:

                    print(f"Invalid icon provided for click: {icon}")

                    continue

            else:

                state = execute_action(
                    current_answer=["white_pixel", -1],
                    current_box=-1,
                    full_page_width=full_page_width1,
                    full_page_height=full_page_height1,
                    page_count=page_count,
                    state=state
                )

            print("Text Time Process Complete")

            return state

        elif action == "click":

            if icon is not None and icon >= 0 and icon < len(boxes_details):

                current_answer1 = [action, icon]

                current_box = boxes_details[icon].copy()

                desired_bbox = cropped_coordinates_process(
                    full_page_height1=full_page_height1,
                    full_page_height2=full_page_height2,
                    min_cut_off_height=min_cut_off_height,
                    desired_bbox=current_box["bbox"]
                )

                current_box["bbox"] = desired_bbox

                state = execute_action(
                    current_answer=current_answer1,
                    current_box=current_box,
                    full_page_width=full_page_width1,
                    full_page_height=full_page_height1,
                    page_count=page_count,
                    process=True,
                    state=state
                )

            else:

                print(f"Invalid icon provided for click: {icon}")

        elif action == "text":

            print(f"Calendar Type: {calendar_type}")
            print(f"Move Left: {move_left}")
            print(f"Spaced Out: {spaced_out}")
            print(f"Date Order: {date_order}")
            print(f"Day: {day}")
            print(f"Month: {month}")
            print(f"Year: {year}")

            if calendar_type is None or year is None:

                print("Invalid calendar type or year")

                continue

            if calendar_type == "day":

                if day is None or month is None:

                    print("Missing day or month")

                    continue

                required_parts = ["month", "day", "year"]

            elif calendar_type == "month":

                if month is None:

                    print("Missing month")

                    continue

                required_parts = ["month", "year"]

            elif calendar_type == "year":

                required_parts = ["year"]

            else:

                print(f"Invalid calendar type: {calendar_type}")

                continue

            if (
                date_order is None
                or len(date_order) != len(required_parts)
                or set(date_order) != set(required_parts)
            ):

                print(f"Invalid date order: {date_order}")

                continue

            if spaced_out is None:

                print("Missing spaced out value")

                continue

            if (
                move_left is None
                or move_left < 0
                or move_left >= len(date_order)
            ):

                print(f"Invalid move left: {move_left}")

                continue

            try:

                from datetime import date

                date(
                    int(year),
                    int(month) if month is not None else 1,
                    int(day) if day is not None else 1
                )

            except (ValueError, TypeError):

                print("Invalid date provided")

                continue

            date_values = {
                "day": f"{int(day):02d}" if day is not None else None,
                "month": f"{int(month):02d}" if month is not None else None,
                "year": str(year)
            }

            # Always move left before entering text.

            for j in range(move_left):

                print(f"Moving left: {j + 1}/{move_left}")

                page.keyboard.press("ArrowLeft")

                time.sleep(0.1)

            if spaced_out == True:

                print("Entering spaced out date")

                for j, date_part in enumerate(date_order):

                    typing_text = date_values[date_part]

                    print(f"Entering {date_part}: {typing_text}")

                    page.keyboard.type(typing_text)

                    time.sleep(0.2)

                    if j < len(date_order) - 1:

                        print("Moving right to next date segment")

                        page.keyboard.press("ArrowRight")

                        time.sleep(0.1)

            else:

                typing_text = "/".join([
                    date_values[date_part]
                    for date_part in date_order
                ])

                print(f"Entering date: {typing_text}")

                page.keyboard.type(typing_text)

        time.sleep(1)

    print("Text Time Process Failed To Complete")

    return state

def text_time_process(
    current_answer: list,
    desired_date: str,
    old_encoded_bytes: str,
    old_boxes_details: list[dict],
    old_page_height: int,
    cut_off_height: int,
    state: ApplicationState
):

    page = state["current_page"]["page"]
    context = state.get("context")
    page_count = len(context.pages)

    previous_answers = []
    complete, state = shortcut_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
    if complete:
        return state
    for i in range(4):
        print(f"Text Time Process Attempt: {i + 1}")

        body_text = page.locator("body").inner_text() or ""

        encoded_bytes, full_page_width1, full_page_height1 = screenshot_process(
            state=state
        )

        if old_page_height == full_page_height1:

            encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
                encoded_bytes1=old_encoded_bytes,
                encoded_bytes2=encoded_bytes
            )

        else:

            encoded_bytes, boxes_details, full_page_width1, full_page_height1 = omniparser_process(
                state=state
            )

            encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(
                encoded_bytes1=old_encoded_bytes,
                boxes_details1=old_boxes_details,
                encoded_bytes2=encoded_bytes,
                boxes_details2=boxes_details,
                cut_off_height=cut_off_height,
                full_page_width=full_page_width1,
                old_page_height=old_page_height,
                state=state
            )

        if encoded_bytes is None or min_cut_off_height is None or max_cut_off_height is None:

            encoded_bytes, full_page_width1, full_page_height1 = screenshot_process(
                state=state
            )

            min_cut_off_height = 0
            max_cut_off_height = full_page_height1

        encoded_bytes, boxes_details, full_page_width2, full_page_height2 = omniparser_process(
            encoded_bytes=encoded_bytes,
            state=state
        )

        decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
        buffer = io.BytesIO(decoded_bytes)
        image = Image.open(buffer)
        # image.show()

        page_elements = [
            [
                box["icon"],
                box["type"],
                [round(v, 4) for v in box["bbox"]],
                box.get("content")
            ]
            for box in boxes_details
        ]

        prompt = f"""
    You're an AI Applicant Helper in the Text Time Process.

    You will only be looking at the current question.
    You will have to determine what type of action we will use and then answer the extra details that come with that action.
    You will also have your previous answers to the time question to help you understand the context.

    You will follow the Text Time Process to answer the current question.

    Current Question: {current_answer}

    Desired Date: {desired_date}

    IMPORTANT DATE FORMATTING RULE:

    - If there is already a date inputted into the current question in the image, format the Desired Date EXACTLY like the date that is already inputted.
    - Even if the currently inputted date is incorrect, use its formatting as a reference.
    - Match the order, separators, spacing, and number of digits used in the existing date.
    - Only change the actual day, month, and year to match the Desired Date. Do not change the formatting.
    - If there is a partial date already inputted, use the visible formatting and remaining placeholders to determine the correct formatting.
    - If there is no date already inputted, look at the placeholder text, formatting instructions, and structure of the date input.
    - Do not assume that every date uses American date formatting.
    - Do not assume that every date uses / as a separator.
    - The Desired Date determines the actual date values.
    - The current question in the image determines the formatting of those values.

    Formatting Examples:

    Example 1:
    Existing Date: 10/31/2024
    Desired Date: August 25, 2025
    formatted_date: "08/25/2025"

    Example 2:
    Existing Date: 2024-10-31
    Desired Date: August 25, 2025
    formatted_date: "2025-08-25"

    Example 3:
    Existing Date: 31.10.2024
    Desired Date: August 25, 2025
    formatted_date: "25.08.2025"

    Example 4:
    Existing Date: 10/2024
    Desired Date: August 2025
    formatted_date: "08/2025"

    Example 5:
    Existing Date: 2024-10
    Desired Date: August 2025
    formatted_date: "2025-08"

    Example 6:
    Existing Date: 10     2024
    Desired Date: August 2025
    spaced_out: True
    date_order: [month, year]

    Example 7:
    Existing Date: 2024     10     31
    Desired Date: August 25, 2025
    spaced_out: True
    date_order: [year, month, day]

    Look at the Previous Answers to help not make the same mistakes.
    Previous Answers: {previous_answers}

    Body Text: {body_text}

    Page Elements Format:
    [icon, type, coordinates, content]

    Page Elements: {page_elements}

    Text Time Choices:

    1. white_pixel - use this when the current question is answered correctly and there is no exit icon.
    2. click - use this when you need to click something.
    3. text - use this when you need to enter text to answer the current time question.

    Text Time Process:

    1. First find the current question in the photo.

    - Make sure you are looking at the correct date input.
    - Do not confuse the From and To date inputs.
    - Look at the date that is already inputted into the current question, if there is one.
    - Use the formatting of the existing date to determine how the Desired Date should be entered.

    2. If the current question's answer is the Desired Date, stop and follow this subprocess.

    - If there are other questions on the screen or there is no exit icon, stop and return something like this.

    Example Response - Complete Without Exit Icon:

    {{action: white_pixel, icon: -1, complete: True}}

    - If there is some type of exit icon that is needed to click to leave the current question, return something like this.

    Example Response - Complete With Exit Icon:

    {{action: click, icon: 8, complete: True}}

    3. If we are able to enter text into the current question, follow this subprocess.

    - Determine the calendar_type based on what the current question requires.
        - day: The current question requires a day, month, and year.
        - month: The current question requires a month and year.
        - year: The current question only requires a year.
        - None: The calendar type cannot be determined.

    - Determine if the text is spaced out or not.

        - spaced_out is True when the date has separate segments that require us to enter each part individually and move between them using the arrow keys.

        - spaced_out is False when we are able to enter the entire date as one formatted string.

        - If there is a large gap between the individual date segments and they need to be entered separately, spaced_out is True.

        - If the date uses separators such as /, -, or . and accepts the entire date as text, spaced_out is False.

        - Look at the existing date inputted into the current question in the image to help determine whether spaced_out is True or False.

        - Do not assume that every date uses the same formatting.

    - Regardless of whether spaced_out is True or False, look at which part of the date is currently highlighted and determine how many times we need to move left to get to the first part of the date.

        - If the first part of the date is highlighted, move_left is 0.
        - If the second part of the date is highlighted, move_left is 1.
        - If the third part of the date is highlighted, move_left is 2.
        - If the current question only requires a year, move_left is 0.
        - If the date input is already at the first part of the date, move_left is 0.
        - If the current question is a normal text input without individual highlighted date segments, move_left is 0.

    - We will always move left the number of times specified in move_left before entering any text.

    - If spaced_out is True, follow this subprocess.

        - Determine the date_order based on the order of the individual date segments from left to right in the image.

        - If there is already a date inputted, use the order of the existing date to determine date_order.

        - The date_order can be any order that matches the current question.

        - Examples:
            - [month, year]
            - [year, month]
            - [month, day, year]
            - [year, month, day]
            - [day, month, year]
            - [year]

        - Look at the Desired Date to determine the day, month, and year that need to be entered.

        - If the current question does not require a day or month, return None for the parts that are not required.

        - Return None for formatted_date.

        - We will enter each part of the date individually and press the right arrow between each part of the date.

        - If date_order is [month, year], we will enter the month, press the right arrow, and enter the year.

        - If date_order is [year, month, day], we will enter the year, press the right arrow, enter the month, press the right arrow, and enter the day.

        - If date_order is [day, month, year], we will enter the day, press the right arrow, enter the month, press the right arrow, and enter the year.

        - We will not press the right arrow after entering the final part of the date.

    - If spaced_out is False, follow this subprocess.

        - Look at the current question in the image to determine the exact formatting that the current question requires.

        - If there is already a date inputted into the current question, format the Desired Date EXACTLY like the date that is already inputted.

        - Match the exact order, separators, and formatting of the existing date.

        - Even if the existing date is incorrect, its formatting can still be correct.

        - If there is no existing date, use the placeholder text, formatting instructions, and structure of the date input to determine the correct formatting.

        - Look at the Desired Date and convert it into the formatting that the current question requires.

        - Return the entire formatted date as a string in formatted_date.

        - We will enter formatted_date EXACTLY as you provide it.

        - We will not change the formatting of formatted_date before entering it.

        - Do not assume that the date uses / as a separator.

        - Use the correct separators and order based on the current question.

        - Do not change the actual day, month, or year from the Desired Date.

        - Do not add a day or month if the current question does not require it.

        - Return None for date_order, day, month, and year.

        - Examples of formatted_date:
            - "08/25/2025"
            - "2025-08-25"
            - "25/08/2025"
            - "25.08.2025"
            - "08/2025"
            - "2025-08"
            - "2025"

    Example Response 1 - Spaced Out Month and Year:

    {{action: text, calendar_type: month, move_left: 1, spaced_out: True, date_order: [month, year], day: None, month: 8, year: 2025, formatted_date: None, complete: False, reason: The year is highlighted so we need to move left once and enter the month and year individually.}}

    Example Response 2 - Spaced Out Month, Day, and Year:

    {{action: text, calendar_type: day, move_left: 2, spaced_out: True, date_order: [month, day, year], day: 25, month: 8, year: 2025, formatted_date: None, complete: False, reason: The year is highlighted so we need to move left twice and enter the month, day, and year individually.}}

    Example Response 3 - Spaced Out Year, Month, and Day:

    {{action: text, calendar_type: day, move_left: 0, spaced_out: True, date_order: [year, month, day], day: 25, month: 8, year: 2025, formatted_date: None, complete: False, reason: The existing date in the image is ordered by year, month, and day, and the year is highlighted.}}

    Example Response 4 - Spaced Out Day, Month, and Year:

    {{action: text, calendar_type: day, move_left: 1, spaced_out: True, date_order: [day, month, year], day: 25, month: 8, year: 2025, formatted_date: None, complete: False, reason: The existing date is ordered by day, month, and year, and the month is highlighted.}}

    Example Response 5 - Slash Formatting:

    {{action: text, calendar_type: day, move_left: 0, spaced_out: False, date_order: None, day: None, month: None, year: None, formatted_date: "08/25/2025", complete: False, reason: The existing date in the image uses MM/DD/YYYY formatting.}}

    Example Response 6 - Hyphen Formatting:

    {{action: text, calendar_type: day, move_left: 0, spaced_out: False, date_order: None, day: None, month: None, year: None, formatted_date: "2025-08-25", complete: False, reason: The existing date in the image uses YYYY-MM-DD formatting.}}

    Example Response 7 - Period Formatting:

    {{action: text, calendar_type: day, move_left: 0, spaced_out: False, date_order: None, day: None, month: None, year: None, formatted_date: "25.08.2025", complete: False, reason: The existing date in the image uses DD.MM.YYYY formatting.}}

    Example Response 8 - Month and Year Formatting:

    {{action: text, calendar_type: month, move_left: 1, spaced_out: False, date_order: None, day: None, month: None, year: None, formatted_date: "08/2025", complete: False, reason: The existing date uses MM/YYYY formatting and the year is highlighted.}}

    Example Response 9 - Year and Month Formatting:

    {{action: text, calendar_type: month, move_left: 0, spaced_out: False, date_order: None, day: None, month: None, year: None, formatted_date: "2025-08", complete: False, reason: The existing date in the image uses YYYY-MM formatting.}}

    Example Response 10 - Year Formatting:

    {{action: text, calendar_type: year, move_left: 0, spaced_out: False, date_order: None, day: None, month: None, year: None, formatted_date: "2025", complete: False, reason: The current question only requires a year.}}

    - Look at the Previous Answers to determine if we previously entered text incorrectly and what we need to do differently to answer the current question.

    - If a previous attempt entered the date incorrectly, look at the resulting date in the current image and compare it to the Previous Answers.

    - Determine whether the previous attempt failed because of incorrect formatting, incorrect date_order, incorrect move_left, or incorrect keyboard navigation.

    - Do not repeat the same action if the previous attempt was unsuccessful and the current question has not changed.

    - Your reason helps future answers understand what we are doing and why.

    4. If we are not currently able to enter text into the current question, follow this route.

    - Find the icon that is going to allow us to enter text into the current question.
    - If multiple date segments are available to click, prioritize clicking the first part of the date.
    - If no part of the current date input is focused, click the date input before attempting to enter text.
    - Do not click the calendar icon, we are strictly answering the current question through text.

    Example Response 11 - Click Date Input:

    {{action: click, icon: 20, complete: False, reason: We need to click the first portion of the current question to enter text.}}

    FINAL RULES:

    - Only focus on the current question.
    - Make sure we are entering the Desired Date into the correct date input.
    - Do not confuse the From and To date inputs.
    - Do not mark complete as True just because we previously entered text.
    - Look at the current question in the image to determine if the date was entered correctly.
    - If there is already a date inputted into the current question, ALWAYS use its formatting as the reference for formatting the Desired Date.
    - The Desired Date determines the date values.
    - The current question in the image determines the date formatting.
"""

        response = text_time_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{encoded_bytes}"
                        }
                    }
                ]
            }
        ])

        state["total_ai_calls"] += 1

        print(f"total ai calls: {state['total_ai_calls']}")

        details = response["raw"]

        new_tokens, model_name = details_process(
            details=details
        )

        state = ai_token_tracker(
            new_tokens=new_tokens,
            model_name=model_name,
            state=state
        )

        answer = response["parsed"]

        print(f"Text Time Answer: {answer}")

        previous_answers.append(answer)

        action = answer.get("action")
        icon = answer.get("icon")
        calendar_type = answer.get("calendar_type")
        move_left = answer.get("move_left")
        spaced_out = answer.get("spaced_out")
        date_order = answer.get("date_order")
        day = answer.get("day")
        month = answer.get("month")
        year = answer.get("year")
        formatted_date = answer.get("formatted_date")
        complete = answer.get("complete")

        if complete == True:

            if action == "click":

                if icon is not None and icon >= 0 and icon < len(boxes_details):

                    current_answer1 = [action, icon]

                    current_box = boxes_details[icon].copy()

                    desired_bbox = cropped_coordinates_process(
                        full_page_height1=full_page_height1,
                        full_page_height2=full_page_height2,
                        min_cut_off_height=min_cut_off_height,
                        desired_bbox=current_box["bbox"]
                    )

                    current_box["bbox"] = desired_bbox

                    state = execute_action(
                        current_answer=current_answer1,
                        current_box=current_box,
                        full_page_width=full_page_width1,
                        full_page_height=full_page_height1,
                        page_count=page_count,
                        state=state
                    )

                else:

                    print(f"Invalid icon provided for click: {icon}")

                    continue

            else:

                state = execute_action(
                    current_answer=["white_pixel", -1],
                    current_box=-1,
                    full_page_width=full_page_width1,
                    full_page_height=full_page_height1,
                    page_count=page_count,
                    state=state
                )

            print("Text Time Process Complete")

            return state

        elif action == "click":

            if icon is not None and icon >= 0 and icon < len(boxes_details):

                current_answer1 = [action, icon]

                current_box = boxes_details[icon].copy()

                desired_bbox = cropped_coordinates_process(
                    full_page_height1=full_page_height1,
                    full_page_height2=full_page_height2,
                    min_cut_off_height=min_cut_off_height,
                    desired_bbox=current_box["bbox"]
                )

                current_box["bbox"] = desired_bbox

                state = execute_action(
                    current_answer=current_answer1,
                    current_box=current_box,
                    full_page_width=full_page_width1,
                    full_page_height=full_page_height1,
                    page_count=page_count,
                    process=True,
                    state=state
                )

            else:

                print(f"Invalid icon provided for click: {icon}")

        elif action == "text":

            print(f"Calendar Type: {calendar_type}")
            print(f"Move Left: {move_left}")
            print(f"Spaced Out: {spaced_out}")
            print(f"Date Order: {date_order}")
            print(f"Day: {day}")
            print(f"Month: {month}")
            print(f"Year: {year}")
            print(f"Formatted Date: {formatted_date}")

            if calendar_type == "day":

                required_parts = ["month", "day", "year"]

            elif calendar_type == "month":

                required_parts = ["month", "year"]

            elif calendar_type == "year":

                required_parts = ["year"]

            else:

                print(f"Invalid calendar type: {calendar_type}")

                continue

            if spaced_out is None:

                print("Missing spaced out value")

                continue

            if (
                move_left is None
                or move_left < 0
                or move_left >= len(required_parts)
            ):

                print(f"Invalid move left: {move_left}")

                continue

            if spaced_out == True:

                if (
                    date_order is None
                    or len(date_order) != len(required_parts)
                    or set(date_order) != set(required_parts)
                ):

                    print(f"Invalid date order: {date_order}")

                    continue

                if year is None:

                    print("Missing year")

                    continue

                if calendar_type == "day":

                    if day is None or month is None:

                        print("Missing day or month")

                        continue

                elif calendar_type == "month":

                    if month is None:

                        print("Missing month")

                        continue

                try:

                    from datetime import date

                    date(
                        int(year),
                        int(month) if month is not None else 1,
                        int(day) if day is not None else 1
                    )

                except (ValueError, TypeError):

                    print("Invalid date provided")

                    continue

                date_values = {
                    "day": f"{int(day):02d}" if day is not None else None,
                    "month": f"{int(month):02d}" if month is not None else None,
                    "year": f"{int(year):04d}"
                }

            else:

                if (
                    not isinstance(formatted_date, str)
                    or not formatted_date.strip()
                ):

                    print("Invalid formatted date")

                    continue

            # Always move left before entering text.

            for j in range(move_left):

                print(f"Moving left: {j + 1}/{move_left}")

                page.keyboard.press("ArrowLeft")

                time.sleep(0.1)

            if spaced_out == True:

                print("Entering spaced out date")

                for j, date_part in enumerate(date_order):

                    typing_text = date_values[date_part]

                    print(f"Entering {date_part}: {typing_text}")

                    page.keyboard.type(typing_text)

                    time.sleep(0.2)

                    if j < len(date_order) - 1:

                        print("Moving right to next date segment")

                        page.keyboard.press("ArrowRight")

                        time.sleep(0.1)

            else:

                typing_text = formatted_date

                print(f"Entering formatted date: {typing_text}")

                page.keyboard.type(typing_text)

        time.sleep(1)

    print("Text Time Process Failed To Complete")

    return state

def review_time_process(current_question: str, desired_date: str, encoded_pyautogui_bytes: str, state: ApplicationState):
    encoded_bytes, boxes_details, full_page_width, full_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    prompt = f"""
You're an AI Applicant helper in the Review Time Process.

You will only be looking at the current question during this process.

Current Question: {current_question}

We will be trying to get the desired date within the respective question response format.

Desired Date: {desired_date}

You will answer this question by following the Review Time Process.

Review Time Process.
1. Your first step is to find the current question {current_question}, and you will only be looking at the current question.
2. Next Determine if there is text inputted in the current question.
- If no text has been inputted then determine if image 1, image 2, both, or neither have the calendar popup in the image.
- Based on which images have or don't have a calendar popup in them we will return something like this.
- Ex: {{"text_inputted": False, "image1": True, "image2": False, "complete": False}}
3. If there is text inputted and it is correct then you will return this.
- {{"text_inputted": True, "complete": True}}
4. If there is text inputted and it is not correct you will return something like this.
- {{"text_inputted": True, "complete": False}}

Example output 1
{{
"text_inputted": True,
"complete": True

On the current question there is text inputted and the text inputted is correct.
}}

Example 2
{{
"text_inputted": True,
"complete": False

There is text inputted but the text inputted is not correct.
}}

Example 3
{{
"text_inputted": False,
"image1": False,
"image2": False,
"complete": False

There is no text inputted and both images do not show a calendar popup.
}}

Example 4
{{
"text_inputted": False,
"image1": True,
"image2": False,
"complete": False

There is no text inputted and image 1 shows a calendar popup but not image 2.
}}

Example 5
{{
"text_inputted": False,
"image1": False,
"image2": True,
"complete": False

There is no text inputted and image 2 shows a calendar popup but image 1 does not show a calendar popup.
}}

Example 6
{{
"text_inputted": False,
"image1": True,
"image2": True,
"complete": False

There is no text inputted and both images show a calendar popup.
}}
"""
    response = review_time_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_pyautogui_bytes}"}},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"review time process answer: {answer}")
    text_inputted = answer.get("text_inputted")
    image1 = answer.get("image1")
    image2 = answer.get("image2")
    complete = answer.get("complete")
    return state, text_inputted, image1, image2, complete

def day_calculator(current_day: int, current_month: int, current_year: int, desired_day: int, desired_month: int, desired_year: int):
    current_date = date(current_year, current_month, current_day)
    desired_date = date(desired_year, desired_month, desired_day)

    return (desired_date - current_date).days

def month_calculator(current_month: int, current_year: int, desired_month: int, desired_year: int):
    return (desired_year - current_year) * 12 + (desired_month - current_month)

def calendar_time_process(current_answer: list, desired_date: str, image1: bool, image2: bool, full_page_width: int, page_x: int, page_y: int, current_attempt: int, previous_attempt: False, state: ApplicationState):
    page = state["current_page"]["page"]
    active_element = page.locator(":focus")
    complete, state = shortcut_process(current_answer=current_answer, state=state)
    if complete:
        return state
    print(f"calendar active element: {active_element}")
    active_element = page.evaluate_handle("document.activeElement")
    print(f"calendar document active element: {active_element}")
    
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    image1_elements = ""
    image2_elements = ""
    if image2 or (not image1 and not image2):
        for i in range(len(boxes_details)):
            current_box = boxes_details[i]
            icon = current_box["icon"]
            box_type = current_box["type"]
            bbox = current_box["bbox"]
            coordinate = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
            content = current_box["content"]
            image2_elements += f"{icon}, {box_type}, {str(coordinate)}, {content}\n"
    if image1 and not image2:
        print("used the page_x and page_y to click the calendar icon for image1")
        page.mouse.click(page_x, page_y)
        time.sleep(0.2)
    if not image2:
        pyautogui_image = pyautogui.screenshot(region=(10, 40, full_page_width, 910))
        buffer = io.BytesIO()
        pyautogui_image.save(buffer, format="PNG")
        pyautogui_bytes = buffer.getvalue()
        encoded_bytes = base64.b64encode(pyautogui_bytes).decode("utf-8")
        data = {"image_input": encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
        response = requests.post("http://127.0.0.1:8000/image_process", json=data)
        state["total_omniparser_calls"] += 1
        print(f"total omniparser calls: {state['total_omniparser_calls']}")
        data = response.json()
        pyautogui_encoded_bytes = data["encoded_bytes"]
        boxes_details = data["boxes_details"]
        pyautogui_encoded_bytes = boxes_only_process(encoded_bytes=pyautogui_encoded_bytes, boxes_details=boxes_details)
        for i in range(len(boxes_details)):
            current_box = boxes_details[i]
            icon = current_box["icon"]
            box_type = current_box["type"]
            bbox = current_box["bbox"]
            coordinate = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
            content = current_box["content"]
            image1_elements += f"{icon}, {box_type}, {str(coordinate)}, {content}"
        
    prompt = f"""
You're an AI Applicant Helper in the Calendar Time Process.

Your job is to determine if the question is correct, find the calendar popup, and determine which icon to click. You will go through the Calendar Time Process to answer this question.

You will only be looking at the current question this entire time and will ignore every other question.

Current Question: {current_answer}

Desired Date: {desired_date}

Calendar Time Process

If the question is answered correctly stop and return, {{"action": None, complete: True}}

1. First find the question, if the question is answered correctly stop and return, {{"action": None, "complete": True}}
2. Next if the question is not correct and there is no calendar popup in the images stop and return, {{"action": None, "complete": False, reason: whatever your reason is and cite the images as your source.}}
3. Next determine what type of calendar it is between click_day, click_month, click_year.
4. If the calendar showcases the days that means we are in the click_day calendar.
5. Click_day, if we are in the desired month and year click the day icon of the desired day.
6. If we are not in the desired month and year click the arrows to move it to the desired month and year.
7. If the calendar showcases just the year and the months we are in the click_month calendar.
8. If we are in the correct year click the correct month for the calendar.
9. If we are not in the correct year for the calendar click the arrows to move it to the correct year.
10. If you only see the year in the calendar popup we are in the click_year calendar.
11. Click the year that matches the desired year or the closest to the desired year as possible.

Action Explanation
click_day: we choose click_day when we see days inside the calendar popup
click_month: we choose click_month when we see the year and the months but no days.
click_year: we choose click_year when we just see the year and no months or days.


Use the Page Elements and the images to find your icon.

PAGE ELEMENTS FORMAT

[icon, type, coordinates, content]

Image 1 page elements: {image1_elements}

Image 2 page elements: {image2_elements}

Example 1

{{
    "action": None,
    "complete": True
}}

The current question is answered correctly.

Example 2

{{
    "action": None,
    "complete": False
}}

The current question is answered incorrectly with no calendar popup in the images.

Example 3

{{
    "action": "click_day",
    "icon": 88,
    "current_day": 1,
    "desired_day": 20,
    "current_month": 8,
    "desired_month": 12,
    "current_year": 2004,
    "desired_year": 2028,
    "image2": True
    complete: False
}}

You must have action, icon, current_day, desired_day, current_month, desired_month, current_year, desired_year when doing the click_day.

We will click the arrow icon if the current month and current year don't match the desired month and year.

If the current month and year match the desired month and year we will click the day for the icon.

We are clicking the icon within page 2.

Example 4

{{
    "action": "click_month",
    "icon": 55,
    "current_month": 5,
    "desired_month": 3,
    "current_year": 2045,
    "desired_year": 2025,
    "image1": True
    complete: False
}}
You must have action, icon, current_month, desired_month, current_year, desired_year when doing the click_month.

If the current year and desired year match, click the desired month icon. If the current year and desired year don't match then click the arrow icon that will move us in the direction to the desired year.

We are clicking the icon within image 1 page elements.

Example 5

{{
    "action": "click_year",
    "icon": 28,
    "current_year": 2028,
    "desired_year": 2024,
    "image2": True
    complete: False
}}
You must have action, icon, current_year, desired_year when doing the click_year.

We will always click the icon that matches the desired year and if you don't see the desired year click the icon that is the closest to the desired year.

We are clicking the icon within image 2 page elements.

"""

    if image2:
        response = calendar_time_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                ]
            }
        ])
    else:
        response = calendar_time_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{pyautogui_encoded_bytes}"}},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                ]
            }
        ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    action = answer.get("action")
    icon = answer.get("icon")
    current_day = answer.get("current_day")
    current_month = answer.get("current_month")
    current_year = answer.get("current_year")
    desired_day = answer.get("desired_day")
    desired_month = answer.get("desired_month")
    desired_year = answer.get("desired_year")
    complete = answer.get("complete")
    image1 = answer.get("image1")
    image2 = answer.get("image2")
    print(f"calendar time answer: {answer}")
    if complete:
        previous_attempt = False
        return state, image1, image2, page_x, page_y, previous_attempt, complete
    if not action and not complete:
        print("going to use find time and review time process")
        previous_attempt = True
        state, page_x, page_y, complete = find_time_process(current_question=current_answer, desired_date=desired_date, state=state)
        if complete:
            return state, image1, image2, page_x, page_y, previous_attempt, complete
        state, image1, image2, page_x, page_y = review_find_time_process(current_question=current_answer, full_page_width=full_page_width, page_x=page_x, page_y=page_y, state=state)
        if not image1 and not image2:
            state, image1, image2, page_x, page_y = review_find_time_process(current_question=current_answer, full_page_width=full_page_width, page_x=page_x, page_y=page_y, state=state)
        return state, image1, image2, page_x, page_y, previous_attempt, complete
    if action:
        state = calendar_action_process(action=action, icon=icon, current_day=current_day, current_month=current_month, current_year=current_year, desired_day=desired_day, desired_month=desired_month, desired_year=desired_year, boxes_details=boxes_details, image2=image2, full_page_width=full_page_width, current_attempt=current_attempt, previous_attempt=previous_attempt, state=state)
    previous_attempt = False
    return state, image1, image2, page_x, page_y, previous_attempt, complete

def calendar_action_process(boxes_details: list[dict], full_page_width: int, image2: bool, current_attempt: int, state: ApplicationState, action=None, icon=None, current_day=None, current_month=None, current_year=None, desired_day=None, desired_month=None, desired_year=None, previous_attempt=None):
    print(f"calendar attempt: {current_attempt}")
    print(f"image2 yes or no: {image2}")
    page = state["current_page"]["page"]
    context = state.get("context")
    page_count = len(context.pages)
    active_element = page.locator(":focus")
    has_type = False
    if active_element.count() > 0:
        has_type = active_element.get_attribute("type") in ["date", "month"]
    if not has_type:
        active_element = page.evaluate_handle("document.activeElement")
        try:
            has_type = page.evaluate("""() => ["date", "month"].includes(document.activeElement?.getAttribute("type"))""")
        except Exception:
            has_type = False
    if action != "white_pixel":
        current_box = boxes_details[icon]
        coordinates = current_box["bbox"]
        if image2:
            print("coordinates processed used for playwright")
            full_page_height = page.evaluate("""() => { return Math.max( document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, document.body.clientHeight, document.documentElement.clientHeight ); }""")
            page_x, page_y = coordinates_process(coordinates=coordinates, full_page_width=full_page_width, full_page_height=full_page_height)
        else:
            print("coordinates processed used for pyautogui")
            page_x, page_y = coordinates_process(coordinates=coordinates, full_page_width=full_page_width, full_page_height=870)
            page_x += 10
            page_y += 40
    if action == "click_day":
        if current_attempt == 0 or (previous_attempt and not image2) or has_type:
            days_apart = day_calculator(current_day=current_day, current_month=current_month, current_year=current_year,desired_day=desired_day, desired_month=desired_month, desired_year=desired_year)
            if days_apart > 0:
                for i in range(days_apart):
                    page.keyboard.press("ArrowRight")
            elif days_apart < 0:
                for i in range(abs(days_apart)):
                    page.keyboard.press("ArrowLeft")
        else:
            if current_month == desired_month and current_year == desired_year:
                if image2:
                    page.mouse.click(page_x, page_y)
                else:
                    print("using pyautogui to click a day")
                    pyautogui.click(page_x, page_y)
            else:
                months_apart = month_calculator(current_month=current_month, current_year=current_year, desired_month=desired_month, desired_year=desired_year)
                if image2:
                    for i in range(abs(months_apart)):
                        page.mouse.click(page_x, page_y)
                else:
                    for i in range(abs(months_apart)):
                        pyautogui.click(page_x, page_y)
    elif action == "click_month":
        years_apart = desired_year - current_year
        if current_attempt == 0 or (previous_attempt and not image2) or has_type:
            total_months = month_calculator(current_month=current_month, current_year=current_year, desired_month=desired_month, desired_year=desired_year)
            if total_months > 0:
                for i in range(total_months):
                    pyautogui.hotkey("right")
            else:
                for i in range(abs(total_months)):
                    pyautogui.hotkey("left")
        elif years_apart != 0:
            if image2:
                for i in range(abs(years_apart)):
                    page.mouse.click(page_x, page_y)
            else:
                for i in range(abs(years_apart)):
                    pyautogui.click(page_x, page_y)
        else:
            print("clicking month")
            if image2:
                print("used playwright for click")
                page.mouse.click(page_x, page_y)
            else:
                print("used pyautogui for click")
                pyautogui.click(page_x, page_y)
    elif action == "click_year":
        total_click = abs(desired_year - current_year)
        if current_attempt == 0 or (previous_attempt and not image2):
            if image2:
                for i in range(total_click):
                    page.keyboard.press("ArrowRight")
            else:
                for i in range(total_click):
                    pyautogui.click(page_x, page_y)
        else:
            if image2:
                page.mouse.click(page_x, page_y)
            else:
                pyautogui.click(page_x, page_y)
    return state

def markdown_process(current_answer: dict, encoded_pyautogui_bytes1: str, old_bytes: str, body_text: str, page_x: float, page_y: float, state: ApplicationState, white_x=None, white_y=None):
    page = state["current_page"]["page"]

    for attempt in range(3):
        real_width, real_height = page_width_and_height_process(state=state)
        print(f"real width: {real_width}")
        pyautogui_width = real_width
        pyautogui_image2 = pyautogui.screenshot(region=(10, 40, real_width, 780))
        pyautogui_image2.show()
        pyautogui_buffer2 = io.BytesIO()
        pyautogui_image2.save(pyautogui_buffer2, format="PNG")
        pyautogui_bytes2 = pyautogui_buffer2.getvalue()
        encoded_pyautogui_bytes2 = base64.b64encode(pyautogui_bytes2).decode("utf-8")

        encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
        encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)

        new_box = []
        for i in range(len(boxes_details)):
            current_box = boxes_details[i]
            icon = current_box["icon"]
            box_type = current_box["type"]
            content = current_box["content"]
            new_box.append([icon, box_type, content])

        prompt = f"""
You're an AI Applicant Helper that is in the markup process.

Markdown definition: markdown - Used when clicking an element opens a list of selectable options, such as a dropdown, combobox, menu, or similar selection component. The markdown process is responsible for opening the element, discovering the available options, and selecting the correct option.

You're goal is to look at the the body text + the two images to find all the options for the question we are in and to choose what option we need to arrow down to.

current_question: {current_answer}
body_text: {body_text}

IMPORTANT:
You will showcase the option choice you hope to click.
You will also showcase the current option that our keyboard is at, so we know how many times we need to use the keyboard to go up or down to click the option_choice.
Use the User Profile Section and common sense to help answer the markdown process.

USER PROFILE
User Profile: {state["user_profile"]}

Example to how you model your reasoning
options: [
{{
text: Alabama,
option_number: 1
}},
{{
text: Alaska,
option_number: 2
}},
{{
text: Arkansas,
option_number: 3
}},
{{
text: California,
option_number: 4
}}
]

Example output
{{
option_choice: 3,
current_option: 1
}}

Why we did that: The image shows we are on currently highlighted on option 1 and we need to go to option 3


Example to model your reasoning 2:
options: [
{{
text: Alabama,
option_number: 1
}},
{{
text: Alaska,
option_number: 2
}},
{{
text: Arkansas,
option_number: 3
}},
{{
text: California,
option_number: 4
}}
]

Example output 2
{{
option_choice: 3,
current_option: 0
}}


Why we did that: There is currently no highlighted option in the photo and we need to move to the third option
"""

        response = markdown_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_pyautogui_bytes2}"}}
                ]
            }
        ])
        state["total_ai_calls"] += 1
        print(f"total ai calls: {state['total_ai_calls']}")
        details = response["raw"]
        print(f"AI Details: {details}")
        new_tokens, model_name = details_process(details=details)

        state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
        total_cost = state["token_usage"]["total_cost"]
        if total_cost > 0.10:
            state["action"] = "exit"
            state["leaving_reason"] = f"The cost extended above $0.10 at the markdown page process with the total being ${total_cost}"

        decision = response["parsed"]

        print(f"Markdown decision: {decision}")

        option_choice = decision["option_choice"]
        current_option = decision["current_option"]

        arrow_count = option_choice - current_option

        print(f"How many times we need to move the arrow: {arrow_count}")

        if arrow_count == 0:
            pyautogui.press("down")
            pyautogui.press("up")
            pyautogui.press("enter")

        elif arrow_count < 0:
            for i in range(abs(arrow_count)):
                pyautogui.press("up")

            pyautogui.press("enter")

        elif arrow_count > 0:
            for i in range(arrow_count):
                pyautogui.press("down")
                print(f"Arrow down: {i+1}")
                time.sleep(1)

            pyautogui.press("enter")
        time.sleep(5)

        markdown_status, state = review_markdown_process(
        current_answer=current_answer,
            body_text=body_text,
            page_x=page_x,
            page_y=page_y,
            state=state
        )

        if markdown_status == "correct":
            break

        elif markdown_status == "more_questions":
            return state

        elif markdown_status == "incorrect_and_box_closed":
            encoded_bytes, page_x, page_y, state = find_icon(current_answer=current_answer, state=state)
            page.mouse.click(page_x, page_y)
            time.sleep(1)
            body_text = page.locator("body").inner_text()
            continue

        elif markdown_status == "incorrect_and_box_open":
            body_text = page.locator("body").inner_text()
            continue

        elif markdown_status == "more_markdown":
            body_text = page.locator("body").inner_text()
            continue

        else:
            continue
    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    white_x, white_y = empty_pixel_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details, full_page_width=full_page_width, full_page_height=full_page_height)
    if white_x and white_y:
        page.mouse.click(white_x, white_y)
        time.sleep(2)
    return state

def markdown_process(current_answer: list, ai_answers: list[list], markdown_type: str, image1: bool, image2: bool, state: ApplicationState, white_x=None, white_y=None):
    # state = time_process(current_answer=current_answer, desired_date=desired_date, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, cut_off_height=cut_off_height, page_x=page_x, page_y=page_y, state=state)
    page = state["current_page"]["page"]
    context = state.get("context")
    page_count = len(context.pages)
    print(f"current answer: {current_answer}")
    current_question = current_answer[2]
    print(f"markdown current question: {current_question}")
    complete = False
    for attempt in range(5):

        encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
        encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
        pyautogui_image = pyautogui.screenshot(region=(10, 40, full_page_width, 780))
        buffer = io.BytesIO()
        pyautogui_image.save(buffer, format="PNG")
        pyautogui_bytes = buffer.getvalue()
        pyautogui_encoded_bytes = base64.b64encode(pyautogui_bytes).decode("utf-8")
        data = {"image_input": pyautogui_encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
        response = requests.post("http://127.0.0.1:8000/image_process", json=data)
        state["total_omniparser_calls"] += 1
        print(f"total omniparser calls: {state['total_omniparser_calls']}")
        response = response.json()
        pyautogui_encoded_bytes = response["encoded_bytes"]
        pyautogui_boxes_details = response["boxes_details"]
        pyautogui_encoded_bytes = boxes_only_process(encoded_bytes=pyautogui_encoded_bytes, boxes_details=pyautogui_boxes_details)

        body_text = page.locator("body").inner_text() or ""
        page_elements = []

        text_elements = ""
        icon_elements = ""
        for i in range(len(boxes_details)):
            current_box = boxes_details[i]
            icon = current_box["icon"]
            box_type = current_box["type"]
            bbox = current_box["bbox"]
            coordinates = [round(bbox[0], 2), round(bbox[1], 2), round(bbox[2], 2), round(bbox[3], 2)]
            content = current_box["content"]
            if box_type == "text":
                text_elements += f"{icon},{coordinates[0]},{coordinates[1]},{coordinates[2]},{coordinates[3]},{content}\n"
            else:
                icon_elements += f"{icon},{coordinates[0]},{coordinates[1]},{coordinates[2]},{coordinates[3]},{content}\n"
        print(f"markdown current question: {current_question}")
        prompt = f"""

You are an AI Applicant Helper handling ONLY the current job application question.



Use the visible page, body text, USER PROFILE, and common sense to determine the correct action.

Current Question: {current_question}

PAGE ELEMENTS FORMAT
[icon, coordinates, content]

Text elements: {text_elements}

Icon elements: {icon_elements}

Body Text: {body_text}

ACTIONS

1. arrow
Use for keyboard-selectable options/dropdowns.
- Find ALL available options from the image/page/body text.
- Identify the currently highlighted option.
- Choose the option that best matches the USER PROFILE.
- current_option = index of highlighted option.
- option_choice = index of desired option.

Format:
["arrow", current_option, option_choice]


2. fill
Use when a text field only needs text entered.

Format:
["fill", icon, text]


3. search
Use when typing text causes suggestions/options to appear.
Return all relevant text values that should be searched/entered.

Format:
["search", icon, current_question, list_of_text]


4. click
Use for a one-off click needed to complete ONLY the current question, such as selecting an option, continuing, or confirming.

Format:
["click", icon]


OUTPUT

Return ONE action using this structure:

{{
    "action": "arrow" | "fill" | "search" | "click",
    "icon": int | None,
    "text": str | None,
    "list_text": list[str] | None,
    "current_question": str | None,
    "current_option": int | None,
    "option_choice": int | None
}}

Examples:

Arrow:
{{
    "action": "arrow",
    "icon": None,
    "text": None,
    "list_text": None,
    "current_question": None,
    "current_option": 0,
    "option_choice": 4
}}

Fill:
{{
    "action": "fill",
    "icon": 10,
    "text": "Charlotte",
    "list_text": None,
    "current_question": None,
    "current_option": None,
    "option_choice": None
}}

Search:
{{
    "action": "search",
    "icon": 7,
    "text": None,
    "list_text": ["Python", "Playwright", "Java"],
    "current_question": {current_question},
    "current_option": None,
    "option_choice": None
}}

Click:
{{
    "action": "click",
    "icon": 3,
    "text": None,
    "list_text": None,
    "current_question": None,
    "current_option": None,
    "option_choice": None
}}


USER PROFILE
User Profile: {state["user_profile"]}
"""
        if not complete:
            response = markdown_process_llm2.invoke([
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{pyautogui_encoded_bytes}"}},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                    ]
                }
            ])
            details = response["raw"]
            state["total_ai_calls"] += 1
            print(f"total ai calls: {state['total_ai_calls']}")
            new_tokens, model_name = details_process(details=details)
            state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
            answers = response["parsed"]
            print(f"markdown answers: {answers}")
            action = answers.get("action")
            icon = answers.get("icon")
            text = answers.get("text")
            list_text = answers.get("list_text")
            new_current_question = answers.get("current_question")
            current_option = answers.get("current_option")
            option_choice = answers.get("option_choice")
            if new_current_question:
                current_question = new_current_question
            if action == "arrow":
                current_answer = [action, current_option, option_choice]
            elif action == "fill":
                current_answer = [action, icon, text]
            elif action == "search":
                current_answer = [action, icon, current_question, list_text]
            else:
                current_answer = [action, icon]
            state = markdown_action(current_answer=current_answer, boxes_details=boxes_details, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
            state, complete, action = review_markdown_process(current_question=current_question, ai_answers=ai_answers, state=state)
        if complete:
            if action == "white_pixel":
                return state
            state, fully_complete = complete_markdown_process(current_question=current_question, ai_answers=ai_answers, state=state)
            if fully_complete:
                return state
    return state

def dropdown_process(current_answer: list, previous_action: str, old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, page_x: int, page_y: int, first_text: str, desired_text: str, desired_option: str, total_options: int, image1: bool, image2: bool, state: ApplicationState):
    print("we are at dropdown process")
    print(f"current answer: {current_answer}")
    complete, state = shortcut_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
    if complete:
        return state
    page = state["current_page"]["page"]
    context = state.get("context")
    page_count = len(context.pages)
    arrow_temp_status = True
    arrow_permanent_status = False
    needs_scroll = False
    previous_answers = []
    for i in range(6):
        if image1 == False:
            full_page_width = page.evaluate("""() => { return Math.max( document.body.scrollWidth, document.documentElement.scrollWidth, document.body.offsetWidth, document.documentElement.offsetWidth, document.body.clientWidth, document.documentElement.clientWidth ); }""")
            pyautogui_image = pyautogui.screenshot(region=(10, 40, full_page_width, 910))
            buffer = io.BytesIO()
            pyautogui_image.save(buffer, format="PNG")
            pyautogui_bytes = buffer.getvalue()
            pyautogui_encoded_bytes = base64.b64encode(pyautogui_bytes).decode("utf-8")
            data = {"image_input": pyautogui_encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
            response = requests.post("http://127.0.0.1:8000/image_process", json=data)
            state["total_omniparser_calls"] += 1
            print(f"total omniparser calls: {state['total_omniparser_calls']}")
            data = response.json()
            pyautogui_encoded_bytes = data["encoded_bytes"]
            pyautogui_boxes_details = data["boxes_details"]
            pyautogui_encoded_bytes = boxes_only_process(encoded_bytes=pyautogui_encoded_bytes, boxes_details=pyautogui_boxes_details)
        body_text = page.locator("body").inner_text() or ""
        encoded_bytes, full_page_width1, full_page_height1 = screenshot_process(state=state)
        if full_page_height1 == old_page_height:
            print("used pixel image cropping in dropdown")
            encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(encoded_bytes1=old_encoded_bytes, encoded_bytes2=encoded_bytes)
        else:
            print("used cropped image process in dropdown")
            do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
            encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(encoded_bytes1=old_encoded_bytes, boxes_details1=old_boxes_details, encoded_bytes2=encoded_bytes, boxes_details2=boxes_details, cut_off_height=cut_off_height, full_page_width=full_page_width1, old_page_height=old_page_height, state=state)
        
        if min_cut_off_height is None or max_cut_off_height is None:
            print("min cut off height is None")
            min_cut_off_height = 0
            max_cut_off_height = 0

        encoded_bytes, boxes_details, full_page_width2, full_page_height2 = omniparser_process(encoded_bytes=encoded_bytes, state=state)
        decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
        buffer1 = io.BytesIO(decoded_bytes)
        image1 = Image.open(buffer1)
        # image1.show()
        page_elements = []
        for i in range(len(boxes_details)):
            current_box = boxes_details[i]
            icon = current_box["icon"]
            box_type = current_box["type"]
            bbox = current_box["bbox"]
            coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
            content = current_box["content"]
            page_elements.append([icon, box_type, coordinates, content])
        print(f"desired answer: {desired_text}")
        if arrow_permanent_status:
            print("going down where arrow does work")
            prompt = f"""
    You're an AI Applicant Helper in the Dropdown Process.

    You will only be looking at the current question.
    You will have to determine what type of action we will use and then answer the extra details that come with that action.
    You will also have your previous answers to the dropdown question to help you understand the context.

    You will Follow the Dropdown Process to answer the current question.

    Current Question: {current_answer}
    Answer the question with the logic and common sense.

    Look at the Previous Answers to help not make the same mistakes.
    previous answers: {previous_answers}

    Body Text: {body_text}

    Page Elements Format:
    [icon, type, coordinates, content]

    Page Elements: {page_elements}

    Dropdown choices
    1. complete - this is when the current question is answered correctly.
    2. click - use this when you need to click something
    3. arrow - use this when you need to choose a dropdown option that is not visible
    4. fill - use this when you just need to fill text in and not search.
    5. search - use this when you need to search and find an answer.

    Dropdown Process:
    1. First find the current question in the photo.
    2. If the current question's answer is the desired answer based on the User Profile, stop and follow this subprocess.

    - If there are other questions on the screen or there is no exit icon stop and return something like this.
    - Ex: {{action: “white_pixel”, icon: -1, complete: True}}
    - If there is some type of exit icon that is needed to click to leave the current question then return something like this.
    - Ex: {{action: “click”, icon: 8, complete: True}}

    2. If there are options on the screen follow this subprocess.
    - If the desired option is on the screen then click it. Return something like this.
    - Ex: {{action: click, icon: 12, reason: whatever your reason is (your reason helps future answers)}}
    - If the desired option is not seen then follow this return process. 
    - Find the current option in the photo and the desired_option, the total amount of options, first option text that appears in the photo, desired text. Return something like this.
    - Ex: {{action: arrow, current_option: 8, desired_option: 4, total_options: 80, reason: whatever your reason is (your reason helps future answers)}}
    - If there is text that needs to be inputted for the current question, find the icon that needs to be clicked and look at the User Profile to answer the Current Question.
    - return something like this (just because there is a place to input text for the current question doesn't mean we need to input text, think logically to determine if we do or don't need to).
    - You also need to determine if this requires a basic fill in or is this something we need to search for.
    - If this is just a basic fill in text box then return something like this.
    - Ex: {{action: fill, icon: 6, action_text: no, reason: whatever your reason is (your reason helps future answers)}}
    - If this is a text box where we need to search for the answer then return something like this.
    - Ex: {{action: search, icon: 8, list_text: [skill 1, skill 2], reason: whatever your reason is (your reason helps future answers)}}
    - Ex: {{action: search, icon: 12, list_text: [skill 4], reason: whatever your reason is (your reason helps future answers)}}

    3. If there is no options present follow this route
    - Find the icon that is going to reopen the current question that will allow us to continue the drop down process.
    - Ex: {{action: click, icon: 20}}

    USER PROFILE
    User Profile: {state["user_profile"]}
    """
        elif arrow_temp_status and not arrow_permanent_status:
            print("going down arrow temp status and not arrow permanent status")
            print(f"previous action: {previous_action}")
            prompt = f"""
    You're an AI Applicant Helper in the Dropdown Process.

    You will only be looking at the current question.
    You will have to determine what type of action we will use and then answer the extra details that come with that action.
    You will also have your previous answers to the dropdown question to help you understand the context.

    You will Follow the Dropdown Process to answer the current question.

    Current Question: {current_answer}
    Answer the question with the logic and common sense.

    Previous Action: {previous_action}

    Look at the Previous Answers to help not make the same mistakes.
    previous answers: {previous_answers}

    Body Text: {body_text}

    Page Elements Format:
    [icon, type, coordinates, content]

    Page Elements: {page_elements}

    Dropdown choices
    1. complete - this is when the current question is answered correctly.
    2. click - use this when you need to click something
    3. arrow - use this when you need to choose a dropdown option that is not visible
    4. fill - use this when you just need to fill text in and not search.
    5. search - use this when you need to search and find an answer.

    If the Previous action is arrow you need to determine if the arrow status worked by if you do not see the first option in {first_text} in the current question/dropdown option that means the arrow process worked and arrow_status: True, if you do see the first option that means arrow_status: False.

    Dropdown Process:
    1. First find the current question in the photo.
    2. If the current question's answer is the desired answer based on the User Profile, stop and follow this subprocess.    - If there are other questions on the screen or there is no exit icon stop and return something like this.
    - Ex: {{action: “white_pixel”, icon: -1, complete: True, reason: whatever your reason}}
    - If there is some type of exit icon that is needed to click to leave the current question then return something like this.
    - Ex: {{action: “click”, icon: 8, complete: True, reason: whatever your reason}}

    2. If the previous action was arrow follow this subprocess.
    - If we do not see the first option in {first_text} in the current question that means the arrow process worked.
    - If the first text is not shown then follow this subprocess:
        - If there are no options/dropdown options then we need to find the icon that reopens the current question and return something like this.
        - Ex: {{action: click, icon: 28, arrow_status: True, reason We did not choose the first option in {first_text} and there are no options on the screen. (your reason helps future answers)}}
        - Ex: {{action: arrow, current_option: 80, desired_option: 100, total_options: 105, desired_text: option 4, arrow_status: True, reason We did not choose the first option in {first_text} and there are options on the screen. (your reason helps future answers)}}
    - If the first text is shown then follow this subprocess:
        - If there are no options on the screen or we chose the first option in {first_text}. Find the icon to click that reopens the current question and return something like this.
        - Choose this option if we clicked {first_text} or there are no options on the screen.
        - If there are options still shown on the screen and you see the first option: {first_text} in the image that means we need to use the scroll process.
        - Ex: {{action: "click", icon: 28, arrow_status: False, reason: : Looking at the current question, we chose the first text and the icon is closed that needs to reopened.(your reason helps future answers)}}
        - If there are options still shown on the screen and you see the first option: {first_text} in the image that means we need to use the scroll process.
        - Scroll process needs you to find the current_option (usually the option that is highlighted in the image if not just choose the first option that is shown in the image for the current question), desired_option, total_options, and desired_text, if move down is True that means we are moving downwards to find our option, if move down is False we are moving up to Find our option, return something like this.
        - Ex: {{action: scroll, current_option: 2, desired_option: 8, total_options: 20, current_text: option 2, desired_text: option 8, arrow_status: False, move_down: True, reason: The question is not answered and there is no options for the current question on the screen and the correct option is downwards. (your reason helps future answers)}}
        - Your reasoning for choosing scroll should only be if the first text is shown or there is no options listed with no answer. That means if there is an answer to the question do not choose scroll.

    3. You need to look at the current question, image, body text, and page elements, and the USER PROFILE to correctly answer the question.
    - If the desired option is on the screen then click it and return something like this.
    - Ex: {{action: click, icon: 12, reason: whatever your reason is (your reason helps future answers)}}
    - If you cannot find the icon for desired option then find the current option which is usually highlighted in the image, if not just go with the first option shown, find the desired option, first_text (first option text), and the desired text to answer the question.
    - {{action: arrow, current_option: 0, desired_option: 4, reason: whatever your reason is (your reason helps future answers)}}
    - If there is text that needs to be inputted to answer the current question (just because there is a text input spot doesn't automatically mean that text needs to be inputted, think logically to determine if text needs to be inputted to answer the question), find the icon that needs to be clicked and look at the User Profile to answer the Current Question.
    - If this is just a basic fill in text box then return something like this.
    - Ex: {{action: fill, icon: 6, action_text: no, reason: whatever your reason is (your reason helps future answers)}}
    - If this is a text box where we need to search for the answer then return something like this.
    - Ex: {{action: search, icon: 8, list_text: [skill 1, skill 2], reason: whatever your reason is (your reason helps future answers)}}
    - Ex: {{action: search, icon: 12, list_text: [skill 4], reason: whatever your reason is (your reason helps future answers)}}

    3. If there is no options present follow this route
    - If there is no options/input text that is for the current question that means we need to click the icon of the current question to reopen the question.
    - Find the icon by looking at the page elements and the image to reopen the question.
    - Ex: {{action: click, icon: 28}}

    USER PROFILE
    User Profile: {state["user_profile"]}
    """
        else:
            print("going down the process where arrow doesn't work and we must use scroll")
            prompt = f"""
    You're an AI Applicant Helper in the Dropdown Process.

    You will only be looking at the current question.
    You will have to determine what type of action we will use and then answer the extra details that come with that action.
    You will also have your previous answers to the dropdown question to help you understand the context.

    You will Follow the Dropdown Process to answer the current question.

    Current Question: {current_answer}
    Answer the question with the logic and common sense.

    Look at the Previous Answers to help not make the same mistakes.
    previous answers: {previous_answers}
    
    Body Text: {body_text}

    Page Elements Format:
    [icon, type, coordinates, content]

    Page Elements: {page_elements}

    Dropdown choices
    1. complete - this is when the current question is answered correctly.
    2. click - use this when you need to click something
    3. scroll - use this when you need to choose a dropdown option that is not visible
    4. fill - use this when you just need to fill text in and not search.
    5. search - use this when you need to search and find an answer.

    Dropdown Process:
    1. First find the current question in the photo.
    2. If the current question's answer is the desired answer based on the User Profile, stop and follow this subprocess.    - If there are other questions on the screen or there is no exit icon stop and return something like this.
    - If there are other questions on the screen or there is no exit icon stop and return something like this.
    - Ex: {{action: “white_pixel”, icon: -1, complete: True}}
    - If there is some type of exit icon that is needed to click to leave the current question then return something like this.
    - Ex: {{action: “click”, icon: 8, complete: True}}

    2. You need to look at the current question, image, body text, and page elements, and the USER PROFILE to correctly answer the question.
    - If the desired option is on the screen then click it and return something like this.
    - Ex: {{action: click, icon: 12, reopen: False, complete: False, reason: whatever your reason is (your reason helps future answers)}}
    - If you need to click to reopen the question do this.
    - Ex: {{action: click, icon: 12, reopen: True, complete: False, reason: whatever your reason is (your reason helps future answers)}}
    - Scroll process needs you to find the current_option (usually the option that is highlighted in the image if not just choose the first option that is shown in the image for the current question), desired_option, total_options, and desired_text, if move down is True that means we are moving downwards to find our option, if move down is False we are moving up to Find our option, return something like this.
    - Ex: {{action: scroll, current_option: 10, desired_option: 5, total_options: 20, current_text: option 2, desired_text: option 8, move_down: False, complete: False, reason: we need to move upward to find our desired option. (your reason helps future answers).}}
    - If there is text that needs to be inputted to answer the current question (just because there is a text input spot doesn't automatically mean that text needs to be inputted, think logically to determine if text needs to be inputted to answer the question), find the icon that needs to be clicked and look at the User Profile to answer the Current Question.
    - If this is just a basic fill in text box then return something like this.
    - Ex: {{action: fill, icon: 6, action_text: no, complete: False, reason: whatever your reason is (your reason helps future answers)}}
    - If this is a text box where we need to search for the answer then return something like this.
    - The list_text for search must be one word per item in the list that gives us the best chance to find the desired answer.
    - Ex: {{action: search, icon: 8, list_text: [skill1, skill2], complete: False, reason: whatever your reason is (your reason helps future answers)}}
    - Ex: {{action: search, icon: 12, list_text: [absolutely], complete: False, reason: whatever your reason is (your reason helps future answers)}}

    3. If there is no options present follow this route
    - If there is text that needs to be inputted for the current question, find the icon that needs to be clicked and look at the User Profile to answer the Current Question and return something like this.
    - Ex: {{action: fill, icon: 6, action_text: yes, complete: False, reason: whatever your reason is (your reason helps future answers)}}
    
    USER PROFILE
    User Profile: {state["user_profile"]}
    """
        
        if not image1:
            response = dropdown_process_llm2.invoke([
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{pyautogui_encoded_bytes}"}}
                    ]
                }
            ])

        else:
            response = dropdown_process_llm2.invoke([
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
                    ]
                }
            ])
        state["total_ai_calls"] += 1
        print(f"total ai calls: {state['total_ai_calls']}")
        details = response["raw"]
        new_tokens, model_name = details_process(details=details)
        state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
        answer = response["parsed"]
        previous_answers.append(answer)
        print(f"dropdown answer: {answer}")
        action = answer.get("action")
        icon = answer.get("icon")
        reopen = answer.get("reopen")
        complete = answer.get("complete")
        arrow_status = answer.get("arrow_status")
        current_option = answer.get("current_option")
        desired_option = answer.get("desired_option")
        total_options = answer.get("total_options")
        current_text = answer.get("current_text")
        desired_text = answer.get("desired_text")

        action_text = answer.get("action_text")
        list_text = answer.get("list_text")
        move_down = answer.get("move_down")
        if arrow_temp_status == True and previous_action == "arrow":
            print("seeing if setting arrow status permanently works")
            print(f"arrow status: {arrow_status}")
            if arrow_status == True:
                arrow_permanent_status = True
                arrow_temp_status = False
            elif arrow_status == False or action == "scroll":
                arrow_permanent_status = False
                arrow_temp_status = False
        previous_action = action
        if complete == True:
            if action == "click":
                if icon is not None and icon < len(boxes_details) and icon >= 0:
                    current_answer = [action, icon]
                    current_box = boxes_details[icon]
                    desired_bbox = cropped_coordinates_process(full_page_height1=full_page_height1, full_page_height2=full_page_height2, min_cut_off_height=min_cut_off_height, desired_bbox=current_box["bbox"])
                    current_box["bbox"] = desired_bbox
                    state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width1, full_page_height=full_page_height1, page_count=page_count, state=state)
            else:
                state = execute_action(current_answer=["white_pixel", -1], current_box=-1, full_page_width=full_page_width1, full_page_height=full_page_height1, page_count=page_count, state=state)
            return state
        elif action == "click":
            new_answer = ["click", icon]
            if icon is not None and icon < len(boxes_details) and icon >= 0:
                current_box = boxes_details[icon]
                desired_bbox = cropped_coordinates_process(full_page_height1=full_page_height1, full_page_height2=full_page_height2, min_cut_off_height=min_cut_off_height, desired_bbox=current_box["bbox"])
                current_box["bbox"] = desired_bbox
                state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width1, full_page_height=full_page_height1, page_count=page_count, process=True, state=state)
                if reopen == True:
                    for i in range(500):
                        page.keyboard.press("ArrowRight")
                    for i in range(500):
                        page.keyboard.press("Backspace")
                    page.keyboard.press("ArrowDown")
        elif action == "arrow":
            new_answer = [action, current_option, desired_option]
            state = execute_action(current_answer=new_answer, current_box=-1, full_page_width=full_page_width1, full_page_height=full_page_height1, page_count=page_count, state=state)
        elif action == "fill":
            if icon is not None and icon < len(boxes_details) and icon >= 0:
                new_answer = [action, icon, action_text]
                current_box = boxes_details[icon]
                desired_bbox = cropped_coordinates_process(full_page_height1=full_page_height1, full_page_height2=full_page_height2, min_cut_off_height=min_cut_off_height, desired_bbox=current_box["bbox"])
                current_box["bbox"] = desired_bbox
                state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width1, full_page_height=full_page_height1, page_count=page_count, process=True, state=state)
        elif action == "search":
            if icon is not None and icon < len(boxes_details) and icon >= 0:
                new_answer = ["delete", icon]
                current_box = boxes_details[icon]
                desired_bbox = cropped_coordinates_process(full_page_height1=full_page_height1, full_page_height2=full_page_height2, min_cut_off_height=min_cut_off_height, desired_bbox=current_box["bbox"])
                current_box["bbox"] = desired_bbox
                state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width1, full_page_height=full_page_height1, page_count=page_count, process=True, state=state)
            state = search_process(current_answer=current_answer, list_text=list_text, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, old_x=page_x, old_y=page_y, old_cropped_boxes_details=boxes_details, process=True, state=state)
        elif action == "scroll":
            state = scroll_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_x=page_x, old_y=page_y, old_page_width=full_page_width1, old_page_height=old_page_height, cut_off_height=cut_off_height, desired_option=desired_option, total_options=total_options, first_text=current_text, desired_text=desired_text, move_down=move_down, state=state)
    return state

def review_markdown_process(current_question: str, ai_answers: list[list], state: ApplicationState):
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    encoded_bytes2, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    encoded_bytes2 = boxes_only_process(encoded_bytes=encoded_bytes2, boxes_details=boxes_details)
    page_elements = []
    text_elements = ""
    icon_elements = ""
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 2), round(bbox[1], 2), round(bbox[2], 2), round(bbox[3], 2)]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, content])
        if box_type == "text":
            text_elements += f"{icon},{coordinates[0]},{coordinates[1]},{coordinates[2]},{coordinates[3]},{content}\n"
        else:
            icon_elements += f"{icon},{coordinates[0]},{coordinates[1]},{coordinates[2]},{coordinates[3]},{content}\n"
    print(f"review markdown current question: {current_question}")
    prompt = f"""

You are an AI Applicant Helper in the Review Markdown Process.

Current Question: {current_question}

PAGE ELEMENTS FORMAT
[icon, coordinates, content]

text elements: {text_elements}

icon elements: {icon_elements}

All Answers: {ai_answers}

Decision Process

IMPORTANT
- Only look at the current question in your reasoning

1. First only look at the current question
2. If the question is answered correctly use the Escape Question Process
3. If the question is incorrect or not answered use the Finish Question Process

Finish Question Process
1. First determine if the question is finished and answered correctly. If it is return this.
- Ex: {{action: white_pixel, icon: -1, complete: True}}
2. First determine if the options for the current question is open or not
3. If you see no options that means we need to reopen the box again.
   - Your responsibility is to find the icon that reopens the question
   - Example output: {{action: "click", icon: 8, complete: False}}


3. If you see options for the question, you will just mark the question as complete and make the action and icon None
   - Example: {{action: None, icon: None, complete: False}}

Escape Question Process
1. The first Step is to find all the questions in the image and list them
    - If we only see our current question then we will use the "exit" action
        - {{"action": "exit", "icon": whatever the exit icon is, complete: True}}
    - If we see all the questions in the image, then we will use the "white_pixel" action
        - {{"action": "white_pixel", "icon": -1, complete: True}}

Output Format"
action: str | None
icon: int | None
complete: bool

Example 1:
{{
action: "click",
icon: 12,
complete: False
reason:
I chose to click the current question again because the current question was not finished.
I chose to click the current question again because the answer was incorrect.
}}

Example 2:
{{
action: None,
icon: None,
complete: False
reason:
I chose to have no action because the option for the question is still open with no further action needing to be done.
}}


Example 3:
{{
action: "white_pixel",
icon: -1,
complete: True
reason:
I chose the white pixel because the question is answered correctly. We also see other questions in the image. Look at all answers to determine if other questions are in the image.
}}

Example 4:
{{
action: "exit",
icon: 9,
complete: True
reason:
I chose the exit action because the question is answered correctly but no other question is in the image, look at all answers for guidance.
}}


USER PROFILE
User Profile: {state["user_profile"]}

"""
    response = review_markdown_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes2}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answers = response["parsed"]
    print(f"review markdown answers: {answers}")
    action = answers.get("action")
    icon = answers.get("icon")
    complete = answers.get("complete")
    if not action or not icon:
        return state, complete, action
    context = state.get("context")
    page_count = len(context.pages)
    current_answer = [action, icon]
    if icon >= 0:
        current_box = boxes_details[icon]
    else:
        current_box = -1
    state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    return state, complete, action



def complete_markdown_process(current_question: str, ai_answers: list[list], state: ApplicationState):
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    encoded_bytes2, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    encoded_bytes2 = boxes_only_process(encoded_bytes=encoded_bytes2, boxes_details=boxes_details)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, content])
    prompt = f"""
Your an AI Applicant helper in the complete markdown process.

Your Task is to look at the instrucitons, images, all answers, and current question to help you through the complete markdown process.

You will only be looking at the current question and no other question.

current_question: {current_question}

All Answers: {ai_answers}

Instructions
1. First determine if we see options for the current question or if we only see our question in the images and not any other questions, look at the image and All Answers to determine that.
2. If we only see our question in the images, use the escape question process
3. If we see options for the current question that is not natural, which means options are overlapping other questions, and we need to get rid of them, use the escape question process
4. IF we see no other options for our question and see other questions in the image that means our question is complete and we don't need to use the escape question process.

Escape Question Process
1. Look at All Answers and determine if we only see our question on the images or do we see all questions.
2. If we only see our question on the images.
    - We need to find the exit icon to leave the question with the "exit" action.
    - Look for an icon that will allow us to leave the question.
    - Example output: {{action: "white_pixel", icon: -1, complete: True}}
3. If we see more questions besides for our own.
    - We use the "white_pixel" action to leave
    - the icon we will return for "white_pixel" will always be -1.
    - Example output: {{action: "exit", icon: 4, complete: True}}

ACTIONS
1. white_pixel - this will call a background pixel to leave the question, always call -1 for icon in white_pixel.
2. exit - this will click an icon on the page to leave the current question
For exit you need to be able to find the icon that will leave the current question so look at the images and NEW BOX to answer.

current_question: {current_question}

PAGE ELEMENTS FORMAT
[icon, type, coordinates, content]

Page Elements: {page_elements}

ITEMS FORMAT
[action, icon]
[str, int]

Example 1:
{{
action: "white_pixel"
icon: -1
complete: False
}}
Example 2:
{{
action: "exit"
icon: 8
complete: False
}}
Example 3:
{{
action: None
icon: None
complete: True
}}
"""
    response = complete_markdown_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes2}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"complete search answer: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    complete = answer.get("complete")
    if action:
        if icon and icon >= 0:
            current_box = boxes_details[icon]
        else:
            current_box = -1
        context = state.get("context")
        page_count = len(context.pages)
        current_answer = [action, icon]


        state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    return state, complete

def markdown_action(current_answer: list, boxes_details: list[dict], full_page_width: int, full_page_height: int, page_count: int, state: ApplicationState):
    print(f"current markdown answer: {current_answer}")
    action = current_answer[0]
    if action == "arrow":
        state = execute_action(current_answer=current_answer, current_box=-1, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
        return state
    icon = current_answer[1]
    current_box = boxes_details[icon]
    state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    return state

def check_arrow_option(old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, cut_off_height: int, desired_text: str, state: ApplicationState):
    page = state["current_page"]["page"]

    comparison_bytes, full_page_width, full_page_height = screenshot_process(state=state)

    full_page_height = page.evaluate("""() => { return Math.max(
        document.body.scrollHeight,
        document.documentElement.scrollHeight,
        document.body.offsetHeight,
        document.documentElement.offsetHeight,
        document.body.clientHeight,
        document.documentElement.clientHeight
    ); }""")

    if old_page_height == full_page_height:
        encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(encoded_bytes1=old_encoded_bytes, encoded_bytes2=comparison_bytes)

    else:
        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)

        encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(encoded_bytes1=old_encoded_bytes, boxes_details1=old_boxes_details, encoded_bytes2=comparison_bytes, boxes_details2=boxes_details, cut_off_height=cut_off_height, old_page_height=old_page_height, full_page_width=full_page_width, state=state)

    encoded_bytes, boxes_details, do_not_use, do_not_use2 = omniparser_process(encoded_bytes=encoded_bytes, state=state)

    desired_text = normalize_text(desired_text)

    for current_box in boxes_details:
        content = normalize_text(current_box.get("content", ""))

        print(f"Current box content: {content}")

        if not content:
            continue

        if content == desired_text:
            print(f"Found desired text: {content}")
            return True, state

    print(f"Desired text not found: {desired_text}")
    return False, state

def quick_search_options(current_answer: list, list_text: list[str], state: ApplicationState):
    prompt = f"""
You’re an AI Applicant Helper in the get more searches function.

Your job is to look at the current question, look at the list of failed searches and then User Profile to give a list of searches to try.

All the list of text must be one word.

Good example: [Carolina, Skills, hello]

Bad example: [North Carolina, a lot of skills, hello that is great]

The more_searches must be one word searches that have not already been tried and that are done based on the User Profile.

Current Question: {current_answer}

Failed Searches: {list_text}

The logic you need to follow:
    - If there is 1 or less failed searches then 2 backup searches.
    - If there is 2 or more failed searches then only give one replacement per search

Example Response 1:

{{

more_searches: [skill4, skill8, skill10]

The failed searches had 3 searches so I gave 3 replacements
These are all one word searches that have not been done in the failed searches.

}}

Example Response 2:
{{
more_searches: [texas, georgia]

We had one failed search so I gave 2 replacements.
}}

USER PROFILE
User Profile: {state["user_profile"]}

"""
    response = quick_search_options_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt}
            ]
        }
    ])
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"quick search options answer: {answer}")
    search_options = answer.get("search_options")
    return search_options, state


def search_process(current_answer: list[str], list_text: list[str], old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, old_x: int, old_y: int, cut_off_height: int, old_cropped_boxes_details: list[dict], state: ApplicationState, process=False):
    page = state["current_page"]["page"]
    print(f"page: {page}")
    print(f"current answer: {current_answer}")

    context = state.get("context")

    if len(list_text) == 0:
        if not process:
            state = exit_process(current_answer=current_answer, state=state)
        return state

    most_recent_search = list_text[0]
    previous_search = True
    previous_answers = []
    previous_action = None

    arrow_permanent_status = False
    arrow_checked = False

    need_to_leave = False

    for i in range(500):
        page.keyboard.press("ArrowRight")
    for i in range(500):
        page.keyboard.press("Backspace")

    page.keyboard.type(list_text[0])

    before_text = page.locator("body").inner_text() or ""

    page.keyboard.press("Enter")

    options_shown, caused_error, backup_searches, state = check_used_enter(
        current_answer=current_answer,
        list_text=list_text,
        before_text=before_text,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    if caused_error:
        used_enter = False
    elif options_shown or not caused_error:
        used_enter = True

    print(f"Options shown: {options_shown}")
    print(f"Caused error: {caused_error}")
    print(f"Used enter: {used_enter}")

    most_recent_search = list_text[0]
    typing_text = list_text[1:]

    print(f"Final list_text: {list_text}")
    print(f"Most recent search: {most_recent_search}")
    print(f"Remaining typing text: {typing_text}")
    print(f"Used enter: {used_enter}")

    for i in range(500):
        page.keyboard.press("ArrowRight")
    for i in range(500):
        page.keyboard.press("Backspace")

    page.keyboard.type(list_text[0])

    if used_enter:
        page.keyboard.press("Enter")
        time.sleep(4)
    page.keyboard.press("ArrowDown")

    max_iterations = (len(list_text) * 2) - 1

    # If there is only one search, the first iteration
    # will also be the final iteration.
    need_to_leave = len(typing_text) == 0

    for iteration in range(max_iterations):

        print(f"Search iteration: {iteration + 1}/{max_iterations}")
        print(f"Desired text: {most_recent_search}")
        print(f"Previous search: {previous_search}")
        print(f"Used enter: {used_enter}")
        print(f"Arrow permanent status: {arrow_permanent_status}")
        print(f"Remaining typing text: {typing_text}")
        print(f"Need to leave: {need_to_leave}")

        print(f"page2: {page}")
        body_text = page.locator("body").inner_text() or ""

        encoded_bytes, full_page_width1, full_page_height1 = screenshot_process(state=state)
        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)

        if previous_search == True:
            if full_page_height == old_page_height:
                encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
                    encoded_bytes1=old_encoded_bytes,
                    encoded_bytes2=encoded_bytes
                )
            else:
                encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(
                    encoded_bytes1=old_encoded_bytes,
                    boxes_details1=old_boxes_details,
                    encoded_bytes2=encoded_bytes,
                    boxes_details2=boxes_details,
                    cut_off_height=cut_off_height,
                    full_page_width=full_page_width,
                    old_page_height=old_page_height,
                    state=state
                )

            encoded_bytes, boxes_details, do_not_use, do_not_use2 = omniparser_process(
                encoded_bytes=encoded_bytes,
                state=state
            )
        else:
            encoded_bytes = do_not_use_bytes

        if min_cut_off_height is None or max_cut_off_height is None:
            min_cut_off_height = 0
            max_cut_off_height = 0

        decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
        image1 = Image.open(io.BytesIO(decoded_bytes))

        full_page_width2, full_page_height2 = image1.size

        page_elements = []

        for current_box in boxes_details:
            icon = current_box["icon"]
            box_type = current_box["type"]
            bbox = current_box["bbox"]
            coordinates = [round(value, 4) for value in bbox]
            content = current_box["content"]

            page_elements.append([icon, box_type, coordinates, content])

        print(f"page elements: {page_elements}")

        if not arrow_checked or arrow_permanent_status:
            print("Using arrow prompt")

            prompt = f"""
You're an AI Applicant Helper in the Search Process.

Your job is to answer the current question by searching for and selecting multiple items.

Current Question: {current_answer}

Desired Text: {most_recent_search}

Previous Search: {previous_search}

Body Text: {body_text}

Page Elements Format:
[icon, type, coordinates, content]

Page Elements: {page_elements}

Action type:
Click - this is used when we need to click a page element
arrow - this is used when we need to use the arrows to to find a option/dropdown option that is not visible.

SEARCH PROCESS:
1. Only focus on the current question.
2. Use the screenshot, Body Text, Page Elements, and Previous Search to come up with your answer.
3. We are currently trying to search for or click/arrow/scroll: {most_recent_search}.

If Previous search is False follow this subprocess:
1. We need to find the icon that will allow us to input the next text.
2. Find the current question and the icon that will allow us to input the next text and return something like this.
- {{action: click, icon: 12, typed_search: True, reason: We are clicking the icon that will allow us to enter the next text.}}

If Previous Search IS True follow this subprocess:
1. If there are no options/dropdown options available that means we need to find the icon to click that will allow us to enter our next text.
- Find the the search input for the current question and return something like this.
- Now click the desired text search and not any of the option/dropdown options.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because there was no dropdown options available."}}
2. If the desired option: {most_recent_search} is not an option/something super similar then we will still cllick the search input icon and return something like this.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because none of the options/dropdown options fit my desired option."}}

3. If there are options/dropdown available then follow this subprocess
- If the desired option: {most_recent_search} is visible then click it and return something like this.
- Only click the icon that is an option/dropdown option and not the text we searched for.
- {{"action": "click", "icon": 12, typed_search: False, "reason": "The desired option is visible, so we can click it directly."}}
- If the desired option: {most_recent_search} is not visible then follow this subproceess.
- Identify the current option, usually the highlighted option.
- If no option is highlighted, use the first visible option.
- Determine the current option position.
- Determine the desired option position.
- Return an arrow action like this.
- Look at the Body text to find the desired option for the current question.
{{"action": "arrow", "current_option": 2, "desired_option": 8, current_text: "alabama", desired_text: "brazil", typed_search: False, "reason": "The desired option is not visible and is further down."}}

"""

        else:
            print("Using scroll prompt")

            prompt = f"""
You're an AI Applicant Helper in the Search Process.

Your job is to answer the current question by searching for and selecting multiple items.

Current Question: {current_answer}

Current Desired Text: {most_recent_search}

Previous Search: {previous_search}

Body Text: {body_text}

Page Elements Format:
[icon, type, coordinates, content]

Page Elements: {page_elements}

Action type:
Click - this is used when we need to click a page element
scroll - this is used when we need to choose the option/dropdown option that is not visible.

SEARCH PROCESS:
1. Only focus on the current question.
2. Use the screenshot, Body Text, Page Elements, and Previous Search to come up with your answer.
3. We are currently trying to search for or click/arrow/scroll: {most_recent_search}.

If Previous search is False follow this subprocess:
1. We need to find the icon that will allow us to input the next text.
2. Find the current question and the icon that will allow us to input the next text and return something like this.
- {{action: click, icon: 12, typed_search: True, reason: We are clicking the icon that will allow us to enter the next text.}}

If Previous Search IS True follow this subprocess:
1. If there are no options/dropdown options available that means we need to find the icon to click that will allow us to enter our next text.
- Find the the search input for the current question and return something like this.
- Now click the desired text search and not any of the option/dropdown options.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because there was no dropdown options available."}}
2. If the desired option: {most_recent_search} is not an option/something super similar then we will still cllick the search input icon and return something like this.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because none of the options/dropdown options fit my desired option."}}

3. If there are options/dropdown available then follow this subprocess
- If the desired option: {most_recent_search} is visible then click it and return something like this.
- Only click the icon that is an option/dropdown option and not the text we searched for.
- {{"action": "click", "icon": 12, typed_search: False, "reason": "The desired option is visible, so we can click it directly."}}
- If the desired option: {most_recent_search} is not visible then follow this subproceess.

- If the desired option: {most_recent_search} is not visible, but it may exist further up or down in the dropdown, follow this subprocess:
- Identify the current option, usually the highlighted option.
- If no option is highlighted, use the first visible option.
- Determine the current option position.
- Determine the desired option position.
- Estimate the total number of dropdown options.
- Determine whether we need to scroll upward or downward.
- If move_down is True, we need to scroll downward.
- If move_down is False, we need to scroll upward.
- Return a scroll action like this:

{{"action": "scroll", "current_option": 2, "desired_option": 8, "total_options": 50, "current_text": "Option 2", "desired_text": "{most_recent_search}", "move_down": True, "used_search": False, "reason": "The desired option is not visible and is further down."}}

- If the desired option is above the current option, return something like this:

{{"action": "scroll", "current_option": 10, "desired_option": 4, "total_options": 50, "current_text": "Option 10", "desired_text": "{most_recent_search}", "move_down": False, "used_search": False, "reason": "The desired option is not visible and is above."}}

IMPORTANT:

- Always prioritize clicking the desired option if it is visible.
- Only use scroll when the desired option is not visible but may exist further up or down.
- If no dropdown options exist, click the search input.
- If none of the available options are relevant to the desired option and further scrolling is not warranted, click the search input.
- Never use arrow navigation.
- Never select an unrelated option.
- Return exactly one action.
"""

        response = search_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{encoded_bytes}"
                        }
                    },
                ]
            }
        ])

        state["total_ai_calls"] += 1
        print(f"total ai calls: {state['total_ai_calls']}")

        details = response["raw"]
        new_tokens, model_name = details_process(details=details)

        state = ai_token_tracker(
            new_tokens=new_tokens,
            model_name=model_name,
            state=state
        )

        answer = response["parsed"]
        previous_answers.append(answer)

        print(f"Search answer: {answer}")

        action = answer.get("action")
        icon = answer.get("icon")
        current_option = answer.get("current_option")
        desired_option = answer.get("desired_option")
        total_options = answer.get("total_options")
        current_text = answer.get("current_text")
        move_down = answer.get("move_down")
        typed_search = answer.get("typed_search")

        previous_action = action

        page_count = len(context.pages)

        if action == "click":
            print("do click")

            if icon is None:
                print("No icon provided for click.")

                if need_to_leave:
                    break

                continue

            current_box = boxes_details[icon]

            if previous_search == True:
                desired_bbox = cropped_coordinates_process(
                    full_page_height1=full_page_height1,
                    full_page_height2=full_page_height2,
                    min_cut_off_height=min_cut_off_height,
                    desired_bbox=current_box["bbox"]
                )

                current_box["bbox"] = desired_bbox

            if typed_search == False:
                new_answer = ["click", icon]
                print("did not type")

                state = execute_action(
                    current_answer=new_answer,
                    current_box=current_box,
                    full_page_height=full_page_height,
                    full_page_width=full_page_width,
                    page_count=page_count,
                    process=True,
                    state=state
                )

            elif typed_search == True:
                if len(typing_text) == 0:
                    print("won't fill due to nothing to fill inside of typing text")

                else:
                    print(f"did type this: {typing_text[0]}")

                    new_answer = ["delete_and_fill", icon, typing_text[0]]

                    state = execute_action(
                        current_answer=new_answer,
                        current_box=current_box,
                        full_page_height=full_page_height,
                        full_page_width=full_page_width,
                        page_count=page_count,
                        process=True,
                        state=state
                    )

                    most_recent_search = typing_text.pop(0)

                    if used_enter:
                        page.keyboard.press("Enter")
                        time.sleep(2)
                    page.keyboard.press("ArrowDown")

        elif action == "arrow":
            print("do arrow")

            if arrow_checked and not arrow_permanent_status:
                print("Arrow navigation is disabled.")

                if need_to_leave:
                    break

                continue

            new_answer = ["arrow", current_option, desired_option]

            state = execute_action(
                current_answer=new_answer,
                current_box=-1,
                full_page_width=full_page_width,
                full_page_height=full_page_height,
                page_count=page_count,
                state=state
            )

            if not arrow_checked:
                print("Checking arrow navigation for the first time")

                arrow_status, state = check_arrow_option(
                    old_encoded_bytes=old_encoded_bytes,
                    old_boxes_details=old_boxes_details,
                    old_page_height=old_page_height,
                    cut_off_height=cut_off_height,
                    desired_text=most_recent_search,
                    state=state
                )

                arrow_checked = True
                arrow_permanent_status = arrow_status

                print(f"Arrow navigation works: {arrow_permanent_status}")

        elif action == "scroll":
            print("do scroll")

            state = scroll_process(
                current_answer=current_answer,
                old_encoded_bytes=old_encoded_bytes,
                old_boxes_details=old_boxes_details,
                old_x=old_x,
                old_y=old_y,
                old_page_width=full_page_width,
                old_page_height=old_page_height,
                cut_off_height=cut_off_height,
                desired_option=desired_option,
                total_options=total_options,
                first_text=current_text,
                desired_text=most_recent_search,
                move_down=move_down,
                state=state
            )

        previous_search = typed_search

        # Exit after completing the iteration following
        # the entry of the final search text.
        if need_to_leave:
            print("Completed final search iteration.")
            break

        # All search texts have been entered.
        # Allow exactly one more iteration.
        if len(typing_text) == 0:
            need_to_leave = True
    if not process:
        state = exit_process(current_answer=current_answer, state=state)
    return state

def search_process(current_answer: list[str], list_text: list[str], old_encoded_bytes: str, old_boxes_details: list[dict], old_page_height: int, old_x: int, old_y: int, cut_off_height: int, old_cropped_boxes_details: list[dict], state: ApplicationState, process=False):
    page = state["current_page"]["page"]
    print(f"page: {page}")
    print(f"current answer: {current_answer}")

    context = state.get("context")

    if len(list_text) == 0:
        if not process:
            state = exit_process(current_answer=current_answer, state=state)
        return state
    complete, state = shortcut_process(current_answer=current_answer, old_encoded_bytes=old_encoded_bytes, old_boxes_details=old_boxes_details, old_page_height=old_page_height, cut_off_height=cut_off_height, state=state)
    if complete:
        return state
    if len(list_text) > 5:
        list_text = list_text[0:5]

    list_text = list(list_text)
    original_search_count = len(list_text)
    using_backup_searches = False
    pending_backup_replacement = False

    most_recent_search = list_text[0]
    previous_search = True
    previous_answers = []
    previous_action = None

    arrow_permanent_status = False
    arrow_checked = False

    need_to_leave = False

    for i in range(500):
        page.keyboard.press("ArrowRight")
    for i in range(500):
        page.keyboard.press("Backspace")

    page.keyboard.type(list_text[0])

    before_text = page.locator("body").inner_text() or ""


    image1_options, image2_options, caused_error, backup_searches, state = check_used_enter(
        current_answer=current_answer,
        list_text=list_text,
        before_text=before_text,
        old_encoded_bytes=old_encoded_bytes,
        old_boxes_details=old_boxes_details,
        old_page_height=old_page_height,
        cut_off_height=cut_off_height,
        state=state
    )

    if not image1_options and image2_options:
        used_enter = True
    else:
        used_enter = False

    print(f"image1 options: {image1_options}")
    print(f"image2 options: {image2_options}")
    print(f"Caused error: {caused_error}")
    print(f"Used enter: {used_enter}")

    backup_searches = list(backup_searches or [])

    if not image1_options and not image2_options:

        if caused_error:

            if original_search_count <= 2 and backup_searches:
                pending_backup_replacement = True

            print(f"Original search reentered: {list_text[0]}")

        elif len(list_text) > 1:

            print(f"Removing failed search: {list_text[0]}")

            list_text = list_text[1:]

            if original_search_count == 2 and backup_searches:
                list_text.append(backup_searches[0])

            print(f"Next search already entered: {list_text[0]}")

        elif backup_searches:

            list_text = backup_searches.copy()
            using_backup_searches = True

            print(f"First backup search already entered: {list_text[0]}")

    most_recent_search = list_text[0]
    typing_text = list_text[1:]

    print(f"Final list_text: {list_text}")
    print(f"Most recent search: {most_recent_search}")
    print(f"Remaining typing text: {typing_text}")
    print(f"Used enter: {used_enter}")

    page.keyboard.press("ArrowDown")

    max_iterations = (len(list_text) * 2) - 1

    if pending_backup_replacement:
        max_iterations += 2

    # If there is only one search, the first iteration
    # will also be the final iteration.
    need_to_leave = len(typing_text) == 0

    for iteration in range(max_iterations):
        print(f"Search iteration: {iteration + 1}/{max_iterations}")
        print(f"Desired text: {most_recent_search}")
        print(f"Previous search: {previous_search}")
        print(f"Used enter: {used_enter}")
        print(f"Arrow permanent status: {arrow_permanent_status}")
        print(f"Remaining typing text: {typing_text}")
        print(f"Need to leave: {need_to_leave}")

        print(f"page2: {page}")
        body_text = page.locator("body").inner_text() or ""

        encoded_bytes, full_page_width1, full_page_height1 = screenshot_process(state=state)
        do_not_use_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)

        if previous_search == True:
            if full_page_height == old_page_height:
                encoded_bytes, min_cut_off_height, max_cut_off_height = pixel_image_cropping(
                    encoded_bytes1=old_encoded_bytes,
                    encoded_bytes2=encoded_bytes
                )
            else:
                encoded_bytes, min_cut_off_height, max_cut_off_height = cropped_image_process(
                    encoded_bytes1=old_encoded_bytes,
                    boxes_details1=old_boxes_details,
                    encoded_bytes2=encoded_bytes,
                    boxes_details2=boxes_details,
                    cut_off_height=cut_off_height,
                    full_page_width=full_page_width,
                    old_page_height=old_page_height,
                    state=state
                )

            encoded_bytes, boxes_details, do_not_use, do_not_use2 = omniparser_process(
                encoded_bytes=encoded_bytes,
                state=state
            )
        else:
            encoded_bytes = do_not_use_bytes

        if min_cut_off_height is None or max_cut_off_height is None:
            min_cut_off_height = 0
            max_cut_off_height = 0

        decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
        image1 = Image.open(io.BytesIO(decoded_bytes))
        image1.show()

        full_page_width2, full_page_height2 = image1.size

        page_elements = []

        for current_box in boxes_details:
            icon = current_box["icon"]
            box_type = current_box["type"]
            bbox = current_box["bbox"]
            coordinates = [round(value, 4) for value in bbox]
            content = current_box["content"]

            page_elements.append([icon, box_type, coordinates, content])

        print(f"page elements: {page_elements}")

        if not arrow_checked or arrow_permanent_status:
            print("Using arrow prompt")

            prompt = f"""
You're an AI Applicant Helper in the Search Process.

Your job is to answer the current question by searching for and selecting multiple items.

Current Question: {current_answer}

Desired Text: {most_recent_search}

Previous Search: {previous_search}

Body Text: {body_text}

Page Elements Format:
[icon, type, coordinates, content]

Page Elements: {page_elements}

Action type:
Click - this is used when we need to click a page element
arrow - this is used when we need to use the arrows to to find a option/dropdown option that is not visible.

SEARCH PROCESS:
1. Only focus on the current question.
2. Use the screenshot, Body Text, Page Elements, and Previous Search to come up with your answer.
3. We are currently trying to search for or click/arrow/scroll: {most_recent_search}.

If Previous search is False follow this subprocess:
1. We need to find the icon that will allow us to input the next text.
2. Find the current question and the icon that will allow us to input the next text and return something like this.
- {{action: click, icon: 12, typed_search: True, reason: We are clicking the icon that will allow us to enter the next text.}}

If Previous Search IS True follow this subprocess:
1. If there are no options/dropdown options available that means we need to find the icon to click that will allow us to enter our next text.
- Find the the search input for the current question and return something like this.
- Now click the desired text search and not any of the option/dropdown options.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because there was no dropdown options available."}}
2. If the desired option: {most_recent_search} is not an option/something super similar then we will still cllick the search input icon and return something like this.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because none of the options/dropdown options fit my desired option."}}

3. If there are options/dropdown available then follow this subprocess
- If the desired option: {most_recent_search} is visible then click it and return something like this.
- Only click the icon that is an option/dropdown option and not the text we searched for.
- {{"action": "click", "icon": 12, typed_search: False, "reason": "The desired option is visible, so we can click it directly."}}
- If the desired option: {most_recent_search} is not visible then follow this subproceess.
- Identify the current option, usually the highlighted option.
- If no option is highlighted, use the first visible option.
- Determine the current option position.
- Determine the desired option position.
- Return an arrow action like this.
- Look at the Body text to find the desired option for the current question.
{{"action": "arrow", "current_option": 2, "desired_option": 8, current_text: "alabama", desired_text: "brazil", typed_search: False, "reason": "The desired option is not visible and is further down."}}

"""

        else:
            print("Using scroll prompt")

            prompt = f"""
You're an AI Applicant Helper in the Search Process.

Your job is to answer the current question by searching for and selecting multiple items.

Current Question: {current_answer}

Current Desired Text: {most_recent_search}

Previous Search: {previous_search}

Body Text: {body_text}

Page Elements Format:
[icon, type, coordinates, content]

Page Elements: {page_elements}

Action type:
Click - this is used when we need to click a page element
scroll - this is used when we need to choose the option/dropdown option that is not visible.

SEARCH PROCESS:
1. Only focus on the current question.
2. Use the screenshot, Body Text, Page Elements, and Previous Search to come up with your answer.
3. We are currently trying to search for or click/arrow/scroll: {most_recent_search}.

If Previous search is False follow this subprocess:
1. We need to find the icon that will allow us to input the next text.
2. Find the current question and the icon that will allow us to input the next text and return something like this.
- {{action: click, icon: 12, typed_search: True, reason: We are clicking the icon that will allow us to enter the next text.}}

If Previous Search IS True follow this subprocess:
1. If there are no options/dropdown options available that means we need to find the icon to click that will allow us to enter our next text.
- Find the the search input for the current question and return something like this.
- Now click the desired text search and not any of the option/dropdown options.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because there was no dropdown options available."}}
2. If the desired option: {most_recent_search} is not an option/something super similar then we will still cllick the search input icon and return something like this.
{{"action": "click", "icon": 8, typed_search: True, "reason": "Opening the search input because none of the options/dropdown options fit my desired option."}}

3. If there are options/dropdown available then follow this subprocess
- If the desired option: {most_recent_search} is visible then click it and return something like this.
- Only click the icon that is an option/dropdown option and not the text we searched for.
- {{"action": "click", "icon": 12, typed_search: False, "reason": "The desired option is visible, so we can click it directly."}}
- If the desired option: {most_recent_search} is not visible then follow this subproceess.

- If the desired option: {most_recent_search} is not visible, but it may exist further up or down in the dropdown, follow this subprocess:
- Identify the current option, usually the highlighted option.
- If no option is highlighted, use the first visible option.
- Determine the current option position.
- Determine the desired option position.
- Estimate the total number of dropdown options.
- Determine whether we need to scroll upward or downward.
- If move_down is True, we need to scroll downward.
- If move_down is False, we need to scroll upward.
- Return a scroll action like this:

{{"action": "scroll", "current_option": 2, "desired_option": 8, "total_options": 50, "current_text": "Option 2", "desired_text": "{most_recent_search}", "move_down": True, "used_search": False, "reason": "The desired option is not visible and is further down."}}

- If the desired option is above the current option, return something like this:

{{"action": "scroll", "current_option": 10, "desired_option": 4, "total_options": 50, "current_text": "Option 10", "desired_text": "{most_recent_search}", "move_down": False, "used_search": False, "reason": "The desired option is not visible and is above."}}

IMPORTANT:

- Always prioritize clicking the desired option if it is visible.
- Only use scroll when the desired option is not visible but may exist further up or down.
- If no dropdown options exist, click the search input.
- If none of the available options are relevant to the desired option and further scrolling is not warranted, click the search input.
- Never use arrow navigation.
- Never select an unrelated option.
- Return exactly one action.
"""

        if pending_backup_replacement or using_backup_searches:
            prompt += f"""

Backup search rules:
Current search list: {list_text}
If Previous Search is True and there are no dropdown options at all for the current search, start your reason with NO_OPTIONS: and return the click action for the search input with typed_search True.
If any dropdown options exist, start your reason with OPTIONS_SHOWN: and follow the normal selection rules, even if none of the options match.
Do not use NO_OPTIONS merely because the desired option is missing.
"""

        response = search_process_llm2.invoke([
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{encoded_bytes}"
                        }
                    },
                ]
            }
        ])

        state["total_ai_calls"] += 1
        print(f"total ai calls: {state['total_ai_calls']}")

        details = response["raw"]
        new_tokens, model_name = details_process(details=details)

        state = ai_token_tracker(
            new_tokens=new_tokens,
            model_name=model_name,
            state=state
        )

        answer = response["parsed"]
        previous_answers.append(answer)

        print(f"Search process answer: {answer}")

        action = answer.get("action")
        icon = answer.get("icon")
        current_option = answer.get("current_option")
        desired_option = answer.get("desired_option")
        total_options = answer.get("total_options")
        current_text = answer.get("current_text")
        move_down = answer.get("move_down")
        typed_search = answer.get("typed_search")

        reason = str(answer.get("reason") or "")
        no_options = reason.startswith("NO_OPTIONS:")

        if pending_backup_replacement:
            pending_backup_replacement = False
            if no_options and previous_search and action == "click" and typed_search == True and icon is not None and icon < len(boxes_details) and icon >= 0:
                if original_search_count == 1:
                    list_text = backup_searches[:2]
                    typing_text = list_text[:]
                    using_backup_searches = True
                elif original_search_count == 2:
                    list_text[0] = backup_searches[0]
                    typing_text = list_text[:]
                need_to_leave = False

        if using_backup_searches and previous_search and typed_search == True and not no_options:
            print("Backup search showed options. Skipping remaining backups.")
            break

        previous_action = action

        page_count = len(context.pages)

        if action == "click":
            print("do click")

            if icon is None or icon >= len(boxes_details) or icon < 0 or len(boxes_details) == 0:
                print(f"Invalid icon provided for click: {icon}")

                if need_to_leave:
                    break

                continue

            current_box = boxes_details[icon]

            if previous_search == True:
                desired_bbox = cropped_coordinates_process(
                    full_page_height1=full_page_height1,
                    full_page_height2=full_page_height2,
                    min_cut_off_height=min_cut_off_height,
                    desired_bbox=current_box["bbox"]
                )

                current_box["bbox"] = desired_bbox

            if typed_search == False:
                new_answer = ["click", icon]
                print("did not type")

                state = execute_action(
                    current_answer=new_answer,
                    current_box=current_box,
                    full_page_height=full_page_height,
                    full_page_width=full_page_width,
                    page_count=page_count,
                    process=True,
                    state=state
                )

            elif typed_search == True:
                if len(typing_text) == 0:
                    print("won't fill due to nothing to fill inside of typing text")

                else:
                    print(f"did type this: {typing_text[0]}")

                    new_answer = ["delete_and_fill", icon, typing_text[0]]

                    state = execute_action(
                        current_answer=new_answer,
                        current_box=current_box,
                        full_page_height=full_page_height,
                        full_page_width=full_page_width,
                        page_count=page_count,
                        process=True,
                        state=state
                    )

                    most_recent_search = typing_text.pop(0)

                    if used_enter:
                        print("used enter")
                        page.keyboard.press("Enter")
                        time.sleep(2)
                    else:
                        if "workday" in state["current_page"]["url"]:
                            page.keyboard.press("Enter")
                            time.sleep(2)
                        print("didn't use enter")
                    page.keyboard.press("ArrowDown")

        elif action == "arrow":
            print("do arrow")

            if arrow_checked and not arrow_permanent_status:
                print("Arrow navigation is disabled.")

                if need_to_leave:
                    break

                continue

            new_answer = ["arrow", current_option, desired_option]

            state = execute_action(
                current_answer=new_answer,
                current_box=-1,
                full_page_width=full_page_width,
                full_page_height=full_page_height,
                page_count=page_count,
                state=state
            )

            if not arrow_checked:
                print("Checking arrow navigation for the first time")

                arrow_status, state = check_arrow_option(
                    old_encoded_bytes=old_encoded_bytes,
                    old_boxes_details=old_boxes_details,
                    old_page_height=old_page_height,
                    cut_off_height=cut_off_height,
                    desired_text=most_recent_search,
                    state=state
                )

                arrow_checked = True
                arrow_permanent_status = arrow_status

                print(f"Arrow navigation works: {arrow_permanent_status}")

        elif action == "scroll":
            print("do scroll")

            state = scroll_process(
                current_answer=current_answer,
                old_encoded_bytes=old_encoded_bytes,
                old_boxes_details=old_boxes_details,
                old_x=old_x,
                old_y=old_y,
                old_page_width=full_page_width,
                old_page_height=old_page_height,
                cut_off_height=cut_off_height,
                desired_option=desired_option,
                total_options=total_options,
                first_text=current_text,
                desired_text=most_recent_search,
                move_down=move_down,
                state=state
            )

        if using_backup_searches and typed_search == False and action in ("click", "arrow", "scroll"):
            print("Completed backup selection. Skipping remaining backups.")
            break

        previous_search = typed_search

        # Exit after completing the iteration following
        # the entry of the final search text.
        if need_to_leave:
            print("Completed final search iteration.")
            break

        # All search texts have been entered.
        # Allow exactly one more iteration.
        if len(typing_text) == 0:
            need_to_leave = True
    if not process:
        state = exit_process(current_answer=current_answer, state=state)
    return state

def review_search_process(current_question: str, all_text: list[str], current_text: str, ai_answers: list[list], option_inputted: bool, state: ApplicationState, process=None):
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    encoded_bytes2, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    encoded_bytes2 = boxes_only_process(encoded_bytes=encoded_bytes2, boxes_details=boxes_details)
    page_elements = []
    text_elements = ""
    icon_elements = ""
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 2), round(bbox[1], 2), round(bbox[2], 2), round(bbox[3], 2)]
        content = current_box["content"]
        if box_type == "text":
            text_elements += f"{icon},{coordinates[0]},{coordinates[1]},{coordinates[2]},{coordinates[3]},{content}\n"
        else:
            icon_elements += f"{icon},{coordinates[0]},{coordinates[1]},{coordinates[2]},{coordinates[3]},{content}\n"
        page_elements.append([icon, box_type, coordinates, content])
    print(f"review search process current question: {current_question}")
    prompt = f"""


You are an AI Applicant Helper handling ONLY the current question.

Current Question: {current_question}
All Text: {all_text}
Current Text: {current_text}

PAGE ELEMENTS
[icon, coordinates, content]

Text elements: {text_elements}

Icon Elements: {icon_elements}

AI Answers: {ai_answers}

Option Inputted: {option_inputted}

RULES

If Current Text is NOT the last item in All Text:
- Find the current question's text-input icon.
- Return "click" and the NEXT item from All Text.

If option inputted is False, here is option_inputted: {option_inputted} and we are on the last item of all text with no answer to the question so far then do this.
- Find the current question's text-input icon.
- Look at the Current Text and try searching a different text for the current text, use the User Profile as help.

If Current Text IS the last item of the all text:
- Other questions visible in AI Answers → "white_pixel", icon -1.
- Only current question visible in AI Answers → "exit" using its exit icon.

If option inputted is False and we are on the last item of all text with no answer to the question so far then do this.
{{
"action": "click",
"icon": 12
"reason": option inputted is false, there is no answered question, and we are on the last option in all text
next_text: A different variation of current text, use User Profile as help
}}

OUTPUT
{{
"action": "click" | "white_pixel" | "exit",
"icon": int,
"reason": str,
"next_text": str | None
}}

USER PROFILE
User Profile: {state["user_profile"]}
"""
    prompt = f"""
You're an AI Applicant Helper and you will only be looking at the current question, images, and Boxes to help decide your answer.

current_question: {current_question}

all_text: {all_text}

current_text: {current_text}

PAGE ELEMENTS FORMAT
[icon, coordinates, content]

Text Elements: {text_elements}

Icon Elements: {icon_elements}

You have 3 options:

All Answers: {ai_answers}

Process for deciding output
1. First look at the current question and see if we are on the last input of {all_text}
2. If we are not on the last input of {all_text}
    - we need to find the text icon of the current question to continue inputting our next text.
3. If we are on the last input then we use the Escape Question Process.

Escape Question Process
1. Look at All Answers and determine if we only see our question on the images or do we see all questions.
2. If we only see our question on the images.
    - We need to find the exit icon to leave the question with the "exit" action.
    - Look for an icon that will allow us to leave the question.
    - Example output: {{action: "white_pixel", icon: -1, complete: True}}
3. If we see more questions besides for our own.
    - We use the "white_pixel" action to leave
    - the icon we will return for "white_pixel" will always be -1.
    - Example output: {{action: "exit", icon: 4, complete: True}}

Actions
1. click - we only use this to click the icon to enter text, if we have no more text to enter do no call this.
2. white_pixel - we only use this if we have inputted the last text and there are more questions that show up on the images.
3. exit - we use the exit action when we have inputted the last text and there is only the {current_question} on the images with no other questions present so we need to find the exit icon.

Example Output Format:

["Action", icon, "reason"]
[str, int, str]

Next text should be the next item in the all text list


Example 1:

{{
action: "click"
icon: 4
reason: "We need to click icon 4 to allow us to input the next text"
next_text: "whatever the next input is on the lists"
}}


Example 2:
action: "white_pixel"
icon: -1
reason: "We have inputted every text and there are other questions present which means we use the white pixel"
next_text: None

Example 3:

action: "exit"
icon: 8
reason: "We have inputted the last text in {all_text} and there is only the current question in the image which means we need to find and click the exit icon
next_text: None

USER PROFILE
User Profile: {state["user_profile"]}
"""
    prompt = f"""
You are an AI Applicant Helper handling ONLY the current question.

Current Question: {current_question}
All Text: {all_text}
Current Text: {current_text}
All Answers: {ai_answers}

PAGE ELEMENTS
[icon, type, coordinates, content]

{page_elements}

RULES

If Current Text is NOT the last item in All Text:
- Find the current question's text-input icon.
- Return "click" and the NEXT item from All Text.


If Current Text IS the last item:
- Other questions visible → "white_pixel", icon -1.
- Only current question visible → "exit" using its exit icon.

OUTPUT
{{
"action": "click" | "white_pixel" | "exit",
"icon": int,
"reason": str,
"next_text": str | None
}}

USER PROFILE
User Profile: {state["user_profile"]}
"""
    response = review_search_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes2}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"review search answers: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    print(f"action: {action}")
    print(f"icon: {icon}")
    next_text = answer.get("next_text")
    current_answer = [action, icon]
    complete = False
    if icon != None and icon >= 0:
        current_box = boxes_details[icon]
    else:
        current_box = -1
    if action != "click":
        complete = True
        if process:
            return state, complete, next_text, action
        context = state.get("context")
        page_count = len(context.pages)
        state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    else:
        coordinates = current_box["bbox"]
        page_x, page_y = coordinates_process(coordinates=coordinates, full_page_width=full_page_width, full_page_height=full_page_height)
        page.mouse.click(page_x, page_y)
        for i in range(500):
            page.keyboard.press("Backspace")
        page.keyboard.type(next_text)
        page.keyboard.press("Enter")
        time.sleep(4)
    return state, complete, next_text, action

def exit_process(current_answer: str, state: ApplicationState):
    page = state["current_page"]["page"]

    encoded_bytes, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer = io.BytesIO(decoded_bytes)
    image = Image.open(buffer)

    page_elements = []

    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, coordinates, content])

    print(f"current question: {current_answer}")
    print(f"page elements: {page_elements}")

    prompt = f"""
You're an AI Applicant Helper in the Exit Process with only looking at the current question.

Your only job is to determine how we need to exit the current question's open interface.

Current Question: {current_answer}

PAGE ELEMENTS FORMAT
[icon, coordinates, content]

Page Elements: {page_elements}

Exit Process

1. First look at the current question, the image, and the page elements.
2. Determine if we need to click an exit icon or click outside of the current question to exit.
3. If the current question has an exit icon that we need to click to exit, choose exit and give us the icon.
4. If other questions are visible and we can exit by clicking outside of the current question, choose white_pixel.
5. If there is no appropriate exit icon, choose white_pixel.
6. Never choose an icon that deletes an existing answer or exits the entire application.

Actions Descriptions

exit - Click an icon that closes the current question's open interface.

white_pixel - Click outside of the current question to close its open interface.

Example Response 1:

{{
    "action": "exit",
    "icon": 12,
    "reason": "Icon 12 closes the current question's open interface."
}}

Example Response 2:

{{
    "action": "white_pixel",
    "icon": -1,
    "reason": "We can click outside of the current question to exit."
}}
"""

    response = review_search_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}}
            ]
        }
    ])

    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)

    answer = response["parsed"]
    print(f"exit process answer: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")

    context = state.get("context")
    page_count = len(context.pages)

    if action == "exit" and icon is not None and 0 <= icon < len(boxes_details):
        print("used exit icon in exit process")
        new_answer = ["click", icon]
        current_box = boxes_details[icon]
        current_bbox = current_box["bbox"]
        state = execute_action(current_answer=new_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, process=True, state=state)
    else:
        print("used white pixel in exit process")
        state = execute_action(current_answer=["white_pixel", -1], current_box=-1, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)

    return state

def exit_question_process(current_answer: str, ai_answers: list[list], state: ApplicationState, all_text=None, process=None):
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    encoded_bytes2, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    encoded_bytes2 = boxes_only_process(encoded_bytes=encoded_bytes2, boxes_details=boxes_details)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, content])
    print(f"current question: {current_answer}")
    print(f"all text: {all_text}")
    print(f"page elements: {page_elements}")
    prompt = f"""
You are an AI Applicant Helper handling ONLY the current question.

Current Question: {current_answer}
All Text: {all_text}

PAGE ELEMENTS
[icon, type, coordinates, content]

RULES

If Current Text is NOT the last item in All Text:
- Find the current question's text-input icon.
- Return "click" and the NEXT item from All Text.

If Current Text IS the last item:
- Other questions visible → "white_pixel", icon -1.
- Only current question visible → "exit" using its exit icon.

OUTPUT
{{
"action": "click" | "white_pixel" | "exit",
"icon": int,
"reason": str,
"next_text": str | None
}}

USER PROFILE
User Profile: {state["user_profile"]}
"""
    response = review_search_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes2}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"review search answers: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    print(f"action: {action}")
    print(f"icon: {icon}")
    next_text = answer.get("next_text")

def complete_search_process(current_question: str, ai_answers: list[list], state: ApplicationState):
    page = state["current_page"]["page"]
    encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state)
    encoded_bytes2, boxes_details, full_page_width, full_page_height = omniparser_process(state=state)
    encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
    encoded_bytes2 = boxes_only_process(encoded_bytes=encoded_bytes2, boxes_details=boxes_details)
    page_elements = []
    for i in range(len(boxes_details)):
        current_box = boxes_details[i]
        icon = current_box["icon"]
        
        box_type = current_box["type"]
        bbox = current_box["bbox"]
        coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        content = current_box["content"]
        page_elements.append([icon, box_type, coordinates, content])
    prompt = f"""
Your an AI Applicant helper in the complete search process.

We have entered all the text in the search process.

We will only be looking at the current question

current_question: {current_question}

All Answers: {ai_answers}

IMPORTANT
1. First determine if we see options for the current question or if we only see our question in the images and not any other questions, look at the image and All Answers to determine that.
2. If we only see our question in the images, use the escape question process
3. If we see options for the current question that is not natural, which means options are overlapping other questions, and we need to get rid of them, use the escape question process
4. IF we see no other options for our question and see other questions in the image that means our question is complete and we don't need to use the escape question process.

All Answers: {ai_answers}

current_question: {current_question}

Escape Question Process
1. Look at All Answers and determine if we only see our question on the images or do we see all questions.
2. If we only see our question on the images.
    - We need to find the exit icon to leave the question with the "exit" action.
    - Look for an icon that will allow us to leave the question.
    - Example output: {{action: "white_pixel", icon: -1, complete: True}}
3. If we see more questions besides for our own.
    - We use the "white_pixel" action to leave
    - the icon we will return for "white_pixel" will always be -1.
    - Example output: {{action: "exit", icon: 4, complete: True}}

ACTIONS
1. white_pixel - this will call a background pixel to leave the question, always call -1 for icon in white_pixel.
2. exit - this will click an icon on the page to leave the current question
For exit you need to be able to find the icon that will leave the current question so look at the images and NEW BOX to answer.

PAGE ELEMENTS FORMAT
[icon, type, coordinates, content]

Page Elements: {page_elements}

ITEMS FORMAT
[action, icon]
[str, int]

Example 1:
{{
action: "white_pixel"
icon: -1
complete: False
}}
Example 2:
{{
action: "exit"
icon: 8
complete: False
}}
Example 3:
{{
action: None
icon: None
complete: True
}}
"""
    response = complete_search_process_llm2.invoke([
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes2}"}}
            ]
        }
    ])
    state["total_ai_calls"] += 1
    print(f"total ai calls: {state['total_ai_calls']}")
    print(f"total ai calls: {state['total_ai_calls']}")
    details = response["raw"]
    new_tokens, model_name = details_process(details=details)
    state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)
    answer = response["parsed"]
    print(f"complete search answer: {answer}")
    action = answer.get("action")
    icon = answer.get("icon")
    complete = answer.get("complete")
    if action:
        if icon and icon >= 0:
            current_box = boxes_details[icon]
        else:
            current_box = -1
        context = state.get("context")
        page_count = len(context.pages)
        current_answer = [action, icon]


        state = execute_action(current_answer=current_answer, current_box=current_box, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count, state=state)
    return state, complete

def search_action(current_answer: list, state: ApplicationState):
    print(f"search action answer: {current_answer}")
    action = current_answer[0]
    if action == "arrow":
        print(f"going through search action")
        option_choice = current_answer[1]
        current_option = current_answer[2]
        option_difference = option_choice - current_option
        if option_difference == 0:
            pyautogui.hotkey("up")
            pyautogui.hotkey("down")
            pyautogui.hotkey("enter")
        elif option_difference > 0:
            for i in range(option_difference):
                pyautogui.hotkey("down")
            pyautogui.hotkey("enter")
        else:
            for i in range(abs(option_difference)):
                pyautogui.hotkey("up")
            pyautogui.hotkey("enter")
    return state

def click_and_view_process(current_questions: list, state: ApplicationState):
    page = state["current_page"]["page"]
    context = state.get("context")
    page_count = len(context.pages)
    print(f"current questions: {current_questions}")
    previous_answers = []
    for attempt in range(5):
        encoded_bytes, full_page_width, full_page_height = screenshot_process(state=state, viewport=True)
        encoded_bytes2, boxes_details, full_page_width, full_page_height = omniparser_process(state=state, viewport=True)

        encoded_bytes = boxes_only_process(encoded_bytes=encoded_bytes, boxes_details=boxes_details)
        encoded_bytes2 = boxes_only_process(encoded_bytes=encoded_bytes2, boxes_details=boxes_details)
        decoded_bytes = base64.b64decode(encoded_bytes2.encode("utf-8"))
        buffer = io.BytesIO(decoded_bytes)
        image = Image.open(buffer)
        image.show()

        # Convert the OmniParser results into the smaller format
        # that will be sent to the AI.
        page_elements = []

        for current_box in boxes_details:
            bbox = current_box["bbox"]
            coordinates = [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4),]
            page_elements.append([current_box["icon"], current_box["type"], coordinates, current_box["content"]])


        prompt = f"""
You are an AI job-application assistant completing fields revealed by an
"Add more" or "Add another" option.

Current Questions + guidance to answering the questions: {current_questions}
Answer these questions with the logic and common sense.

Look at your previous answers to avoid making the same mistakes.
Previous Answers: {previous_answers}

GOAL
- Correctly answer every relevant visible question.
- Fix visible validation errors.
- Leave already-correct answers unchanged.
- Use the user's profile as the primary source of truth.
- Use reasonable inference when the profile does not directly provide an answer.
- Complete all currently visible fields before clicking an "Add more" option.
- Return an action for every visible field that needs an action.
- Use the input or option icon instead of the question-label icon.
- Do not submit or advance the overall application.

HOW THIS PROCESS WORKS
- Never pick the icon that is used to submit or to save and continue, that is for another process.
- Its final action can be click_and_view when an "Add more" option should
  reveal another group of questions.
- If no "Add more" option should be clicked, do not return click_and_view.
- Returning no click_and_view action tells the controller that this process
  is complete.
- Do not return a submit action

ACTIONS
skip: No change needed or question should be skipped.
fill: Fill an empty input. Requires action_text + icon. (don't use fill for time questions)
delete: Clear incorrect/unwanted text (only for text). Requires icon.
delete_and_click: Delete an incorrect/unwanted option (only for options). Requires icon.
delete_and_fill: Delete text and fill it in with new text.
click: Select/unselect an immediately answerable option. Requires icon.
upload_resume: Resume upload field. Requires icon.
upload_cover_letter: Cover-letter upload field. Requires icon.
extra_steps: we use this for time questions, dropdown questions, or when we need to search to answer the question. Requires icon + Current Question with guidance between (search, dropdown, time).
save: we use this to click and save an entry
add_more: add another option will add more items for examples like add more education, add more experience, things of that nature


Page Elements format
[icon, type, coordinates, content]

PAGE ELEMENTS
{page_elements}

Actions Format

skip: [action, reason]

fill: [action, icon, action_text, reason]

delete: [action, icon, reason]

delete_and_click: [action, icon, reason]

delete_and_fill: [action, icon, action_text, reason]

click: [action, icon, reason]

upload_resume: [action, icon, reason]

upload_cover_letter: [action, icon, reason]

extra_steps: [action, icon, current_question, reason]

save: [action, icon, reason]

add_more: [action, icon, submit_text]

Example:
items: [["skip"], ["fill", 28, {state["user_profile"]["email"]}], ["delete", 5] ["delete_and_fill", 75, "{state["user_profile"]["country"]}], ["click", 32], ["upload_resume", 50], ["upload_cover_letter", 52], ["extra_steps", 20, "What skills do you have"] ["click_and_view", 22, "Add More Work Experience"], ["save", 52], ["save", 20] ["add_more", 30], ["add_more", 50]]

USER PROFILE
User Profile: {state["user_profile"]}
"""

        response = question_process_llm2.invoke(
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_bytes}"}},
                        {"type": "image_url","image_url": {"url": f"data:image/png;base64,{encoded_bytes2}"}},
                    ],
                }
            ]
        )
        state["total_ai_calls"] += 1
        print(f"total ai calls: {state['total_ai_calls']}")
        details = response["raw"]
        print(f"Click and view details: {details}")

        new_tokens, model_name = details_process(details=details)

        state = ai_token_tracker(new_tokens=new_tokens, model_name=model_name, state=state)

        total_cost = state["token_usage"]["total_cost"]

        if total_cost > 0.10:
            state["action"] = "exit"
            state["leaving_reason"] = (
                "The cost exceeded $0.10 during the click-and-view "
                f"process. Total cost: ${total_cost}"
            )
            return state

        answers = response["parsed"]
        ai_answers = answers["items"]
        previous_answers.append(ai_answers)

        print(f"Click and view AI answers: {ai_answers}")

        add_more = False
        for i in range(len(ai_answers)):
            current_answer = ai_answers[i]
            action = current_answer[0] if len(current_answer) > 0 else None
            if action == "add_more":
                add_more = True

        if not add_more:
            state = action_process(ai_answers=ai_answers, boxes_details=boxes_details, state=state, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count)
            return state

        state = action_process(ai_answers=ai_answers, boxes_details=boxes_details, state=state, full_page_width=full_page_width, full_page_height=full_page_height, page_count=page_count)


    return state


def signup_process(state: ApplicationState):
    state = answser_question_process(state=state)
    return state
    
"""def signup_process(state: ApplicationState):
    old_bytes, ai_answers, boxes_details, state = answer_question_process(state=state)
    old_bytes, ai_answers, state = execute_question_process(old_bytes=old_bytes, ai_answers=ai_answers, boxes_details=boxes_details, state=state)
    ai_review, boxes_details, state = review_question_process(old_bytes=old_bytes, ai_answers=ai_answers, state=state)
    state = review_and_execute(ai_review=ai_review, boxes_details=boxes_details, state=state)
    return state"""

def load_test_user(state: ApplicationState):

    state["user_profile"] = {

        # ── Current Date ───────────────────────────
        "today_date": str(date.today()),

        # ── User Identity ──────────────────────────
        "user_id": "76f6e1cd-85de-46f7-b4c7-074284b3a1cc",
        "first_name": "Peyton",
        "last_name": "Rivers",
        "preferred_name": None,
        "email": "peytonrivers716@gmail.com",
        "password": "Bprivers1!",
        "phone_number": "9197026557",

        # ── Address ────────────────────────────────
        "address_line1": "90 Holstein Ln",
        "address_line2": "",
        "city": "Youngsville",
        "user_state": "North Carolina",
        "zip_code": "27596",
        "country": "United States",

        # ── Work Eligibility ───────────────────────
        "us_citizen": True,
        "work_authorized": True,
        "requires_sponsorship": False,
        "veteran": False,
        "disability": False,

        # ── Links ──────────────────────────────────
        "linkedin_url": "https://linkedin.com/in/peytonrivers",
        "github_url": "https://github.com/peytonrivers",
        "portfolio_url": "https://applyjo.com",

        # ── Work Experience ────────────────────────


        # ── Education ──────────────────────────────
        "education": [
            {
                "school": "The University of North Carolina at Charlotte",
                "degree": "Bachelor of Science",
                "major": "Computer Science",
                "minor": "Statistics",
                "gpa": 4.0,
                "start_date": "August 2025",
                "end_date": "May 2029",
                "graduated": False,
                "currently_attending": True
            }
        ]
    }

    # ── Resume ─────────────────────────────────────
    state["user_profile"]["resume_text"] = """
Peyton Rivers
Computer Science Student | Software Developer
Youngsville, North Carolina

PROFESSIONAL SUMMARY

Computer Science undergraduate at the University of North
Carolina at Charlotte pursuing a Bachelor of Science in
Computer Science with a minor in Statistics.

Interested in software engineering, artificial intelligence,
full-stack development, backend engineering, and intelligent
automation systems. Experienced in developing software
applications, integrating AI models, designing relational
databases, and building automated browser workflows.

EDUCATION

University of North Carolina at Charlotte
Bachelor of Science in Computer Science
Minor in Statistics

Start Date: August 2025
Expected Graduation: May 2029
GPA: 4.00/4.00

Academic Achievements:
- Chancellor's List 2x
- Strong academic performance in computer science and mathematics

Relevant Coursework:
- Introduction to Computer Science I
- Introduction to Computer Science II
- Object-Oriented Programming
- Calculus I
- Calculus II
- Discrete Mathematics
- Computer Systems
- Statistics

TECHNICAL SKILLS

Programming Languages:
- Python
- Java
- C
- JavaScript
- SQL
- HTML
- CSS

Frameworks and Libraries:
- FastAPI
- Playwright
- LangGraph
- LangChain
- Pandas
- NumPy

Databases and Backend Technologies:
- PostgreSQL
- Supabase
- REST APIs
- Database Design
- User Authentication
- OAuth

Artificial Intelligence:
- Large Language Models
- AI Agent Development
- Prompt Engineering
- Computer Vision
- Optical Character Recognition
- Structured AI Outputs
- AI Workflow Automation
- OpenAI API Integration
- OmniParser

Developer Tools:
- Git
- GitHub
- Visual Studio Code
- PyCharm
- Linux
- macOS
- Browser Developer Tools

Software Engineering Concepts:
- Object-Oriented Programming
- Data Structures
- Software Testing
- Debugging
- Asynchronous Programming
- Browser Automation
- Full-Stack Development
- Backend Development
- API Integration
- Error Handling
- State Management

PROJECT EXPERIENCE

ApplyJo
Founder and Software Developer
AI-Powered Job Application Automation Platform

- Designed and developed an AI-powered platform that assists
  users with completing online job applications.

- Developed backend services using Python and FastAPI.

- Implemented browser automation using Playwright to interact
  with dynamic websites and application forms.

- Integrated large language models to interpret application
  questions and generate structured responses based on user
  profile information.

- Developed computer vision and OCR workflows to identify
  interactive elements within website screenshots.

- Implemented LangGraph workflows to manage application
  navigation, form completion, and error recovery.

- Developed specialized automation functions for dropdowns,
  searchable fields, date inputs, and document uploads.

- Worked with applicant tracking systems including Workday,
  Greenhouse, Lever, Ashby, SmartRecruiters, and iCIMS.

- Implemented PostgreSQL and Supabase for user information,
  authentication, and document storage.

- Developed responsive frontend interfaces using HTML, CSS,
  and JavaScript.

- Implemented token usage and cost tracking to monitor AI
  processing expenses.

- Optimized automation workflows to reduce execution time,
  unnecessary AI requests, and computational costs.

- Developed fallback mechanisms for unexpected website
  layouts, validation errors, and dynamic form elements.

CERTIFICATIONS AND PROFESSIONAL DEVELOPMENT

- IBM Tools for Data Science
- DataCamp PostgreSQL coursework
- Independent study in artificial intelligence, software
  engineering, database management, and web development.

EXTRACURRICULAR ACTIVITIES

- Association for Computing Machinery (ACM)
- Association of Data Science
- Charlotte AI

PROFESSIONAL INTERESTS

- Software Engineering
- Artificial Intelligence
- Backend Engineering
- Full-Stack Development
- Web Development
- Mobile Application Development
- Database Engineering
- Software Automation
- AI Agent Development
- Software Quality Assurance
- Cloud Computing

ADDITIONAL INFORMATION

- United States citizen.
- Legally authorized to work in the United States.
- Does not require employment sponsorship.
- Currently pursuing an undergraduate degree.
- Expected to graduate in May 2029.
- Interested in software engineering internships and
  relevant software development opportunities.
"""

    # ── Cover Letter ───────────────────────────────
    state["user_profile"]["cover_letter_text"] = """
Dear Hiring Manager,

I am writing to express my interest in software engineering
and technology opportunities within your organization.

I am currently pursuing a Bachelor of Science in Computer
Science with a minor in Statistics at the University of North
Carolina at Charlotte. I maintain a 4.0 GPA and expect to
graduate in May 2029.

My academic background and independent software development
experience have allowed me to develop a strong foundation in
programming, problem-solving, mathematics, database management,
and software engineering.

Outside of my coursework, I am developing ApplyJo, an
AI-powered job application automation platform that combines
artificial intelligence, browser automation, computer vision,
and full-stack software development.

Through this project, I have gained practical experience
working with Python, FastAPI, Playwright, PostgreSQL, Supabase,
LangGraph, and large language model APIs.

I have developed backend services, implemented automated
browser interactions, designed database structures, integrated
AI models, and built systems capable of handling dynamic
website interfaces.

Developing this platform has strengthened my ability to
debug complex software problems, learn unfamiliar technologies,
design reliable systems, and improve application performance.

I am particularly interested in software engineering,
artificial intelligence, backend development, full-stack
development, and automation. I enjoy working on challenging
technical problems and developing practical software solutions.

I value collaboration, continuous learning, attention to
detail, and writing reliable, maintainable code. I am eager
to apply my technical knowledge in a professional environment
while learning from experienced engineers and contributing
to meaningful software projects.

I believe my academic dedication, technical interests,
independent development experience, and willingness to learn
would allow me to contribute positively to your organization.

Thank you for taking the time to review my application.
I look forward to the opportunity to discuss how my skills,
experience, and professional interests align with your team.

Sincerely,
Peyton Rivers
"""
    state["user_profile"]["job_source"] = "If asked how the job was found, prefer Other, Job Board, Website, or the closest equivalent."
    state["user_profile"]["has_account"] = False

    return state

def load_user(state: ApplicationState):
    user_id = state["user_id"]
    company_name = state["company_name"]

    with Session() as db:

        user = db.query(Users).filter(
            Users.user_id == user_id
        ).first()

        if user is None:
            raise ValueError("User not found.")

        if not user.signup_complete:
            raise ValueError("User has not completed signup.")

        if not user.application_authorized:
            raise ValueError("User has not authorized applications.")

        # ── Check Existing Company Account ──────────
        companies_applied = user.companies_applied or []

        has_account = any(
            company.strip().casefold() == company_name.strip().casefold()
            for company in companies_applied
        )

        state["user_profile"] = {

            # ── Current Date ────────────────────────
            "today_date": str(date.today()),

            # ── User Identity ───────────────────────
            "first_name": user.first_name,
            "last_name": user.last_name,
            "middle_name": user.middle_name,
            "preferred_name": user.preferred_name,
            "email": user.application_email,
            "password": "Bprivers1!",
            "phone_number": user.phone_number,
            "over_18": user.over_18,

            # ── Address ─────────────────────────────
            "address_line1": user.address_line1,
            "address_line2": user.address_line2,
            "city": user.city,
            "user_state": user.user_state,
            "zip_code": user.zipcode,
            "country": user.country,

            # ── Professional Links ──────────────────
            "linkedin_url": user.linkedin_url,
            "github_url": user.github_url,
            "portfolio_url": user.portfolio_url,

            # ── Work Experience ─────────────────────
            "work_experience": user.work_experience or [],

            # ── Education ───────────────────────────
            "education": user.school or [],

            # ── Documents ───────────────────────────
            "resume_text": user.resume_text,
            "cover_letter_text": user.cover_letter_text,

            # ── Employment Preferences ──────────────
            "minimum_salary": user.minimum_salary,
            "maximum_salary": user.maximum_salary,
            "available_start_date": (
                str(user.available_start_date)
                if user.available_start_date is not None
                else None
            ),
            "willing_to_relocate": user.willing_to_relocate,
            "willing_to_travel": user.willing_to_travel,
            "travel_percentage": user.travel_percentage,
            "willing_to_work_weekends": user.willing_to_work_weekends,
            "willing_to_work_evenings": user.willing_to_work_evenings,
            "willing_to_work_overtime": user.willing_to_work_overtime,
            "willing_to_work_holidays": user.willing_to_work_holidays,
            "willing_to_work_flexible_shifts": user.willing_to_work_flexible_shifts,

            # ── Work Eligibility ────────────────────
            "us_citizen": user.us_citizen,
            "work_authorized": user.us_work_authorization,
            "requires_sponsorship": user.requires_sponsorship,
            "requires_future_sponsorship": user.requires_future_sponsorship,

            # ── Employment Screening ────────────────
            "willing_background_check": user.willing_background_check,
            "willing_drug_screening": user.willing_drug_screening,
            "willing_fingerprinting": user.willing_fingerprinting,

            # ── Government Employment ───────────────
            "interested_government_employment": user.interested_government_employment,
            "government_employee": user.government_employee,
            "government_contractor": user.government_contractor,
            "selective_service": user.selective_service,
            "veterans_preference": user.veterans_preference,

            # ── Security Clearance ──────────────────
            "has_security_clearance": user.has_security_clearance,
            "security_clearance_level": user.security_clearance_level,
            "other_security_clearance": user.other_security_clearance,

            # ── Legal Agreements ────────────────────
            "has_nda": user.has_nda,
            "nda_explanation": user.nda_explanation,
            "has_non_compete": user.has_non_compete,
            "non_compete_explanation": user.non_compete_explanation,

            # ── Demographic Information ─────────────
            "gender": user.gender,
            "ethnicity": user.ethnicity,
            "veteran": user.veteran,
            "disability": user.disability,

            # ── Additional Information ──────────────
            "extra_professional_information": user.extra_professional_information,
            "extra_security_information": user.extra_security_information,

            # ── Job Application Information ──────────
            "job_source": "If asked how the job was found, prefer Other, Job Board, Website, or the closest equivalent that accurately describes the source.",
            "company_name": state.get("company_name"),
            "company_position": state.get("company_position"),
            "user_emails": [{"sender":"security@northstarsoftware.example","subject":"Verify your email address","body_text":"Your one-time verification code is 829104. Enter this code to continue your registration. This code expires in 10 minutes.","links":[],"attachments":[]},{"sender":"no-reply@acmetechnologies.example","subject":"Confirm your email address","body_text":"Thank you for your interest in the Software Engineer Intern position.\n\nPlease confirm your email address by visiting the following link:\n\nhttps://testing-kohl-psi.vercel.app/verification_link.html?verify=acme583291\n\nOnce your email address has been verified, return to your application to continue.","links":["https://testing-kohl-psi.vercel.app/verification_link.html?verify=acme583291"],"attachments":[]},{"sender":"recruiting@vertexsystems.example","subject":"Application received","body_text":"Thank you for submitting your application for the Software Engineer Intern position. Our recruiting team will contact you if selected for an interview.","links":[],"attachments":[]},{"sender":"no-reply@cloudpoint.example","subject":"Your email verification code","body_text":"To verify your email address and continue your application, enter the following six-digit code: 619382. This code expires in 15 minutes.","links":[],"attachments":[]},{"sender":"accounts@talentbridge.example","subject":"Confirm your candidate account","body_text":"Your verification code is 305927. If you did not request this code, please disregard this message.","links":[],"attachments":[]}],
            "has_account": False
        }

    print("User profile successfully loaded.")
    print(f"Company: {state['company_name']}")
    print(f"Position: {state['company_position']}")
    print(f"Has account: {state['user_profile']['has_account']}")

    return state

"""with Stealth().use_sync(sync_playwright()) as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    page.goto(url)
    print(page.title)
    time.sleep(3)
    screenshot = page.screenshot()
    encoded_bytes = base64.b64encode(screenshot).decode("utf-8")
    data = {"image_input": encoded_bytes, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
    response = requests.post("http://127.0.0.1:8000/image_process",json=data)
    response_data = response.json()
    encoded_bytes = response_data["encoded_bytes"]
    decoded_new_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
    buffer_bytes = io.BytesIO(decoded_new_bytes)
    new_image = Image.open(buffer_bytes)
    new_image.show()
    print(response_data["boxes_details"])
    print(f"Ram memory: {memory.percent}%")"""


graph = StateGraph(ApplicationState)

graph.add_node("decide_page", decide_page)
graph.add_node("cookies_process", cookies_process)
graph.add_node("decide_routing", decide_routing)
graph.add_node("apply_process", apply_process)
graph.add_node("signup_process", signup_process)
graph.add_node("wait_process", wait_process)
graph.add_node("load_test_user", load_test_user)
graph.add_node("load_user", load_user)

graph.add_edge(START, "load_user")
graph.add_edge("load_user", "decide_page")
graph.add_conditional_edges("decide_page", decide_routing, {"cookies": "cookies_process", "apply": "apply_process", "signup": "signup_process", "forms": "signup_process", "wait": "wait_process", "complete": END, "exit": END})
graph.add_edge("cookies_process", "decide_page")
graph.add_edge("apply_process", "decide_page")
graph.add_conditional_edges("signup_process", signup_routing, {"max_tries": END, "total_cost": END, "complete": END, "new_form": "signup_process", "different_page": "decide_page", "decide_page": "decide_page"})
graph.add_conditional_edges("wait_process", wait_routing, {"continue": "decide_page", "exit": END})

mapping = graph.compile()

def complete_application(user_id: str, url: str, company_name: str, company_position: str):
    with Stealth().use_sync(sync_playwright()) as p:
        application_start_time = datetime.now(timezone.utc)
        browser = p.chromium.launch(channel="chrome", headless=False, ignore_default_args=["--enable-automation"], args=["--disable-blink-features=AutomationControlled"])
        context = browser.new_context()

        context.add_init_script("""
            // Prevent context menu
            document.addEventListener(
                "contextmenu",
                event => {
                    event.preventDefault();
                    event.stopPropagation();
                },
                true
            );

            // Initialize file popup checks
            const checks = {
                direct_click: false,
                programmatic_click: false,
                show_picker: false,
                show_open_file_picker: false
            };

            window.filePopupChecks = checks;

            // Check 1: Direct file input click
            document.addEventListener("click", (event) => {
                if (event.target.matches('input[type="file"]')) {
                    checks.direct_click = true;
                }
            }, true);

            // Check 2: Programmatic click
            const originalClick = HTMLInputElement.prototype.click;

            HTMLInputElement.prototype.click = function (...args) {
                if (this.type === "file") {
                    checks.programmatic_click = true;
                }

                return originalClick.apply(this, args);
            };

            // Check 3: showPicker()
            const originalShowPicker =
                HTMLInputElement.prototype.showPicker;

            if (originalShowPicker) {
                HTMLInputElement.prototype.showPicker = function (...args) {
                    if (this.type === "file") {
                        checks.show_picker = true;
                    }

                    return originalShowPicker.apply(this, args);
                };
            }

            // Check 4: showOpenFilePicker()
            const originalShowOpenFilePicker =
                window.showOpenFilePicker;

            if (originalShowOpenFilePicker) {
                window.showOpenFilePicker = function (...args) {
                    checks.show_open_file_picker = true;

                    return originalShowOpenFilePicker.apply(this, args);
                };
            }
        """)
        page = context.new_page()
        current_page = {
            "page": page,
            "url": url,
        }
        page.goto(url)
        token_usage = {
            "tracker": 0,
            "input_tokens": 0,
            "cached_tokens": 0,
            "output_tokens": 0,
            "total_cost": 0
        }
        time.sleep(25)
        pyautogui.moveTo(0, 0)
        final_state = mapping.invoke({"user_id": user_id, "url": url, "company_name": company_name, "company_position": company_position, "current_page": current_page, "token_usage": token_usage, "browser": browser, "context": context, "wait_tracker": 0, "total_ai_calls": 0, "total_omniparser_calls": 0, "click_and_view_questions": [], "application_start_time": application_start_time})
        print(f"final_state: {final_state}")
        print(f"Final Cost: {final_state.get("token_usage")}")
        leaving_reason = final_state.get("leaving_reason")
        print(f"Browser closing due to : {leaving_reason}")
        browser.close()

user_id = "b9da5d57-e4a2-4fb7-be10-450d9bf74f9b"
# user_id = "6d0da6b5-2be5-4025-a03c-7c3ff160bdf2"

url = "https://testing-kohl-psi.vercel.app/"
company_name = "Acme Technologies"
company_position = "Software Engineer"

the_start_time = time.perf_counter()

complete_application(user_id, url, company_name, company_position)

print(f"Time to complete application: {time.perf_counter() - the_start_time} seconds")

"""results = test_rapidocr("/Users/peytonrivers/Desktop/small5.png")
print(f"results: {results}")"""

"""image = Image.open("/Users/peytonrivers/Desktop/Screenshot 2026-10-20 at 12.26.18 PM.png.png")
buffer = io.BytesIO()

image.save(buffer, format="PNG")
decoded_bytes = buffer.getvalue()
encoded_bytes1 = base64.b64encode(decoded_bytes).decode("utf-8")
data = {"image_input": encoded_bytes1, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
response = requests.post("http://127.0.0.1:8000/image_process", json=data)
state["total_omniparser_calls"] += 1
print(f"total omniparser calls: {state['total_omniparser_calls']}")
response = response.json()
boxes_details1 = response["boxes_details"]

image = Image.open("/Users/peytonrivers/Desktop/test23.png")
image.show()
buffer = io.BytesIO()
image.save(buffer, format="PNG")
decoded_bytes = buffer.getvalue()
encoded_bytes2 = base64.b64encode(decoded_bytes).decode("utf-8")
data = {"image_input": encoded_bytes2, "box_threshold": 0.05, "iou_threshold": 0.10, "use_paddleocr": True, "imgsz": 640}
response = requests.post("http://127.0.0.1:8000/image_process", json=data)
state["total_omniparser_calls"] += 1
print(f"total omniparser calls: {state['total_omniparser_calls']}")
response = response.json()
boxes_details2 = response["boxes_details"]

encoded_bytes = pixel_image_cropping(encoded_bytes1=encoded_bytes1, encoded_bytes2=encoded_bytes2)
encoded_bytes, boxes_details = expand_image(encoded_bytes=encoded_bytes)
print(f"boxes details: {boxes_details}")
decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
buffer = io.BytesIO(decoded_bytes)
image = Image.open(buffer)
image.show()

image = Image.open("/Users/peytonrivers/Desktop/test24.png")
buffer = io.BytesIO()

image.save(buffer, format="PNG")
decoded_bytes = buffer.getvalue()
encoded_bytes1 = base64.b64encode(decoded_bytes).decode("utf-8")
encoded_bytes, boxes_details = expand_image(encoded_bytes1)
decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
buffer = io.BytesIO(decoded_bytes)
image = Image.open(buffer)
image.show()
print(f"boxes details: {boxes_details}")
print("--------------------------------------------------------------")

image = Image.open("/Users/peytonrivers/Desktop/test25.png")
buffer = io.BytesIO()

image.save(buffer, format="PNG")
decoded_bytes = buffer.getvalue()
encoded_bytes1 = base64.b64encode(decoded_bytes).decode("utf-8")
encoded_bytes, boxes_details = expand_image(encoded_bytes1)
decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
buffer = io.BytesIO(decoded_bytes)
image = Image.open(buffer)
image.show()
print(f"boxes details: {boxes_details}")
print("--------------------------------------------------------------")

image = Image.open("/Users/peytonrivers/Desktop/test26.png")
buffer = io.BytesIO()

image.save(buffer, format="PNG")
decoded_bytes = buffer.getvalue()
encoded_bytes1 = base64.b64encode(decoded_bytes).decode("utf-8")
encoded_bytes, boxes_details = expand_image(encoded_bytes1)
decoded_bytes = base64.b64decode(encoded_bytes.encode("utf-8"))
buffer = io.BytesIO(decoded_bytes)
image = Image.open(buffer)
image.show()
print(f"boxes details: {boxes_details}")
print("--------------------------------------------------------------")"""