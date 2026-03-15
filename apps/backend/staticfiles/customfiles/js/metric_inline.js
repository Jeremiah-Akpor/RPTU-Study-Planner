/* metric_inline.js — Custom Selector formset + Unfold UI wiring (no framework)
 *
 * This script is the browser-side companion to the Metric inline in the Django admin.
 *
 * Responsibilities:
 *  - Render and manage the nested "Custom Selector" formset inside each Metric card
 *    (rows of: field / operator / value).
 *  - Hydrate selector rows from backend JSON (Metric.selector_jsonb.filters).
 *  - Keep HTML <select>/<input> names aligned with the Django formset conventions:
 *      metrics-0-selector-0-field
 *      metrics-0-selector-0-op
 *      metrics-0-selector-0-value_...
 *  - Apply Unfold-compatible styling to selects, inputs, and boolean switches.
 *  - Toggle UI panels and apply guardrails based on metric_type and aggregation.
 *  - Wire the "Delete metric" button to the inline formset's DELETE checkbox.
 */

/* =========================
 * Unfold styling constants
 * ========================= */

/**
 * CSS class string used for all Unfold-styled <select> elements in this script.
 * Whitespace is collapsed so the template literal can stay readable.
 */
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

/**
 * CSS class string used for text/number <input> elements in selector rows.
 */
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

/**
 * CSS class string used for Unfold-style boolean switch <input type="checkbox">.
 */
const unfoldSwitchCls = `
  appearance-none bg-base-300 block cursor-pointer h-5 relative rounded-full
  transition-colors w-8 min-w-8 disabled:cursor-not-allowed disabled:opacity-50
  focus:outline-none after:absolute after:bg-white after:content-['']
  after:bg-red-300 after:h-3 after:rounded-full after:shadow-xs after:transition-all
  after:left-1 after:top-1 after:w-3 checked:bg-green-500 checked:after:left-4
  dark:bg-base-600 dark:checked:bg-green-700
`.replace(/\s+/g, " ");

/* =========================
 * Small DOM helpers
 * ========================= */

/**
 * Tiny wrapper around querySelector.
 *
 * @param {Element|Document|null} el - Optional root node; defaults to document.
 * @param {string} sel - CSS selector.
 * @returns {Element|null} First matching element or null.
 */
function qs(el, sel) {
  return (el || document).querySelector(sel);
}

/**
 * Tiny wrapper around querySelectorAll, always returns a real Array.
 *
 * @param {Element|Document|null} el - Optional root node; defaults to document.
 * @param {string} sel - CSS selector.
 * @returns {Element[]} Array of matching elements (possibly empty).
 */
function qsa(el, sel) {
  return Array.from((el || document).querySelectorAll(sel));
}

/* =========================
 * Catalog field metadata
 * ========================= */

/**
 * Client-side mirror of the Python FIELD_META in admin_forms.py.
 *
 * For each supported field in the selector builder:
 *  - type: "enum" | "number" | "boolean"
 *  - choices: for "enum" types, list of [value, label] pairs.
 *
 * This drives:
 *  - Which operators are allowed (via OPS below).
 *  - Which value widget is rendered (single select, multi-select, number input, etc.).
 */
