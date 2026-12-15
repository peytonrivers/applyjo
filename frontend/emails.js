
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


    // ── Today ─────────────────────────────────────

    if (date.toDateString() === now.toDateString()) {

      return date.toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
        hour12: true
      });

    }


    // ── Yesterday ─────────────────────────────────

    if (
      date.toDateString() === yesterday.toDateString()
    ) {

      return "Yesterday";

    }


    // ── Current Calendar Year ─────────────────────

    if (date.getFullYear() === now.getFullYear()) {

      return date.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric"
      });

    }


    // ── Previous Calendar Years ───────────────────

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

     Uses textContent instead of innerHTML to prevent
     malicious email content from executing.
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
     RENDER INDIVIDUAL EMAIL ROW

     Displays only:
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


    // ── Unread Indicator ──────────────────────────

    const dot = element("span", "dot");

    dot.setAttribute("aria-hidden", "true");


    // ── Email Content Container ───────────────────

    const copy = element("span", "email-copy");

    const top = element("span", "email-top");


    // ── Subject and Timestamp ─────────────────────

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


    // ── Email Content Preview ─────────────────────

    copy.append(

      top,

      element(
        "span",
        "preview",
        email.preview || ""
      )

    );


    // ── Assemble Email Row ────────────────────────

    row.append(dot, copy);


    // ── Open Full Email When Clicked ──────────────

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


    // ── Build Query Parameters ────────────────────

    const params = new URLSearchParams({

      limit: "20",

      unread_only: String(unread),

      q: get("searchEmail").value.trim(),

      days: get("dateFilter").value

    });


    // ── Include Pagination Cursor ─────────────────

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

      // ── Retrieve Emails From FastAPI ─────────────

      const data = await request(
        `/emails?${params}`,
        {
          signal: controller.signal
        }
      );


      // ── Ignore Outdated Requests ─────────────────

      if (current !== generation) return;


      // ── Render New Emails ────────────────────────

      for (const email of data.items) {

        if (!seen.has(email.email_id)) {

          seen.add(email.email_id);

          render(email);

        }

      }


      // ── Update Pagination Cursor ─────────────────

      cursor = data.next_cursor;

      more = Boolean(cursor);


      // ── Update Loading Status ────────────────────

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


        // ── Continue Loading If Screen Is Not Full ──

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

     Resets pagination when search terms or filters change.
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


    // ── Update Local Email State ──────────────────

    email.is_read = value;

    row.classList.toggle("unread", !value);


    // ── Remove Read Emails From Unread Tab ─────────

    if (unread && value) {

      row.remove();

    }

  }


  /* ============================================================
     OPEN FULL-SCREEN EMAIL

     Retrieves the original email from Supabase Storage
     through FastAPI only when the user opens the email.
     ============================================================ */

  async function openEmail(email, row) {

    const token = ++detailGeneration;

    opened = {
      email,
      row
    };


    // ── Display Email Subject ─────────────────────

    get("messageSubject").textContent =
      email.subject || "(No subject)";


    // ── Display Full Local Date and Time ───────────

    get("messageDate").textContent =
      fullDateLabel(email.received_at);


    // ── Reset Previous Email Content ──────────────

    get("messageText").textContent = "";

    get("messageHtml").hidden = true;

    get("messageHtml").removeAttribute("srcdoc");

    get("markUnread").hidden = true;

    get("messageStatus").textContent =
      "Loading message…";


    // ── Open Full-Screen Email Viewer ──────────────

    dialog.showModal();

    document.body.classList.add("email-open");

    get("messageContent").scrollTop = 0;


    try {

      // ── Retrieve Full Email ──────────────────────

      const data = await request(
        `/emails/${encodeURIComponent(email.email_id)}`
      );


      // ── Ignore Outdated Email Requests ────────────

      if (token !== detailGeneration) return;


      // ── Display Sanitized HTML Email ──────────────

      if (data.safe_body_html) {

        const frame = get("messageHtml");

        frame.srcdoc = `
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
          ${data.safe_body_html}
        `;

        frame.hidden = false;


      } else {

        // ── Plain-Text Email Fallback ───────────────

        get("messageText").textContent =
          data.body_text ||
          "No plain-text content available.";

      }


      // ── Clear Loading Status ─────────────────────

      get("messageStatus").textContent = "";


      // ── Automatically Mark Email as Read ─────────

      if (!email.is_read) {

        await setRead(email, row, true);

      }


      // ── Display Mark Unread Button ───────────────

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

    // ── Restore Inbox Scrolling ───────────────────

    document.body.classList.remove("email-open");


    // ── Invalidate Previous Email Requests ─────────

    detailGeneration++;

    opened = null;


    // ── Clear Email HTML ──────────────────────────

    get("messageHtml").removeAttribute("srcdoc");


    // ── Refresh Empty Unread Inbox ────────────────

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

      // ── Update Read Status in Supabase ────────────

      await setRead(email, row, false);


      // ── Return to Inbox ──────────────────────────

      if (token === detailGeneration) {

        dialog.close();

      }


      // ── Refresh Unread Emails ─────────────────────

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


      // ── Update Active Tab ────────────────────────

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


      // ── Reload Emails ────────────────────────────

      reset();

    };

  });


  /* ============================================================
     EMAIL SEARCH

     Waits 300 milliseconds after the user stops typing.
     FastAPI performs case-insensitive searching across
     the sender, subject and email body.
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

     Displays the user's ApplyJo email address and their
     first and last name initials.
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
