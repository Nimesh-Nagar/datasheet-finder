// Datasheet Finder v0.1: search page logic
//
// Page layout after a search:
//   1. Featured part  - photo, status, price, stock, actions, tabs (specs / pricing / compliance)
//   2. Documents      - filter by type; the chip's own documents, then "related" ones folded away
//   3. Boards & kits  - development boards that use this chip
//   4. All parts      - every matching part; click a row to feature it in panel 1

// ============================================================
// 1. Page elements and state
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
const TYPE_ICONS = {
  datasheet: "fileText",
  reference_manual: "book",
  errata: "alert",
  user_guide: "compass",
  app_note: "bulb",
  other: "file",
};

const state = {
  data: null, // last API response
  selected: null, // part number shown in the featured panel
  tab: "specs", // open tab in the featured panel
  docFilter: "all", // document type filter
  ms: 0, // how long the search took
};

let currentRequest = null; // lets a new search cancel the previous one

// ============================================================
// 2. Icons: inline SVG (Lucide-style, 24x24, stroke).
//    Each icon is a list of [tag, attributes]. No external library needed.
// ============================================================
const ICONS = {
  search: [
    ["circle", { cx: 11, cy: 11, r: 7 }],
    ["path", { d: "m20 20-3.5-3.5" }],
  ],
  chip: [
    ["rect", { x: 4, y: 4, width: 16, height: 16, rx: 2 }],
    ["rect", { x: 9, y: 9, width: 6, height: 6 }],
    ["path", { d: "M9 2v2M15 2v2M9 20v2M15 20v2M2 9h2M2 15h2M20 9h2M20 15h2" }],
  ],
  board: [
    ["rect", { x: 3, y: 3, width: 18, height: 18, rx: 2 }],
    ["path", { d: "M11 9h4a2 2 0 0 0 2-2V3" }],
    ["circle", { cx: 9, cy: 9, r: 2 }],
    ["path", { d: "M7 21v-4a2 2 0 0 1 2-2h4" }],
    ["circle", { cx: 15, cy: 15, r: 2 }],
  ],
  file: [
    [
      "path",
      { d: "M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" },
    ],
    ["path", { d: "M14 2v4a2 2 0 0 0 2 2h4" }],
  ],
  fileText: [
    [
      "path",
      { d: "M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" },
    ],
    ["path", { d: "M14 2v4a2 2 0 0 0 2 2h4" }],
    ["path", { d: "M10 9H8M16 13H8M16 17H8" }],
  ],
  book: [
    ["path", { d: "M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z" }],
    ["path", { d: "M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z" }],
  ],
  alert: [
    [
      "path",
      {
        d: "m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3",
      },
    ],
    ["path", { d: "M12 9v4M12 17h.01" }],
  ],
  compass: [
    ["circle", { cx: 12, cy: 12, r: 10 }],
    [
      "path",
      {
        d: "m16.24 7.76-1.8 5.4a2 2 0 0 1-1.28 1.28l-5.4 1.8 1.8-5.4a2 2 0 0 1 1.28-1.28z",
      },
    ],
  ],
  bulb: [
    [
      "path",
      {
        d: "M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5",
      },
    ],
    ["path", { d: "M9 18h6M10 22h4" }],
  ],
  external: [
    ["path", { d: "M15 3h6v6M10 14 21 3" }],
    ["path", { d: "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" }],
  ],
  globe: [
    ["circle", { cx: 12, cy: 12, r: 10 }],
    ["path", { d: "M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20M2 12h20" }],
  ],
  copy: [
    ["rect", { x: 8, y: 8, width: 14, height: 14, rx: 2 }],
    ["path", { d: "M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" }],
  ],
  check: [["path", { d: "M20 6 9 17l-5-5" }]],
  verified: [
    [
      "path",
      {
        d: "M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76Z",
      },
    ],
    ["path", { d: "m9 12 2 2 4-4" }],
  ],
  tag: [
    [
      "path",
      {
        d: "M12.59 2.59A2 2 0 0 0 11.17 2H4a2 2 0 0 0-2 2v7.17a2 2 0 0 0 .59 1.42l8.7 8.7a2.43 2.43 0 0 0 3.42 0l6.58-6.58a2.43 2.43 0 0 0 0-3.42z",
      },
    ],
    ["circle", { cx: 7.5, cy: 7.5, r: 1 }],
  ],
  box: [
    [
      "path",
      {
        d: "M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z",
      },
    ],
    ["path", { d: "M12 22V12M3.3 7l8.7 5 8.7-5" }],
  ],
  clock: [
    ["circle", { cx: 12, cy: 12, r: 10 }],
    ["path", { d: "M12 6v6l4 2" }],
  ],
  layers: [
    ["path", { d: "m12 2 10 5-10 5L2 7z" }],
    ["path", { d: "m2 17 10 5 10-5M2 12l10 5 10-5" }],
  ],
  factory: [
    ["path", { d: "M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z" }],
    [
      "path",
      {
        d: "M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2",
      },
    ],
    ["path", { d: "M10 6h4M10 10h4M10 14h4M10 18h4" }],
  ],
  cart: [
    ["circle", { cx: 8, cy: 21, r: 1 }],
    ["circle", { cx: 19, cy: 21, r: 1 }],
    [
      "path",
      {
        d: "M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12",
      },
    ],
  ],
  play: [["polygon", { points: "6 3 20 12 6 21 6 3" }]],
  sliders: [
    [
      "path",
      {
        d: "M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M2 14h4M10 8h4M18 16h4",
      },
    ],
  ],
  shield: [
    [
      "path",
      {
        d: "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z",
      },
    ],
    ["path", { d: "m9 12 2 2 4-4" }],
  ],
  leaf: [
    [
      "path",
      {
        d: "M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z",
      },
    ],
    ["path", { d: "M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12" }],
  ],
  flask: [
    [
      "path",
      {
        d: "M10 2v7.31M14 9.3V1.99M8.5 2h7M14 9.3a6.5 6.5 0 1 1-4 0M5.52 16h12.96",
      },
    ],
  ],
  droplet: [
    [
      "path",
      {
        d: "M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5C6 11.1 5 13 5 15a7 7 0 0 0 7 7z",
      },
    ],
  ],
  plane: [
    [
      "path",
      {
        d: "M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z",
      },
    ],
  ],
  receipt: [
    [
      "path",
      {
        d: "M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z",
      },
    ],
    ["path", { d: "M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8M12 17.5v-11" }],
  ],
  chevron: [["path", { d: "m6 9 6 6 6-6" }]],
  info: [
    ["circle", { cx: 12, cy: 12, r: 10 }],
    ["path", { d: "M12 16v-4M12 8h.01" }],
  ],
};

