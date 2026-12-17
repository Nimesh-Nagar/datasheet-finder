// Datasheet Finder v0.1: search page logic

// ============================================================
// 1. Find the page elements once
// ============================================================
const form = document.getElementById("search-form");
const input = document.getElementById("q");
const button = document.getElementById("search-btn");
const statusEl = document.getElementById("status");
const warningEl = document.getElementById("warning");
const resultsEl = document.getElementById("results");

const TYPE_LABELS = {
  datasheet: "Datasheet",
  reference_manual: "Reference manual",
  errata: "Errata",
  user_guide: "User guide",
  app_note: "App note",
  other: "Document",
};
const TYPE_SHORT = {
  datasheet: "DS",
  reference_manual: "RM",
  errata: "ES",
  user_guide: "UG",
  app_note: "AN",
  other: "DOC",
};

let currentRequest = null; // lets a new search cancel the previous one

// ============================================================
// 2. Small helpers
// ============================================================

// Build DOM elements safely. Text always goes in as textContent,
// never innerHTML, so data from the API can't inject HTML or scripts.
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else if (key === "style") node.style.cssText = value;
    else node.setAttribute(key, value);
  }
  for (const child of children) {
    if (child == null) continue;
    node.append(
      child instanceof Node ? child : document.createTextNode(String(child)),
    );
  }
  return node;
}

// Only allow real web links. Blocks e.g. "javascript:..." URLs.
function safeUrl(raw) {
  try {
    const url = new URL(raw);
    return url.protocol === "https:" || url.protocol === "http:" ? url : null;
  } catch {
    return null;
  }
}

function typeColors(type) {
  const key = TYPE_LABELS[type] ? type : "other";
  return `color: var(--t-${key}); background: var(--b-${key});`;
}

function setStatus(text, isError = false) {
  statusEl.textContent = "";
  statusEl.classList.toggle("error", isError);
  if (text instanceof Node) statusEl.append(text);
  else statusEl.textContent = text;
}

// ============================================================
// 3. Rendering
// ============================================================
function renderLoading() {
  resultsEl.replaceChildren(
    ...[0, 1, 2].map(() =>
      el("li", { class: "skeleton", "aria-hidden": "true" }),
    ),
  );
  warningEl.hidden = true;
  setStatus("Searching sources…");
}

function renderCard(hit) {
  const url = safeUrl(hit.url);
  if (!url) return null; // skip anything that isn't a proper web link

  const copyBtn = el(
    "button",
    { class: "icon-btn", type: "button" },
    "Copy link",
  );
  copyBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(url.href);
      copyBtn.textContent = "Copied";
    } catch {
      copyBtn.textContent = "Copy failed";
    }
    setTimeout(() => (copyBtn.textContent = "Copy link"), 1500);
  });

  return el(
    "li",
    { class: "card" },
    el(
      "div",
      {
        class: "doc-icon",
        style: typeColors(hit.document_type),
        "aria-hidden": "true",
      },
      TYPE_SHORT[hit.document_type] || "DOC",
    ),
    el(
      "div",
      {},
      el("h3", {}, hit.title),
      el(
        "div",
        { class: "meta" },
        el(
          "span",
          { class: "badge", style: typeColors(hit.document_type) },
          TYPE_LABELS[hit.document_type] || "Document",
        ),
        el("span", { class: "part" }, hit.part_number),
        el("span", { class: "dot" }, hit.manufacturer),
        el("span", { class: "dot" }, url.hostname.replace(/^www\./, "")),
      ),
    ),
    el(
      "div",
      { class: "actions" },
      el(
        "a",
        {
          class: "icon-btn primary",
          href: url.href,
          target: "_blank",
          rel: "noopener noreferrer",
        },
        "Open PDF ↗",
      ),
      copyBtn,
    ),
  );
}

function renderResults(data, ms) {
  const cards = data.hits.map(renderCard).filter(Boolean);

  if (data.errors.length) {
    warningEl.textContent =
      "Some sources didn't respond, so results may be incomplete: " +
      data.errors.join(", ") +
      ".";
    warningEl.hidden = false;
  } else {
    warningEl.hidden = true;
  }

  if (!cards.length) {
    resultsEl.replaceChildren(
      el(
        "li",
        { class: "empty" },
        el("strong", {}, `No documents found for "${data.query}"`),
        "Try the chip or family name (e.g. MCXN236 instead of a board name), or fewer characters.",
      ),
    );
    setStatus("");
    return;
  }

  resultsEl.replaceChildren(...cards);
  const noun = cards.length === 1 ? "document" : "documents";
  setStatus(
    el(
      "span",
      {},
      el("strong", {}, `${cards.length} ${noun}`),
      ` for "${data.query}" · ${(ms / 1000).toFixed(1)} s`,
    ),
  );
}

// ============================================================
// 4. Talking to the API
// ============================================================
async function search(query, { updateUrl = true } = {}) {
  query = query.trim();
  if (query.length < 2) {
    setStatus("Type at least 2 characters.", true);
    input.focus();
    return;
  }

  input.value = query;
  if (updateUrl)
    history.pushState({ q: query }, "", `?q=${encodeURIComponent(query)}`);

  currentRequest?.abort(); // cancel an older search still running
  currentRequest = new AbortController();
  const started = performance.now();
  button.disabled = true;
  renderLoading();

  try {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`, {
      signal: currentRequest.signal,
    });
    if (!response.ok) throw new Error(`Server answered ${response.status}`);
    const data = await response.json();
    renderResults(data, performance.now() - started);
  } catch (err) {
    if (err.name === "AbortError") return; // replaced by a newer search: nothing to show
    resultsEl.replaceChildren();
    setStatus(
      "The search failed. Is the server running? (" + err.message + ")",
      true,
    );
  } finally {
    button.disabled = false;
  }
}

// ============================================================
// 5. Wire up events
// ============================================================
form.addEventListener("submit", (event) => {
  event.preventDefault(); // stop the browser reloading the page
  search(input.value);
});

document
  .querySelectorAll(".chip")
  .forEach((chip) =>
    chip.addEventListener("click", () => search(chip.dataset.q)),
  );

// "/" jumps to the search box (unless you're already typing somewhere)
document.addEventListener("keydown", (event) => {
  if (event.key === "/" && document.activeElement !== input) {
    event.preventDefault();
    input.focus();
    input.select();
  }
});

// Back/forward buttons and shared links like /?q=stm32
window.addEventListener("popstate", () => {
  const q = new URLSearchParams(location.search).get("q");
  if (q) search(q, { updateUrl: false });
});
const initial = new URLSearchParams(location.search).get("q");
if (initial) search(initial, { updateUrl: false });
else input.focus();