const FIELD_META = {
  "module.area": {
    type: "enum",
    choices: [
      ["CORE", "Core/Kern"],
      ["VERT", "Specialization/Vertiefung"],
      ["ERG", "Supplement/Ergänzung"],
      ["THESIS", "Thesis/Abschlussarbeit"],
    ],
  },
  "module.type": {
    type: "enum",
    choices: [
      ["VORLESUNG", "Vorlesung/Lecture"],
      ["PROJEKT", "Projekt/Project"],
      ["SEMINAR", "Seminar"],
      ["THESIS", "Thesis"],
      ["PRAKTIKUM", "Praktikum/Lab"],
      ["SONSTIGES", "Sonstiges/Other"],
    ],
  },
  "module.status": {
    type: "enum",
    choices: [
      ["active", "Active/Aktiv"],
      ["deprecated", "Deprecated/Veraltet"],
      ["hidden", "Hidden/Versteckt"],
    ],
  },
  "module.offered_in": {
    type: "enum",
    choices: [
      ["WS", "WS/Winter"],
      ["SS", "SS/Sommer"],
      ["WS/SS", "Both/Beide"],
    ],
  },
  "module.language": {
    type: "enum",
    choices: [
      ["DE", "DE/Deutsch"],
      ["EN", "EN/Englisch"],
      ["DE/EN", "Both/Beide"],
    ],
  },
  "module.credit_points": { type: "number" },
  "spec.role": {
    type: "enum",
    choices: [
      ["VERT", "Vert/Spec"],
      ["ERG", "Erg/Suppl"],
    ],
  },
  "spec.kind": {
    type: "enum",
    choices: [
      ["LECTURE", "Lecture/VL"],
      ["PROJECT", "Project"],
      ["SEMINAR", "Seminar"],
      ["OTHER", "Other/Sonst."],
    ],
  },
  denylist: { type: "boolean" },
};

/**
 * Allowed operators per field type.
 * Mirrors the OPS_ENUM / OPS_NUM / OPS_BOOL in Python.
 */
const OPS = {
  enum: [
    ["=", "="],
    ["!=", "!="],
  ],
  enumMulti: [
    ["in", "in"],
    ["not_in", "not in"],
  ],
  number: [
    ["=", "="],
    ["!=", "!="],
    [">", ">"],
    [">=", ">="],
    ["<", "<"],
    ["<=", "<="],
    ["between", "between"],
  ],
  boolean: [["is", "is"]],
};

/* =========================
 * HTML templates
 * ========================= */

/**
 * Template for a single selector row within a metric card.
 *
 * @param {string} fullPrefix - Formset prefix for this nested selector,
 *   e.g. "metrics-0-selector".
 * @param {number} index - Row index, e.g. 0, 1, 2...
 *
 * The <select> and <input> names follow Django formset conventions:
 *   ${fullPrefix}-${index}-field
 *   ${fullPrefix}-${index}-op
 *   ${fullPrefix}-${index}-value_...
 */
const ROW_TPL = (fullPrefix, index) => `
  <div class="grid grid-cols-12 gap-2 items-end rounded-default p-2" data-row data-index="${index}">
    <div class="col-span-4">
      <label class="text-xs block mb-1">Field</label>
      <select name="${fullPrefix}-${index}-field" class="${unfoldSelectCls}"></select>
    </div>
    <div class="col-span-2">
      <label class="text-xs block mb-1">Op</label>
      <select name="${fullPrefix}-${index}-op" class="${unfoldSelectCls}"></select>
    </div>
    <div class="col-span-5" data-value-cell>
      <label class="text-xs block mb-1">Value</label>
      <div data-value-container></div>
    </div>
    <div class="col-span-1 flex justify-end">
      <button type="button" class="button bg-red-600 text-white px-2 py-1 rounded-default" data-row-del>&times;</button>
    </div>
  </div>`;

/**
 * Template for nested selector management fields.
 *
 * Django expects these hidden inputs for each nested formset:
 *   <prefix>-TOTAL_FORMS
 *   <prefix>-INITIAL_FORMS
 *   <prefix>-MIN_NUM_FORMS
 *   <prefix>-MAX_NUM_FORMS
 */
const MGMT_TPL = (prefix) => `
  <input type="hidden" name="${prefix}-TOTAL_FORMS" value="0">
  <input type="hidden" name="${prefix}-INITIAL_FORMS" value="0">
  <input type="hidden" name="${prefix}-MIN_NUM_FORMS" value="0">
  <input type="hidden" name="${prefix}-MAX_NUM_FORMS" value="1000">
`;

/* =========================
 * Unfold select arrow wrapper
 * ========================= */

