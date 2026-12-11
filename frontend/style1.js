
/* ============================================================
   SCROLL REVEAL
   ============================================================ */

(function () {
  const OBSERVER_OPTIONS = {
    threshold: 0.06,
    rootMargin: "0px 0px -40px 0px",
  };

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("visible");
        observer.unobserve(entry.target);
      }
    });
  }, OBSERVER_OPTIONS);

  function initReveal() {
    document.querySelectorAll("[data-reveal]").forEach((el) => {
      observer.observe(el);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initReveal);
  } else {
    initReveal();
  }
})();


/* ============================================================
   API CONFIG
   ============================================================ */

const API_URL = "https://api.applyjo.com";

async function apiFetch(url, options = {}) {

  const res = await fetch(url, {
    credentials: "include",
    ...options
  });

  if (res.status === 401) {

    const refreshRes = await fetch(`${API_URL}/auth/refresh`, {
      method: "POST",
      credentials: "include",
    });

    if (refreshRes.ok) {

      return fetch(url, {
        credentials: "include",
        ...options
      });

    } else {

      window.location.href = "index.html";
      return;

    }
  }

  return res;
}


/* ============================================================
   SIGN UP BUTTONS
   ============================================================ */

const googleAuthUrl = `${API_URL}/auth/google`;

const headerSignUpBtn = document.getElementById("headerSignUpBtn");

if (headerSignUpBtn) {
  headerSignUpBtn.addEventListener("click", () => {
    window.location.href = googleAuthUrl;
  });
}

const heroSignUpBtn = document.getElementById("heroSignUpBtn");

if (heroSignUpBtn) {
  heroSignUpBtn.addEventListener("click", () => {
    window.location.href = googleAuthUrl;
  });
}

document.querySelectorAll(".btn-signup").forEach((btn) => {
  btn.addEventListener("click", () => {
    window.location.href = googleAuthUrl;
  });
});


/* ============================================================
   SIGNUP FORM
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {

  const form = document.getElementById("signupForm");
  const firstNameInput = document.getElementById("firstName");
  const lastNameInput = document.getElementById("lastName");
  const phoneInput = document.getElementById("phoneNumber");

  if (!form) return;

  const lettersOnly = /[^A-Za-z]/g;
  const digitsOnly = /\D/g;
  const isValidName = /^[A-Za-z]+$/;
  const isValidPhone = /^\d{10}$/;

  [firstNameInput, lastNameInput].forEach((input) => {

    if (!input) return;

    input.addEventListener("input", () => {

      input.setCustomValidity("");

      input.value = input.value.replace(
        lettersOnly,
        ""
      );

    });

  });

  if (phoneInput) {

    phoneInput.addEventListener("input", () => {

      phoneInput.setCustomValidity("");

      const digits = phoneInput.value
        .replace(digitsOnly, "")
        .slice(0, 10);

      let formatted = "";

      if (digits.length <= 3) {

        formatted = digits.length
          ? `(${digits}`
          : "";

      } else if (digits.length <= 6) {

        formatted =
          `(${digits.slice(0, 3)}) ${digits.slice(3)}`;

      } else {

        formatted =
          `(${digits.slice(0, 3)}) ${digits.slice(3, 6)}-${digits.slice(6)}`;

      }

      phoneInput.value = formatted;

    });

  }

  form.addEventListener("submit", async (e) => {

    e.preventDefault();

    if (!form.reportValidity()) {
      return;
    }

    const first_name = firstNameInput.value.trim();
    const last_name = lastNameInput.value.trim();

    const phone_number = phoneInput.value.replace(
      digitsOnly,
      ""
    );

    const us_citizen = document.querySelector(
      'input[name="usCitizen"]:checked'
    ).value;

    if (!isValidName.test(first_name)) {

      firstNameInput.setCustomValidity(
        "Please enter a valid first name."
      );

      firstNameInput.reportValidity();

      return;
    }

    if (!isValidName.test(last_name)) {

      lastNameInput.setCustomValidity(
        "Please enter a valid last name."
      );

      lastNameInput.reportValidity();

      return;
    }

    if (!isValidPhone.test(phone_number)) {

      phoneInput.setCustomValidity(
        "Please enter a valid 10-digit phone number."
      );

      phoneInput.reportValidity();

      return;
    }

    try {

      const response = await apiFetch(
        `${API_URL}/complete-signup`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json"
          },

          body: JSON.stringify({
            first_name,
            last_name,
            phone_number,
            us_citizen,
          }),
        }
      );

      if (response.ok) {

        window.location.href = "skill.html";

      } else if (response.status === 401) {

        window.location.href = "index.html";

      } else {

        console.error(
          "Signup error:",
          await response.json()
        );

        window.location.href = "error.html";

      }

    } catch (error) {

      console.error("Request failed:", error);

      window.location.href = "error.html";

    }

  });

});


/* ============================================================
   HEADER SCROLL
   ============================================================ */

