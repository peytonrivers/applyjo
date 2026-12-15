
/* ============================================================
   APPLYJO EMAIL SYSTEM
   Uses API_URL and apiFetch from style.js
   ============================================================ */

(() => {

  const get = id => document.getElementById(id);

  const list = get("emailList");
  const status = get("status");
  const retry = get("retry");
  const dialog = get("messageDialog");


  /* ============================================================
     EMAIL STATE
     ============================================================ */

  let cursor = null;
  let loading = false;
  let more = true;
  let unread = false;

  let generation = 0;
  let controller;
  let searchTimer;

  let opened = null;
  let detailGeneration = 0;

  let failed = false;

  const seen = new Set();


  /* ============================================================
     API REQUESTS
     ============================================================ */

  const request = async (path, options = {}) => {

    const response = await apiFetch(
      `${API_URL}${path}`,
      options
    );

    if (!response || !response.ok) {
      throw new Error("Request failed");
    }

    return response.json();

  };


  /* ============================================================
     EMAIL DATE FORMATTING

     Automatically converts UTC timestamps into the user's
     local timezone.

     Today:         10:42 PM
     Yesterday:     Yesterday
     Current year:  May 26
     Previous year: 11/28/25
     ============================================================ */

  function dateLabel(value) {

    if (!value) return "";

    const date = new Date(value);
    const now = new Date();

    if (Number.isNaN(date.getTime())) {
      return "";
    }

    const yesterday = new Date(now);

    yesterday.setDate(yesterday.getDate() - 1);


    // Today

    if (date.toDateString() === now.toDateString()) {

      return date.toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
        hour12: true
      });

    }


    // Yesterday

    if (date.toDateString() === yesterday.toDateString()) {

      return "Yesterday";

    }


    // Current calendar year

    if (date.getFullYear() === now.getFullYear()) {

      return date.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric"
      });

    }


    // Previous calendar years

    return date.toLocaleDateString("en-US", {
      month: "numeric",
      day: "numeric",
      year: "2-digit"
    });

  }


  /* ============================================================
     FULL EMAIL DATE FORMATTING
     ============================================================ */

  function fullDateLabel(value) {

    if (!value) return "";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return "";
    }

    return date.toLocaleString("en-US", {
      month: "long",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
      hour12: true
    });

  }


  /* ============================================================
     CREATE HTML ELEMENT
     ============================================================ */

  function element(tag, cls, text) {

    const el = document.createElement(tag);

    el.className = cls;

    if (text !== undefined) {
      el.textContent = text;
    }

    return el;

  }


  /* ============================================================
     RESPONSIVE HTML EMAIL RENDERING

     Resizes the displayed email based on the available
     screen width without modifying original.eml.

     Maintains iframe sandbox and security restrictions.
     ============================================================ */

  function responsiveEmailHTML(safeHTML) {

    return `
      <!DOCTYPE html>
      <html lang="en">

      <head>

        <meta charset="UTF-8">

        <meta
          name="viewport"
          content="width=device-width, initial-scale=1.0"
        >

        <meta
          http-equiv="Content-Security-Policy"
          content="
            default-src 'none';
            style-src 'unsafe-inline';
            img-src data:;
            base-uri 'none';
            form-action 'none';
          "
        >

        <style>

          * {
            box-sizing: border-box;
          }

          html,
          body {
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
          }

          body {
            overflow-wrap: anywhere;
            -webkit-text-size-adjust: 100%;
            text-size-adjust: 100%;
          }

          img,
          video {
            max-width: 100% !important;
            height: auto !important;
          }

          table {
            max-width: 100% !important;
            min-width: 0 !important;
          }

          td,
          th,
          div,
          section,
          p {
            max-width: 100% !important;
            min-width: 0 !important;
            overflow-wrap: anywhere !important;
          }

          pre {
            max-width: 100% !important;
            white-space: pre-wrap !important;
            overflow-wrap: anywhere !important;
          }

          a {
            overflow-wrap: anywhere !important;
          }


          /* ================================================
             MOBILE EMAIL FORMATTING
             ================================================ */

          @media (max-width: 600px) {

            html,
            body {
              width: 100% !important;
              max-width: 100% !important;
              min-width: 0 !important;
            }

            table {
              width: 100% !important;
              max-width: 100% !important;
              min-width: 0 !important;
              table-layout: fixed !important;
            }

            td,
            th {
              max-width: 100% !important;
              min-width: 0 !important;
              white-space: normal !important;
              overflow-wrap: anywhere !important;
            }

            div,
            section,
            article,
            p {
              max-width: 100% !important;
              min-width: 0 !important;
            }

            a,
            span,
            p {
              overflow-wrap: anywhere !important;
              word-break: break-word !important;
            }

            img {
              max-width: 100% !important;
              height: auto !important;
            }

            pre {
              white-space: pre-wrap !important;
              overflow-wrap: anywhere !important;
            }

          }

        </style>

      </head>

      <body>

        ${safeHTML}

      </body>

      </html>
    `;

  }


  /* ============================================================
     RENDER INDIVIDUAL EMAIL ROW

     Displays:
       - Unread indicator
       - Email subject
       - Email content preview
       - Local date/time

     Sender addresses and company initials are not displayed.
     ============================================================ */

  function render(email) {

    const row = element(
      "button",
      `email-row${email.is_read ? "" : " unread"}`
    );

    row.type = "button";

    row.dataset.id = email.email_id;


    // Unread indicator

    const dot = element("span", "dot");

    dot.setAttribute("aria-hidden", "true");


    // Email content container

    const copy = element("span", "email-copy");

    const top = element("span", "email-top");


    // Subject and timestamp

    top.append(

      element(
        "span",
        "subject",
        email.subject || "(No subject)"
      ),

      element(
        "span",
        "email-time",
        dateLabel(email.received_at)
      )

    );


    // Email content preview

    copy.append(

      top,

      element(
        "span",
        "preview",
        email.preview || ""
      )

    );


    // Assemble email row

    row.append(dot, copy);


    // Open full email when clicked

    row.addEventListener("click", () => {

      openEmail(email, row);

    });

    list.append(row);

  }


  /* ============================================================
     LAZY LOAD EMAILS

     Retrieves 20 emails at a time using cursor-based
     pagination.
     ============================================================ */

  async function loadEmails() {

    if (loading || !more || failed) return;

    const current = generation;

    loading = true;

    controller = new AbortController();

    status.textContent = "Loading emails…";

    retry.hidden = true;


    // Build query parameters

    const params = new URLSearchParams({

      limit: "20",

      unread_only: String(unread),

      q: get("searchEmail").value.trim(),

      days: get("dateFilter").value

    });


    // Include pagination cursor

    if (cursor) {

      params.set(
        "before_received_at",
        cursor.received_at
      );

      params.set(
        "before_email_id",
        cursor.email_id
      );

    }


    try {

      // Retrieve emails from FastAPI

      const data = await request(
        `/emails?${params}`,
        {
          signal: controller.signal
        }
      );


      // Ignore outdated requests

      if (current !== generation) return;


      // Render new emails

      for (const email of data.items) {

        if (!seen.has(email.email_id)) {

          seen.add(email.email_id);

          render(email);

        }

      }


      // Update pagination cursor

      cursor = data.next_cursor;

      more = Boolean(cursor);


      // Update loading status

      status.textContent = !seen.size

        ? "No emails found."

        : more

          ? ""

          : "You're all caught up.";


    } catch (error) {

      if (
        current !== generation ||
        error.name === "AbortError"
      ) {

        return;

      }

      console.error("Email loading error:", error);

      failed = true;

      status.textContent = "Unable to load emails.";

      retry.hidden = false;


    } finally {

      if (current === generation) {

        loading = false;


        // Continue loading if screen is not full

        if (
          more &&
          !failed &&
          get("sentinel").getBoundingClientRect().top
            < innerHeight + 200
        ) {

          requestAnimationFrame(loadEmails);

        }

      }

    }

  }


  /* ============================================================
     RESET EMAIL INBOX
     ============================================================ */

  function reset() {

    generation++;

    controller?.abort();

    cursor = null;

    loading = false;
    more = true;
    failed = false;

    seen.clear();

    list.replaceChildren();

    loadEmails();

  }


  /* ============================================================
     UPDATE EMAIL READ STATUS
     ============================================================ */

  async function setRead(email, row, value) {

    await request(

      `/emails/${encodeURIComponent(email.email_id)}/read`,

      {

        method: "PATCH",

        headers: {
          "Content-Type": "application/json"
        },

        body: JSON.stringify({
          is_read: value
        })

      }

    );


    // Update local email state

    email.is_read = value;

    row.classList.toggle("unread", !value);


    // Remove read emails from unread tab

    if (unread && value) {

      row.remove();

    }

  }


  /* ============================================================
     OPEN FULL-SCREEN EMAIL

     Retrieves the original email from Supabase Storage
     through FastAPI only when the user opens the email.

     HTML content is rendered responsively.
     ============================================================ */

  async function openEmail(email, row) {

    const token = ++detailGeneration;

    opened = {
      email,
      row
    };


    // Display email subject

    get("messageSubject").textContent =
      email.subject || "(No subject)";


    // Display full local date and time

    get("messageDate").textContent =
      fullDateLabel(email.received_at);


    // Reset previous email content

    get("messageText").textContent = "";

    get("messageHtml").hidden = true;

    get("messageHtml").removeAttribute("srcdoc");

    get("markUnread").hidden = true;

    get("messageStatus").textContent =
      "Loading message…";


    // Open full-screen email viewer

    dialog.showModal();

    document.body.classList.add("email-open");

    get("messageContent").scrollTop = 0;


    try {

      // Retrieve full email

      const data = await request(
        `/emails/${encodeURIComponent(email.email_id)}`
      );


      // Ignore outdated email requests

      if (token !== detailGeneration) return;


      /* ======================================================
         DISPLAY RESPONSIVE HTML EMAIL
         ====================================================== */

      if (data.safe_body_html) {

        const frame = get("messageHtml");

        frame.srcdoc = responsiveEmailHTML(
          data.safe_body_html
        );

        frame.hidden = false;


      } else {

        // Plain-text email fallback

        get("messageText").textContent =
          data.body_text ||
          "No plain-text content available.";

      }


      // Clear loading status

      get("messageStatus").textContent = "";


      // Automatically mark email as read

      if (!email.is_read) {

        await setRead(email, row, true);

      }


      // Display mark unread button

      if (token === detailGeneration) {

        get("markUnread").hidden = false;

      }


    } catch (error) {

      console.error("Email retrieval error:", error);

      if (token === detailGeneration) {

        get("messageStatus").textContent =
          "Unable to load message or update read status. Reopen to retry.";

      }

    }

  }


  /* ============================================================
     RETURN TO EMAIL INBOX
     ============================================================ */

  get("closeMessage").onclick = () => {

    dialog.close();

  };


  dialog.addEventListener("close", () => {

    // Restore inbox scrolling

    document.body.classList.remove("email-open");


    // Invalidate previous email requests

    detailGeneration++;

    opened = null;


    // Clear email HTML

    get("messageHtml").removeAttribute("srcdoc");


    // Refresh empty unread inbox

    if (unread && !list.children.length) {

      reset();

    }

  });


  /* ============================================================
     MARK EMAIL AS UNREAD
     ============================================================ */

  get("markUnread").onclick = async () => {

    if (!opened) return;

    const { email, row } = opened;

    const token = detailGeneration;

    get("markUnread").disabled = true;


    try {

      // Update read status in Supabase

      await setRead(email, row, false);


      // Return to inbox

      if (token === detailGeneration) {

        dialog.close();

      }


      // Refresh unread emails

      if (unread) {

        reset();

      }


    } catch (error) {

      console.error("Read status error:", error);

      if (token === detailGeneration) {

        get("messageStatus").textContent =
          "Unable to update read status.";

      }


    } finally {

      get("markUnread").disabled = false;

    }

  };


  /* ============================================================
     ALL AND UNREAD EMAIL TABS
     ============================================================ */

  document.querySelectorAll("[data-unread]").forEach(button => {

    button.onclick = () => {

      unread = button.dataset.unread === "true";


      // Update active tab

      document.querySelectorAll("[data-unread]").forEach(b => {

        b.classList.toggle(
          "active",
          b === button
        );

        b.setAttribute(
          "aria-pressed",
          String(b === button)
        );

      });


      // Reload emails

      reset();

    };

  });


  /* ============================================================
     EMAIL SEARCH

     Waits 300 milliseconds after the user stops typing.
     ============================================================ */

  get("searchEmail").addEventListener("input", () => {

    clearTimeout(searchTimer);

    searchTimer = setTimeout(reset, 300);

  });


  /* ============================================================
     EMAIL DATE FILTER
     ============================================================ */

  get("dateFilter").onchange = reset;


  /* ============================================================
     FILTER BUTTON
     ============================================================ */

  get("filterButton").onclick = () => {

    const panel = get("filters");

    panel.hidden = !panel.hidden;

    get("filterButton").setAttribute(
      "aria-expanded",
      String(!panel.hidden)
    );

  };


  /* ============================================================
     RETRY FAILED EMAIL REQUEST
     ============================================================ */

  retry.onclick = () => {

    failed = false;

    loadEmails();

  };


  /* ============================================================
     AUTOMATIC LAZY LOADING

     Retrieves the next batch of emails when the user
     approaches within 200 pixels of the bottom.
     ============================================================ */

  const emailObserver = new IntersectionObserver(

    entries => {

      if (entries.some(entry => entry.isIntersecting)) {

        loadEmails();

      }

    },

    {
      rootMargin: "200px"
    }

  );

  emailObserver.observe(get("sentinel"));


  /* ============================================================
     RETRIEVE USER ACCOUNT INFORMATION
     ============================================================ */

  request("/emails/account")

    .then(data => {

      get("emailAddress").textContent =
        data.email_address || "Address unavailable";

      get("initials").textContent =
        data.initials || "AJ";

      get("copyEmail").disabled =
        !data.email_address;

    })

    .catch(error => {

      console.error("Account retrieval error:", error);

      get("emailAddress").textContent =
        "Address unavailable";

      get("copyEmail").disabled = true;

    });


  /* ============================================================
     COPY APPLYJO EMAIL ADDRESS
     ============================================================ */

  get("copyEmail").onclick = async () => {

    try {

      await navigator.clipboard.writeText(
        get("emailAddress").textContent
      );

      get("copyEmail").title = "Copied!";


    } catch (error) {

      console.error("Clipboard error:", error);

      get("copyEmail").title = "Unable to copy";

    }

  };


  /* ============================================================
     INITIALIZE EMAIL INBOX
     ============================================================ */

  loadEmails();

})();