/**
 * Wrap a <select> element with a container that adds an Unfold-style dropdown arrow.
 *
 * @param {HTMLSelectElement} selectEl - The select to wrap.
 * @returns {HTMLDivElement} The wrapper div containing the select and SVG arrow.
 */
function wrapSelectWithArrow(selectEl) {
  const wrapper = document.createElement("div");
  wrapper.className = "relative inline-block w-full";
  selectEl.className = unfoldSelectCls;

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

  wrapper.appendChild(selectEl);
  wrapper.appendChild(arrow);
  return wrapper;
}

/**
 * Replace a raw <select> element with a wrapped, styled version.
 *
 * - Preserves the original name and id attributes (critical for Django).
 * - Returns the new <select> element inside the wrapper.
 *
 * @param {HTMLSelectElement} oldSel
 * @returns {HTMLSelectElement} newSel
 */
function replaceWithWrappedSelect(oldSel) {
  if (!oldSel) return null;
  const parent = oldSel.parentElement;
  if (!parent) {
    // Don’t crash — just make sure it has the right class and continue.
    oldSel.className = unfoldSelectCls;
    return oldSel;
  }
  const newSel = document.createElement("select");
  if (oldSel.name) newSel.name = oldSel.name;
  if (oldSel.id) newSel.id = oldSel.id;
  const wrapped = wrapSelectWithArrow(newSel);
  parent.replaceChild(wrapped, oldSel);
  return newSel;
}

/* =========================
 * Renderers with event safety
 * ========================= */

/**
 * Render a field <select>:
 *  - Wraps the raw element in the Unfold wrapper.
 *  - Populates options from FIELD_META keys.
 *
 * @param {HTMLSelectElement} sel - Raw select from template.
 * @returns {HTMLSelectElement} The live, wrapped field <select>.
 */
function renderFieldSelect(sel) {
  const s = replaceWithWrappedSelect(sel);
  if (!s) return null;
  s.innerHTML = "";
  Object.keys(FIELD_META).forEach((k) => {
    const o = document.createElement("option");
    o.value = k;
    o.textContent = k;
    s.appendChild(o);
  });
  return s; // live element
}

/**
 * Render an operator <select> based on a given field key.
 *
 * @param {HTMLSelectElement} sel - Raw select from template.
 * @param {string} fkey - Field key, e.g. "module.area".
 * @returns {HTMLSelectElement} The live, wrapped operator <select>.
 */
function renderOpSelect(sel, fkey) {
  const s = replaceWithWrappedSelect(sel);
  if (!s) return null;
  s.innerHTML = "";

  const meta = FIELD_META[fkey];
  if (!meta) {
    return s; // unknown field (e.g. bucket_id) → leave empty, no crash
  }

  let opsList = [];
  if (meta.type === "boolean") {
    opsList = OPS.boolean;
  } else if (meta.type === "number") {
    opsList = OPS.number;
  } else if (meta.type === "enum") {
    // For enum fields, only denylist gets in/not_in
    if (fkey === "denylist") {
      opsList = OPS.enum;
    } else {
      // Only "=" and "!=" for normal enum fields
      opsList = OPS.enum.filter(([v]) => v === "=" || v === "!=");
    }
  }

  opsList.forEach(([v, l]) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = l;
    s.appendChild(o);
  });

  return s;
}

/**
 * Render the "Value" input for a selector row, based on field type and operator.
 *
 * - For enum fields:
 *     - "=" / "!=" → single-value <select> (value_enum_single)
 *     - "in" / "not_in" → multi-select (value_enum_multi)
 * - For number fields:
 *     - "between" → two inputs (value_number_min, value_number_max)
 *     - otherwise → single number input (value_number)
 * - For boolean fields:
 *     - "is" → Unfold switch (value_boolean)
 *
 * @param {Element} cell       - The <div data-value-cell> container.
 * @param {string} fkey        - Field key, e.g. "module.language".
 * @param {string} op          - Operator, e.g. "=", "in", "between".
 * @param {string} fullPrefix  - Form prefix, e.g. "metrics-0-selector".
 * @param {number} index       - Row index.
 */
