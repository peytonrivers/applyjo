# LangGraph Agent to start the Application
"""
    1. Open the URL
    2. 404 error or Timeout
        - break & set the url to inactive
    3. Track Domain inside of url
    4. Find Apply Button
        - HTML Scraping
        - Looking for buttons as well
    5. Click Apply with playwright apply tool
        - If 404 Error or Timeout
            - break & set the url to inactive
        - If Not the same Domain
            - break & est the url to inactive
    6. Send to Recognition Tool
"""

from typing import TypedDict, Literal, Annotated
from pydantic import BaseModel
from datetime import datetime, timezone
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage, SystemMessage, AIMessage, HumanMessage, ToolMessage
from playwright.sync_api import Locator

class FormsAction(TypedDict):
    action: Literal[
        "fill_text",
        "choose_options",
        "check_boxes",
        "click_button",
        "click_and_expand",
        "click_and_screenshot",
        "upload_resume",
        "upload_cover_letter",
        "need_more_content",
        "screenshot",
        "skip"
    ]
    answer_text: str | None
    option_answer_index: list[int] | None
    needs_options: bool
    needs_children_elements: bool
    needs_sister_elements: bool
    needs_parent_elements: bool
    element_done: bool
    reason: Annotated[str, "Maximum 5 words."]

class AnswerItem(TypedDict):
    icon: int | str
    answer_type: Literal["fill", "click"]
    answer_text: str
    reason: Annotated[str, "Maximum 5 words."]

class ExtraStepsProcess(TypedDict):
    action: str
    current_question: str
    action_type: str | None
    icon: int | None
    current_option: int | None
    desired_option: int | None
    current_text: str | None
    desired_text: str | None
    total_options: int | None
    list_text: list[str] | None
    desired_date: str | None
    left_arrow: int | None
    image1: bool | None
    image2: bool | None

class ReviewQuickProcess(TypedDict):
    action: str | None
    icon: int | None
    complete: bool

class QuickSelectProcess(TypedDict):
    desired_option: int | None
    list_text: list[str] | None
    reason: str

class QuickSearchProcess(TypedDict):
    list_text: list[str]

class SetupSelectProcess(TypedDict):
    action: str
    icon: list[int] | None
    reason: str

class FindIcon(TypedDict):
    icon: int
    icon_reason: Annotated[str, "Maximum 5 words."]

class QuestionProcess(TypedDict):
    items: list[list]
    error: str | None
    add_option: bool | None

class ReviewQuestionProcess(TypedDict):
    decision: str
    reason: str

class ReviewClickAndViewProcess(TypedDict):
    click_and_view_status: Literal["complete", "more_questions", "incorrect"]

class SearchProcess(TypedDict):
    action: str | None
    current_option: int | None
    option_choice: int | None
    all_options: list[str]

class ReviewSearchProcess(TypedDict):
    action: str | None
    icon: int | None
    reason: str
    next_text: str | None

class CompleteSearchProcess(TypedDict):
    action: str | None
    icon: int | None
    complete: bool

class SignupProcess(TypedDict):
    input_indexes: list[int] | None
    input_indexes_reason: str
    radio_indexes: list[int] | None
    radio_indexes_reason: str
    checkbox_indexes: list[int] | None
    checkbox_indexes_reason: str
    select_indexes: list[int] | None
    select_indexes_reason: str
    datalist_indexes: list[int] | None
    datalist_indexes_reason: str
    follow_through_element: int | None
    follow_through_reason: str

class ApplyProcess(TypedDict):
    icon: int | None
    reason: str

class DecidePage(TypedDict):
    action: Literal["forms", "wait", "complete"]
    action_reason: Annotated[str, "Maximum 5 words."]

class WaitProcess(TypedDict):
    action: str
    reason: str

class MultipleQuestionItem(TypedDict):
    label_text: str | None
    index: int | None


class MultipleQuestionGrouping(TypedDict):
    question: str
    grouping: str | None
    options: list[MultipleQuestionItem]


class MultipleQuestion(TypedDict):
    questions: list[str] | None
    needs_custom_grouping: bool
    custom_grouping: list[MultipleQuestionGrouping] | None

class AllElementsItem(TypedDict):
    question: str 
    index: int

