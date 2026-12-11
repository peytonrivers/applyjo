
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

  const form = document.getElementById("securityForm");

  if (!form) return;

  form.noValidate = true;

  const submitButton = document.getElementById("submitButton");

  // Government employment
  const governmentQuestions = document.getElementById(
    "governmentQuestions"
  );

  // Security clearance
  const securityClearanceQuestions = document.getElementById(
    "securityClearanceQuestions"
  );

  const securityClearanceLevel = document.getElementById(
    "securityClearanceLevel"
  );

  const otherClearanceField = document.getElementById(
    "otherClearanceField"
  );

  const otherClearanceInput = document.getElementById(
    "otherClearance"
  );

  // NDA
  const ndaExplanationField = document.getElementById(
    "ndaExplanationField"
  );

  const ndaExplanationInput = document.getElementById(
    "ndaExplanation"
  );

  // Non-compete
  const nonCompeteExplanationField = document.getElementById(
    "nonCompeteExplanationField"
  );

  const nonCompeteExplanationInput = document.getElementById(
    "nonCompeteExplanation"
  );

  // Additional security information
  const extraSecurityInformationInput = document.getElementById(
    "extraSecurityInformation"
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

    if (selected === null) {
      return null;
    }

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
     CONDITIONAL FIELD VISIBILITY
     ============================================================ */

  function setConditionalVisibility(container, visible) {

    container.classList.toggle("hidden", !visible);

    const inputs = container.querySelectorAll(
      "input, select, textarea"
    );

    inputs.forEach((input) => {

      input.disabled = !visible;
      input.required = visible;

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

        if (input.matches("textarea[data-word-limit]")) {
          updateWordCounter(input);
        }

      }

    });

  }


  /* ============================================================
     RADIO CHANGE LISTENERS
     ============================================================ */

  function addRadioChangeListener(name, callback) {

    const inputs = form.querySelectorAll(
      `input[name="${name}"]`
    );

    inputs.forEach((input) => {

      input.addEventListener("change", callback);

    });

  }


  /* ============================================================
     GOVERNMENT EMPLOYMENT
     ============================================================ */

  function updateGovernmentQuestions() {

    const interested = getBooleanValue(
      "interested_government_employment"
    );

    setConditionalVisibility(
      governmentQuestions,
      interested === true
    );

  }

  addRadioChangeListener(
    "interested_government_employment",
    updateGovernmentQuestions
  );


  /* ============================================================
     SECURITY CLEARANCE
     ============================================================ */

  function updateOtherClearanceField() {

    const hasClearance = getBooleanValue(
      "has_security_clearance"
    );

    const showOther =
      hasClearance === true &&
      securityClearanceLevel.value === "other";

    setConditionalVisibility(
      otherClearanceField,
      showOther
    );

  }

  function updateSecurityClearanceQuestions() {

    const hasClearance = getBooleanValue(
      "has_security_clearance"
    );

    setConditionalVisibility(
      securityClearanceQuestions,
      hasClearance === true
    );

    updateOtherClearanceField();

  }

  addRadioChangeListener(
    "has_security_clearance",
    updateSecurityClearanceQuestions
  );

  securityClearanceLevel.addEventListener(
    "change",
    updateOtherClearanceField
  );


  /* ============================================================
     NDA EXPLANATION
     ============================================================ */

  function updateNdaExplanation() {

    const hasNda = getBooleanValue("has_nda");

    setConditionalVisibility(
      ndaExplanationField,
      hasNda === true
    );

  }

  addRadioChangeListener(
    "has_nda",
    updateNdaExplanation
  );


  /* ============================================================
     NON-COMPETE EXPLANATION
     ============================================================ */

  function updateNonCompeteExplanation() {

    const hasNonCompete = getBooleanValue(
      "has_non_compete"
    );

    setConditionalVisibility(
      nonCompeteExplanationField,
      hasNonCompete === true
    );

  }

  addRadioChangeListener(
    "has_non_compete",
    updateNonCompeteExplanation
  );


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
     PROCESS SECURITY INFORMATION
     ============================================================ */

  function processSecurityInformation() {

    const interestedGovernmentEmployment = getBooleanValue(
      "interested_government_employment"
    );

    const hasSecurityClearance = getBooleanValue(
      "has_security_clearance"
    );

    const hasNda = getBooleanValue(
      "has_nda"
    );

    const hasNonCompete = getBooleanValue(
      "has_non_compete"
    );

    return {

      // Employment eligibility
      us_citizen: getBooleanValue(
        "us_citizen"
      ),

      work_authorized: getBooleanValue(
        "work_authorized"
      ),

      requires_sponsorship: getBooleanValue(
        "requires_sponsorship"
      ),

      requires_future_sponsorship: getBooleanValue(
        "requires_future_sponsorship"
      ),


      // Employment screening
      willing_background_check: getBooleanValue(
        "willing_background_check"
      ),

      willing_drug_screening: getBooleanValue(
        "willing_drug_screening"
      ),

      willing_fingerprinting: getBooleanValue(
        "willing_fingerprinting"
      ),


      // Government employment
      interested_government_employment:
        interestedGovernmentEmployment,

      government_employee:
        interestedGovernmentEmployment === true
          ? getBooleanValue("government_employee")
          : null,

      government_contractor:
        interestedGovernmentEmployment === true
          ? getBooleanValue("government_contractor")
          : null,

      selective_service:
        interestedGovernmentEmployment === true
          ? getRadioValue("selective_service")
          : null,

      veterans_preference:
        interestedGovernmentEmployment === true
          ? getRadioValue("veterans_preference")
          : null,


      // Security clearance
      has_security_clearance:
        hasSecurityClearance,

      security_clearance_level:
        hasSecurityClearance === true
          ? getTextValue(securityClearanceLevel)
          : null,

      other_security_clearance:
        hasSecurityClearance === true &&
        securityClearanceLevel.value === "other"
          ? getTextValue(otherClearanceInput)
          : null,


      // Employment agreements
      has_nda:
        hasNda,

      nda_explanation:
        hasNda === true
          ? getTextValue(ndaExplanationInput)
          : null,

      has_non_compete:
        hasNonCompete,

      non_compete_explanation:
        hasNonCompete === true
          ? getTextValue(nonCompeteExplanationInput)
          : null,


      // Additional security information
      extra_security_information:
        getTextValue(extraSecurityInformationInput),

    };

  }


  /* ============================================================
     INITIAL FORM STATE
     ============================================================ */

  updateGovernmentQuestions();

  updateSecurityClearanceQuestions();

  updateNdaExplanation();

  updateNonCompeteExplanation();