function renderValueInputs(cell, fkey, op, fullPrefix, index) {
  const meta = FIELD_META[fkey];
  const wrap = qs(cell, "[data-value-container]");
  wrap.innerHTML = "";
  if (!meta) return;

  if (meta.type === "enum") {
    const select = document.createElement("select");
    select.name =
      op === "in" || op === "not_in"
        ? `${fullPrefix}-${index}-value_enum_multi`
        : `${fullPrefix}-${index}-value_enum_single`;
    if (op === "in" || op === "not_in") select.multiple = true;
    meta.choices.forEach(([v, l]) => {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = l;
      select.appendChild(o);
    });
    wrap.appendChild(wrapSelectWithArrow(select));
  } else if (meta.type === "number") {
    if (op === "between") {
      ["min", "max"].forEach((kind) => {
        const input = document.createElement("input");
        input.type = "number";
        input.step = "any";
        input.name = `${fullPrefix}-${index}-value_number_${kind}`;
        input.className = unfoldInputCls;
        input.min = "0";
        wrap.appendChild(input);
      });
    } else {
      const input = document.createElement("input");
      input.type = "number";
      input.step = "any";
      input.name = `${fullPrefix}-${index}-value_number`;
      input.className = unfoldInputCls;
      input.min = "0";
      wrap.appendChild(input);
    }
  } else if (meta.type === "boolean") {
    const sw = document.createElement("input");
    sw.type = "checkbox";
    sw.name = `${fullPrefix}-${index}-value_boolean`;
    sw.className = unfoldSwitchCls;
    wrap.appendChild(sw);
  }
}

/* =========================
 * Formset logic
 * ========================= */

/**
 * Increment or decrement the TOTAL_FORMS hidden input for a nested selector formset.
 *
 * @param {Element} mgmt - <div data-selector-mgmt> containing management inputs.
 * @param {number} delta - Change to apply (usually +1 or -1).
 */
function incTotal(mgmt, delta) {
  const total = qs(mgmt, 'input[name$="-TOTAL_FORMS"]');
  total.value = String(parseInt(total.value || "0", 10) + delta);
}

function bindRowEvents(row, fullPrefix, idx, fld, opSel, valCell) {
  if (!row || !fld || !opSel || !valCell) return;

  // When field changes → recalc ops + value inputs
  fld.addEventListener("change", () => {
    opSel = renderOpSelect(opSel, fld.value || "module.area");
    const opVal =
      opSel.value || (opSel.options[0] && opSel.options[0].value) || "=";
    renderValueInputs(valCell, fld.value, opVal, fullPrefix, idx);

    // Re-attach op change listener whenever we re-render opSel
    opSel.addEventListener("change", () => {
      renderValueInputs(valCell, fld.value, opSel.value, fullPrefix, idx);
    });
  });

  // When op changes → recalc value inputs
  opSel.addEventListener("change", () => {
    renderValueInputs(valCell, fld.value, opSel.value, fullPrefix, idx);
  });
}
/**
 * Add a new selector row to a given selector formset root.
 *
 * - Reads and updates the nested TOTAL_FORMS.
 * - Creates row HTML from ROW_TPL.
 * - Wraps and populates field/op selects.
 * - Renders appropriate value widget.
 * - Wires up change handlers and row delete button.
 *
 * @param {Element} fsRoot - The root <div data-selector-fs> for a metric.
 */
