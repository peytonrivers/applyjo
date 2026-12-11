
const API_URL = "https://api.applyjo.com";

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    credentials: "include",
    ...options,
  });

  if (res.status === 401) {
    const refreshRes = await fetch(`${API_URL}/auth/refresh`, {
      method: "POST",
      credentials: "include",
    });

    if (refreshRes.ok) {
      return fetch(url, {
        credentials: "include",
        ...options,
      });
    }

    window.location.href = "index.html";
    return null;
  }

  return res;
}


/* ============================================================
   HEADER
   ============================================================ */

const header = document.querySelector(".site-header");

if (header) {
  window.addEventListener("scroll", () => {
    header.classList.toggle("scrolled", window.scrollY > 20);
  });
}


/* ============================================================
   REGISTRATION FORM
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {

  const form = document.getElementById("skillForm");

  if (!form) return;

  form.noValidate = true;

  const submitButton = document.getElementById("submitButton");

  // Professional links
  const linkedinInput = document.getElementById("linkedinUrl");
  const githubInput = document.getElementById("githubUrl");
  const portfolioInput = document.getElementById("portfolioUrl");

  // Documents
  const resumeInput = document.getElementById("resume");
  const coverLetterInput = document.getElementById("coverLetter");

  const resumeFileName = document.getElementById("resumeFileName");
  const coverLetterFileName = document.getElementById("coverLetterFileName");

  // Work experience
  const showWorkButton = document.getElementById("show-work-experience");
  const workExperienceDiv = document.getElementById("work-experience");

  const workExperienceContainer = document.getElementById(
    "work-experience-container"
  );

  const continueWorkButton = document.getElementById(
    "continue-work-experience"
  );

  // Education
  const showEducationButton = document.getElementById("show-education");
  const educationDiv = document.getElementById("education");
  const educationContainer = document.getElementById("education-container");

  const continueEducationButton = document.getElementById(
    "continue-education"
  );

  // Limits
  const MAX_FILE_SIZE = 5 * 1024 * 1024;
  const ALLOWED_EXTENSIONS = ["pdf", "docx"];

  const MAX_WORK_EXPERIENCE = 7;
  const MAX_EDUCATION = 7;

  let workEntryId = 0;
  let educationEntryId = 0;
  let submitting = false;

  /* ============================================================
   URL NORMALIZATION
   ============================================================ */

  function normalizeURL(value) {

    value = value.trim();

    if (!value) {
      return "";
    }

    if (!/^[a-z][a-z0-9+.-]*:/i.test(value)) {
      value = "https://" + value;
    }

    return value;
  }

  /* ============================================================
     FILE UPLOAD VALIDATION
     ============================================================ */

  function showSelectedFile(input, label, fallbackText) {
    const file = input.files?.[0];

    label.textContent = file ? file.name : fallbackText;
  }

  function setFileError(input, message) {
    const field = input.closest(".upload-field");
    const uploadBox = field.querySelector(".upload-box");

    let errorElement = field.querySelector(".file-error");

    if (!errorElement) {
      errorElement = document.createElement("p");
      errorElement.className = "file-error";
      errorElement.setAttribute("role", "alert");

      field.appendChild(errorElement);
    }

    errorElement.textContent = message;
    errorElement.classList.toggle("hidden", !message);

    uploadBox.classList.toggle("invalid-file", Boolean(message));

    uploadBox.classList.toggle(
      "has-file",
      !message && Boolean(input.files?.[0])
    );

    input.setCustomValidity(message);
  }

  function validateFile(input, fileTypeName) {
    const file = input.files?.[0];

    if (!file) {
      setFileError(input, `Please upload your ${fileTypeName}.`);
      return false;
    }

    const extension = file.name.split(".").pop().toLowerCase();

    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      setFileError(input, "Please upload a PDF or DOCX file.");
      return false;
    }

    if (file.size > MAX_FILE_SIZE) {
      setFileError(input, "File must be 5MB or smaller.");
      return false;
    }

    if (file.size === 0) {
      setFileError(input, "The selected file is empty.");
      return false;
    }

    setFileError(input, "");

    return true;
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

    const cards = workExperienceContainer.querySelectorAll(".work-card");

    const count = cards.length;

    cards.forEach((card, index) => {
      card.querySelector(".entry-title").textContent =
        `Work Experience ${index + 1}`;
    });

    showWorkButton.classList.toggle("hidden", count > 0);
    workExperienceDiv.classList.toggle("hidden", count === 0);

    continueWorkButton.disabled = count >= MAX_WORK_EXPERIENCE;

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
      workExperienceContainer.querySelectorAll(".work-card").length;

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
          <span class="optional-label">(Optional)</span>
        </label>

        <textarea
          id="description-${id}"
          name="description"
          class="field-input"
          placeholder="Describe your responsibilities and accomplishments..."
        ></textarea>

      </div>

    `;

    const startDate = card.querySelector('[name="work_start_date"]');
    const endDate = card.querySelector('[name="work_end_date"]');

    const currentlyWorking = card.querySelector(
      '[name="currently_working"]'
    );

    currentlyWorking.addEventListener("change", () => {

      if (currentlyWorking.checked) {

        endDate.value = "";
        endDate.disabled = true;
        endDate.required = false;

      } else {

        endDate.disabled = false;
        endDate.required = true;

      }

    });

    card.querySelector(".remove-entry").addEventListener("click", () => {
      card.remove();
      updateWorkExperienceSection();
    });

    workExperienceContainer.appendChild(card);

    updateWorkExperienceSection();
  }


  /* ============================================================
     UPDATE EDUCATION SECTION
     ============================================================ */

  function updateEducationSection() {

    const cards = educationContainer.querySelectorAll(".education-card");

    const count = cards.length;

    cards.forEach((card, index) => {
      card.querySelector(".entry-title").textContent =
        `Education ${index + 1}`;
    });

    showEducationButton.classList.toggle("hidden", count > 0);
    educationDiv.classList.toggle("hidden", count === 0);

    continueEducationButton.disabled = count >= MAX_EDUCATION;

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
      educationContainer.querySelectorAll(".education-card").length;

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

    const startDate = card.querySelector('[name="school_start_date"]');
    const endDate = card.querySelector('[name="school_end_date"]');

    const endDateLabel = card.querySelector(".school-end-label");

    const currentlyAttending = card.querySelector(
      '[name="currently_attending"]'
    );

    const degreeInput = card.querySelector('[name="degree"]');
    const majorInput = card.querySelector('[name="major"]');

    const gpaInput = card.querySelector('[name="gpa"]');

    const gpaNotApplicable = card.querySelector(
      '[name="gpa_not_applicable"]'
    );

    setupDateValidation(startDate, endDate);

    currentlyAttending.addEventListener("change", () => {

      endDateLabel.textContent = currentlyAttending.checked
        ? "Expected Graduation Date"
        : "Graduation / End Date";

    });

    degreeInput.addEventListener("change", () => {

      const noMajorRequired = [
        "High School Diploma",
        "GED"
      ].includes(degreeInput.value);

      majorInput.required = !noMajorRequired;

      majorInput.placeholder = noMajorRequired
        ? "Not applicable"
        : "Computer Science";

    });

    gpaNotApplicable.addEventListener("change", () => {

      if (gpaNotApplicable.checked) {

        gpaInput.value = "";
        gpaInput.disabled = true;
        gpaInput.required = false;

      } else {

        gpaInput.disabled = false;
        gpaInput.required = true;

      }

    });

    card.querySelector(".remove-entry").addEventListener("click", () => {
      card.remove();
      updateEducationSection();
    });

    educationContainer.appendChild(card);

    updateEducationSection();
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

        const today = new Date().toISOString().split("T")[0];

        const currentlyWorking =
          card.querySelector('[name="currently_working"]').checked ||
          (
            startDate &&
            endDate &&
            startDate <= today &&
            endDate >= today
          ) || false;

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

        const today = new Date().toISOString().split("T")[0];

        const currentlyAttending =
          card.querySelector('[name="currently_attending"]').checked ||
          (
            startDate &&
            endDate &&
            startDate <= today &&
            endDate >= today
          ) || false;

        const gpa = card.querySelector(
          '[name="gpa"]'
        ).value;

        const gpaNotApplicable = card.querySelector(
          '[name="gpa_not_applicable"]'
        ).checked;

        results.push({

          school: school,
          degree: degree,
          major: major || null,
          start_date: startDate,
          end_date: endDate,

          currently_attending: currentlyAttending,

          gpa: gpaNotApplicable
            ? null
            : Number(gpa),

          gpa_not_applicable: gpaNotApplicable,

        });

      });

    return results;
  }


  /* ============================================================
     ADD ENTRY BUTTONS
     ============================================================ */

  showWorkButton.addEventListener("click", createWorkExperience);

  continueWorkButton.addEventListener("click", createWorkExperience);

  showEducationButton.addEventListener("click", createEducation);

  continueEducationButton.addEventListener("click", createEducation);


  /* ============================================================
     DOCUMENT EVENT LISTENERS
     ============================================================ */

  resumeInput.addEventListener("change", () => {

    showSelectedFile(
      resumeInput,
      resumeFileName,
      "Upload your resume"
    );

    validateFile(resumeInput, "resume");

  });

  coverLetterInput.addEventListener("change", () => {

    showSelectedFile(
      coverLetterInput,
      coverLetterFileName,
      "Upload your cover letter"
    );

    validateFile(coverLetterInput, "cover letter");

  });


  /* ============================================================
     FORM SUBMISSION
     ============================================================ */

  form.addEventListener("submit", async (e) => {

    e.preventDefault();

    if (submitting) return;

    const resumeValid = validateFile(resumeInput, "resume");

    const coverLetterValid = validateFile(
      coverLetterInput,
      "cover letter"
    );

    if (!resumeValid || !coverLetterValid) return;

    // Reject required text inputs containing only spaces
    for (const input of form.querySelectorAll(
      'input[type="text"][required]'
    )) {

      input.value = input.value.trim();

    }

    // Validate dates only after the user presses Submit
    form.querySelectorAll(".work-card, .education-card").forEach((card) => {

      const startInput = card.querySelector(
        '[name="work_start_date"], [name="school_start_date"]'
      );

      const endInput = card.querySelector(
        '[name="work_end_date"], [name="school_end_date"]'
      );

      if (startInput && endInput) {
        setupDateValidation(startInput, endInput)();
      }

    });

    // Normalize professional links before validation
    linkedinInput.value = normalizeURL(linkedinInput.value);
    githubInput.value = normalizeURL(githubInput.value);
    portfolioInput.value = normalizeURL(portfolioInput.value);

    // Validate the form
    if (!form.reportValidity()) return;

    // Professional links
    const linkedinUrl = linkedinInput.value.trim();
    const githubUrl = githubInput.value.trim();
    const portfolioUrl = portfolioInput.value.trim();

    // Work experience and education
    const workExperience = processWorkExperience();
    const education = processEducation();

    // Create multipart form data
    const formData = new FormData();

    formData.append("linkedin_url", linkedinUrl);
    formData.append("github_url", githubUrl);
    formData.append("portfolio_url", portfolioUrl);

    formData.append(
      "work_experience",
      JSON.stringify(workExperience)
    );

    formData.append(
      "school",
      JSON.stringify(education)
    );

    formData.append("resume", resumeInput.files[0]);

    formData.append(
      "cover_letter",
      coverLetterInput.files[0]
    );

    // Prevent duplicate submissions
    submitting = true;

    submitButton.disabled = true;
    submitButton.textContent = "Saving Your Information...";

    try {

      const response = await apiFetch(
        `${API_URL}/complete-skill`,
        {
          method: "POST",
          body: formData,
        }
      );

      if (!response) return;

      if (response.ok) {

        window.location.href = "preferences.html";

      } else {

        const errorText = await response.text();

        console.error("Skill form error:", errorText);

        alert(errorText || "Unable to save your information.");

      }

    } catch (error) {

      console.error("Request failed:", error);

      alert("Unable to connect to ApplyJo. Please try again.");

    } finally {

      submitting = false;

      submitButton.disabled = false;
      submitButton.textContent = "Save & Continue";

    }

  });

});
