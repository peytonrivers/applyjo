/* ============================================================
   APPLYJO SETTINGS
   ============================================================ */

(() => {
  "use strict";

  const API_URL = "/api";

  async function apiFetch(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      credentials: "include",
    });

    if (response.status === 401) {
      const refreshResponse = await fetch(
        `${API_URL}/auth/refresh`,
        {
          method: "POST",
          credentials: "include",
        }
      );

      if (refreshResponse.ok) {
        return fetch(url, {
          ...options,
          credentials: "include",
        });
      }

      window.location.href = "index.html";
      return null;
    }

    return response;
  }

  /* ============================================================
     API REQUESTS
     ============================================================ */

  async function request(path, options = {}) {
    const response = await apiFetch(
      `${API_URL}${path}`,
      options
    );

    if (!response) {
      throw new Error(
        "Session expired. Please sign in again."
      );
    }

    if (!response.ok) {
      let message =
        `Request failed (${response.status}). Please try again.`;

      try {
        const result = await response.json();

        if (typeof result.detail === "string") {
          message = result.detail;
        }
      } catch {
        // Use the default error message.
      }

      throw new Error(message);
    }

    return response.status === 204
      ? null
      : response.json();
  }

  /* ============================================================
     LOADING SCREEN
     ============================================================ */

  const loadingCard = document.getElementById(
    "settingsLoading"
  );

  const settingsContent = document.getElementById(
    "settingsContent"
  );

  const retryButton = document.getElementById(
    "retryProfile"
  );

  let loading = false;
  let initialized = false;

  /* ============================================================
     RETRIEVE SUBSCRIPTION PLANS
     ============================================================ */

  async function loadCatalog() {
    try {
      const response = await fetch(
        `${API_URL}/checkout/plans`,
        {
          credentials: "include",
          cache: "no-store",
          signal: AbortSignal.timeout(15000),
        }
      );

      if (!response.ok) {
        throw new Error(
          "Plan catalog unavailable"
        );
      }

      const result = await response.json();

      const plans = Array.isArray(result)
        ? result
        : result?.plans;

      if (
        !Array.isArray(plans) ||
        !plans.length
      ) {
        throw new Error(
          "No plans available"
        );
      }

      for (const plan of plans) {
        if (
          typeof plan.plan_name !== "string" ||
          !Number.isInteger(plan.price_cents) ||
          plan.price_cents < 0 ||
          !Number.isInteger(plan.weekly_swipe_limit) ||
          plan.weekly_swipe_limit < 1 ||
          plan.currency !== "usd" ||
          plan.billing_interval !== "month"
        ) {
          throw new Error("Invalid plan");
        }
      }

      return plans.slice().sort(
        (a, b) => a.price_cents - b.price_cents
      );

    } catch {
      return null;
    }
  }

  /* ============================================================
     RENDER SUBSCRIPTION PLANS
     ============================================================ */

  function renderCatalog(plans) {
    const grid = document.getElementById(
      "settingsPlanGrid"
    );

    const status = document.getElementById(
      "planCatalogStatus"
    );

    if (!grid || !status) return;

    grid.replaceChildren();

    if (!plans) {
      status.textContent =
        "Available plans could not be loaded. Please try again later.";

      return;
    }

    for (const plan of plans) {
      const card = document.createElement(
        "article"
      );

      card.className = "plan-option";

      const title = document.createElement(
        "h3"
      );

      title.textContent = plan.plan_name;

      const allowance = document.createElement(
        "p"
      );

      allowance.textContent =
        `${plan.weekly_swipe_limit} job applications per week.`;

      const price = document.createElement(
        "p"
      );

      price.className = "plan-price";

      const amount = document.createElement(
        "strong"
      );

      amount.textContent =
        new Intl.NumberFormat("en-US", {
          style: "currency",
          currency: plan.currency,
        }).format(plan.price_cents / 100);

      price.append(
        amount,
        " / month"
      );

      card.append(
        title,
        allowance,
        price
      );

      grid.append(card);
    }
  }

  /* ============================================================
     INITIAL PAGE LOADING
     ============================================================ */

  async function load() {
    if (loading || initialized) return;

    loading = true;

    retryButton.hidden = true;

    document.getElementById(
      "settingsSpinner"
    ).hidden = false;

    document.getElementById(
      "settingsLoadingTitle"
    ).textContent = "Loading settings...";

    document.getElementById(
      "settingsStatus"
    ).textContent =
      "Preparing your account details, subscription, and preferences.";

    loadingCard.setAttribute(
      "role",
      "status"
    );

    settingsContent.setAttribute(
      "aria-busy",
      "true"
    );

    try {
      const result = await request(
        "/settings/profile",
        {
          cache: "no-store",
          signal: AbortSignal.timeout(20000),
        }
      );

      const data = result?.profile || result;

      if (
        !data ||
        typeof data !== "object" ||
        Array.isArray(data) ||
        typeof data.email !== "string"
      ) {
        throw new Error(
          "Invalid profile"
        );
      }

      const plans = await loadCatalog();

      /* MOUNT SETTINGS HTML */

      settingsContent.replaceChildren(
        document.getElementById(
          "settingsTemplate"
        ).content.cloneNode(true)
      );

      /* POPULATE USER INFORMATION */

      initializeSettings(data);

      /* POPULATE SUBSCRIPTION PLANS */

      renderCatalog(plans);

      initialized = true;

      /* REVEAL SETTINGS PAGE */

      settingsContent.hidden = false;

      settingsContent.removeAttribute(
        "inert"
      );

      document.getElementById(
        "settingsProfileLink"
      ).hidden = false;

      loadingCard.hidden = true;

    } catch (error) {
      settingsContent.replaceChildren();

      settingsContent.hidden = true;

      document.getElementById(
        "settingsSpinner"
      ).hidden = true;

      document.getElementById(
        "settingsLoadingTitle"
      ).textContent =
        "Unable to load settings";

      document.getElementById(
        "settingsStatus"
      ).textContent =
        "We couldn't load your account details. Please try again.";

      loadingCard.setAttribute(
        "role",
        "alert"
      );

      retryButton.hidden = false;

      console.error(
        "Unable to initialize settings:",
        error
      );

    } finally {
      loading = false;

      settingsContent.setAttribute(
        "aria-busy",
        "false"
      );
    }
  }

  retryButton.addEventListener(
    "click",
    load
  );

  /* ============================================================
     INITIALIZE SETTINGS CONTENT

     All elements below are retrieved only after
     the authenticated profile request succeeds.
     ============================================================ */

  function initializeSettings(initialProfile) {

    const $ = (id) =>
      document.getElementById(id);

    const forms = [
      ...document.querySelectorAll(
        ".settings-form"
      ),
    ];

    const workExperienceContainer = $(
      "work-experience-container"
    );

    const educationContainer = $(
      "education-container"
    );

    const showWorkButton = $(
      "show-work-experience"
    );

    const continueWorkButton = $(
      "continue-work-experience"
    );

    const workExperienceDiv = $(
      "work-experience"
    );

    const showEducationButton = $(
      "show-education"
    );

    const continueEducationButton = $(
      "continue-education"
    );

    const educationDiv = $(
      "education"
    );

    const MAX_WORK_EXPERIENCE = 7;
    const MAX_EDUCATION = 7;
    const MAX_FILE_SIZE = 5 * 1024 * 1024;

    let workEntryId = 0;
    let educationEntryId = 0;

    let profile = initialProfile;
    let opened = null;
    let dirty = false;
    let saving = false;
    let toastTimer;

    /* ============================================================
       FIELD MAPPINGS
       ============================================================ */

    const aliases = {
      firstName: "first_name",
      lastName: "last_name",
      middleName: "middle_name",
      preferredName: "preferred_name",
      phoneNumber: "phone_number",
      over18: "over_18",
      addressLine1: "address_line1",
      addressLine2: "address_line2",
      state: "user_state",
      zipCode: "zip_code",
      linkedinUrl: "linkedin_url",
      githubUrl: "github_url",
      portfolioUrl: "portfolio_url",
    };

    const bools = new Set([
      "over_18",
      "willing_to_relocate",
      "willing_to_travel",
      "willing_to_work_weekends",
      "willing_to_work_evenings",
      "willing_to_work_overtime",
      "willing_to_work_holidays",
      "willing_to_work_flexible_shifts",
      "us_citizen",
      "work_authorized",
      "requires_sponsorship",
      "requires_future_sponsorship",
      "willing_background_check",
      "willing_drug_screening",
      "willing_fingerprinting",
      "interested_government_employment",
      "government_employee",
      "government_contractor",
      "has_security_clearance",
      "has_nda",
      "has_non_compete",
    ]);

    /* ============================================================
       GENERAL HELPERS
       ============================================================ */

    function visible(element, show) {
      if (!element) return;

      element.hidden = !show;

      element.classList.toggle(
        "hidden",
        !show
      );
    }

    function formFor(section) {
      return forms.find(
        (form) =>
          form.dataset.section === section
      );
    }

    function notify(message) {
      clearTimeout(toastTimer);

      const toast = $("settingsToast");

      if (!toast) {
        alert(message);
        return;
      }

      toast.textContent = message;

      visible(toast, true);

      toastTimer = setTimeout(() => {
        visible(toast, false);
      }, 4500);
    }

    function normalizeURL(value) {
      value = String(
        value || ""
      ).trim();

      if (!value) return "";

      if (
        !/^[a-z][a-z0-9+.-]*:/i.test(value)
      ) {
        value = "https://" + value;
      }

      return value;
    }

    function localDate() {
      const date = new Date();

      const year = date.getFullYear();

      const month = String(
        date.getMonth() + 1
      ).padStart(2, "0");

      const day = String(
        date.getDate()
      ).padStart(2, "0");

      return `${year}-${month}-${day}`;
    }

    /* ============================================================
       DATE VALIDATION
       ============================================================ */

    function setupDateValidation(
      startInput,
      endInput
    ) {
      function validateDates() {
        endInput.setCustomValidity("");

        if (
          !endInput.disabled &&
          startInput.value &&
          endInput.value &&
          endInput.valueAsNumber <
            startInput.valueAsNumber
        ) {
          endInput.setCustomValidity(
            "End date cannot be before the start date."
          );
        }
      }

      return validateDates;
    }

    /* ============================================================
       UPDATE WORK EXPERIENCE SECTION
       ============================================================ */

    function updateWorkExperienceSection() {
      const cards =
        workExperienceContainer.querySelectorAll(
          ".work-card"
        );

      const count = cards.length;

      cards.forEach((card, index) => {
        card.querySelector(
          ".entry-title"
        ).textContent =
          `Work Experience ${index + 1}`;
      });

      visible(
        showWorkButton,
        count === 0
      );

      visible(
        workExperienceDiv,
        count > 0
      );

      continueWorkButton.disabled =
        count >= MAX_WORK_EXPERIENCE;

      continueWorkButton.textContent =
        count >= MAX_WORK_EXPERIENCE
          ? "Maximum Work Experience Added"
          : "+ Add More Work Experience";
    }

    /* ============================================================
       CREATE WORK EXPERIENCE
       ============================================================ */

    function createWorkExperience() {
      const count =
        workExperienceContainer.querySelectorAll(
          ".work-card"
        ).length;

      if (
        count >= MAX_WORK_EXPERIENCE
      ) return;

      const id = ++workEntryId;

      const card = document.createElement(
        "div"
      );

      card.className = "work-card";

      card.innerHTML = `
        <div class="entry-header">

          <h3 class="entry-title">
            Work Experience ${count + 1}
          </h3>

          <button
            type="button"
            class="remove-entry"
          >
            Remove
          </button>

        </div>

        <div class="field">

          <label for="company-${id}">
            Company Name
          </label>

          <input
            type="text"
            id="company-${id}"
            name="company"
            class="field-input"
            placeholder="Google"
            required
          />

        </div>

        <div class="field">

          <label for="position-${id}">
            Job Title
          </label>

          <input
            type="text"
            id="position-${id}"
            name="position"
            class="field-input"
            placeholder="Software Engineer"
            required
          />

        </div>

        <div class="field">

          <label for="work-start-${id}">
            Start Date
          </label>

          <input
            type="date"
            id="work-start-${id}"
            name="work_start_date"
            class="field-input"
            required
          />

        </div>

        <div class="field">

          <label for="work-end-${id}">
            End Date
          </label>

          <input
            type="date"
            id="work-end-${id}"
            name="work_end_date"
            class="field-input"
            required
          />

        </div>

        <div class="checkbox-field">

          <input
            type="checkbox"
            id="currently-working-${id}"
            name="currently_working"
          />

          <label for="currently-working-${id}">
            I currently work here
          </label>

        </div>

        <div class="field full-width">

          <label for="description-${id}">
            Job Description / Responsibilities

            <span class="optional-label">
              (Optional)
            </span>

          </label>

          <textarea
            id="description-${id}"
            name="description"
            class="field-input"
            placeholder="Describe your responsibilities and accomplishments..."
          ></textarea>

        </div>
      `;

      const startDate = card.querySelector(
        '[name="work_start_date"]'
      );

      const endDate = card.querySelector(
        '[name="work_end_date"]'
      );

      const currentlyWorking =
        card.querySelector(
          '[name="currently_working"]'
        );

      const validateDates =
        setupDateValidation(
          startDate,
          endDate
        );

      startDate.addEventListener(
        "change",
        validateDates
      );

      endDate.addEventListener(
        "change",
        validateDates
      );

      currentlyWorking.addEventListener(
        "change",
        () => {
          if (currentlyWorking.checked) {
            endDate.value = "";
            endDate.disabled = true;
            endDate.required = false;

          } else {
            endDate.disabled = false;
            endDate.required = true;
          }

          validateDates();
        }
      );

      card.querySelector(
        ".remove-entry"
      ).addEventListener(
        "click",
        () => {
          card.remove();

          dirty = true;

          updateWorkExperienceSection();
        }
      );

      workExperienceContainer.appendChild(
        card
      );

      updateWorkExperienceSection();

      return card;
    }

    /* ============================================================
       UPDATE EDUCATION SECTION
       ============================================================ */

    function updateEducationSection() {
      const cards =
        educationContainer.querySelectorAll(
          ".education-card"
        );

      const count = cards.length;

      cards.forEach((card, index) => {
        card.querySelector(
          ".entry-title"
        ).textContent =
          `Education ${index + 1}`;
      });

      visible(
        showEducationButton,
        count === 0
      );

      visible(
        educationDiv,
        count > 0
      );

      continueEducationButton.disabled =
        count >= MAX_EDUCATION;

      continueEducationButton.textContent =
        count >= MAX_EDUCATION
          ? "Maximum Education Added"
          : "+ Add More Education";
    }

    /* ============================================================
       CREATE EDUCATION
       ============================================================ */

    function createEducation() {
      const count =
        educationContainer.querySelectorAll(
          ".education-card"
        ).length;

      if (count >= MAX_EDUCATION) return;

      const id = ++educationEntryId;

      const card = document.createElement(
        "div"
      );

      card.className = "education-card";

      card.innerHTML = `
        <div class="entry-header">

          <h3 class="entry-title">
            Education ${count + 1}
          </h3>

          <button
            type="button"
            class="remove-entry"
          >
            Remove
          </button>

        </div>

        <div class="field full-width">

          <label for="school-${id}">
            School or University
          </label>

          <input
            type="text"
            id="school-${id}"
            name="school"
            class="field-input"
            placeholder="The University of North Carolina at Charlotte (Exact Name!!)"
            required
          />

        </div>

        <div class="field">

          <label for="degree-${id}">
            Degree Type
          </label>

          <select
            id="degree-${id}"
            name="degree"
            class="field-input"
            required
          >

            <option value="" disabled selected>
              Select degree
            </option>

            <option value="High School Diploma">
              High School Diploma
            </option>

            <option value="GED">
              GED
            </option>

            <option value="Associate Degree">
              Associate Degree
            </option>

            <option value="Bachelor's Degree">
              Bachelor's Degree
            </option>

            <option value="Master's Degree">
              Master's Degree
            </option>

            <option value="Doctorate">
              Doctorate
            </option>

            <option value="Professional Degree">
              Professional Degree
            </option>

            <option value="Trade or Technical School">
              Trade or Technical School
            </option>

            <option value="Other">
              Other
            </option>

          </select>

        </div>

        <div class="field">

          <label for="major-${id}">
            Major / Field of Study
          </label>

          <input
            type="text"
            id="major-${id}"
            name="major"
            class="field-input"
            placeholder="Computer Science"
            required
          />

        </div>

        <div class="field">

          <label for="school-start-${id}">
            Start Date
          </label>

          <input
            type="date"
            id="school-start-${id}"
            name="school_start_date"
            class="field-input"
            required
          />

        </div>

        <div class="field">

          <label
            for="school-end-${id}"
            class="school-end-label"
          >
            Graduation / End Date
          </label>

          <input
            type="date"
            id="school-end-${id}"
            name="school_end_date"
            class="field-input"
            required
          />

        </div>

        <div class="checkbox-field">

          <input
            type="checkbox"
            id="currently-attending-${id}"
            name="currently_attending"
          />

          <label for="currently-attending-${id}">
            I currently attend this school
          </label>

        </div>

        <div class="field full-width">

          <label for="gpa-${id}">
            GPA
          </label>

          <input
            type="number"
            id="gpa-${id}"
            name="gpa"
            class="field-input"
            placeholder="3.85"
            min="0"
            step="0.01"
            required
          />

          <p class="field-help">
            Enter your GPA as reported by your school.
          </p>

        </div>

        <div class="checkbox-field">

          <input
            type="checkbox"
            id="gpa-not-applicable-${id}"
            name="gpa_not_applicable"
          />

          <label for="gpa-not-applicable-${id}">
            My school does not issue a GPA
          </label>

        </div>
      `;

      const startDate = card.querySelector(
        '[name="school_start_date"]'
      );

      const endDate = card.querySelector(
        '[name="school_end_date"]'
      );

      const endDateLabel =
        card.querySelector(
          ".school-end-label"
        );

      const currentlyAttending =
        card.querySelector(
          '[name="currently_attending"]'
        );

      const degreeInput =
        card.querySelector(
          '[name="degree"]'
        );

      const majorInput =
        card.querySelector(
          '[name="major"]'
        );

      const gpaInput = card.querySelector(
        '[name="gpa"]'
      );

      const gpaNotApplicable =
        card.querySelector(
          '[name="gpa_not_applicable"]'
        );

      const validateDates =
        setupDateValidation(
          startDate,
          endDate
        );

      startDate.addEventListener(
        "change",
        validateDates
      );

      endDate.addEventListener(
        "change",
        validateDates
      );

      currentlyAttending.addEventListener(
        "change",
        () => {
          endDateLabel.textContent =
            currentlyAttending.checked
              ? "Expected Graduation Date"
              : "Graduation / End Date";
        }
      );

      degreeInput.addEventListener(
        "change",
        () => {
          const noMajorRequired = [
            "High School Diploma",
            "GED",
          ].includes(
            degreeInput.value
          );

          majorInput.required =
            !noMajorRequired;

          majorInput.placeholder =
            noMajorRequired
              ? "Not applicable"
              : "Computer Science";
        }
      );

      gpaNotApplicable.addEventListener(
        "change",
        () => {
          if (gpaNotApplicable.checked) {
            gpaInput.value = "";
            gpaInput.disabled = true;
            gpaInput.required = false;

          } else {
            gpaInput.disabled = false;
            gpaInput.required = true;
          }
        }
      );

      card.querySelector(
        ".remove-entry"
      ).addEventListener(
        "click",
        () => {
          card.remove();

          dirty = true;

          updateEducationSection();
        }
      );

      educationContainer.appendChild(
        card
      );

      updateEducationSection();

      return card;
    }

    /* ============================================================
       PROCESS WORK EXPERIENCE
       ============================================================ */

    function processWorkExperience() {
      const results = [];

      workExperienceContainer
        .querySelectorAll(".work-card")
        .forEach((card) => {
          const company =
            card.querySelector(
              '[name="company"]'
            ).value.trim();

          const position =
            card.querySelector(
              '[name="position"]'
            ).value.trim();

          const startDate =
            card.querySelector(
              '[name="work_start_date"]'
            ).value;

          const endDate =
            card.querySelector(
              '[name="work_end_date"]'
            ).value;

          const today = localDate();

          const currentlyWorking =
            card.querySelector(
              '[name="currently_working"]'
            ).checked ||
            Boolean(
              startDate &&
              endDate &&
              startDate <= today &&
              endDate >= today
            );

          const description =
            card.querySelector(
              '[name="description"]'
            ).value.trim();

          results.push({
            company: company,

            position: position,

            start_date: startDate,

            end_date: currentlyWorking
              ? null
              : endDate,

            currently_working:
              currentlyWorking,

            description:
              description || null,
          });
        });

      return results;
    }

    /* ============================================================
       PROCESS EDUCATION
       ============================================================ */

    function processEducation() {
      const results = [];

      educationContainer
        .querySelectorAll(
          ".education-card"
        )
        .forEach((card) => {
          const school =
            card.querySelector(
              '[name="school"]'
            ).value.trim();

          const degree =
            card.querySelector(
              '[name="degree"]'
            ).value;

          const major =
            card.querySelector(
              '[name="major"]'
            ).value.trim();

          const startDate =
            card.querySelector(
              '[name="school_start_date"]'
            ).value;

          const endDate =
            card.querySelector(
              '[name="school_end_date"]'
            ).value;

          const currentlyAttending =
            card.querySelector(
              '[name="currently_attending"]'
            ).checked;

          const gpaNotApplicable =
            card.querySelector(
              '[name="gpa_not_applicable"]'
            ).checked;

          const gpa =
            card.querySelector(
              '[name="gpa"]'
            ).value;

          results.push({
            school: school,

            degree: degree,

            major: major || null,

            start_date: startDate,

            end_date: endDate,

            currently_attending:
              currentlyAttending,

            gpa: gpaNotApplicable || !gpa
              ? null
              : Number(gpa),

            gpa_not_applicable:
              gpaNotApplicable,
          });
        });

      return results;
    }

    /* ============================================================
       POPULATE WORK EXPERIENCE
       ============================================================ */

    function populateWorkExperience(
      experiences
    ) {
      workExperienceContainer
        .replaceChildren();

      if (
        !Array.isArray(experiences)
      ) {
        updateWorkExperienceSection();
        return;
      }

      for (const experience of experiences) {
        const card =
          createWorkExperience();

        if (!card) break;

        card.querySelector(
          '[name="company"]'
        ).value =
          experience.company || "";

        card.querySelector(
          '[name="position"]'
        ).value =
          experience.position || "";

        card.querySelector(
          '[name="work_start_date"]'
        ).value =
          experience.start_date || "";

        card.querySelector(
          '[name="work_end_date"]'
        ).value =
          experience.end_date || "";

        card.querySelector(
          '[name="description"]'
        ).value =
          experience.description || "";

        const currentlyWorking =
          card.querySelector(
            '[name="currently_working"]'
          );

        currentlyWorking.checked =
          Boolean(
            experience.currently_working
          );

        currentlyWorking.dispatchEvent(
          new Event("change")
        );
      }

      updateWorkExperienceSection();
    }

    /* ============================================================
       POPULATE EDUCATION
       ============================================================ */

    function populateEducation(education) {
      educationContainer.replaceChildren();

      if (!Array.isArray(education)) {
        updateEducationSection();
        return;
      }

      for (const entry of education) {
        const card = createEducation();

        if (!card) break;

        card.querySelector(
          '[name="school"]'
        ).value =
          entry.school || "";

        const degreeInput =
          card.querySelector(
            '[name="degree"]'
          );

        degreeInput.value =
          entry.degree || "";

        degreeInput.dispatchEvent(
          new Event("change")
        );

        card.querySelector(
          '[name="major"]'
        ).value =
          entry.major || "";

        card.querySelector(
          '[name="school_start_date"]'
        ).value =
          entry.start_date || "";

        card.querySelector(
          '[name="school_end_date"]'
        ).value =
          entry.end_date || "";

        const attending =
          card.querySelector(
            '[name="currently_attending"]'
          );

        attending.checked =
          Boolean(
            entry.currently_attending
          );

        attending.dispatchEvent(
          new Event("change")
        );

        card.querySelector(
          '[name="gpa"]'
        ).value =
          entry.gpa ?? "";

        const noGPA = card.querySelector(
          '[name="gpa_not_applicable"]'
        );

        noGPA.checked =
          Boolean(
            entry.gpa_not_applicable ||
            entry.gpa === null
          );

        noGPA.dispatchEvent(
          new Event("change")
        );
      }

      updateEducationSection();
    }

    /* ============================================================
       DOCUMENT VALIDATION
       ============================================================ */

    function validateDocument(file) {
      if (!file) return false;

      if (file.size > MAX_FILE_SIZE) {
        notify(
          "Files must be 5 MB or smaller."
        );

        return false;
      }

      if (
        !/\.(pdf|doc|docx)$/i.test(
          file.name
        )
      ) {
        notify(
          "Please select a PDF or Word document."
        );

        return false;
      }

      return true;
    }

    /* ============================================================
       RENDER USER PROFILE
       ============================================================ */

    function renderHeader() {
      const firstName =
        profile.first_name || "";

      const lastName =
        profile.last_name || "";

      const fullName = [
        firstName,
        lastName,
      ].filter(Boolean).join(" ");

      const initials = (
        firstName.charAt(0) +
        lastName.charAt(0)
      ).toUpperCase() ||
        String(
          profile.email || ""
        ).charAt(0).toUpperCase();

      $("initials").textContent =
        initials;

      $("profileInitials").textContent =
        initials;

      $("profileName").textContent =
        fullName || profile.email;

      $("profileEmail").textContent =
        profile.email || "";
    }

    /* ============================================================
       FIELD VALUE HELPERS
       ============================================================ */

    function fieldName(element) {
      return aliases[element.name] ||
        element.name;
    }

    function radioValue(form, name) {
      return [
        ...form.querySelectorAll(
          'input[type="radio"]'
        ),
      ].find(
        (input) =>
          input.name === name &&
          input.checked
      )?.value;
    }

    function booleanValue(value) {
      if (value === true) return true;
      if (value === false) return false;

      if (
        ["yes", "true", "1"].includes(
          String(value).toLowerCase()
        )
      ) {
        return true;
      }

      if (
        ["no", "false", "0"].includes(
          String(value).toLowerCase()
        )
      ) {
        return false;
      }

      return null;
    }

    function formatPhone(value) {
      const digits = String(
        value || ""
      ).replace(
        /\D/g,
        ""
      ).slice(0, 10);

      if (!digits) return "";

      if (digits.length <= 3) {
        return `(${digits}`;
      }

      if (digits.length <= 6) {
        return (
          `(${digits.slice(0, 3)}) ` +
          digits.slice(3)
        );
      }

      return (
        `(${digits.slice(0, 3)}) ` +
        `${digits.slice(3, 6)}-` +
        digits.slice(6)
      );
    }

    /* ============================================================
       CONDITIONAL FIELD MANAGEMENT
       ============================================================ */

    function sync(form) {
      if (!form) return;

      const section =
        form.dataset.section;

      /* PERSONAL INFORMATION */

      if (section === "personal") {
        const race = $("race");

        const multipleRacesField =
          $("multipleRacesField");

        const multiple =
          race?.value === "multiple_races" ||
          race?.value === "two_or_more_races";

        visible(
          multipleRacesField,
          multiple
        );

        if (multipleRacesField) {
          const checkboxes = [
            ...multipleRacesField.querySelectorAll(
              'input[type="checkbox"]'
            ),
          ];

          checkboxes.forEach(
            (checkbox) => {
              checkbox.disabled = !multiple;

              checkbox.setCustomValidity("");
            }
          );

          const count = checkboxes.filter(
            (checkbox) =>
              checkbox.checked
          ).length;

          if ($("raceSelectionCounter")) {
            $("raceSelectionCounter")
              .textContent =
              `${count} races selected`;
          }

          visible(
            $("raceSelectionError"),
            multiple && count < 2
          );

          if (
            multiple &&
            count < 2 &&
            checkboxes.length
          ) {
            checkboxes[0].setCustomValidity(
              "Select at least two races."
            );
          }
        }
      }

      /* CONDITIONAL GROUPS */

      form.querySelectorAll(
        "[data-show-if]"
      ).forEach((group) => {
        const condition =
          group.dataset.showIf;

        if (!condition) return;

        const [
          name,
          expected = "yes",
        ] = condition.split("=");

        const value = radioValue(
          form,
          name.trim()
        );

        const show =
          value === expected.trim();

        visible(group, show);

        group.querySelectorAll(
          "input, select, textarea"
        ).forEach((element) => {
          element.disabled = !show;

          if (!show) {
            element.setCustomValidity("");
          }
        });
      });

      /* WORD COUNTERS */

      form.querySelectorAll(
        "textarea"
      ).forEach((textarea) => {
        const count = textarea.value
          .trim()
          .split(/\s+/)
          .filter(Boolean)
          .length;

        const counter =
          textarea.id
            ? $(
                textarea.id +
                "WordCounter"
              ) ||
              $(
                textarea.id +
                "Counter"
              )
            : null;

        if (counter) {
          const limit = Number(
            textarea.dataset.maxWords || 0
          );

          counter.textContent = limit
            ? `${count}/${limit} words`
            : `${count} words`;

          textarea.setCustomValidity(
            limit && count > limit
              ? `Please enter no more than ${limit} words.`
              : ""
          );
        }
      });

      /* DATE VALIDATION */

      form.querySelectorAll(
        ".work-card"
      ).forEach((card) => {
        setupDateValidation(
          card.querySelector(
            '[name="work_start_date"]'
          ),

          card.querySelector(
            '[name="work_end_date"]'
          )
        )();
      });

      form.querySelectorAll(
        ".education-card"
      ).forEach((card) => {
        setupDateValidation(
          card.querySelector(
            '[name="school_start_date"]'
          ),

          card.querySelector(
            '[name="school_end_date"]'
          )
        )();
      });
    }

    /* ============================================================
       POPULATE FORM
       ============================================================ */

    function populate(form) {
      if (!form || !profile) return;

      form.reset();

      const section =
        form.dataset.section;

      for (
        const element of form.elements
      ) {
        if (
          !element.name ||
          element.type === "file" ||
          element.type === "submit" ||
          element.type === "button" ||
          element.closest(
            ".work-card, .education-card"
          )
        ) {
          continue;
        }

        const name = fieldName(element);

        const value = profile[name];

        element.setCustomValidity?.("");

        if (element.type === "radio") {
          if (bools.has(name)) {
            const normalized =
              booleanValue(value);

            element.checked =
              normalized !== null &&
              booleanValue(
                element.value
              ) === normalized;

          } else {
            element.checked =
              value !== null &&
              value !== undefined &&
              String(value) ===
                element.value;
          }

          continue;
        }

        if (element.type === "checkbox") {
          if (Array.isArray(value)) {
            element.checked =
              value.includes(
                element.value
              );

          } else {
            element.checked =
              booleanValue(value) === true;
          }

          continue;
        }

        if (name === "phone_number") {
          element.value =
            formatPhone(value);

        } else {
          element.value =
            value ?? "";
        }
      }

      if (section === "skill") {
        populateWorkExperience(
          profile.work_experience
        );

        populateEducation(
          profile.school
        );

        const resumeInput = $("resume");

        const coverLetterInput =
          $("coverLetter");

        if (resumeInput) {
          resumeInput.value = "";
        }

        if (coverLetterInput) {
          coverLetterInput.value = "";
        }

        if ($("resumeFileName")) {
          $("resumeFileName").textContent =
            profile.resume_filename ||
            (
              profile.has_resume
                ? "Current resume on file"
                : "Upload your resume"
            );
        }

        if ($("coverLetterFileName")) {
          $("coverLetterFileName")
            .textContent =
            profile.cover_letter_filename ||
            (
              profile.has_cover_letter
                ? "Current cover letter on file"
                : "Upload your cover letter"
            );
        }
      }

      sync(form);
    }

    /* ============================================================
       CLOSE SETTINGS SECTION
       ============================================================ */

    function close() {
      for (const section of [
        "personal",
        "skill",
        "preferences",
        "security",
      ]) {
        visible(
          $(section + "Panel"),
          false
        );

        $(section + "Toggle")
          ?.setAttribute(
            "aria-expanded",
            "false"
          );
      }

      opened = null;
      dirty = false;
    }

    /* ============================================================
       OPEN SETTINGS SECTION
       ============================================================ */

    function open(section) {
      if (saving) {
        notify(
          "Please wait for your changes to finish saving."
        );

        return;
      }

      if (
        dirty &&
        !window.confirm(
          "Discard your unsaved changes?"
        )
      ) {
        return;
      }

      const previous = opened;

      if (previous) {
        populate(
          formFor(previous)
        );
      }

      close();

      if (previous === section) {
        return;
      }

      const form = formFor(section);

      if (!form) return;

      populate(form);

      visible(
        $(section + "Panel"),
        true
      );

      $(section + "Toggle")
        ?.setAttribute(
          "aria-expanded",
          "true"
        );

      opened = section;
      dirty = false;
    }

    /* ============================================================
       BUILD FORM PAYLOAD
       ============================================================ */

    function payload(form) {
      const result = {};

      const data = new FormData(form);

      for (
        const element of form.elements
      ) {
        if (
          !element.name ||
          element.disabled ||
          element.type === "file" ||
          element.type === "button" ||
          element.type === "submit" ||
          element.closest(
            ".work-card, .education-card"
          )
        ) {
          continue;
        }

        const originalName =
          element.name;

        const name = fieldName(element);

        if (
          Object.prototype.hasOwnProperty.call(
            result,
            name
          )
        ) {
          continue;
        }

        if (
          element.type === "checkbox"
        ) {
          const group = [
            ...form.elements,
          ].filter(
            (item) =>
              item.type === "checkbox" &&
              item.name === originalName &&
              !item.disabled
          );

          if (
            group.length > 1 ||
            originalName === "multiple_races"
          ) {
            result[name] = group
              .filter(
                (item) => item.checked
              )
              .map(
                (item) => item.value
              );

          } else {
            result[name] =
              element.checked;
          }

          continue;
        }

        let value = data.get(
          originalName
        );

        if (value === null) {
          result[name] = null;
          continue;
        }

        value = String(value).trim();

        if (bools.has(name)) {
          result[name] =
            booleanValue(value);

        } else if (
          name === "phone_number"
        ) {
          result[name] =
            value.replace(/\D/g, "");

        } else if (
          element.type === "number"
        ) {
          result[name] = value
            ? Number(value)
            : null;

        } else {
          result[name] =
            value || null;
        }
      }

      return result;
    }

    /* ============================================================
       SAVE SETTINGS
       ============================================================ */

    async function save(form) {
      if (saving) return;

      const section =
        form.dataset.section;

      sync(form);

      if (section === "personal") {
        const firstName = $("firstName");

        const lastName = $("lastName");

        const phoneInput =
          $("phoneNumber");

        if (firstName) {
          firstName.setCustomValidity(
            /^[A-Za-z]+$/.test(
              firstName.value.trim()
            )
              ? ""
              : "Please enter a valid first name."
          );
        }

        if (lastName) {
          lastName.setCustomValidity(
            /^[A-Za-z]+$/.test(
              lastName.value.trim()
            )
              ? ""
              : "Please enter a valid last name."
          );
        }

        if (phoneInput) {
          phoneInput.setCustomValidity(
            /^\d{10}$/.test(
              phoneInput.value.replace(
                /\D/g,
                ""
              )
            )
              ? ""
              : "Please enter a valid 10-digit phone number."
          );
        }
      }

      if (section === "skill") {
        for (const id of [
          "resume",
          "coverLetter",
        ]) {
          const input = $(id);

          if (!input) continue;

          const existing =
            id === "resume"
              ? profile.has_resume
              : profile.has_cover_letter;

          input.required = !existing;
        }
      }

      if (!form.reportValidity()) {
        return;
      }

      const data = payload(form);

      let options = {
        method: "PATCH",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify(data),
      };

      /* ==========================================================
         APPLICATION PROFILE MULTIPART REQUEST
         ========================================================== */

      if (section === "skill") {
        const body = new FormData();

        for (const key of [
          "linkedin_url",
          "github_url",
          "portfolio_url",
        ]) {
          const value = normalizeURL(
            data[key]
          );

          if (value) {
            try {
              const url = new URL(value);

              if (
                !["http:", "https:"].includes(
                  url.protocol
                )
              ) {
                throw new Error();
              }

            } catch {
              notify(
                "Enter a valid professional URL."
              );

              return;
            }
          }

          body.append(
            key,
            value
          );
        }

        body.append(
          "extra_professional_information",
          data.extra_professional_information ||
            ""
        );

        body.append(
          "work_experience",
          JSON.stringify(
            processWorkExperience()
          )
        );

        body.append(
          "school",
          JSON.stringify(
            processEducation()
          )
        );

        /* OPTIONAL DOCUMENT REPLACEMENTS */

        for (const id of [
          "resume",
          "coverLetter",
        ]) {
          const file = $(id).files[0];

          if (!file) {
            const existingDocument =
              id === "resume"
                ? profile.has_resume
                : profile.has_cover_letter;

            if (!existingDocument) {
              notify(
                id === "resume"
                  ? "Please upload your resume."
                  : "Please upload your cover letter."
              );

              return;
            }

            continue;
          }

          if (!validateDocument(file)) {
            return;
          }

          body.append(
            id === "resume"
              ? "resume"
              : "cover_letter",

            file
          );
        }

        options = {
          method: "PATCH",
          body: body,
        };
      }

      /* ==========================================================
         PREVENT DUPLICATE SUBMISSIONS
         ========================================================== */

      saving = true;

      const button = form.querySelector(
        '[type="submit"]'
      );

      const oldText =
        button.textContent;

      const controls = [
        ...form.elements,
      ].filter(
        (element) =>
          !element.disabled
      );

      controls.forEach(
        (element) => {
          element.disabled = true;
        }
      );

      button.disabled = true;

      button.textContent = "Saving...";

      try {
        const result = await request(
          "/settings/" + section,
          options
        );

        /*
          Each PATCH endpoint should return
          the complete updated profile.
        */

        if (result) {
          profile =
            result.profile || result;

        } else {
          const updated =
            await request(
              "/settings/profile"
            );

          profile =
            updated.profile || updated;
        }

        renderHeader();

        close();

        notify(
          "Changes saved successfully."
        );

      } catch (error) {
        console.error(
          "Unable to save settings:",
          error
        );

        notify(error.message);

      } finally {
        controls.forEach(
          (element) => {
            element.disabled = false;
          }
        );

        button.disabled = false;

        button.textContent = oldText;

        saving = false;

        sync(form);

        if (section === "skill") {
          updateWorkExperienceSection();

          updateEducationSection();
        }
      }
    }

    /* ============================================================
       POPULATE AUTHENTICATED SETTINGS
       ============================================================ */

    renderHeader();

    forms.forEach(populate);

    document.querySelectorAll(
      '.settings-toggle, #editProfile, .settings-form button[type="submit"]'
    ).forEach((element) => {
      element.disabled = false;
    });

    dirty = false;

    /* ============================================================
       FORM EVENT LISTENERS
       ============================================================ */

    forms.forEach((form) => {
      form.noValidate = true;

      form.addEventListener(
        "input",
        () => {
          if (
            opened ===
            form.dataset.section
          ) {
            dirty = true;
          }

          sync(form);
        }
      );

      form.addEventListener(
        "change",
        () => {
          if (
            opened ===
            form.dataset.section
          ) {
            dirty = true;
          }

          sync(form);
        }
      );

      form.addEventListener(
        "submit",
        (event) => {
          event.preventDefault();

          save(form);
        }
      );
    });

    /* ============================================================
       SETTINGS SECTION BUTTONS
       ============================================================ */

    for (const section of [
      "personal",
      "skill",
      "preferences",
      "security",
    ]) {
      $(section + "Toggle")
        .addEventListener(
          "click",
          () => {
            open(section);
          }
        );
    }

    $("editProfile").addEventListener(
      "click",
      () => {
        open("personal");
      }
    );

    /* ============================================================
       CANCEL BUTTONS
       ============================================================ */

    document.querySelectorAll(
      "[data-cancel]"
    ).forEach((element) => {
      element.addEventListener(
        "click",
        () => {
          if (saving) return;

          populate(
            formFor(
              element.dataset.cancel
            )
          );

          close();
        }
      );
    });

    /* ============================================================
       WORK EXPERIENCE BUTTONS
       ============================================================ */

    showWorkButton.addEventListener(
      "click",
      () => {
        createWorkExperience();

        dirty = true;
      }
    );

    continueWorkButton.addEventListener(
      "click",
      () => {
        createWorkExperience();

        dirty = true;
      }
    );

    /* ============================================================
       EDUCATION BUTTONS
       ============================================================ */

    showEducationButton.addEventListener(
      "click",
      () => {
        createEducation();

        dirty = true;
      }
    );

    continueEducationButton.addEventListener(
      "click",
      () => {
        createEducation();

        dirty = true;
      }
    );

    /* ============================================================
       DOCUMENT UPLOAD LISTENERS
       ============================================================ */

    for (const id of [
      "resume",
      "coverLetter",
    ]) {
      $(id).addEventListener(
        "change",
        () => {
          const input = $(id);

          const file =
            input.files[0];

          const label = $(
            id + "FileName"
          );

          const fallback =
            id === "resume"
              ? profile?.resume_filename ||
                (
                  profile?.has_resume
                    ? "Current resume on file"
                    : "Upload your resume"
                )
              : profile?.cover_letter_filename ||
                (
                  profile?.has_cover_letter
                    ? "Current cover letter on file"
                    : "Upload your cover letter"
                );

          if (!file) {
            label.textContent = fallback;
            return;
          }

          if (!validateDocument(file)) {
            input.value = "";

            label.textContent = fallback;

            return;
          }

          label.textContent = file.name;

          dirty = true;
        }
      );
    }

    /* ============================================================
       PHONE NUMBER FORMATTING
       ============================================================ */

    const phoneInput = $("phoneNumber");

    if (phoneInput) {
      phoneInput.addEventListener(
        "input",
        () => {
          phoneInput.setCustomValidity("");

          phoneInput.value =
            formatPhone(
              phoneInput.value
            );
        }
      );
    }

    /* ============================================================
       UNSAVED CHANGES WARNING
       ============================================================ */

    window.addEventListener(
      "beforeunload",
      (event) => {
        if (dirty || saving) {
          event.preventDefault();

          event.returnValue = "";
        }
      }
    );

    /* ============================================================
       LOGOUT FUNCTIONALITY
       ============================================================ */

    const logoutButton = $(
      "logoutButton"
    );

    const logoutLabel = $(
      "logoutLabel"
    );

    logoutButton.addEventListener(
      "click",
      async () => {
        if (logoutButton.disabled) {
          return;
        }

        if (saving) {
          notify(
            "Please wait for your changes to finish saving."
          );

          return;
        }

        if (
          dirty &&
          !window.confirm(
            "Log out and discard unsaved changes?"
          )
        ) {
          return;
        }

        logoutButton.disabled = true;

        logoutLabel.textContent =
          "Logging out…";

        logoutButton.setAttribute(
          "aria-busy",
          "true"
        );

        try {
          const response = await fetch(
            `${API_URL}/auth/logout`,
            {
              method: "POST",

              credentials: "include",

              cache: "no-store",
            }
          );

          if (!response.ok) {
            throw new Error(
              "Logout failed"
            );
          }

          dirty = false;

          window.location.replace(
            "/index.html"
          );

        } catch (error) {
          notify(
            "Unable to log out. Please try again."
          );

          logoutButton.disabled = false;

          logoutLabel.textContent =
            "Log Out";

          logoutButton.removeAttribute(
            "aria-busy"
          );
        }
      }
    );
  }

  /* ============================================================
     START SETTINGS PAGE
     ============================================================ */

  load();

})();