/* ============================================================
   FORM SUBMISSION
   ============================================================ */

form.addEventListener("submit", async (e) => {

  e.preventDefault();

  if (submitting) return;

  // Trim all enabled text fields
  form.querySelectorAll(
    'input[type="text"]:not(:disabled), textarea:not(:disabled)'
  ).forEach((input) => {

    input.value = input.value.trim();

  });

  // Final word-limit validation
  limitedTextareas.forEach((textarea) => {

    if (!textarea.disabled) {
      enforceWordLimit(textarea);
    }

  });

  // Validate required and conditional questions
  if (!form.reportValidity()) return;

  // Process security information
  const securityInformation =
    processSecurityInformation();

  // Prevent duplicate submissions
  submitting = true;

  submitButton.disabled = true;

  submitButton.textContent =
    "Saving Your Information...";

  try {

    const response = await apiFetch(
      `${API_URL}/complete-security`,
      {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify(
          securityInformation
        ),
      }
    );

    if (!response) return;

    if (response.ok) {

      window.location.href = "details.html";

    } else {

      const errorText = await response.text();

      console.error(
        "Security form error:",
        response.status,
        errorText
      );

      alert(
        "Unable to save your security information. Please try again."
      );

    }

  } catch (error) {

    console.error(
      "Request failed:",
      error
    );

    alert(
      "Unable to connect to ApplyJo. Please try again."
    );

  } finally {

    submitting = false;

    submitButton.disabled = false;

    submitButton.textContent =
      "Save & Continue";

  }

});

});
