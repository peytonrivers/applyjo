/* ============================================================
   APPLYJO SETTINGS
   ============================================================ */

(() => {
  "use strict";

  /* ============================================================
     ELEMENTS AND CONSTANTS
     ============================================================ */

  const $ = (id) => document.getElementById(id);

  const forms = [
    ...document.querySelectorAll(".settings-form"),
  ];

  const workExperienceContainer = $(
    "work-experience-container"
  );

  const educationContainer = $(
    "education-container"
  );

  const showWorkButton = $("show-work-experience");
  const continueWorkButton = $("continue-work-experience");
  const workExperienceDiv = $("work-experience");

  const showEducationButton = $("show-education");
  const continueEducationButton = $("continue-education");
  const educationDiv = $("education");

  const MAX_WORK_EXPERIENCE = 7;
  const MAX_EDUCATION = 7;
  const MAX_FILE_SIZE = 5 * 1024 * 1024;

  let workEntryId = 0;
  let educationEntryId = 0;

  let profile = null;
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
    element.classList.toggle("hidden", !show);
  }

  function formFor(section) {
    return forms.find(
      (form) => form.dataset.section === section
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
    value = String(value || "").trim();

    if (!value) return "";

    if (!/^[a-z][a-z0-9+.-]*:/i.test(value)) {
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

  function setupDateValidation(startInput, endInput) {
    function validateDates() {
      endInput.setCustomValidity("");

      if (
        !endInput.disabled &&
        startInput.value &&
        endInput.value &&
        endInput.valueAsNumber < startInput.valueAsNumber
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
      card.querySelector(".entry-title").textContent =
        `Work Experience ${index + 1}`;
    });

    visible(showWorkButton, count === 0);
    visible(workExperienceDiv, count > 0);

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

    if (count >= MAX_WORK_EXPERIENCE) return;

    const id = ++workEntryId;

    const card = document.createElement("div");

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

    const currentlyWorking = card.querySelector(
      '[name="currently_working"]'
    );

    const validateDates = setupDateValidation(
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

    card.querySelector(".remove-entry")
      .addEventListener("click", () => {
        card.remove();

        dirty = true;

        updateWorkExperienceSection();
      });

    workExperienceContainer.appendChild(card);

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
      card.querySelector(".entry-title").textContent =
        `Education ${index + 1}`;
    });

    visible(showEducationButton, count === 0);
    visible(educationDiv, count > 0);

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

    const card = document.createElement("div");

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

    const endDateLabel = card.querySelector(
      ".school-end-label"
    );

    const currentlyAttending = card.querySelector(
      '[name="currently_attending"]'
    );

    const degreeInput = card.querySelector(
      '[name="degree"]'
    );

    const majorInput = card.querySelector(
      '[name="major"]'
    );

    const gpaInput = card.querySelector(
      '[name="gpa"]'
    );

    const gpaNotApplicable = card.querySelector(
      '[name="gpa_not_applicable"]'
    );

    const validateDates = setupDateValidation(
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

    degreeInput.addEventListener("change", () => {
      const noMajorRequired = [
        "High School Diploma",
        "GED",
      ].includes(degreeInput.value);

      majorInput.required = !noMajorRequired;

      majorInput.placeholder = noMajorRequired
        ? "Not applicable"
        : "Computer Science";
    });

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

    card.querySelector(".remove-entry")
      .addEventListener("click", () => {
        card.remove();

        dirty = true;

        updateEducationSection();
      });

    educationContainer.appendChild(card);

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
        const company = card.querySelector(
          '[name="company"]'
        ).value.trim();

        const position = card.querySelector(
          '[name="position"]'
        ).value.trim();

        const startDate = card.querySelector(
          '[name="work_start_date"]'
        ).value;

        const endDate = card.querySelector(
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

        const description = card.querySelector(
          '[name="description"]'
        ).value.trim();

        results.push({
          company: company,
          position: position,
          start_date: startDate,
          end_date: currentlyWorking
            ? null
            : endDate,
          currently_working: currentlyWorking,
          description: description || null,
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
      .querySelectorAll(".education-card")
      .forEach((card) => {
        const school = card.querySelector(
          '[name="school"]'
        ).value.trim();

        const degree = card.querySelector(
          '[name="degree"]'
        ).value;

        const major = card.querySelector(
          '[name="major"]'
        ).value.trim();

        const startDate = card.querySelector(
          '[name="school_start_date"]'
        ).value;

        const endDate = card.querySelector(
          '[name="school_end_date"]'
        ).value;

        const today = localDate();

        const currentlyAttending =
          card.querySelector(
            '[name="currently_attending"]'
          ).checked ||
          Boolean(
            startDate &&
            endDate &&
            startDate <= today &&
            endDate >= today
          );

        const gpa = card.querySelector(
          '[name="gpa"]'
        ).value;

        const gpaNotApplicable =
          card.querySelector(
            '[name="gpa_not_applicable"]'
          ).checked;

        results.push({
          school: school,
          degree: degree,
          major: major || null,
          start_date: startDate,
          end_date: endDate,
          currently_attending: currentlyAttending,
          gpa: gpaNotApplicable || gpa === ""
            ? null
            : Number(gpa),
          gpa_not_applicable: gpaNotApplicable,
        });
      });

    return results;
  }

  /* ============================================================
     PREPOPULATE INDIVIDUAL FIELDS
     ============================================================ */

  function setField(root, name, value) {
    root.querySelectorAll(
      `[name="${name}"]`
    ).forEach((element) => {
      if (element.type === "file") return;

      if (element.type === "radio") {
        const radioValue =
          typeof value === "boolean"
            ? value ? "yes" : "no"
            : String(value ?? "");

        element.checked =
          element.value === radioValue;
      }

      else if (element.type === "checkbox") {
        element.checked = Array.isArray(value)
          ? value.includes(element.value)
          : value === true;
      }

      else {
        element.value = value ?? "";
      }
    });
  }

  /* ============================================================
     CONDITIONAL QUESTIONS
     ============================================================ */

  function condition(id, enabled, required = false) {
    const element = $(id);

    if (!element) return;

    visible(element, enabled);

    element.querySelectorAll(
      "input, select, textarea"
    ).forEach((input) => {
      input.disabled = !enabled;
      input.required = enabled && required;
    });
  }

  function sync(form) {
    const yes = (name) => {
      return form.querySelector(
        `[name="${name}"]:checked`
      )?.value === "yes";
    };

    /* PERSONAL INFORMATION */

    if (form.dataset.section === "personal") {
      const multiple = $("race")?.value === "multiple";

      condition(
        "multipleRacesField",
        multiple
      );

      const count = form.querySelectorAll(
        '[name="multiple_races"]:checked'
      ).length;

      const counter = $("raceSelectionCounter");

      if (counter) {
        counter.textContent =
          `${count} races selected`;
      }

      visible(
        $("raceSelectionError"),
        multiple && count < 2
      );
    }

    /* JOB PREFERENCES */

    if (form.dataset.section === "preferences") {
      condition(
        "travelPercentageField",
        yes("willing_to_travel"),
        true
      );
    }

    /* SECURITY */

    if (form.dataset.section === "security") {
      condition(
        "governmentQuestions",
        yes("interested_government_employment"),
        true
      );

      condition(
        "securityClearanceQuestions",
        yes("has_security_clearance"),
        true
      );

      condition(
        "otherClearanceField",
        yes("has_security_clearance") &&
        $("securityClearanceLevel")?.value === "other",
        true
      );

      condition(
        "ndaExplanationField",
        yes("has_nda")
      );

      condition(
        "nonCompeteExplanationField",
        yes("has_non_compete")
      );
    }

    /* WORD COUNTERS */

    form.querySelectorAll(
      "[data-word-limit]"
    ).forEach((element) => {
      const count = element.value
        .trim()
        .split(/\s+/)
        .filter(Boolean).length;

      const limit = Number(
        element.dataset.wordLimit
      );

      const counter = $(
        element.id + "Counter"
      );

      if (counter) {
        counter.textContent =
          `${count} / ${limit} words`;
      }

      element.setCustomValidity(
        !element.disabled && count > limit
          ? `Maximum ${limit} words.`
          : ""
      );
    });
  }

  /* ============================================================
     MULTIPLE RACE OPTION
     ============================================================ */

  const raceSelect = $("race");

  if (
    raceSelect &&
    ![...raceSelect.options].some(
      (option) => option.value === "multiple"
    )
  ) {
    raceSelect.add(
      new Option(
        "Two or more races",
        "multiple"
      )
    );
  }

  /* ============================================================
     PREPOPULATE WORK EXPERIENCE AND EDUCATION
     ============================================================ */

  function fillCards(items, education) {
    const container = education
      ? educationContainer
      : workExperienceContainer;

    container.replaceChildren();

    for (const item of items ?? []) {
      const card = education
        ? createEducation()
        : createWorkExperience();

      if (!card) {
        throw new Error(
          "Saved profile exceeds the supported entry limit."
        );
      }

      const map = education
        ? {
            school_start_date: "start_date",
            school_end_date: "end_date",
          }
        : {
            work_start_date: "start_date",
            work_end_date: "end_date",
          };

      card.querySelectorAll("[name]")
        .forEach((element) => {
          setField(
            card,
            element.name,
            item[
              map[element.name] || element.name
            ]
          );
        });

      card.querySelectorAll("input, select")
        .forEach((element) => {
          element.dispatchEvent(
            new Event("change")
          );
        });
    }

    if (education) {
      updateEducationSection();
    } else {
      updateWorkExperienceSection();
    }
  }

  /* ============================================================
     PREPOPULATE SETTINGS FORM
     ============================================================ */

  function populate(form) {
    if (!form || !profile) return;

    form.reset();

    const p = profile;

    const values = {
      ...p,

      zip_code:
        p.zip_code ?? p.zipcode,

      work_authorized:
        p.work_authorized ??
        p.us_work_authorization,

      gender:
        p.gender?.gender,

      hispanic_or_latino:
        p.ethnicity?.hispanic_or_latino,

      race:
        p.ethnicity?.multiple_ethnicities
          ? "multiple"
          : p.ethnicity?.ethnicities?.[0],

      multiple_races:
        p.ethnicity?.ethnicities,

      veteran:
        p.veteran?.status,

      disability:
        p.disability?.has_disability,
    };

    const names = new Set(
      [...form.elements]
        .map((element) => element.name)
        .filter(Boolean)
    );

    for (const name of names) {
      setField(
        form,
        name,
        values[aliases[name] || name]
      );
    }

    if (form.dataset.section === "skill") {
      fillCards(
        p.work_experience,
        false
      );

      fillCards(
        p.school,
        true
      );

      $("resumeFileName").textContent =
        p.resume_filename ||
        (
          p.has_resume
            ? "Current resume on file"
            : "Upload your resume"
        );

      $("coverLetterFileName").textContent =
        p.cover_letter_filename ||
        (
          p.has_cover_letter
            ? "Current cover letter on file"
            : "Upload your cover letter"
        );
    }

    sync(form);
  }

  /* ============================================================
     PROFILE HEADER
     ============================================================ */

  function renderHeader() {
    const name = [
      profile.first_name,
      profile.last_name,
    ].filter(Boolean).join(" ");

    const initials = [
      profile.first_name,
      profile.last_name,
    ].map(
      (value) => value?.[0] || ""
    ).join("").toUpperCase() || "AJ";

    $("profileName").textContent =
      name || "Your account";

    $("profileEmail").textContent =
      profile.email || "";

    $("initials").textContent =
      initials;

    $("profileInitials").textContent =
      initials;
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
     LOAD USER PROFILE
     ============================================================ */

  async function load() {
    $("settingsStatus").textContent =
      "Loading your profile...";
    $("subscriptionPlans").querySelectorAll("button").forEach(b => b.disabled = true);

    visible($("retryProfile"), false);

    document.querySelectorAll(
      '.settings-toggle, #editProfile, .settings-form button[type="submit"]'
    ).forEach((element) => {
      element.disabled = true;
    });

    try {
      const result = await request(
        "/settings/profile"
      );

      profile = result.profile || result;

      renderHeader();

      forms.forEach(populate);

      document.querySelectorAll(
        '.settings-toggle, #editProfile, .settings-form button[type="submit"]'
      ).forEach((element) => {
        element.disabled = false;
      });

      $("settingsStatus").textContent = "";

      dirty = false;
      await loadSubscriptions();

    } catch (error) {
      profile = null;

      $("settingsStatus").textContent =
        error.message;

      visible($("retryProfile"), true);

      console.error(
        "Unable to load profile:",
        error
      );
    }
  }

  /* ============================================================
     CLOSE SETTINGS SECTION
     ============================================================ */

  function close() {
    if (!opened) return;

    visible(
      $(opened + "Panel"),
      false
    );

    $(opened + "Toggle").setAttribute(
      "aria-expanded",
      "false"
    );

    opened = null;
    dirty = false;
  }

  /* ============================================================
     OPEN SETTINGS SECTION
     ============================================================ */

  function open(section) {
    if (!profile || saving) return;

    if (
      dirty &&
      !window.confirm(
        "Discard unsaved changes?"
      )
    ) {
      return;
    }

    const previous = opened;

    close();

    if (previous === section) return;

    populate(formFor(section));

    opened = section;
    dirty = false;

    visible(
      $(section + "Panel"),
      true
    );

    $(section + "Toggle").setAttribute(
      "aria-expanded",
      "true"
    );
  }

  /* ============================================================
     BUILD FORM PAYLOAD
     ============================================================ */

  function payload(form) {
    const fd = new FormData(form);

    const data = {};

    for (const element of form.elements) {
      if (
        !element.name ||
        element.type === "file" ||
        element.closest(
          ".work-card, .education-card"
        ) ||
        element.name === "multiple_races"
      ) {
        continue;
      }

      const key =
        aliases[element.name] ||
        element.name;

      const value = fd.get(
        element.name
      );

      if (bools.has(key)) {
        data[key] =
          value === null
            ? null
            : value === "yes";
      } else {
        data[key] =
          value === null ||
          String(value).trim() === ""
            ? null
            : String(value).trim();
      }

      if (
        [
          "minimum_salary",
          "maximum_salary",
          "travel_percentage",
        ].includes(key) &&
        data[key] !== null
      ) {
        data[key] = Number(data[key]);
      }
    }

    /* PERSONAL INFORMATION AND DEMOGRAPHICS */

    if (form.dataset.section === "personal") {
      const multiple =
        data.race === "multiple";

      data.gender = {
        gender: data.gender,
      };

      data.ethnicity = {
        hispanic_or_latino:
          data.hispanic_or_latino === null
            ? null
            : data.hispanic_or_latino === "yes",

        multiple_ethnicities:
          multiple,

        ethnicities:
          multiple
            ? fd.getAll("multiple_races")
            : data.race
              ? [data.race]
              : [],
      };

      data.veteran = {
        status: data.veteran,
      };

      data.disability = {
        has_disability:
          data.disability === null
            ? null
            : data.disability === "yes",
      };

      if (data.phone_number) {
        data.phone_number =
          data.phone_number.replace(/\D/g, "");
      }

      delete data.race;
      delete data.hispanic_or_latino;
    }

    /* JOB PREFERENCES */

    if (
      form.dataset.section === "preferences" &&
      data.willing_to_travel === false
    ) {
      data.travel_percentage = 0;
    }

    return data;
  }

  /* ============================================================
     DOCUMENT VALIDATION
     ============================================================ */

  function validateDocument(file) {
    if (!file) return true;

    if (file.size === 0) {
      notify("The selected document is empty.");
      return false;
    }

    if (file.size > MAX_FILE_SIZE) {
      notify(
        "Documents cannot exceed 5 MB."
      );

      return false;
    }

    if (!/\.(pdf|docx)$/i.test(file.name)) {
      notify(
        "Documents must be PDF or DOCX files."
      );

      return false;
    }

    return true;
  }

  /* ============================================================
     VALIDATE DYNAMIC CARDS
     ============================================================ */

  function validateCardDates(form) {
    form.querySelectorAll(
      ".work-card, .education-card"
    ).forEach((card) => {
      const startInput = card.querySelector(
        '[name="work_start_date"], [name="school_start_date"]'
      );

      const endInput = card.querySelector(
        '[name="work_end_date"], [name="school_end_date"]'
      );

      if (startInput && endInput) {
        setupDateValidation(
          startInput,
          endInput
        )();
      }
    });
  }

  /* ============================================================
     SAVE PROFILE CHANGES
     ============================================================ */

  async function save(form) {
    if (saving || !profile) return;

    sync(form);

    const section = form.dataset.section;

    /* PERSONAL INFORMATION VALIDATION */

    if (section === "personal") {
      if (
        $("race")?.value === "multiple" &&
        form.querySelectorAll(
          '[name="multiple_races"]:checked'
        ).length < 2
      ) {
        notify("Select at least two races.");
        return;
      }

      const phoneInput = $("phoneNumber");

      if (
        phoneInput &&
        phoneInput.value.replace(/\D/g, "").length !== 10
      ) {
        notify(
          "Enter a valid 10-digit phone number."
        );

        return;
      }
    }

    /* SALARY VALIDATION */

    if (section === "preferences") {
      const minimumSalary =
        $("minimumSalary")?.value;

      const maximumSalary =
        $("maximumSalary")?.value;

      if (
        minimumSalary &&
        maximumSalary &&
        Number(minimumSalary) >
          Number(maximumSalary)
      ) {
        notify(
          "Maximum salary must be at least the minimum salary."
        );

        return;
      }
    }

    /* APPLICATION PROFILE VALIDATION */

    if (section === "skill") {
      validateCardDates(form);

      for (const id of [
        "linkedinUrl",
        "githubUrl",
        "portfolioUrl",
      ]) {
        const input = $(id);

        if (input) {
          input.value = normalizeURL(
            input.value
          );
        }
      }
    }

    if (!form.reportValidity()) return;

    const data = payload(form);

    let options = {
      method: "PATCH",

      headers: {
        "Content-Type": "application/json",
      },

      body: JSON.stringify(data),
    };

    /* APPLICATION PROFILE MULTIPART REQUEST */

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

        body.append(key, value);
      }

      body.append(
        "extra_professional_information",
        data.extra_professional_information || ""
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

    /* PREVENT DUPLICATE SUBMISSIONS */

    saving = true;

    const button = form.querySelector(
      '[type="submit"]'
    );

    const oldText = button.textContent;

    const controls = [
      ...form.elements,
    ].filter(
      (element) => !element.disabled
    );

    controls.forEach((element) => {
      element.disabled = true;
    });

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
        profile = result.profile || result;
      } else {
        const updated = await request(
          "/settings/profile"
        );

        profile = updated.profile || updated;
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
      controls.forEach((element) => {
        element.disabled = false;
      });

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
     FORM EVENT LISTENERS
     ============================================================ */

  forms.forEach((form) => {
    form.noValidate = true;

    form.addEventListener("input", () => {
      if (opened === form.dataset.section) {
        dirty = true;
      }

      sync(form);
    });

    form.addEventListener("change", () => {
      if (opened === form.dataset.section) {
        dirty = true;
      }

      sync(form);
    });

    form.addEventListener("submit", (event) => {
      event.preventDefault();

      save(form);
    });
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
      .addEventListener("click", () => {
        open(section);
      });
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
    element.addEventListener("click", () => {
      if (saving) return;

      populate(
        formFor(element.dataset.cancel)
      );

      close();
    });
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
    $(id).addEventListener("change", () => {
      const input = $(id);

      const file = input.files[0];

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
    });
  }

  /* ============================================================
     PHONE NUMBER FORMATTING
     ============================================================ */

  const phoneInput = $("phoneNumber");

  if (phoneInput) {
    phoneInput.addEventListener("input", () => {
      const digits = phoneInput.value
        .replace(/\D/g, "")
        .slice(0, 10);

      let formatted = "";

      if (digits.length <= 3) {
        formatted = digits.length
          ? `(${digits}`
          : "";
      }

      else if (digits.length <= 6) {
        formatted =
          `(${digits.slice(0, 3)}) ${digits.slice(3)}`;
      }

      else {
        formatted =
          `(${digits.slice(0, 3)}) ` +
          `${digits.slice(3, 6)}-${digits.slice(6)}`;
      }

      phoneInput.value = formatted;
    });
  }

  /* ============================================================
     RETRY PROFILE LOADING
     ============================================================ */

  $("retryProfile").addEventListener(
    "click",
    load
  );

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
     INITIALIZE SETTINGS
     ============================================================ */

  /* ============================================================
     LOGOUT FUNCTIONALITY
     ============================================================ */

  const logoutButton = $("logoutButton");
  const logoutLabel = $("logoutLabel");

  logoutButton.addEventListener("click", async () => {

    if (logoutButton.disabled) return;

    if (saving) {
      notify("Please wait for your changes to finish saving.");
      return;
    }

    if (
      dirty &&
      !window.confirm("Log out and discard unsaved changes?")
    ) {
      return;
    }

    logoutButton.disabled = true;
    logoutLabel.textContent = "Logging out…";
    logoutButton.setAttribute("aria-busy", "true");

    try {

      const response = await fetch(
        `${API_URL}/auth/logout`,
        {
          method: "POST",
          credentials: "include",
          cache: "no-store"
        }
      );

      if (!response.ok) {
        throw new Error("Logout failed");
      }

      dirty = false;

      window.location.replace("/index.html");

    } catch (error) {

      notify("Unable to log out. Please try again.");

      logoutButton.disabled = false;
      logoutLabel.textContent = "Log Out";
      logoutButton.removeAttribute("aria-busy");

    }

  });

  /* ============================================================
     INITIALIZE SETTINGS
     ============================================================ */

  /* ============================================================
     SUBSCRIPTION SELECTION — CENTRAL ACCOUNT ROUTING
     ============================================================ */

  let subscriptionBusy = false;
  let availablePlans = [];
  let subscriptionRoute = null;

  const subscriptionIcons = {
    Starter: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m13 2-9 12h7l-1 8 10-12h-7z"/></svg>',
    Pro: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5"/></svg>',
    Elite: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m2 5 5 5 5-8 5 8 5-5-3 15H5z"/></svg>'
  };

  function subscriptionPrice(plan) {
    return new Intl.NumberFormat("en-US", {
      style: "currency", currency: "USD"
    }).format(plan.price_cents / 100);
  }

  async function resolveSubscriptionRoute(planId = null) {
    // The account service returns a successful unauthenticated routing
    // response for OAuth continuation. Settings requires an existing login.
    // Refresh once before asking the user to sign in again.
    const options = {
      method: "POST", credentials: "include", cache: "no-store",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ current_destination: "settings",
        goal_destination: planId ? "checkout" : "settings",
        selected_plan_id: planId })
    };
    let route = await request("/account/route", options);
    if (route?.authenticated === false) {
      const refresh = await fetch(`${API_URL}/auth/refresh`, {
        method: "POST", credentials: "include", cache: "no-store"
      });
      if (refresh.ok) route = await request("/account/route", options);
    }
    if (route?.authenticated !== true) {
      window.location.replace("index.html");
      throw new Error("Please sign in again.");
    }
    if (
      typeof route.livemode !== "boolean" ||
      route.signup_complete !== true
    ) {
      throw new Error("Checkout requires a completed account.");
    }
    return route;
  }

  function canPurchase(route) {
    return route.has_subscription === false ||
      (route.has_subscription === true &&
        ["canceled", "incomplete_expired"].includes(route.subscription_status));
  }

  function renderSubscriptions(route) {
    const current = $("currentSubscription");
    const grid = $("subscriptionPlans");
    current.replaceChildren();
    grid.replaceChildren();
    const free = canPurchase(route);
    const review = ["verify_payment", "review_existing_subscription", "recover_payment", "review_financial_status"].includes(route.action);
    const heading = document.createElement("h3");
    heading.textContent = review ? (route.current_plan_name || "Payment under review") : free ? "Free" : (route.current_plan_name || "Subscription under review");
    const badge = document.createElement("span");
    badge.className = "plan-badge";
    badge.textContent = "Current Plan";
    const info = document.createElement("p");
    info.textContent = review ? "Existing payment or subscription needs review." : free ? "2 one-time free job applications (subject to remaining eligibility)" : `Status: ${route.subscription_status || "Pending verification"}`;
    current.classList.add("current-plan");
    current.append(badge, heading, info);
    const currentPrice = availablePlans.find(p => p.plan_id === route.current_plan_id);
    if (!review && (free || currentPrice)) {
      const price = document.createElement("strong");
      price.textContent = free ? "$0.00" : `${subscriptionPrice(currentPrice)} / month`;
      current.append(price);
    }
    visible(current, true);
    for (const plan of availablePlans) {
      const card = document.createElement("article");
      card.className = "plan-option";
      const title = document.createElement("h3");
      title.innerHTML = subscriptionIcons[plan.plan_name];
      title.append(document.createTextNode(plan.plan_name));
      const allowance = document.createElement("p");
      allowance.textContent = `${plan.weekly_swipe_limit} job applications per week`;
      const price = document.createElement("p");
      price.className = "plan-price";
      const amount = document.createElement("strong");
      amount.textContent = subscriptionPrice(plan);
      price.append(amount, document.createTextNode(" / month"));
      const button = document.createElement("button");
      button.type = "button";
      button.className = "btn btn-primary";
      button.textContent = !free && plan.plan_id === route.current_plan_id ? "Current Plan" : "Select Plan";
      button.disabled = subscriptionBusy || !free || review;
      button.addEventListener("click", () => openSubscriptionCheckout(plan));
      card.append(title, allowance, price, button);
      grid.append(card);
    }
    $("subscriptionStatus").textContent = review ? "Your existing payment or subscription needs review. No new payment can be started here." : free ? "Billed monthly. Unused weekly applications do not roll over." : "Your subscription is active or already exists. Plan-change controls will be added separately.";
  }

  async function loadSubscriptions() {
    if (subscriptionBusy) return;
    subscriptionBusy = true;
    $("subscriptionPlans").replaceChildren();
    visible($("currentSubscription"), false);
    visible($("retrySubscription"), false);
    $("subscriptionPlans").setAttribute("aria-busy", "true");
    $("subscriptionStatus").textContent = "Loading subscription plans…";
    try {
      const route = await resolveSubscriptionRoute();
      const data = await request("/checkout/plans", { cache: "no-store" });
      const plans = data?.plans;
      if (!Array.isArray(plans) || plans.length !== 3 ||
          new Set(plans.map(p => p.plan_name)).size !== 3 ||
          new Set(plans.map(p => p.plan_id)).size !== 3 ||
          plans.some(p => !Object.hasOwn(subscriptionIcons, p.plan_name) ||
            typeof p.plan_id !== "string" || !Number.isInteger(p.price_cents) || p.price_cents <= 0 ||
            !Number.isInteger(p.weekly_swipe_limit) || p.weekly_swipe_limit <= 0 ||
            p.currency?.toLowerCase() !== "usd" || p.billing_interval !== "month")) {
        throw new Error("Subscription plans are unavailable.");
      }
      availablePlans = plans.sort((a,b) => a.price_cents - b.price_cents);
      subscriptionRoute = route;
      subscriptionBusy = false;
      renderSubscriptions(route);
      if (location.hash === "#subscription" || location.search.includes("section=subscription")) {
        $("subscription").scrollIntoView({ block: "start" });
      }
    } catch (error) {
      subscriptionRoute = null;
      $("subscriptionStatus").textContent = error.message || "Unable to load subscriptions.";
      visible($("retrySubscription"), true);
    } finally {
      subscriptionBusy = false;
      $("subscriptionPlans").setAttribute("aria-busy", "false");
    }
  }

  async function openSubscriptionCheckout(plan) {
    if (subscriptionBusy || !profile || !subscriptionRoute || !canPurchase(subscriptionRoute)) return;
    if (saving) { notify("Please wait for your changes to finish saving."); return; }
    if (dirty && !window.confirm("Continue to checkout and discard unsaved changes?")) return;
    subscriptionBusy = true;
    $("subscriptionPlans").querySelectorAll("button").forEach(b => b.disabled = true);
    $("subscriptionStatus").textContent = "Checking your account…";
    try {
      const route = await resolveSubscriptionRoute(plan.plan_id);
      subscriptionRoute = route;
      if (route.resolved_destination !== "checkout" || route.action !== "create_checkout" ||
          route.selected_plan_id !== plan.plan_id || !canPurchase(route)) {
        throw new Error("Your account is not eligible to create a new checkout. Review your current subscription.");
      }
      const url = new URL("checkout.html", location.href);
      url.searchParams.set("plan_id", plan.plan_id);
      url.searchParams.set("action", "create_checkout");
      dirty = false;
      window.location.assign(url.href);
    } catch (error) {
      subscriptionBusy = false;
      if (subscriptionRoute) renderSubscriptions(subscriptionRoute);
      $("subscriptionStatus").textContent = error.message || "Unable to open checkout.";
      visible($("retrySubscription"), true);
      // A stale account decision must not allow another click until reloaded.
      $("subscriptionPlans").querySelectorAll("button").forEach(b => b.disabled = true);
    }
  }

  $("retrySubscription").addEventListener("click", loadSubscriptions);
  window.addEventListener("pageshow", event => {
    if (event.persisted && profile) loadSubscriptions();
  });

  load();

})();