// customfiles/js/constraint_inline.js
(function () {
  /* ============================================================
   * Debug
   * ============================================================ */
  const RULES_DEBUG = false;
  function log(...args) {
    if (RULES_DEBUG) console.log("[constraint]", ...args);
  }

  /* ============================================================
   * Unfold styling constants (match metric_inline.js vibe)
   * ============================================================ */
  const unfoldSelectCls = `
    border border-base-200 bg-white font-medium min-w-20 placeholder-base-400
    rounded-default shadow-xs text-font-default-light text-sm
    focus:outline-2 focus:-outline-offset-2 focus:outline-primary-600
    group-[.errors]:border-red-600 focus:group-[.errors]:outline-red-600
    dark:bg-base-900 dark:border-base-700 dark:text-font-default-dark
    dark:group-[.errors]:border-red-500 dark:focus:group-[.errors]:outline-red-500
    dark:scheme-dark group-[.primary]:border-transparent
    disabled:!bg-base-50 dark:disabled:!bg-base-800
    px-3 py-2 w-full pr-8 max-w-2xl truncate appearance-none
  `.replace(/\s+/g, " ");

  const unfoldInputCls = `
    border border-base-200 bg-white font-medium min-w-20 placeholder-base-400
    rounded-default shadow-xs text-font-default-light text-sm
    focus:outline-2 focus:-outline-offset-2 focus:outline-primary-600
    group-[.errors]:border-red-600 focus:group-[.errors]:outline-red-600
    dark:bg-base-900 dark:border-base-700 dark:text-font-default-dark
    dark:group-[.errors]:border-red-500 dark:focus:group-[.errors]:outline-red-500
    dark:scheme-dark group-[.primary]:border-transparent
    disabled:!bg-base-50 dark:disabled:!bg-base-800
    px-3 py-2 w-full max-w-2xl
  `.replace(/\s+/g, " ");

  function qs(root, sel) {
    return (root || document).querySelector(sel);
  }
  function qsa(root, sel) {
    return Array.from((root || document).querySelectorAll(sel));
  }

  /* ============================================================
   * Safe select arrow wrapper (no DOM recursion bugs)
   * ============================================================ */
  function wrapSelectWithArrowInPlace(selectEl) {
    if (!selectEl || !selectEl.parentNode) return;

    // keep existing classes from Django widgets? override to match Unfold
    selectEl.className = unfoldSelectCls;

    // already wrapped?
    if (selectEl.parentNode && selectEl.parentNode.classList.contains("relative")) {
      return;
    }

    const wrapper = document.createElement("div");
    wrapper.className = "relative inline-block w-full";

    const arrow = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    arrow.setAttribute(
      "class",
      "pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-base-400 dark:text-base-500"
    );
    arrow.setAttribute("fill", "none");
    arrow.setAttribute("stroke", "currentColor");
    arrow.setAttribute("stroke-width", "2");
    arrow.setAttribute("viewBox", "0 0 24 24");

    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("stroke-linecap", "round");
    path.setAttribute("stroke-linejoin", "round");
    path.setAttribute("d", "M19 9l-7 7-7-7");
    arrow.appendChild(path);

    const parent = selectEl.parentNode;
    parent.replaceChild(wrapper, selectEl);
    wrapper.appendChild(selectEl);
    wrapper.appendChild(arrow);
  }

  /* ============================================================
   * Badge syncing
   * ============================================================ */
  function getPrefix(card) {
    const prefixInput = qs(card, 'input[name="prefix"]');
    if (prefixInput && prefixInput.value) return prefixInput.value;

    const id = card.getAttribute("id") || "";
    const m = id.match(/^constraint-card-(.+)$/);
    return m ? m[1] : null;
  }

  function updateBadges(card) {
    const prefix = getPrefix(card);
    if (!prefix) return;

    const keyInput = qs(card, `input[name="${prefix}-key"]`);
    const severitySelect = qs(card, `select[name="${prefix}-severity"]`);

    const badges =
      qs(card, `#constraint-badges-${prefix}`) || qs(card, '[id^="constraint-badges-"]');

    if (!badges) return;

    const spans = badges.querySelectorAll("span");
    const keyVal = keyInput && keyInput.value ? keyInput.value : "—";
    const sevVal =
      severitySelect && severitySelect.value
        ? (severitySelect.options[severitySelect.selectedIndex]?.text || severitySelect.value)
        : "—";

    if (spans[0]) spans[0].textContent = keyVal;
    if (spans[2]) spans[2].textContent = sevVal;
  }

  /* ============================================================
   * Metric discovery (from current DOM)
   * ============================================================ */
  function collectMetricCodes() {
    // Metric inline uses name like metrics-0-code
    const inputs = qsa(document, 'input[name^="metrics-"][name$="-code"]');
    const out = [];

    for (const inp of inputs) {
      const code = (inp.value || "").trim();
      if (!code) continue;

      // Skip deleted metric cards (if you set data-deleted="1")
      const card = inp.closest("details.metric-card");
      if (card && card.dataset.deleted === "1") continue;

      out.push(code);
    }

    return Array.from(new Set(out)).sort((a, b) => a.localeCompare(b));
  }

  function fillMetricSelect(selectEl, selectedValue) {
    if (!selectEl) return;

    const codes = collectMetricCodes();
    const current = selectedValue || selectEl.value || "";

    selectEl.innerHTML = "";

    const empty = document.createElement("option");
    empty.value = "";
    empty.textContent = "—";
    selectEl.appendChild(empty);

    for (const code of codes) {
      const opt = document.createElement("option");
      opt.value = code;
      opt.textContent = code;
      if (code === current) opt.selected = true;
      selectEl.appendChild(opt);
    }

    wrapSelectWithArrowInPlace(selectEl);
  }

  /* ============================================================
   * Expr editor (nested formset)
   * ============================================================ */
  const EXPR_OPS = ["==", "!=", ">", ">=", "<", "<="];
  const RIGHT_KINDS = [
    ["const", "Constant"],
    ["metric", "Metric"],
  ];

  function ensureExprMgmt(mgmtEl, nestedPrefix) {
    if (!mgmtEl) return;
    if (mgmtEl.dataset.mgmtInit === "1") return;
    mgmtEl.dataset.mgmtInit = "1";

    mgmtEl.innerHTML = `
      <input type="hidden" name="${nestedPrefix}-TOTAL_FORMS" value="0">
      <input type="hidden" name="${nestedPrefix}-INITIAL_FORMS" value="0">
      <input type="hidden" name="${nestedPrefix}-MIN_NUM_FORMS" value="0">
      <input type="hidden" name="${nestedPrefix}-MAX_NUM_FORMS" value="1000">
    `;
  }

  function getTotal(mgmtEl, nestedPrefix) {
    const inp = qs(mgmtEl, `input[name="${nestedPrefix}-TOTAL_FORMS"]`);
    return inp ? parseInt(inp.value || "0", 10) : 0;
  }

  function setTotal(mgmtEl, nestedPrefix, n) {
    const inp = qs(mgmtEl, `input[name="${nestedPrefix}-TOTAL_FORMS"]`);
    if (inp) inp.value = String(n);
  }

  function createLabeledWrap(labelText) {
    const wrap = document.createElement("div");
    wrap.className = "space-y-1";
    const lab = document.createElement("div");
    lab.className = "text-xs text-base-500";
    lab.textContent = labelText;
    wrap.appendChild(lab);
    return wrap;
  }

  function createExprRow(fullPrefix, index, initial) {
    const delName = `${fullPrefix}-${index}-DELETE`;

    const leftKindName = `${fullPrefix}-${index}-left_kind`; // fixed metric
    const leftMetricName = `${fullPrefix}-${index}-left_metric`;

    const opName = `${fullPrefix}-${index}-op`;

    const rightKindName = `${fullPrefix}-${index}-right_kind`;
    const rightMetricName = `${fullPrefix}-${index}-right_metric`;
    const rightConstName = `${fullPrefix}-${index}-right_const`;

    const row = document.createElement("div");
    row.className = "grid grid-cols-12 gap-2 items-end rounded-default p-2";
    row.dataset.exprRow = "1";
    row.dataset.index = String(index);

    // hidden DELETE
    const del = document.createElement("input");
    del.type = "hidden";
    del.name = delName;
    del.value = "";
    del.dataset.exprDelete = "1";
    row.appendChild(del);

    // LEFT (metric)
    const leftCol = document.createElement("div");
    leftCol.className = "col-span-12 md:col-span-4";
    const leftWrap = createLabeledWrap("Left (Metric)");

    const leftKind = document.createElement("input");
    leftKind.type = "hidden";
    leftKind.name = leftKindName;
    leftKind.value = "metric";
    leftWrap.appendChild(leftKind);

    const leftMetricSel = document.createElement("select");
    leftMetricSel.name = leftMetricName;
    leftMetricSel.setAttribute("data-expr-left-metric", "1");
    leftWrap.appendChild(leftMetricSel);
    leftCol.appendChild(leftWrap);

    // OP
    const opCol = document.createElement("div");
    opCol.className = "col-span-12 md:col-span-2";
    const opWrap = createLabeledWrap("Op");

    const op = document.createElement("select");
    op.name = opName;
    op.setAttribute("data-expr-op", "1");

    EXPR_OPS.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v;
      opt.textContent = v;
      op.appendChild(opt);
    });

    opWrap.appendChild(op);
    opCol.appendChild(opWrap);

    // RIGHT
    const rightCol = document.createElement("div");
    rightCol.className = "col-span-12 md:col-span-5";
    const rightWrap = createLabeledWrap("Right");

    const rightKind = document.createElement("select");
    rightKind.name = rightKindName;
    rightKind.setAttribute("data-expr-right-kind", "1");

    RIGHT_KINDS.forEach(([v, t]) => {
      const opt = document.createElement("option");
      opt.value = v;
      opt.textContent = t;
      rightKind.appendChild(opt);
    });

    rightWrap.appendChild(rightKind);

    const rightValueSlot = document.createElement("div");
    rightValueSlot.className = "mt-1";
    rightValueSlot.setAttribute("data-expr-right-slot", "1");
    rightWrap.appendChild(rightValueSlot);

    // metric select + const input (created once; moved in/out of slot)
    const rightMetricSel = document.createElement("select");
    rightMetricSel.name = rightMetricName;
    rightMetricSel.setAttribute("data-expr-right-metric", "1");

    const rightConstInp = document.createElement("input");
    rightConstInp.type = "number";
    rightConstInp.name = rightConstName;
    rightConstInp.step = "any";
    rightConstInp.min = "0";
    rightConstInp.className = unfoldInputCls;
    rightConstInp.placeholder = "e.g. 30";
    rightConstInp.setAttribute("data-expr-right-const", "1");

    rightCol.appendChild(rightWrap);

    // delete row button
    const delCol = document.createElement("div");
    delCol.className = "col-span-12 md:col-span-1 flex justify-end";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "button bg-red-600 text-white px-2 py-1 rounded-default";
    btn.innerHTML = "&times;";
    btn.setAttribute("data-expr-row-del", "1");
    delCol.appendChild(btn);

    // assemble
    row.appendChild(leftCol);
    row.appendChild(opCol);
    row.appendChild(rightCol);
    row.appendChild(delCol);

    // initial values
    const init = initial || {};

    // left
    fillMetricSelect(leftMetricSel, init.left_metric || init.left || "");
    wrapSelectWithArrowInPlace(leftMetricSel);

    // op
    if (init.op) op.value = init.op;
    wrapSelectWithArrowInPlace(op);

    // right kind/value
    const kind = init.right_kind || (init.right_metric ? "metric" : "const");
    rightKind.value = kind;
    wrapSelectWithArrowInPlace(rightKind);

    // render right slot once
    function renderRightSlotNow() {
      rightValueSlot.innerHTML = "";
      if (rightKind.value === "metric") {
        fillMetricSelect(rightMetricSel, init.right_metric || "");
        rightValueSlot.appendChild(rightMetricSel);
        wrapSelectWithArrowInPlace(rightMetricSel);
      } else {
        rightConstInp.value = (init.right_const ?? init.right ?? "") + "";
        rightValueSlot.appendChild(rightConstInp);
      }
    }
    renderRightSlotNow();

    return row;
  }

  function addExprRow(fsRoot, initialRowData) {
    const formPrefix = fsRoot.getAttribute("data-prefix"); // constraints-0
    const nestedPrefix = `${formPrefix}-expr`; // constraints-0-expr

    const mgmt = qs(fsRoot, "[data-expr-mgmt]");
    const rows = qs(fsRoot, "[data-expr-rows]");
    if (!mgmt || !rows) return;

    ensureExprMgmt(mgmt, nestedPrefix);

    const idx = getTotal(mgmt, nestedPrefix);
    rows.appendChild(createExprRow(nestedPrefix, idx, initialRowData || null));
    setTotal(mgmt, nestedPrefix, idx + 1);
  }

  function hydrateExpr(fsRoot) {
    const formPrefix = fsRoot.getAttribute("data-prefix");
    const nestedPrefix = `${formPrefix}-expr`;

    const mgmt = qs(fsRoot, "[data-expr-mgmt]");
    const rows = qs(fsRoot, "[data-expr-rows]");
    if (!mgmt || !rows) return;

    ensureExprMgmt(mgmt, nestedPrefix);

    let initial = [];
    let raw = fsRoot.getAttribute("data-initial") || "[]";

    try {
      raw = raw.replace(/\\u0022/g, '"');
      initial = JSON.parse(raw) || [];
      if (!Array.isArray(initial)) initial = [];
    } catch {
      initial = [];
    }

    rows.innerHTML = "";
    setTotal(mgmt, nestedPrefix, 0);

    if (initial.length === 0) {
      addExprRow(fsRoot, null);
      return;
    }

    initial.forEach((row) => addExprRow(fsRoot, row));
  }

  function initCombineControl(fsRoot) {
    const combineSelect = qs(fsRoot, "[data-expr-combine]");
    if (!combineSelect) return;

    wrapSelectWithArrowInPlace(combineSelect);

    const initial = (fsRoot.getAttribute("data-combine") || "and").toLowerCase();
    combineSelect.value = initial === "or" ? "or" : "and";
  }

  function initExprFS(card) {
    const fsRoot = qs(card, "[data-expr-fs]");
    if (!fsRoot || fsRoot.dataset.exprInit === "1") return;
    fsRoot.dataset.exprInit = "1";

    hydrateExpr(fsRoot);
    initCombineControl(fsRoot);
  }

  /* ============================================================
   * Delegated handlers (HTMX-safe, no null addEventListener)
   * ============================================================ */
  function handleExprAddRule(e) {
    const btn = e.target.closest("[data-expr-row-add]");
    if (!btn) return;

    const fsRoot = btn.closest("[data-expr-fs]");
    if (!fsRoot) return;

    e.preventDefault();
    e.stopPropagation();
    addExprRow(fsRoot, null);
  }

  function handleExprRowDelete(e) {
    const btn = e.target.closest("[data-expr-row-del='1']");
    if (!btn) return;

    const row = btn.closest("[data-expr-row]");
    if (!row) return;

    const del = qs(row, "[data-expr-delete]");
    if (del) del.value = "on";

    row.style.display = "none";

    e.preventDefault();
    e.stopPropagation();
  }

  function handleRightKindChange(e) {
    const sel = e.target.closest("[data-expr-right-kind='1']");
    if (!sel) return;

    const row = sel.closest("[data-expr-row]");
    if (!row) return;

    const slot = qs(row, "[data-expr-right-slot='1']");
    if (!slot) return;

    const metricSel = qs(row, "[data-expr-right-metric='1']");
    const constInp = qs(row, "[data-expr-right-const='1']");
    if (!metricSel || !constInp) return;

    slot.innerHTML = "";

    if (sel.value === "metric") {
      fillMetricSelect(metricSel, metricSel.value);
      slot.appendChild(metricSel);
      wrapSelectWithArrowInPlace(metricSel);
    } else {
      slot.appendChild(constInp);
    }
  }

  document.addEventListener("click", handleExprAddRule, true);
  document.addEventListener("click", handleExprRowDelete, true);
  document.addEventListener("change", handleRightKindChange, true);

  // Badge updates via delegation
  document.addEventListener(
    "input",
    (e) => {
      const t = e.target;
      if (!t || !t.name) return;
      if (!t.closest("details.constraint-card")) return;

      if (/-key$/.test(t.name)) {
        updateBadges(t.closest("details.constraint-card"));
      }
    },
    true
  );

  document.addEventListener(
    "change",
    (e) => {
      const t = e.target;
      if (!t || !t.name) return;
      if (!t.closest("details.constraint-card")) return;

      if (/-severity$/.test(t.name)) {
        updateBadges(t.closest("details.constraint-card"));
      }
    },
    true
  );

  // When metric codes change, refresh all metric dropdowns inside constraints
  document.addEventListener(
    "input",
    (e) => {
      const t = e.target;
      if (!t || !t.matches('input[name^="metrics-"][name$="-code"]')) return;

      qsa(document, 'select[data-expr-left-metric], select[data-expr-right-metric]').forEach((sel) => {
        fillMetricSelect(sel, sel.value);
      });
    },
    true
  );

  /* ============================================================
   * Card init
   * ============================================================ */
  function initConstraintCard(card) {
    if (!card || card.dataset.constraintInit === "1") return;
    card.dataset.constraintInit = "1";

    updateBadges(card);
    initExprFS(card);
  }

  function initAll(root) {
    qsa(root || document, "details.constraint-card").forEach(initConstraintCard);
  }

  // Boot
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => initAll(document));
  } else {
    initAll(document);
  }

  // HTMX re-init (safe even if script runs before <body>)
  (function bindHtmxReinit() {
    if (!window.htmx) return;

    const attach = () => {
      // Prefer body if it exists, else fall back to documentElement
      const target = document.body || document.documentElement;
      if (!target) return; // ultra-edge case

      target.addEventListener("htmx:afterSwap", (e) => initAll(e.target || document));
      target.addEventListener("htmx:load", (e) => initAll(e.target || document));
    };

    // If body isn't ready yet, defer binding
    if (!document.body) {
      document.addEventListener("DOMContentLoaded", attach, { once: true });
    } else {
      attach();
    }
  })();

})();