function addRow(fsRoot) {
  const mgmt = qs(fsRoot, "[data-selector-mgmt]");
  const rows = qs(fsRoot, "[data-rows]");
  const metricPrefix = fsRoot.getAttribute("data-prefix"); // e.g. "metrics-0"
  const fullPrefix = `${metricPrefix}-selector`; // e.g. "metrics-0-selector"
  const idx = parseInt(
    qs(mgmt, 'input[name$="-TOTAL_FORMS"]').value || "0",
    10
  );

  const rowHtml = ROW_TPL(fullPrefix, idx);
  const rowWrap = document.createElement("div");
  rowWrap.innerHTML = rowHtml;
  const el = rowWrap.firstElementChild;
  rows.appendChild(el);

  // Raw selects from template
  let fld = qs(el, `select[name="${fullPrefix}-${idx}-field"]`);
  let op = qs(el, `select[name="${fullPrefix}-${idx}-op"]`);
  const valCell = qs(el, "[data-value-cell]");

  // Replace with wrapped selects and fill options
  fld = renderFieldSelect(fld);
  op = renderOpSelect(op, (fld && fld.value) || "module.area");

  // Render initial value inputs
  renderValueInputs(valCell, fld.value, op.value, fullPrefix, idx);

  // Bind dynamic behaviour for this row
  bindRowEvents(el, fullPrefix, idx, fld, op, valCell);

  // Delete row button (just visually removes row; server-side deletion
  // is handled via the inline DELETE checkbox for the Metric, not per-row)
  qs(el, "[data-row-del]").addEventListener("click", () => {
    el.remove();
    incTotal(mgmt, -1);
  });

  incTotal(mgmt, +1);
}

/**
 * Hydrate a selector formset from data-initial JSON rendered by Django.
 *
 * HTML structure:
 *   <div data-selector-fs
 *        data-prefix="metrics-0"
 *        data-initial="[{...}]">
 *
 * Steps:
 *  - Read and normalise JSON (Django prints \u0022 for quotes).
 *  - If no filters, ensure at least one empty row.
 *  - Ensure enough rows exist for all filters.
 *  - For each filter:
 *      - Set field and op selects.
 *      - Render appropriate value widget.
 *      - Set actual field value(s).
 *  - Sync nested TOTAL_FORMS with number of rows.
 *
 * @param {Element} fsRoot - The <div data-selector-fs> for a metric.
 */