const header = document.querySelector(".site-header");

if (header) {

  window.addEventListener("scroll", () => {

    if (window.scrollY > 20) {

      header.classList.add("scrolled");

    } else {

      header.classList.remove("scrolled");

    }

  });

}


/* ============================================================
   INTERACTIVE JOB DEMO
   ============================================================ */

(function () {

  function initJobDemo() {

    const get = id => document.getElementById(id);

    const card = get("demo-card");
    const image = get("demo-image");

    const company = get("demo-company");
    const state = get("demo-state");
    const level = get("demo-level");
    const title = get("demo-title");

    const like = get("demo-like");
    const dislike = get("demo-dislike");

    const feedback = get("demo-feedback");
    const hint = get("demo-hint");

    if (
      ![
        card,
        image,
        company,
        state,
        level,
        title,
        like,
        dislike,
        feedback
      ].every(Boolean)
    ) {
      return;
    }

    const dots = document.querySelectorAll(
      ".job-demo-dot"
    );


    /* ========================================================
       DEMO JOBS
       ======================================================== */

    const jobs = [

      [
        "Acme Technologies",
        "North Carolina",
        "Entry Level",
        "Software Engineer",
        7988087,
        "Software development workspace"
      ],

      [
        "Summit Financial",
        "New York",
        "Entry Level",
        "Financial Analyst",
        669615,
        "Financial analysis and investment workspace"
      ],

      [
        "Apex Engineering",
        "Texas",
        "Mid Level",
        "Mechanical Engineer",
        3862130,
        "Mechanical engineering workspace"
      ],

      [
        "Meridian Health",
        "Florida",
        "Entry Level",
        "Registered Nurse",
        4386467,
        "Healthcare and medical environment"
      ],

      [
        "Pinnacle Construction",
        "California",
        "Mid Level",
        "Construction Manager",
        1216589,
        "Construction project site"
      ]

    ];


    /* ========================================================
       IMAGE PRELOADING
       ======================================================== */

    const url = id =>
      `https://images.pexels.com/photos/${id}/pexels-photo-${id}.jpeg?auto=compress&cs=tinysrgb&w=1200`;

    const preloads = jobs.map(job => {

      const img = new Image();

      img.src = url(job[4]);

      return img;

    });


    /* ========================================================
       SWIPE CONFIGURATION
       ======================================================== */

    const duration = matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches ? 0 : 1000;

    let index = 0;

    let busy = false;

    let pointer = null;

    let startX = 0;
    let startY = 0;

    let x = 0;
    let y = 0;

    let axis = null;


    /* ========================================================
       RENDER JOB
       ======================================================== */

    function renderJob() {

      const job = jobs[index];

      [company, state, level, title].forEach(
        (el, i) => {

          el.textContent = job[i];

        }
      );

      image.src = preloads[index].src;

      image.alt = job[5];

      dots.forEach((dot, i) => {

        dot.classList.toggle(
          "active",
          i === index
        );

      });

    }


    /* ========================================================
       CLEAR POPUP MESSAGE
       ======================================================== */

    function clearFeedback() {

      feedback.classList.remove(
        "visible",
        "is-apply",
        "is-skip"
      );

      feedback.textContent = "";

      if (hint) {

        hint.textContent =
          "Try it yourself — swipe or tap a button.";

      }

    }


    /* ========================================================
       SHOW POPUP MESSAGE

       The popup is attached directly to the job card.

       Right movement: Apply
       Left movement: Skip
       Centered: Hidden

       No minimum movement is required to show the popup.
       ======================================================== */

    function showFeedback(direction, confirmed = false) {

      // Hide the popup when the card is centered.

      if (!direction) {

        clearFeedback();

        return;

      }

      const apply = direction > 0;

      // Show a confirmation after completing a swipe.

      if (confirmed) {

        feedback.textContent = apply
          ? "✓ Application Queued!"
          : "× Job Skipped";

      } else {

        // Show immediately while dragging.

        feedback.textContent = apply
          ? "✓ Apply"
          : "× Skip";

      }

      // Update the popup styling.

      feedback.classList.toggle(
        "is-apply",
        apply
      );

      feedback.classList.toggle(
        "is-skip",
        !apply
      );

      feedback.classList.add("visible");

      if (confirmed && hint) {

        hint.textContent = apply
          ? "Application queued! (Demo)"
          : "Job skipped.";

      }

    }


    /* ========================================================
       RESET CARD

       Return the card to its original position if the
       user does not complete the swipe.
       ======================================================== */

    function reset() {

      card.classList.remove("is-dragging");

      card.style.transform = "";

      clearFeedback();

      x = 0;
      y = 0;

    }


    /* ========================================================
       COMPLETE SWIPE
       ======================================================== */

    function swipeJob(direction) {

      if (busy) return;

      busy = true;

      card.classList.remove("is-dragging");

      // Change the popup from preview to confirmation.

      showFeedback(direction, true);

      // Preserve the current dragged position.

      void card.offsetWidth;

      // Swipe the entire job card, including the popup.

      card.classList.add(
        direction === 1
          ? "swipe-right"
          : "swipe-left"
      );

      card.style.transform = "";
      card.style.opacity = "";

      // Wait for the 650ms slide-out animation.

      setTimeout(() => {

        // Prepare the next card.

        card.classList.add("demo-reset");

        card.classList.remove(
          "swipe-right",
          "swipe-left"
        );

        // Only remove the popup after the old card exits.

        clearFeedback();

        // Move to the next job.

        index = (index + 1) % jobs.length;

        renderJob();

        // Smoothly animate the next card into position.

        requestAnimationFrame(() => {

          requestAnimationFrame(() => {

            card.classList.remove("demo-reset");

            setTimeout(() => {

              busy = false;

              x = 0;
              y = 0;

            }, duration);

          });

        });

      }, duration);

    }


    /* ========================================================
       POINTER DOWN

       Begin dragging the job card.
       ======================================================== */

    card.addEventListener("pointerdown", e => {

      if (
        busy ||
        pointer !== null ||
        !e.isPrimary ||
        e.button !== 0 ||
        e.target.closest("button")
      ) {

        return;

      }

      pointer = e.pointerId;

      startX = e.clientX;
      startY = e.clientY;

      x = 0;
      y = 0;

      axis = null;

      // Disable transitions while actively dragging.

      card.classList.add("is-dragging");

      card.setPointerCapture(pointer);

    });


    /* ========================================================
       POINTER MOVE

       Move the card with the user's finger or mouse.

       Immediately show the popup for any horizontal
       movement, even if it is only one pixel.
       ======================================================== */

    card.addEventListener("pointermove", e => {

      if (e.pointerId !== pointer) {

        return;

      }

      const dx = e.clientX - startX;
      const dy = e.clientY - startY;

      // Determine whether the user is swiping horizontally
      // or scrolling vertically.

      if (!axis) {

        if (dx === 0 && dy === 0) {

          return;

        }

        axis = Math.abs(dx) >= Math.abs(dy)
          ? "x"
          : "y";

      }

      // Preserve normal vertical page scrolling.

      if (axis !== "x") {

        return;

      }

      x = dx;
      y = dy;

      // Calculate the rotation of the job card.

      const rotation = Math.max(
        -16,
        Math.min(
          16,
          x / card.offsetWidth * 30
        )
      );

      // Move and rotate the entire job card.
      // The popup moves with the card because it is
      // a child element inside the job card.

      card.style.transform = `
        translate3d(
          ${x}px,
          ${y * 0.25}px,
          0
        )
        rotate(${rotation}deg)
      `;

      // Show the popup immediately.

      if (x > 0) {

        showFeedback(1);

      } else if (x < 0) {

        showFeedback(-1);

      } else {

        clearFeedback();

      }

    });


    /* ========================================================
       POINTER UP

       Complete the swipe if the user has moved the card
       at least 20% of its width.
       ======================================================== */

    card.addEventListener("pointerup", e => {

      if (e.pointerId !== pointer) {

        return;

      }

      pointer = null;

      if (card.hasPointerCapture(e.pointerId)) {

        card.releasePointerCapture(e.pointerId);

      }

      const threshold = card.offsetWidth * 0.05;

      if (
        axis === "x" &&
        Math.abs(x) >= threshold
      ) {

        // Complete the swipe.

        swipeJob(Math.sign(x));

      } else {

        // Return to the original position.

        reset();

      }

    });


    /* ========================================================
       CANCELLED SWIPE
       ======================================================== */

    function cancel(e) {

      if (e.pointerId === pointer) {

        pointer = null;

        reset();

      }

    }

    card.addEventListener(
      "pointercancel",
      cancel
    );

    card.addEventListener(
      "lostpointercapture",
      cancel
    );


    /* ========================================================
       THUMBS-UP BUTTON
       ======================================================== */

    like.addEventListener("click", () => {

      if (pointer === null) {

        swipeJob(1);

      }

    });


    /* ========================================================
       THUMBS-DOWN BUTTON
       ======================================================== */

    dislike.addEventListener("click", () => {

      if (pointer === null) {

        swipeJob(-1);

      }

    });


    /* ========================================================
       KEYBOARD ACCESSIBILITY
       ======================================================== */

    card.tabIndex = 0;

    card.addEventListener("keydown", e => {

      if (
        pointer === null &&
        ["ArrowRight", "ArrowLeft"].includes(e.key)
      ) {

        e.preventDefault();

        swipeJob(
          e.key === "ArrowRight" ? 1 : -1
        );

      }

    });


    /* ========================================================
       INITIALIZE DEMO
       ======================================================== */

    renderJob();

  }

  if (document.readyState === "loading") {

    document.addEventListener(
      "DOMContentLoaded",
      initJobDemo
    );

  } else {

    initJobDemo();

  }

})();
