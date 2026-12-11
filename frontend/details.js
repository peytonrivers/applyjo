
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

  const form = document.getElementById("detailsForm");

  if (!form) return;

  form.noValidate = true;

  const submitButton = document.getElementById("submitButton");

  const formError = document.getElementById("formError");

  // Demographic information
  const raceInput = document.getElementById("race");

  const multipleRacesField = document.getElementById(
    "multipleRacesField"
  );

  const multipleRaceInputs = form.querySelectorAll(
    'input[name="multiple_races"]'
  );

  const raceSelectionCounter = document.getElementById(
    "raceSelectionCounter"
  );

  const raceSelectionError = document.getElementById(
    "raceSelectionError"
  );

  const veteranInput = document.getElementById("veteran");

  // Additional professional information
  const extraProfessionalInformationInput =
    document.getElementById(
      "extraProfessionalInformation"
    );

  // Authorization and agreements
  const informationConfirmedInput = document.getElementById(
    "informationConfirmed"
  );

  const applicationAuthorizedInput = document.getElementById(
    "applicationAuthorized"
  );

  const termsAcceptedInput = document.getElementById(
    "termsAccepted"
  );

  const privacyAcknowledgedInput = document.getElementById(
    "privacyAcknowledged"
  );

  let submitting = false;


  /* ============================================================
     GET RADIO VALUE
     ============================================================ */

  function getRadioValue(name) {

    const selected = form.querySelector(
      `input[name="${name}"]:checked:not(:disabled)`
    );

    if (!selected) {
      return null;
    }

    return selected.value;
  }


  /* ============================================================
     GET BOOLEAN VALUE
     ============================================================ */

  function getBooleanValue(name) {

    const selected = getRadioValue(name);

    if (selected === "yes") {
      return true;
    }

    if (selected === "no") {
      return false;
    }

    return null;
  }


  /* ============================================================
     GET TEXT VALUE
     ============================================================ */

  function getTextValue(input) {

    if (!input || input.disabled) {
      return null;
    }

    const value = input.value.trim();

    return value || null;
  }


  /* ============================================================
     GET CHECKBOX VALUES
     ============================================================ */

  function getCheckboxValues(name) {

    const selected = form.querySelectorAll(
      `input[name="${name}"]:checked:not(:disabled)`
    );

    return Array.from(selected).map(
      (input) => input.value
    );

  }

  /* ============================================================
     CONDITIONAL FIELD VISIBILITY
     ============================================================ */

  function setConditionalVisibility(container, visible) {

    container.classList.toggle("hidden", !visible);

    const inputs = container.querySelectorAll(
      "input, select, textarea"
    );

    inputs.forEach((input) => {

      input.disabled = !visible;

      if (!visible) {

        if (
          input.type === "radio" ||
          input.type === "checkbox"
        ) {

          input.checked = false;

        } else {

          input.value = "";

        }

        input.setCustomValidity("");

      }

    });

  }


  /* ============================================================
     MULTIPLE RACE VALIDATION
     ============================================================ */

  function validateMultipleRaces() {

    // Reset previous validation
    raceInput.setCustomValidity("");

    raceInput.classList.remove("invalid");

    if (raceInput.value !== "multiple") {

      raceSelectionCounter.textContent =
        "0 races selected";

      raceSelectionCounter.classList.remove(
        "valid-selection"
      );

      raceSelectionError.classList.add("hidden");

      return true;

    }

    const selectedRaces = getCheckboxValues(
      "multiple_races"
    );

    const selectedCount = selectedRaces.length;

    const validSelection = selectedCount >= 2;

    raceSelectionCounter.textContent =
      `${selectedCount} ${selectedCount === 1 ? "race" : "races"} selected`;

    raceSelectionCounter.classList.toggle(
      "valid-selection",
      validSelection
    );

    raceSelectionError.classList.toggle(
      "hidden",
      validSelection
    );

    if (!validSelection) {

      raceInput.setCustomValidity(
        "Please select at least two races."
      );

      raceInput.classList.add("invalid");

    }

    return validSelection;

  }


  /* ============================================================
     MULTIPLE RACE CONDITIONAL QUESTIONS
     ============================================================ */

  function updateMultipleRacesField() {

    const multipleSelected =
      raceInput.value === "multiple";

    setConditionalVisibility(
      multipleRacesField,
      multipleSelected
    );

    validateMultipleRaces();

  }

  raceInput.addEventListener(
    "change",
    updateMultipleRacesField
  );

  multipleRaceInputs.forEach((input) => {

    input.addEventListener(
      "change",
      validateMultipleRaces
    );

  });


  /* ============================================================
     COUNT WORDS
     ============================================================ */

  function countWords(text) {

    const trimmedText = text.trim();

    if (!trimmedText) {
      return 0;
    }

    return trimmedText.split(/\s+/).length;

  }


  /* ============================================================
     WORD COUNTER
     ============================================================ */

  function updateWordCounter(textarea) {

    const maxWords = Number(
      textarea.dataset.wordLimit
    );

    const counter = document.getElementById(
      `${textarea.id}Counter`
    );

    if (!counter) return;

    const wordCount = countWords(textarea.value);

    counter.textContent =
      `${wordCount} / ${maxWords} words`;

    counter.classList.toggle(
      "near-limit",
      wordCount >= maxWords * 0.9 &&
      wordCount < maxWords
    );

    counter.classList.toggle(
      "at-limit",
      wordCount >= maxWords
    );

  }


  /* ============================================================
     ENFORCE WORD LIMIT
     ============================================================ */

  function enforceWordLimit(textarea) {

    const maxWords = Number(
      textarea.dataset.wordLimit
    );

    if (!Number.isInteger(maxWords) || maxWords <= 0) {
      return;
    }

    const text = textarea.value;

    const words = Array.from(
      text.matchAll(/\S+/g)
    );

    if (words.length > maxWords) {

      const lastAllowedWord = words[maxWords - 1];

      const endIndex =
        lastAllowedWord.index +
        lastAllowedWord[0].length;

      textarea.value = text.slice(0, endIndex);

    }

    updateWordCounter(textarea);

  }


  /* ============================================================
     WORD LIMIT EVENT LISTENERS
     ============================================================ */

  const limitedTextareas = form.querySelectorAll(
    "textarea[data-word-limit]"
  );

  limitedTextareas.forEach((textarea) => {

    textarea.addEventListener("input", (event) => {

      if (event.isComposing) return;

      enforceWordLimit(textarea);

    });

    textarea.addEventListener("compositionend", () => {

      enforceWordLimit(textarea);

    });

    updateWordCounter(textarea);

  });


  /* ============================================================
     PROCESS ETHNICITY INFORMATION
     ============================================================ */

  function processEthnicityInformation() {

    const hispanicOrLatino = getBooleanValue(
      "hispanic_or_latino"
    );

    const selectedRace = getTextValue(raceInput);

    let multipleEthnicities = null;

    let ethnicities = null;

    if (selectedRace === "multiple") {

      multipleEthnicities = true;

      ethnicities = getCheckboxValues(
        "multiple_races"
      );

    } else if (selectedRace !== null) {

      multipleEthnicities = false;

      ethnicities = [selectedRace];

    }

    // No demographic information was provided
    if (
      hispanicOrLatino === null &&
      selectedRace === null
    ) {

      return null;

    }

    return {

      hispanic_or_latino: hispanicOrLatino,

      multiple_ethnicities: multipleEthnicities,

      ethnicities: ethnicities,

    };

  }


  /* ============================================================
     PROCESS DETAILS INFORMATION
     ============================================================ */

  function processDetailsInformation() {

    const gender = getRadioValue("gender");

    const veteran = getTextValue(veteranInput);

    const disability = getBooleanValue("disability");

    return {

      // Demographic information
      gender:
        gender !== null
          ? { gender: gender }
          : null,

      ethnicity:
        processEthnicityInformation(),

      veteran:
        veteran !== null
          ? { status: veteran }
          : null,

      disability:
        disability !== null
          ? { has_disability: disability }
          : null,


      // Additional professional information
      extra_professional_information:
        getTextValue(
          extraProfessionalInformationInput
        ),


      // Authorization and agreements
      information_confirmed:
        informationConfirmedInput.checked,

      application_authorized:
        applicationAuthorizedInput.checked,

      terms_accepted:
        termsAcceptedInput.checked,

      privacy_acknowledged:
        privacyAcknowledgedInput.checked,

    };

  }


  /* ============================================================
     FORM ERROR HANDLING
     ============================================================ */

  function showFormError(message) {

    formError.textContent = message;

    formError.classList.remove("hidden");

  }

  function clearFormError() {

    formError.textContent = "";

    formError.classList.add("hidden");

  }


  /* ============================================================
    INITIAL FORM STATE
    ============================================================ */

  // Require demographic responses
  form.querySelectorAll(
    'input[name="gender"], input[name="hispanic_or_latino"], input[name="disability"]'
  ).forEach((input) => {

    input.required = true;

  });

  // Require race and veteran responses
  raceInput.required = true;
  veteranInput.required = true;

  // Require all authorization and agreement checkboxes
  informationConfirmedInput.required = true;
  applicationAuthorizedInput.required = true;
  termsAcceptedInput.required = true;
  privacyAcknowledgedInput.required = true;

  // Additional professional information remains optional
  extraProfessionalInformationInput.required = false;

  // Initialize conditional questions
  updateMultipleRacesField();


  /* ============================================================
     FORM SUBMISSION
     ============================================================ */

  form.addEventListener("submit", async (e) => {

    e.preventDefault();

    if (submitting) return;

    clearFormError();

    // Validate multiple race selection
    if (!validateMultipleRaces()) {

      form.reportValidity();

      return;

    }

    // Final word-limit validation
    limitedTextareas.forEach((textarea) => {

      if (!textarea.disabled) {
        enforceWordLimit(textarea);
      }

    });

    // Validate all required questions and agreements
    if (!form.reportValidity()) return;

    const detailsInformation =
      processDetailsInformation();

    // Prevent duplicate submissions
    submitting = true;

    submitButton.disabled = true;

    submitButton.textContent =
      "Completing Registration...";

    try {

      const response = await apiFetch(
        `${API_URL}/complete-details`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify(
            detailsInformation
          ),
        }
      );

      if (!response) return;

      if (response.ok) {

        window.location.href = "complete.html";

      } else {
        const errorText = await response.text();

        console.error(
          "Details form request failed:",
          response.status,
          errorText
        );

        showFormError(
          "Unable to complete your registration. Please try again."
        );

      }

    } catch (error) {

      console.error(
        "Request failed:",
        error
      );

      showFormError(
        "Unable to connect to ApplyJo. Please try again."
      );

    } finally {

      submitting = false;

      submitButton.disabled = false;

      submitButton.textContent =
        "Complete Registration";

    }

  });

});