function hydrateFromInitial(fsRoot) {
  const mgmt = qs(fsRoot, "[data-selector-mgmt]");
  const prefix = fsRoot.getAttribute("data-prefix"); // e.g. "metrics-2"
  const fullPrefix = `${prefix}-selector`; // e.g. "metrics-2-selector"

  // ---- 1) Read & normalise JSON from data-initial ----
  let initialJson = fsRoot.getAttribute("data-initial");
  let initial = [];

  try {
    if (initialJson) {
      // Django escapes quotes as \u0022; convert back before parsing.
      initialJson = initialJson.replace(/\\u0022/g, '"');
      initial = JSON.parse(initialJson);
    }
  } catch (e) {
    // If anything goes wrong, just treat it as "no filters"
    initial = [];
  }

  // ---- 2) Existing rows in this selector FS ----
  let rows = qsa(fsRoot, "[data-row]");

  if (!initial.length) {
    // No stored filters → ensure at least one empty row exists.
    if (!rows.length) {
      addRow(fsRoot);
      rows = qsa(fsRoot, "[data-row]");
    }
    const totalEmpty = qs(mgmt, 'input[name$="-TOTAL_FORMS"]');
    if (totalEmpty) {
      totalEmpty.value = String(rows.length);
    }
    return;
  }

  // ---- 3) Ensure we have enough rows to fill ----
  while (rows.length < initial.length) {
    addRow(fsRoot);
    rows = qsa(fsRoot, "[data-row]");
  }

  // ---- 4) Fill each row from stored filters ----
  initial.forEach((flt, idx) => {
    const row = rows[idx];
    if (!row) return;

    const fieldName = `${fullPrefix}-${idx}-field`;
    const opName = `${fullPrefix}-${idx}-op`;

    let fld = row.querySelector(`select[name="${fieldName}"]`);
    let opSel = row.querySelector(`select[name="${opName}"]`);
    const valCell = qs(row, "[data-value-cell]");

    if (!fld || !opSel || !valCell) {
      return;
    }

    // 4a) Field
    if (flt.field) {
      fld.value = flt.field;
    }

    // 4b) Operator (depends on field)
    opSel = renderOpSelect(opSel, fld.value);
    if (flt.op) {
      opSel.value = flt.op;
    }

    // 4c) Render the value input(s) for this field/op
    renderValueInputs(valCell, fld.value, opSel.value, fullPrefix, idx);

    const meta = FIELD_META[fld.value];

    // 4d) Set the value(s)
    if (meta?.type === "enum") {
      if (opSel.value === "in" || opSel.value === "not_in") {
        const sel = qs(
          row,
          `select[name="${fullPrefix}-${idx}-value_enum_multi"]`
        );
        if (sel) {
          const set = new Set((flt.value || []).map(String));
          qsa(sel, "option").forEach((o) => {
            o.selected = set.has(o.value);
          });
        }
      } else {
        const sel = qs(
          row,
          `select[name="${fullPrefix}-${idx}-value_enum_single"]`
        );
        if (sel) {
          const want = String(flt.value ?? "");
          qsa(sel, "option").forEach((o) => {
            o.selected = o.value === want;
          });
        }
      }
    } else if (meta?.type === "number") {
      if (opSel.value === "between") {
        const a = qs(
          row,
          `input[name="${fullPrefix}-${idx}-value_number_min"]`
        );
        const b = qs(
          row,
          `input[name="${fullPrefix}-${idx}-value_number_max"]`
        );
        if (a) a.value = flt.value?.[0] ?? "";
        if (b) b.value = flt.value?.[1] ?? "";
      } else {
        const n = qs(row, `input[name="${fullPrefix}-${idx}-value_number"]`);
        if (n) n.value = flt.value ?? "";
      }
    } else if (meta?.type === "boolean") {
      const sw = qs(row, `input[name="${fullPrefix}-${idx}-value_boolean"]`);
      if (sw) {
        sw.checked = !!flt.value;
      }
    }

    // 4e) Attach dynamic behaviour for hydrated row
    bindRowEvents(row, fullPrefix, idx, fld, opSel, valCell);
  });

  // ---- 5) Sync management TOTAL_FORMS ----
  const total = qs(mgmt, 'input[name$="-TOTAL_FORMS"]');
  if (total) {
    total.value = String(qsa(fsRoot, "[data-row]").length);
  }
}

/* =========================
 * Card toggling + guardrails
 * ========================= */

/**
 * Apply guardrails to aggregation/value_field based on metric_type.
 *
 * Behaviour:
 *  - For bucket_lp_sum:
 *      - Force aggregation = "sum"
 *      - Force value_field = "credit_points"
 *      - Make both look read-only (but not disabled, so they still POST)
 *  - For selector:
 *      - If aggregation = "exists":
 *          - Force value_field = "1" and lock visually.
 *      - If aggregation = "count" and value_field empty:
 *          - Default value_field to "1".
 *
 * This visually enforces the same semantics that are validated and compiled
 * on the Python side.
 *
 * @param {Element} card - The metric card container (e.g. <details class="metric-card">).
 */
function applyGuardrails(card) {
  const agg = qs(card, 'select[name$="-aggregation"]');
  const valField = qs(
    card,
    'input[name$="-value_field"], select[name$="-value_field"]'
  );
  const mt = qs(card, 'select[name$="-metric_type"]');
  if (!agg || !valField || !mt) return;

  function lockField(el) {
    if (!el) return;
    el.classList.add(
      "pointer-events-none",
      "bg-base-100/60",
      "dark:bg-base-900/60"
    );
  }
  function unlockField(el) {
    if (!el) return;
    el.classList.remove(
      "pointer-events-none",
      "bg-base-100/60",
      "dark:bg-base-900/60"
    );
  }

  unlockField(agg);
  unlockField(valField);

  if (mt.value === "bucket_lp_sum") {
    agg.value = "sum";
    valField.value = "credit_points";
    lockField(agg);
    lockField(valField);
  } else {
    if (agg.value === "exists") {
      valField.value = "1";
      lockField(valField);
    } else if (agg.value === "count" && !valField.value) {
      valField.value = "1";
    }
  }
}

