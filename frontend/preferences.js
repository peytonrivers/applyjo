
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

  const form = document.getElementById("preferencesForm");

  if (!form) return;

  const submitButton = document.getElementById("submitButton");

  // Compensation and availability
  const minimumSalaryInput = document.getElementById("minimumSalary");
  const maximumSalaryInput = document.getElementById("maximumSalary");

  const availableStartDateInput = document.getElementById(
    "availableStartDate"
  );

  const salaryError = document.getElementById("salaryError");

  // Travel
  const travelInputs = form.querySelectorAll(
    '[name="willing_to_travel"]'
  );

  const travelPercentageField = document.getElementById(
    "travelPercentageField"
  );

  const travelPercentageInput = document.getElementById(
    "travelPercentage"
  );

  let submitting = false;


  /* ============================================================
     GET BOOLEAN VALUE
     ============================================================ */

  function getBooleanValue(name) {

    const selected = form.querySelector(
      `input[name="${name}"]:checked`
    );

    if (!selected) {
      return null;
    }

    return selected.value === "yes";
  }


  /* ============================================================
     GET NUMBER VALUE
     ============================================================ */

  function getNumberValue(input) {

    const value = input.value.trim();

    if (value === "") {
      return null;
    }

    return Number(value);
  }


  /* ============================================================
     SALARY RANGE VALIDATION
     ============================================================ */

  function validateSalaryRange() {

    const minimumSalary = getNumberValue(minimumSalaryInput);
    const maximumSalary = getNumberValue(maximumSalaryInput);

    let errorMessage = "";

    // Reset previous validation
    minimumSalaryInput.setCustomValidity("");
    maximumSalaryInput.setCustomValidity("");

    minimumSalaryInput.classList.remove("invalid");
    maximumSalaryInput.classList.remove("invalid");

    if (
      minimumSalaryInput.validity.badInput ||
      (
        minimumSalary !== null &&
        (
          !Number.isSafeInteger(minimumSalary) ||
          minimumSalary < 0
        )
      )
    ) {

      errorMessage = "Please enter a valid minimum salary.";

      minimumSalaryInput.setCustomValidity(errorMessage);
      minimumSalaryInput.classList.add("invalid");

    } else if (
      maximumSalaryInput.validity.badInput ||
      (
        maximumSalary !== null &&
        (
          !Number.isSafeInteger(maximumSalary) ||
          maximumSalary < 0
        )
      )
    ) {

      errorMessage = "Please enter a valid maximum salary.";

      maximumSalaryInput.setCustomValidity(errorMessage);
      maximumSalaryInput.classList.add("invalid");

    } else if (
      minimumSalary !== null &&
      maximumSalary !== null &&
      maximumSalary < minimumSalary
    ) {

      errorMessage =
        "Maximum salary cannot be less than minimum salary.";

      maximumSalaryInput.setCustomValidity(errorMessage);
      maximumSalaryInput.classList.add("invalid");

    }

    salaryError.textContent = errorMessage;

    salaryError.classList.toggle(
      "hidden",
      !errorMessage
    );

    return !errorMessage;
  }


  /* ============================================================
     SALARY EVENT LISTENERS
     ============================================================ */

  minimumSalaryInput.addEventListener(
    "input",
    validateSalaryRange
  );

  maximumSalaryInput.addEventListener(
    "input",
    validateSalaryRange
  );


  /* ============================================================
     TRAVEL PERCENTAGE
     ============================================================ */

  function updateTravelPercentage() {

    const willingToTravel = getBooleanValue(
      "willing_to_travel"
    );

    if (willingToTravel === true) {

      travelPercentageField.classList.remove("hidden");

      travelPercentageInput.disabled = false;

    } else {

      travelPercentageField.classList.add("hidden");

      travelPercentageInput.disabled = true;
      travelPercentageInput.value = "";

    }

  }

  travelInputs.forEach((input) => {

    input.addEventListener(
      "change",
      updateTravelPercentage
    );

  });


  /* ============================================================
     PROCESS PREFERENCES
     ============================================================ */

  function processPreferences() {

    const willingToTravel = getBooleanValue(
      "willing_to_travel"
    );

    let travelPercentage = null;

    if (willingToTravel === true) {

      travelPercentage = getNumberValue(
        travelPercentageInput
      );

    } else if (willingToTravel === false) {

      travelPercentage = 0;

    }

    return {

      // Compensation and availability
      minimum_salary: getNumberValue(
        minimumSalaryInput
      ),

      maximum_salary: getNumberValue(
        maximumSalaryInput
      ),

      available_start_date:
        availableStartDateInput.value || null,

      // Relocation and travel
      willing_to_relocate: getBooleanValue(
        "willing_to_relocate"
      ),

      willing_to_travel: willingToTravel,

      travel_percentage: travelPercentage,

      // Work schedule
      willing_to_work_weekends: getBooleanValue(
        "willing_to_work_weekends"
      ),

      willing_to_work_evenings: getBooleanValue(
        "willing_to_work_evenings"
      ),

      willing_to_work_overtime: getBooleanValue(
        "willing_to_work_overtime"
      ),

      willing_to_work_holidays: getBooleanValue(
        "willing_to_work_holidays"
      ),

      willing_to_work_flexible_shifts: getBooleanValue(
        "willing_to_work_flexible_shifts"
      ),

    };
  }


  /* ============================================================
     INITIAL FORM STATE
     ============================================================ */

  updateTravelPercentage();

  validateSalaryRange();


  /* ============================================================
     FORM SUBMISSION
     ============================================================ */

  form.addEventListener("submit", async (e) => {

    e.preventDefault();

    if (submitting) return;

    if (!validateSalaryRange()) {

      form.reportValidity();

      return;
    }

    if (!form.reportValidity()) return;

    const preferences = processPreferences();

    // Prevent duplicate submissions
    submitting = true;

    submitButton.disabled = true;

    submitButton.textContent = "Saving Your Information...";

    try {

      const response = await apiFetch(
        `${API_URL}/complete-preferences`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify(preferences),
        }
      );

      if (!response) return;

      if (response.ok) {

        window.location.href = "security.html";

      } else {

        const errorText = await response.text();

        console.error(
          "Preferences form error:",
          errorText
        );

        alert(
          errorText || "Unable to save your preferences."
        );

      }

    } catch (error) {

      console.error("Request failed:", error);

      alert(
        "Unable to connect to ApplyJo. Please try again."
      );

    } finally {

      submitting = false;

      submitButton.disabled = false;

      submitButton.textContent = "Save & Continue";

    }

  });

});