class AllElementsGrouping(TypedDict):
    question: str
    option: list[AllElementsItem]


class AllElements(TypedDict):
    custom_grouping: list[AllElementsGrouping]
    follow_through_element: int | None
    follow_through_reason: Annotated[str, "Maximum 5 words."]

class ClickAction(TypedDict):
    action: Literal["apply", "signup", "error"]
    index_number: int | None
    reason: Annotated[str, "Maximum 5 words."]

class CurrentPage(TypedDict):
    page: str | None
    url: str | None
    browser: str | None

class MiddlePageDecision(TypedDict):
    action: Literal["apply", "signup", "forms", "cookies", "other", "error"]
    action_reason: Annotated[str, "Maximum 5 words."]

class NewCookiesProcess(TypedDict):
    width: float
    height: float
    reason: Annotated[str, "Maximum 5 words."]

class CookiesProcess(TypedDict):
    icon: int | None
    reason: str

class PageAction(TypedDict):
    action: Literal[
        "fill_text",
        "click",
        "check_box",
        "select_option",
        "upload_resume",
        "upload_cover_letter",
        "skip"
    ]
    element_index: int | None
    answer: str | None
    reason: Annotated[str, "Maximum 5 words."]

class ReviewWorkdaySearchProcess(TypedDict):
    multiple_pages: bool
    icon: int | None
    complete: bool

class AITokens(TypedDict):
    tracker: int
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    total_cost: float

class PageDecision(TypedDict):
    actions_to_take: list[PageAction]
    page_status: Literal[
        "continue",
        "finished",
        "need_more_context",
        "error"
    ]
    follow_through_element: int | None
    reason: str

class MarkdownProcess(TypedDict):
    action: str | None
    icon: int | None
    text: int | None
    list_text: list[str] | None
    current_question: int | None
    current_option: int | None
    option_choice: int | None

class DropdownProcess(TypedDict):
    action: str
    icon: int | None
    complete: bool | None
    reopen: bool | None
    arrow_status: bool | None
    current_option: int | None
    desired_option: int | None
    total_options: int | None
    current_text: str | None
    desired_text: str | None
    action_text: str | None
    list_text: list[str] | None
    move_down: bool | None
    reason: str

class SearchProcess(TypedDict):
    action: str
    icon: int | None
    current_option: int | None
    desired_option: int | None
    current_text: str | None
    desired_text: str | None
    total_options: int | None
    current_text: str | None
    move_up: bool | None
    typed_search: bool | None
    reason: str

class FindResumeProcess(TypedDict):
    action: str
    icon: int

class QuickSearchOptions(TypedDict):
    search_options: list[str]

class CheckUsedEnter(TypedDict):
    image1_options: bool
    image2_options: bool
    caused_error: bool
    backup_searches: list[str]
    icon: int
    reason: str

class ReviewMarkdownProcess(TypedDict):
    action: str | None
    icon: int | None
    complete: bool
    reason: str

class CompleteMarkdownProcess(TypedDict):
    action: str | None
    icon: int | None
    complete: bool

class QuickTimeProcess(TypedDict):
    year: int
    month: int | None
    day: int | None

class FindTimeProcess(TypedDict):
    action: str | None
    icon: int | None
    complete: bool

class ReviewFindTimeProcess(TypedDict):
    action: str | None
    icon: int | None
    image1: bool
    image2: bool

class TextTimeProcess(TypedDict):
    action: str
    icon: int | None
    calendar_type: str | None
    move_left: int | None
    spaced_out: bool | None
    date_order: list[str] | None
    day: int | None
    month: int | None
    year: int | None
    complete: bool | None
    reason: str

class ReviewTimeProcess(TypedDict):
    text_inputted: bool
    image1: bool | None
    image2: bool | None
    complete: bool

class CalendarTimeProcess(TypedDict):
    action: str | None
    icon: int | None
    current_day: int
    current_month: int
    current_year: int
    desired_day: int
    desired_month: int
    desired_year: int 
    image1: bool
    image2: bool
    complete: bool
    reason: str

class VerificationProcess(TypedDict):
    verification_action: str | None
    reason: str

class EmailVerificationProcess(TypedDict):
    action: str
    link: str | None
    code: str | None
    reason: str