/**
 * Show/hide the correct "extra" panel based on metric_type.
 *
 * Panels:
 *  - data-extra-panel="selector"
 *  - data-extra-panel="bucket_lp_sum"
 *
 * Also calls applyGuardrails(card) after toggling.
 *
 * @param {Element} card - The metric card container.
 */
function toggleExtra(card) {
  const mt = qs(card, 'select[name$="-metric_type"]');
  const selBlock = qs(card, '[data-extra-panel="selector"]');
  const buckBlock = qs(card, '[data-extra-panel="bucket_lp_sum"]');
  if (!mt) return;

  if (mt.value === "selector") {
    if (selBlock) selBlock.classList.remove("hidden");
    if (buckBlock) buckBlock.classList.add("hidden");
  } else if (mt.value === "bucket_lp_sum") {
    if (buckBlock) buckBlock.classList.remove("hidden");
    if (selBlock) selBlock.classList.add("hidden");
  }
  applyGuardrails(card);
}

/* =========================
 * Init per metric card
 * ========================= */

/**
 * Initialize the selector formset inside a single metric card.
 *
 * Responsibilities:
 *  - Ensure nested management inputs exist (MGMT_TPL).
 *  - Wire up the "+ Add row" button.
 *  - Hydrate existing filters from data-initial JSON.
 *
 * @param {Element} card - Metric card container.
 */
function initSelectorFS(card) {
  const fsRoot = qs(card, "[data-selector-fs]");
  if (!fsRoot) return;

  const mgmt = qs(fsRoot, "[data-selector-mgmt]");
  if (!mgmt.hasChildNodes()) {
    mgmt.innerHTML = MGMT_TPL(`${fsRoot.getAttribute("data-prefix")}-selector`);
  }

  const addBtn = qs(fsRoot, "[data-row-add]");
  if (addBtn) addBtn.addEventListener("click", () => addRow(fsRoot));

  hydrateFromInitial(fsRoot);
}

// === Card init ===
function initCard(card) {
  // prevent double-initialisation when boot() runs multiple times
  if (!card || card.dataset.metricInit === "1") return;
  card.dataset.metricInit = "1";

  toggleExtra(card);
  initSelectorFS(card);

  const mt = qs(card, 'select[name$="-metric_type"]');
  const agg = qs(card, 'select[name$="-aggregation"]');
  [mt, agg].forEach(
    (el) =>
      el &&
      el.addEventListener("change", () => {
        toggleExtra(card);
      })
  );

  // Delete metric button → mark inline DELETE checkbox
  // const deleteBtn = qs(card, "[data-delete-inline]");
  // const deleteCheckbox = card.querySelector('input[name$="-DELETE"]');

  // if (deleteBtn && deleteCheckbox) {
  //   deleteBtn.addEventListener("click", () => {
  //     const currentlyDeleted = card.getAttribute("data-deleted") === "1";

  //     if (!currentlyDeleted) {
  //       // mark for deletion (inline formset will delete this instance on save)
  //       deleteCheckbox.checked = true;
  //       card.setAttribute("data-deleted", "1");
  //       // optional: collapse the <details> card
  //       card.open = false;
  //     } else {
  //       // allow undo:
  //       deleteCheckbox.checked = false;
  //       card.setAttribute("data-deleted", "0");
  //     }
  //   });
  // }
}

/* =========================
 * Bootstrapping
 * ========================= */

/**
 * Initialize metric cards inside a given root (document or HTMX swap target).
 */
function boot(root) {
  const scope = root || document;
  const cards = qsa(scope, "details.metric-card, .metric-card");
  cards.forEach(initCard);
}

// Initial load
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", function () {
    boot(document);
  });
} else {
  boot(document);
}

// After HTMX swaps, only touch the swapped subtree
document.addEventListener("htmx:afterSwap", function (evt) {
  boot(evt.target);
});