const SVG_NS = "http://www.w3.org/2000/svg";

function icon(name, size = 16, extraClass = "") {
  const svg = document.createElementNS(SVG_NS, "svg");
  for (const [k, v] of Object.entries({
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": 2,
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "aria-hidden": "true",
    class: `icon ${extraClass}`.trim(),
  }))
    svg.setAttribute(k, v);
  for (const [tag, attrs] of ICONS[name] || ICONS.info) {
    const child = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) child.setAttribute(k, v);
    svg.append(child);
  }
  return svg;
}

// ============================================================
// 3. Small helpers
// ============================================================

// Build DOM elements safely. Text always goes in as textContent,
// never innerHTML, so data from the API can't inject HTML or scripts.
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "style") node.style.cssText = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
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

function hostOf(url) {
  return url.hostname.replace(/^www\./, "");
}

// "₹1,046.93" (or "INR 1,046.93" if the browser doesn't know the currency).
function money(value, currency) {
  if (value === null || value === undefined) return "—";
  try {
    return new Intl.NumberFormat(undefined, {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(value);
  } catch {
    return `${currency || ""} ${Number(value).toFixed(2)}`.trim();
  }
}

function number(value) {
  return new Intl.NumberFormat().format(value);
}

function typeColors(type) {
  const key = TYPE_LABELS[type] ? type : "other";
  return `color: var(--t-${key}); background: var(--b-${key});`;
}

function param(part, ...names) {
  for (const name of names) {
    const found = part.parameters.find((p) => p.name === name);
    if (found) return found.value;
  }
  return "";
}

function packageOf(part) {
  return param(part, "Supplier Device Package", "Package / Case");
}

// Lifecycle status -> label and colour tone.
function lifecycle(part) {
  const status = (part.status || "").toLowerCase();
  if (
    part.end_of_life ||
    part.discontinued ||
    status.includes("obsolete") ||
    status.includes("discontinued")
  ) {
    return { label: part.status || "Discontinued", tone: "critical" };
  }
  if (
    status.includes("not for new") ||
    status.includes("last time") ||
    status.includes("nrnd")
  ) {
    return { label: part.status, tone: "caution" };
  }
  if (status === "active") return { label: "Active", tone: "good" };
  return { label: part.status || "Status unknown", tone: "neutral" };
}

function stockInfo(part) {
  if (part.stock === null || part.stock === undefined)
    return { text: "Unknown", tone: "" };
  if (part.stock > 0)
    return { text: `${number(part.stock)} in stock`, tone: "good" };
  return { text: "Out of stock", tone: "critical" };
}

function badge(text, tone, iconName) {
  return el(
    "span",
    { class: `badge tone-${tone}` },
    iconName ? icon(iconName, 12) : null,
    text,
  );
}

// A product photo with a chip/board icon if it is missing or fails to load.
function photo(part, size = 64) {
  const fallbackIcon = part.kind === "board" ? "board" : "chip";
  const box = el("div", { class: "photo" });
  const url = safeUrl(part.photo_url);
  if (!url) {
    box.classList.add("placeholder");
    box.append(icon(fallbackIcon, size));
    return box;
  }
  const img = el("img", {
    src: url.href,
    alt: `Photo of ${part.part_number}`,
    loading: "lazy",
    referrerpolicy: "no-referrer",
  });
  img.addEventListener("error", () => {
    box.classList.add("placeholder");
    box.replaceChildren(icon(fallbackIcon, size));
  });
  box.append(img);
  return box;
}

function linkButton(href, label, iconName, primary = false, small = false) {
  const url = safeUrl(href);
  if (!url) return null;
  return el(
    "a",
    {
      class: `button${primary ? " primary" : ""}${small ? " small" : ""}`,
      href: url.href,
      target: "_blank",
      rel: "noopener noreferrer",
    },
    icon(iconName, small ? 14 : 16),
    label,
  );
}

function copyButton(text, label = "Copy link", small = false) {
  const btn = el(
    "button",
    {
      class: `button${small ? " small" : ""}`,
      type: "button",
      title: `Copy: ${text}`,
    },
    icon("copy", small ? 14 : 16),
    el("span", {}, label),
  );
  btn.addEventListener("click", async () => {
    const span = btn.querySelector("span");
    try {
      await navigator.clipboard.writeText(text);
      btn.replaceChild(icon("check", small ? 14 : 16), btn.firstChild);
      span.textContent = "Copied";
    } catch {
      span.textContent = "Copy failed";
    }
    setTimeout(() => {
      btn.replaceChild(icon("copy", small ? 14 : 16), btn.firstChild);
      span.textContent = label;
    }, 1500);
  });
  return btn;
}

function setStatus(content, isError = false) {
  statusEl.classList.toggle("error", isError);
  statusEl.replaceChildren(
    ...(content instanceof Node
      ? [content]
      : [document.createTextNode(content || "")]),
  );
}

function sectionHead(title, iconName, count, extra = null) {
  return el(
    "div",
    { class: "block-head" },
    el(
      "h2",
      {},
      icon(iconName, 18),
      title,
      count !== undefined ? el("span", { class: "count" }, count) : null,
    ),
    extra,
  );
}

// ============================================================
// 4. Featured part panel
// ============================================================
function renderPartPanel(part, hits) {
  const life = lifecycle(part);
  const stock = stockInfo(part);
  const datasheet = hits.find(
    (h) => h.group === "chip" && h.variants.includes(part.part_number),
  );
  const datasheetUrl = datasheet ? datasheet.url : part.datasheet_url;

  const crumbs = el(
    "div",
    { class: "crumbs" },
    icon("layers", 13),
    part.category_path.flatMap((name, i) =>
      i ? [el("span", { class: "sep" }, "›"), name] : [name],
    ),
  );

  const facts = el(
    "div",
    { class: "facts" },
    fact(
      "tag",
      "Price",
      money(part.unit_price, part.currency),
      part.price_breaks.length > 1
        ? `from ${money(part.price_breaks[part.price_breaks.length - 1].unit_price, part.currency)} at ${number(part.price_breaks[part.price_breaks.length - 1].quantity)}+`
        : "per unit",
    ),
    fact(
      "box",
      "Stock",
      stock.text,
      part.min_order ? `Min. order ${number(part.min_order)}` : "",
      stock.tone,
    ),
    fact(
      "clock",
      "Lead time",
      part.lead_weeks ? `${part.lead_weeks} weeks` : "—",
      "from the manufacturer",
    ),
    fact(
      "chip",
      "Package",
      packageOf(part) || (part.kind === "board" ? "Board" : "—"),
      param(part, "Mounting Type"),
    ),
  );

  const actions = el(
    "div",
    { class: "actions" },
    linkButton(
      datasheetUrl,
      datasheet && datasheet.is_pdf === false ? "Datasheet page" : "Datasheet",
      "fileText",
      true,
    ),
    linkButton(part.product_url, "Buy on DigiKey", "cart"),
    linkButton(part.video_url, "Video", "play"),
    copyButton(part.part_number, "Copy part number"),
  );

  const top = el(
    "div",
    { class: "part-top" },
    photo(part, 72),
    el(
      "div",
      {},
      part.category_path.length ? crumbs : null,
      el(
        "div",
        { class: "part-title" },
        el("h2", {}, part.part_number),
        badge(life.label, life.tone, life.tone === "good" ? "check" : "alert"),
        part.kind === "board" ? badge("Board", "neutral", "board") : null,
      ),
      el(
        "div",
        { class: "maker" },
        icon("factory", 14),
        part.manufacturer,
        part.series
          ? el("span", { class: "dot" }, `Series ${part.series}`)
          : null,
        part.base_product
          ? el("span", { class: "dot" }, `Family ${part.base_product}`)
          : null,
      ),
      el("p", { class: "desc" }, part.detailed_description || part.description),
      part.description && part.description !== part.detailed_description
        ? el("p", { class: "desc-short" }, part.description)
        : null,
      facts,
      actions,
    ),
  );

  const tabs = [
    {
      id: "specs",
      label: "Specifications",
      short: "Specs",
      iconName: "sliders",
      count: part.parameters.length,
    },
    {
      id: "pricing",
      label: "Pricing",
      short: "Price",
      iconName: "tag",
      count: part.price_breaks.length,
    },
    {
      id: "compliance",
      label: "Compliance",
      short: "Compliance",
      iconName: "shield",
    },
  ];
  const panel = el(
    "div",
    { class: "tab-panel", role: "tabpanel" },
    renderTab(state.tab, part),
  );
  const tabBar = el(
    "div",
    { class: "tabs", role: "tablist" },
    tabs.map((t) =>
      el(
        "button",
        {
          class: "tab",
          role: "tab",
          type: "button",
          "aria-selected": String(state.tab === t.id),
          onclick: () => {
            state.tab = t.id;
            tabBar
              .querySelectorAll(".tab")
              .forEach((b, i) =>
                b.setAttribute("aria-selected", String(tabs[i].id === t.id)),
              );
            panel.replaceChildren(renderTab(t.id, part));
          },
        },
        icon(t.iconName, 15),
        el("span", { class: "tab-label" }, t.label),
        el("span", { class: "tab-short" }, t.short),
        t.count ? el("span", { class: "count" }, t.count) : null,
      ),
    ),
  );

  return el(
    "section",
    {
      class: "part-panel",
      id: "part-panel",
      "aria-label": `Part ${part.part_number}`,
    },
    top,
    tabBar,
    panel,
  );
}

function fact(iconName, label, value, note, tone = "") {
  return el(
    "div",
    { class: "fact" },
    el("div", { class: "fact-label" }, icon(iconName, 13), label),
    el("div", { class: `fact-value ${tone}`.trim() }, value),
    note ? el("div", { class: "fact-note" }, note) : null,
  );
}

function renderTab(id, part) {
  if (id === "pricing") return renderPricing(part);
  if (id === "compliance") return renderCompliance(part);
  return renderSpecs(part);
}

function renderSpecs(part) {
  if (!part.parameters.length)
    return el(
      "p",
      { class: "empty-note" },
      "No specifications listed for this part.",
    );
  return el(
    "dl",
    { class: "specs" },
    part.parameters.map((p) =>
      el("div", { class: "spec" }, el("dt", {}, p.name), el("dd", {}, p.value)),
    ),
  );
}

function renderPricing(part) {
  if (!part.price_breaks.length)
    return el(
      "p",
      { class: "empty-note" },
      "No price breaks listed for this part.",
    );
  const base = part.price_breaks[0].unit_price;
  return el(
    "div",
    {},
    el(
      "div",
      { class: "table-wrap" },
      el(
        "table",
        {},
        el(
          "thead",
          {},
          el(
            "tr",
            {},
            el("th", {}, "Quantity"),
            el("th", { class: "num" }, "Unit price"),
            el("th", { class: "num" }, "Order total"),
            el("th", { class: "num" }, "You save"),
          ),
        ),
        el(
          "tbody",
          {},
          part.price_breaks.map((b) => {
            const saving = base
              ? Math.round((1 - b.unit_price / base) * 100)
              : 0;
            return el(
              "tr",
              {},
              el("td", {}, `${number(b.quantity)}+`),
              el("td", { class: "num" }, money(b.unit_price, part.currency)),
              el(
                "td",
                { class: "num" },
                money(b.unit_price * b.quantity, part.currency),
              ),
              el(
                "td",
                { class: "num" },
                saving > 0 ? el("span", { class: "save" }, `${saving}%`) : "—",
              ),
            );
          }),
        ),
      ),
    ),
    el(
      "p",
      { class: "empty-note", style: "margin-top:10px" },
      "Standard DigiKey pricing in ",
      part.currency || "the account currency",
      ". Prices change; check DigiKey before ordering.",
    ),
  );
}

function renderCompliance(part) {
  const rohsOk = /compliant/i.test(part.rohs) && !/non/i.test(part.rohs);
  const items = [
    {
      iconName: "leaf",
      label: "RoHS",
      value: part.rohs,
      tone: part.rohs ? (rohsOk ? "good" : "caution") : "neutral",
    },
    {
      iconName: "flask",
      label: "REACH",
      value: part.reach,
      tone: part.reach
        ? /unaffected|compliant/i.test(part.reach)
          ? "good"
          : "caution"
        : "neutral",
    },
    {
      iconName: "droplet",
      label: "Moisture sensitivity (MSL)",
      value: part.msl,
      tone: "neutral",
    },
    {
      iconName: "plane",
      label: "Export control (ECCN)",
      value: part.eccn,
      tone: "neutral",
    },
    {
      iconName: "receipt",
      label: "Customs tariff (HTS)",
      value: part.hts,
      tone: "neutral",
    },
  ].filter((i) => i.value);
  if (!items.length)
    return el(
      "p",
      { class: "empty-note" },
      "No compliance data listed for this part.",
    );
  return el(
    "div",
    { class: "compliance" },
    items.map((i) =>
      el(
        "div",
        { class: "comp-item" },
        el("div", { class: `comp-icon tone-${i.tone}` }, icon(i.iconName, 18)),
        el(
          "div",
          {},
          el("div", { class: "comp-label" }, i.label),
          el("div", { class: "comp-value" }, i.value),
        ),
      ),
    ),
  );
}

// ============================================================
// 5. Documents
// ============================================================
function renderDocCard(hit) {
  const url = safeUrl(hit.url);
  if (!url) return null; // skip anything that isn't a proper web link

  const others = hit.variants.filter((v) => v !== hit.part_number);
  return el(
    "li",
    { class: "doc" },
    el(
      "div",
      { class: "doc-icon", style: typeColors(hit.document_type) },
      icon(TYPE_ICONS[hit.document_type] || "file", 20),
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
        hit.official ? badge("Official", "good", "verified") : null,
        el("span", { class: "part" }, hit.part_number),
        others.length
          ? el(
              "span",
              { title: others.join(", ") },
              `+${others.length} variant${others.length > 1 ? "s" : ""}`,
            )
          : null,
        el("span", { class: "dot" }, hit.manufacturer),
        el("span", { class: "dot" }, hostOf(url)),
      ),
    ),
    el(
      "div",
      { class: "doc-actions" },
      linkButton(
        url.href,
        hit.is_pdf ? "Open PDF" : "Open page",
        hit.is_pdf ? "external" : "globe",
        true,
      ),
      copyButton(url.href, "Copy", false),
    ),
  );
}

function renderDocuments(hits) {
  if (!hits.length) return null;

  const counts = {};
  for (const h of hits)
    counts[h.document_type] = (counts[h.document_type] || 0) + 1;
  const types = Object.keys(TYPE_LABELS).filter((t) => counts[t]);
  if (state.docFilter !== "all" && !counts[state.docFilter])
    state.docFilter = "all";

  const filters =
    types.length > 1
      ? el(
          "div",
          {
            class: "filters",
            role: "group",
            "aria-label": "Filter documents by type",
          },
          [
            ["all", "All", hits.length],
            ...types.map((t) => [t, TYPE_LABELS[t], counts[t]]),
          ].map(([id, label, n]) =>
            el(
              "button",
              {
                class: "filter",
                type: "button",
                "aria-pressed": String(state.docFilter === id),
                onclick: () => {
                  state.docFilter = id;
                  rerender();
                },
              },
              id === "all" ? null : icon(TYPE_ICONS[id], 13),
              label,
              el("span", { class: "n" }, n),
            ),
          ),
        )
      : null;

  const shown = hits.filter(
    (h) => state.docFilter === "all" || h.document_type === state.docFilter,
  );
  const chipDocs = shown.filter((h) => h.group === "chip");
  const related = shown.filter((h) => h.group !== "chip");

  // Several manufacturers (LM358, 1N4148...): one sub-heading per manufacturer.
  const makers = [...new Set(chipDocs.map((h) => h.manufacturer))];
  const chipList =
    makers.length > 1
      ? makers.map((m) => [
          el("div", { class: "sub-head" }, icon("factory", 14), m),
          el(
            "ul",
            { class: "doc-list" },
            chipDocs.filter((h) => h.manufacturer === m).map(renderDocCard),
          ),
        ])
      : el("ul", { class: "doc-list" }, chipDocs.map(renderDocCard));

  const relatedBlock = related.length
    ? el(
        "details",
        { class: "related" },
        el(
          "summary",
          {},
          icon("board", 16),
          `Related boards, kits & third-party documents`,
          el("span", { class: "count" }, related.length),
          icon("chevron", 16, "chev"),
        ),
        el("ul", { class: "doc-list" }, related.map(renderDocCard)),
      )
    : null;

  return el(
    "section",
    { class: "block", "aria-label": "Documents" },
    sectionHead("Documents", "fileText", hits.length, filters),
    chipDocs.length
      ? chipList
      : el(
          "p",
          { class: "empty-note" },
          "No documents of this type for the chip itself.",
        ),
    relatedBlock,
  );
}

// ============================================================
// 6. Boards and the parts table
// ============================================================
function renderBoards(boards) {
  if (!boards.length) return null;
  return el(
    "section",
    { class: "block", "aria-label": "Development boards and kits" },
    sectionHead("Development boards & kits", "board", boards.length),
    el(
      "div",
      { class: "board-grid" },
      boards.map((b) => {
        const stock = stockInfo(b);
        return el(
          "article",
          { class: "board" },
          photo(b, 56),
          el(
            "div",
            { class: "board-body" },
            el("h3", {}, b.part_number),
            el("p", {}, b.detailed_description || b.description),
            b.utilized_ic
              ? el(
                  "span",
                  { class: "uses" },
                  icon("chip", 12),
                  `Uses ${b.utilized_ic}`,
                )
              : null,
            el(
              "div",
              { class: "meta" },
              icon("factory", 13),
              b.manufacturer,
              el(
                "span",
                { class: `dot ${stock.tone === "good" ? "" : ""}` },
                stock.text,
              ),
            ),
            el(
              "div",
              { class: "board-foot" },
              el(
                "span",
                { class: "price-sm" },
                money(b.unit_price, b.currency),
              ),
              el(
                "span",
                { class: "doc-actions" },
                linkButton(b.datasheet_url, "Docs", "fileText", false, true),
                linkButton(b.product_url, "Buy", "cart", true, true),
              ),
            ),
          ),
        );
      }),
    ),
  );
}

function renderPartsTable(parts) {
  if (parts.length < 2) return null; // one part is already shown in the panel
  return el(
    "section",
    { class: "block", "aria-label": "All matching parts" },
    sectionHead(
      "All matching parts",
      "layers",
      parts.length,
      el(
        "span",
        { class: "fact-note" },
        "Click a row to see its details above",
      ),
    ),
    el(
      "div",
      { class: "table-wrap" },
      el(
        "table",
        { class: "parts" },
        el(
          "thead",
          {},
          el(
            "tr",
            {},
            el("th", { class: "hide-sm" }, ""),
            el("th", {}, "Part"),
            el("th", { class: "hide-sm" }, "Package"),
            el("th", { class: "num" }, "Price"),
            el("th", { class: "num" }, "Stock"),
            el("th", { class: "hide-sm" }, "Status"),
          ),
        ),
        el(
          "tbody",
          {},
          parts.map((p) => {
            const life = lifecycle(p);
            const thumbUrl = safeUrl(p.photo_url);
            const thumb = el(
              "div",
              { class: "thumb" },
              thumbUrl
                ? el("img", {
                    src: thumbUrl.href,
                    alt: "",
                    loading: "lazy",
                    referrerpolicy: "no-referrer",
                    onerror: (e) =>
                      e.target.replaceWith(
                        icon(p.kind === "board" ? "board" : "chip", 18),
                      ),
                  })
                : icon(p.kind === "board" ? "board" : "chip", 18),
            );
            return el(
              "tr",
              {
                "aria-selected": String(p.part_number === state.selected),
                tabindex: "0",
                onclick: () => selectPart(p.part_number),
                onkeydown: (e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    selectPart(p.part_number);
                  }
                },
              },
              el("td", { class: "hide-sm" }, thumb),
              el(
                "td",
                {},
                el("div", { class: "pn" }, p.part_number),
                el(
                  "div",
                  { class: "sm" },
                  p.kind === "board" ? "Development board" : p.manufacturer,
                ),
                el("div", { class: "show-sm" }, badge(life.label, life.tone)),
              ),
              el("td", { class: "hide-sm sm" }, packageOf(p) || "—"),
              el("td", { class: "num" }, money(p.unit_price, p.currency)),
              el(
                "td",
                { class: "num" },
                p.stock === null || p.stock === undefined
                  ? "—"
                  : number(p.stock),
              ),
              el("td", { class: "hide-sm" }, badge(life.label, life.tone)),
            );
          }),
        ),
      ),
    ),
  );
}