class PhoneVerificationProcess(TypedDict):
    action: str
    code: str | None
    reason: str

class CaptchaVerificationProcess(TypedDict):
    captcha_type: str | None
    reason: str

class CloudflareVerificationProcess(TypedDict):
    cloudflare_action: str | None
    reason: str

class QuickWorkableTimeProcess(TypedDict):
    day: int | None
    month: int | None
    year: int | None

class UserProfile(TypedDict):

    # ── Current Date ───────────────────────────────
    today_date: str

    # ── User Identity ──────────────────────────────
    first_name: str
    last_name: str
    middle_name: str | None
    preferred_name: str | None
    email: str
    password: str
    phone_number: str
    over_18: bool

    # ── Address ────────────────────────────────────
    address_line1: str | None
    address_line2: str | None
    city: str | None
    user_state: str | None
    zip_code: str | None
    country: str | None

    # ── Professional Links ─────────────────────────
    linkedin_url: str | None
    github_url: str | None
    portfolio_url: str | None

    # ── Work Experience ────────────────────────────
    work_experience: list[dict]

    # ── Education ──────────────────────────────────
    education: list[dict]

    # ── Documents ──────────────────────────────────
    resume_text: str
    cover_letter_text: str

    # ── Employment Preferences ─────────────────────
    minimum_salary: int | None
    maximum_salary: int | None
    available_start_date: str | None
    willing_to_relocate: bool | None
    willing_to_travel: bool | None
    travel_percentage: int | None
    willing_to_work_weekends: bool | None
    willing_to_work_evenings: bool | None
    willing_to_work_overtime: bool | None
    willing_to_work_holidays: bool | None
    willing_to_work_flexible_shifts: bool | None

    # ── Work Eligibility ───────────────────────────
    us_citizen: bool | None
    work_authorized: bool | None
    requires_sponsorship: bool | None
    requires_future_sponsorship: bool | None

    # ── Employment Screening ───────────────────────
    willing_background_check: bool | None
    willing_drug_screening: bool | None
    willing_fingerprinting: bool | None

    # ── Government Employment ──────────────────────
    interested_government_employment: bool | None
    government_employee: bool | None
    government_contractor: bool | None
    selective_service: str | None
    veterans_preference: str | None

    # ── Security Clearance ─────────────────────────
    has_security_clearance: bool | None
    security_clearance_level: str | None
    other_security_clearance: str | None

    # ── Legal Agreements ───────────────────────────
    has_nda: bool | None
    nda_explanation: str | None
    has_non_compete: bool | None
    non_compete_explanation: str | None

    # ── Demographic Information ────────────────────
    gender: dict | None
    ethnicity: dict | None
    veteran: dict | None
    disability: dict | None

    # ── Additional Information ─────────────────────
    extra_professional_information: str | None
    extra_security_information: str | None

    # ── Job Application Information ────────────────
    job_source: str
    has_account: bool
    company_name: str | None
    company_position: str | None

    # ── User Emails ────────────────
    user_emails: list[dict] | None

