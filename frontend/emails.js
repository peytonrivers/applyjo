
/* ============================================================
   APPLYJO EMAIL SYSTEM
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
     Uses existing API_URL and apiFetch from style.js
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
     ============================================================ */

  function dateLabel(value) {

    const date = new Date(value);
    const now = new Date();
    const yesterday = new Date();

    yesterday.setDate(now.getDate() - 1);

    // Emails received today

    if (date.toDateString() === now.toDateString()) {

      return date.toLocaleTimeString([], {
        hour: "numeric",
        minute: "2-digit"
      });

    }

    // Emails received yesterday

    if (date.toDateString() === yesterday.toDateString()) {

      return "Yesterday";

    }

    // Older emails

    return date.toLocaleDateString([], {
      month: "short",
      day: "numeric",
      ...(date.getFullYear() !== now.getFullYear()
        ? { year: "numeric" }
        : {})
    });

  }


  /* ============================================================
     SENDER NAME FORMATTING
     ============================================================ */

  function senderName(sender) {

    return sender
      .split("<")[0]
      .trim()
      .replace(/^"|"$/g, "") || sender;

  }


  /* ============================================================
     CREATE HTML ELEMENT

     Uses textContent instead of innerHTML to prevent malicious
     email content from being executed inside ApplyJo.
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
     ============================================================ */

  function render(email) {

    const row = element(
      "button",
      `email-row${email.is_read ? "" : " unread"}`
    );

    row.type = "button";
    row.dataset.id = email.email_id;

    const name = senderName(email.sender);


    // Unread indicator

    const dot = element("span", "dot");

    dot.setAttribute("aria-hidden", "true");


    // Sender icon

    const icon = element(
      "span",
      "sender-icon",
      name.slice(0, 1).toUpperCase()
    );

    icon.setAttribute("aria-hidden", "true");


    // Email information

    const copy = element("span", "email-copy");
    const top = element("span", "email-top");

    top.append(

      element(
        "span",
        "sender",
        name
      ),

      element(
        "span",
        "email-time",
        dateLabel(email.received_at)
      )

    );

    copy.append(

      top,

      element(
        "span",
        "subject",
        email.subject || "(No subject)"
      ),

      element(
        "span",
        "preview",
        email.preview || ""
      )

    );

    row.append(dot, icon, copy);


    // Open the full email when selected

    row.addEventListener("click", () => {

      openEmail(email, row);

    });

    list.append(row);

  }


  /* ============================================================
     LAZY LOAD EMAILS

     Retrieves 20 emails at a time.

     Pagination uses received_at and email_id instead of OFFSET.
     ============================================================ */

  async function loadEmails() {

    // Prevent duplicate or unnecessary requests

    if (loading || !more || failed) return;

    const current = generation;

    loading = true;

    controller = new AbortController();

    status.textContent = "Loading emails…";

    retry.hidden = true;


    /* ==========================================================
       BUILD QUERY PARAMETERS
       ========================================================== */

    const params = new URLSearchParams({

      limit: "20",

      unread_only: String(unread),

      q: get("searchEmail").value.trim(),

      days: get("dateFilter").value

    });


    // Retrieve emails older than the previous batch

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


    /* ==========================================================
       REQUEST EMAILS FROM FASTAPI
       ========================================================== */

    try {

      const data = await request(
        `/emails?${params}`,
        {
          signal: controller.signal
        }
      );


      // Ignore outdated requests after a search or filter change

      if (current !== generation) return;


      // Render emails that have not already been displayed

      for (const email of data.items) {

        if (!seen.has(email.email_id)) {

          seen.add(email.email_id);

          render(email);

        }

      }


      // Store cursor for the next batch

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


        // Continue loading if the inbox does not yet fill
        // the available screen space.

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

     Called when the user changes their search or filters.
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


    // Update local email information

    email.is_read = value;

    row.classList.toggle("unread", !value);


    // Remove read emails from the Unread tab

    if (unread && value) {

      row.remove();

      if (!list.children.length) {

        reset();

      }

    }

  }


  /* ============================================================
     OPEN INDIVIDUAL EMAIL

     Full email content is only retrieved when the user
     selects an email.
     ============================================================ */

  async function openEmail(email, row) {

    const token = ++detailGeneration;

    opened = {
      email,
      row
    };


    /* ==========================================================
       DISPLAY EMAIL INFORMATION
       ========================================================== */

    get("messageSubject").textContent =
      email.subject || "(No subject)";

    get("messageSender").textContent =
      email.sender;

    get("messageDate").textContent =
      new Date(email.received_at).toLocaleString();

    get("messageText").textContent = "";

    get("messageHtml").hidden = true;

    get("messageHtml").removeAttribute("srcdoc");

    get("markUnread").hidden = true;

    get("messageStatus").textContent =
      "Loading message…";

    dialog.showModal();


    /* ==========================================================
       RETRIEVE FULL EMAIL
       ========================================================== */

    try {

      const data = await request(
        `/emails/${encodeURIComponent(email.email_id)}`
      );


      // Ignore responses for previously opened emails

      if (token !== detailGeneration) return;


      /* ========================================================
         DISPLAY HTML EMAIL

         FastAPI must sanitize the HTML before returning it.

         External resources, scripts and forms are blocked.
         ======================================================== */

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

        // Plain-text fallback

        get("messageText").textContent =
          data.body_text ||
          "No plain-text content available.";

      }

      get("messageStatus").textContent = "";


      /* ========================================================
         MARK EMAIL AS READ
         ======================================================== */

      if (!email.is_read) {

        await setRead(email, row, true);

      }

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
     CLOSE EMAIL VIEWER
     ============================================================ */

  get("closeMessage").onclick = () => {

    dialog.close();

  };


  dialog.addEventListener("close", () => {

    detailGeneration++;

    opened = null;

    get("messageHtml").removeAttribute("srcdoc");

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

      await setRead(email, row, false);

      if (token === detailGeneration) {

        dialog.close();

      }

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

      reset();

    };

  });


  /* ============================================================
     EMAIL SEARCH

     Wait 300 milliseconds after typing before sending
     another request to FastAPI.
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

     Detect when the user approaches the bottom of the inbox.

     Start retrieving the next batch 200 pixels before
     the user reaches the bottom.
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
        data.email_address;

      get("initials").textContent =
        data.initials || "AJ";

      get("copyEmail").disabled =
        !data.email_address;

    })

    .catch(error => {

      console.error("Account retrieval error:", error);

      get("emailAddress").textContent =
        "Address unavailable";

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

      get("copyEmail").title = "Unable to copy";

    }

  };


  /* ============================================================
     INITIALIZE EMAIL INBOX
     ============================================================ */

  loadEmails();

})();