function selectPart(partNumber) {
  state.selected = partNumber;
  rerender();
  document
    .getElementById("part-panel")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ============================================================
// 7. Whole results page
// ============================================================
function renderLoading() {
  resultsEl.replaceChildren(
    el("div", { class: "skeleton big", "aria-hidden": "true" }),
    el("div", { class: "skeleton row", "aria-hidden": "true" }),
    el("div", { class: "skeleton row", "aria-hidden": "true" }),
  );
  warningEl.hidden = true;
  setStatus("Searching sources…");
}

function rerender() {
  const data = state.data;
  if (!data) return;

  const components = data.parts.filter((p) => p.kind !== "board");
  const boards = data.parts.filter((p) => p.kind === "board");
  const featured =
    data.parts.find((p) => p.part_number === state.selected) ||
    components[0] ||
    boards[0] ||
    null;
  if (featured) state.selected = featured.part_number;

  resultsEl.replaceChildren(
    ...[
      featured ? renderPartPanel(featured, data.hits) : null,
      renderDocuments(data.hits),
      renderBoards(boards),
      renderPartsTable(data.parts),
    ].filter(Boolean),
  );
}

function renderResults(data, ms) {
  state.data = data;
  state.selected = null;
  state.tab = "specs";
  state.docFilter = "all";
  state.ms = ms;

  if (data.errors.length) {
    warningEl.replaceChildren(
      icon("alert", 18),
      `Some sources didn't respond, so results may be incomplete: ${data.errors.join(", ")}.`,
    );
    warningEl.hidden = false;
  } else {
    warningEl.hidden = true;
  }

  if (!data.hits.length && !data.parts.length) {
    resultsEl.replaceChildren(
      el(
        "div",
        { class: "empty" },
        icon("search", 28),
        el("strong", {}, `Nothing found for "${data.query}"`),
        "Try the chip or family name (MCXN236 instead of a board name), or fewer characters.",
      ),
    );
    setStatus("");
    return;
  }

  rerender();
  const docs = `${data.hits.length} document${data.hits.length === 1 ? "" : "s"}`;
  const parts = `${data.parts.length} part${data.parts.length === 1 ? "" : "s"}`;
  setStatus(
    el(
      "span",
      {},
      el("strong", {}, docs),
      " and ",
      el("strong", {}, parts),
      ` for "${data.query}" · ${(ms / 1000).toFixed(1)} s`,
    ),
  );
}

// ============================================================
// 8. Talking to the API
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
  document.body.classList.add("has-results");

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
// 9. Wire up events
// ============================================================
form.addEventListener("submit", (event) => {
  event.preventDefault(); // stop the browser reloading the page
  search(input.value);
});

document
  .querySelectorAll(".chip[data-q]")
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
  else {
    document.body.classList.remove("has-results");
    resultsEl.replaceChildren();
    setStatus("");
  }
});
const initial = new URLSearchParams(location.search).get("q");
if (initial) search(initial, { updateUrl: false });
else input.focus();