class ApplicationState(TypedDict):

    # ── User Profile ───────────────────────────────
    user_id: str
    user_profile: UserProfile
    application_start_time: datetime

    # ── Job Info ───────────────────────────────────
    url: str
    company_name: str
    company_position: str

    # ── Forms Loop ─────────────────────────────────
    total_pages: int | None

    # ── Signup ─────────────────────────────────────
    verification_code: str | None

    # ── Routing ────────────────────────────────────
    current_page: CurrentPage
    browser: str
    context: str
    leaving_reason: str | None
    final_action: str | None

    # ── Date ───────────────────────────────────────
    date: str

    # ── Process Tracking ───────────────────────────
    total_ai_calls: int
    total_omniparser_calls: int

    # ── Application Processes ──────────────────────
    element_action: FormsAction

    previous_action: Literal[
        "apply",
        "signup",
        "forms",
        "cookies",
        "verification",
        "other",
        "error"
    ] | None

    signup_process: SignupProcess
    apply_process: ApplyProcess
    decide_page: DecidePage
    cookies_response: CookiesProcess
    new_cookies_response: NewCookiesProcess

    # -- Verification Process ─────────────────────────
    verification_action: str | None

    # ── Page Information ───────────────────────────
    front_page: str
    body_text: str
    ai_decision: ClickAction

    # ── Page Elements ──────────────────────────────
    all_elements: list[dict]
    all_elements_clickables: Locator

    follow_through_element: dict
    follow_through_reason: str

    radio_elements: list[dict]
    radio_elements_clickables: Locator

    checkbox_elements: list[dict]
    checkbox_elements_clickables: Locator

    select_elements: list[dict]
    select_elements_clickables: Locator

    datalist_elements: list[dict]
    datalist_elements_clickables: Locator

    # ── Full Page AI Forms Agent ───────────────────
    page_decision: PageDecision | None
    forms_done: bool
    forms_error: bool
    needs_more_context: bool

    # ── Token / Cost Tracking ──────────────────────
    token_usage: AITokens

    # ── Wait ───────────────────────────────────────
    wait_action: str
    wait_tracker: int

    # ── AI Action ──────────────────────────────────
    action: str
    verification_action: str
    signup_action: str

    # ── Submit ─────────────────────────────────────
    submit_element: dict | None
    temporary_submit_element: dict | None

    # ── Click and View ─────────────────────────────
    click_and_view_count: int
    current_click_and_view_count: int
    click_and_view_index: int | None
    click_and_view_elements: list[dict]
    click_and_view_questions: list | None
    temporary_click_and_view_index: int | None
    temporary_click_and_view_elements: list[dict]

    # ── Messages ───────────────────────────────────
    company_name: str | None
    company_position: str | None
    messages: Annotated[list[AnyMessage], add_messages]

def convert_to_system(state: ApplicationState):
    user_id = state["user_id"]
    first_name = state["first_name"]
    last_name = state["last_name"]
    preferred_name = state["preferred_name"]
    phone_number = state["phone_number"]
    email = state["email"]

    address_line1 = state["address_line1"]
    address_line2 = state["address_line2"]
    city = state["city"]
    user_state = state["user_state"]
    zip_code = state["zip_code"]
    country = state["country"]

    work_authorized = state["work_authorized"]
    requires_sponsorship = state["requires_sponsorship"]
    veteran = state["veteran"]
    disability = state["disability"]

    linkedin_url = state["linkedin_url"]
    github_url = state["github_url"]
    portfolio_url = state["portfolio_url"]

    resume_text = state["resume_text"]
    cover_letter_text = state["cover_letter_text"]

    company_name = state["company_name"]
    company_position = state["company_position"]
    job_url = state["job_url"]

    system_prompt = f"""You are an AI job application assistant filling out a job application on behalf of the user.

    ## User Profile
    - Name: {first_name} {last_name}
    - Preferred Name: {preferred_name or "N/A"}
    - Email: {email}
    - Phone: {phone_number}

    ## Address
    - {address_line1}{f", {address_line2}" if address_line2 else ""}
    - {city}, {user_state} {zip_code}
    - {country}

    ## Work Eligibility
    - Authorized to work: {work_authorized}
    - Requires sponsorship: {requires_sponsorship}
    - Veteran: {veteran}
    - Disability: {disability}

    ## Links
    - LinkedIn: {linkedin_url or "N/A"}
    - GitHub: {github_url or "N/A"}
    - Portfolio: {portfolio_url or "N/A"}

    ## Job
    - Company: {company_name}
    - Position: {company_position}
    - URL: {job_url}

    ## Resume
    {resume_text}

    ## Cover Letter
    {cover_letter_text or "N/A"}

    Use this information to accurately answer all questions in the job application.
    Always prefer the exact values provided. If a field is N/A, leave it blank or skip it.
    """
    state["messages"] = [SystemMessage(content=system_prompt)]

    return state

    

    
class ApplyClassification(TypedDict):
    your: str
    button_found: bool | None
    need_ai_to_find_button: bool | None
    link_follow_through: bool | None

class RecognitionClassification(TypedDict):
    your: str
    link_follow_through: bool | None
    intent: Literal["apply", "recognition", "signup", "forms"] | None

class SignupClassification(TypedDict):
    your: str
    verification_code: str | None
    link_follow_through: bool | None


class FormsClassification(TypedDict):
    your: str
    questions_total: int | None
    current_questions_done: int | None
    link_follow_through: bool | None