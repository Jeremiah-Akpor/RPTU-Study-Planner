// customfiles/js/examrule_inline.js
(() => {
  /* =========================
   * Unfold styling constants
   * ========================= */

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

  const unfoldSwitchCls = `
    appearance-none bg-base-300 block cursor-pointer h-5 relative rounded-full
    transition-colors w-8 min-w-8 disabled:cursor-not-allowed disabled:opacity-50
    focus:outline-none after:absolute after:bg-white after:content-['']
    after:bg-red-300 after:h-3 after:rounded-full after:shadow-xs after:transition-all
    after:left-1 after:top-1 after:w-3 checked:bg-green-500 checked:after:left-4
    dark:bg-base-600 dark:checked:bg-green-700
  `.replace(/\s+/g, " ");

  /* ============================================================
   * Tiny DOM helpers
   * ============================================================ */
  function qs(root, sel) {
    return (root || document).querySelector(sel);
  }
  function qsa(root, sel) {
    return Array.from((root || document).querySelectorAll(sel));
  }

  function safeJsonParse(raw, fallback) {
    try {
      if (!raw) return fallback;
      const cleaned = (raw + "").replace(/\\u0022/g, '"');
      const v = JSON.parse(cleaned);
      return v ?? fallback;
    } catch {
      return fallback;
    }
  }

  function t(msg) {
    if (!msg) return msg;
    const gt = window.gettext || (window.django && window.django.gettext);
    return typeof gt === "function" ? gt(msg) : msg;
  }

  function getI18n(card) {
    if (!card) return {};
    const prefix = getPrefixFromCard(card);
    if (!prefix) return {};
    const script = qs(
      card,
      `#examrule-i18n-${CSS.escape(prefix)}`
    );
    if (!script) return {};
    try {
      return JSON.parse(script.textContent || "{}");
    } catch {
      return safeJsonParse(script.textContent, {});
    }
  }

  /* ============================================================
   * Schema + defaults (mirrors exam_params.py)
   * ============================================================ */

  const DEFAULTS = {
    MAX_ATTEMPTS: {
      max_attempts: 3,
      count_written: true,
      count_oral: true,
      missed_deadline_counts_as_fail: true,
    },
    RETAKE_DEADLINE: {
      within_periods_first_retake: 2,
      within_periods_second_retake: 4,
      missed_deadline_counts_as_fail: true,
    },
    MISSED_DEADLINE: {
      enabled: true,
      applies_to: "all",
    },
    ORAL_SUPPLEMENTARY: {
      requires_written_fail: true,
      requires_attempt_number: 3,
      max_grade_after: "4.0",
      from_grade: "5.0",
      to_grade: "4.0",
    },
    
    REPLACEMENT: {
      transfer_exam_state: true,
      requires_approval: true,
      irreversible: true,
    },
  };

  const SCHEMA = {
    MAX_ATTEMPTS: {
      title: "Max attempts",
      fields: [
        { key: "max_attempts", type: "int", label: "Max attempts", min: 1 },
        { key: "count_written", type: "bool", label: "Count written exams" },
        { key: "count_oral", type: "bool", label: "Count oral exams" },
        {
          key: "missed_deadline_counts_as_fail",
          type: "bool",
          label: "Missed deadline counts as fail",
        },
      ],
    },
    RETAKE_DEADLINE: {
      title: "Retake deadlines",
      fields: [
        {
          key: "within_periods_first_retake",
          type: "int",
          label: "First retake within (periods)",
          min: 1,
        },
        {
          key: "within_periods_second_retake",
          type: "int",
          label: "Second retake within (periods)",
          min: 1,
        },
        {
          key: "missed_deadline_counts_as_fail",
          type: "bool",
          label: "Missed deadline counts as fail",
        },
      ],
    },
    MISSED_DEADLINE: {
      title: "Missed deadline",
      fields: [
        { key: "enabled", type: "bool", label: "Enabled" },
        {
          key: "applies_to",
          type: "select",
          label: "Applies to",
          choices: [
            { value: "all", label: "All" },
            { value: "first_retake", label: "First retake" },
            { value: "second_retake", label: "Second retake" },
          ],
        },
      ],
    },
    ORAL_SUPPLEMENTARY: {
      title: "Oral supplementary exam",
      fields: [
        {
          key: "requires_written_fail",
          type: "bool",
          label: "Requires written exam fail",
        },
        {
          key: "requires_attempt_number",
          type: "int",
          label: "Requires attempt number",
          min: 1,
        },
        { key: "from_grade", type: "text", label: "From grade" },
        { key: "to_grade", type: "text", label: "To grade" },
        { key: "max_grade_after", type: "text", label: "Max grade after oral" },
      ],
    },
    REPLACEMENT: {
      title: "Replacement rules",
      fields: [
        {
          key: "transfer_exam_state",
          type: "bool",
          label: "Transfer exam attempts/state to the new module",
        },
        { key: "requires_approval", type: "bool", label: "Requires approval" },
        { key: "irreversible", type: "bool", label: "Irreversible" },
      ],
    },
  };

  function normalizeKind(rawKind) {
    const k = (rawKind || "").toString().trim();
    return SCHEMA[k] ? k : k;
  }

  function getDefaults(kind) {
    return DEFAULTS[kind] ? { ...DEFAULTS[kind] } : {};
  }

  function mergeWithDefaults(kind, obj) {
    const base = getDefaults(kind);
    const src =
      obj && typeof obj === "object" && !Array.isArray(obj) ? obj : {};
    return { ...base, ...src };
  }

  /* ============================================================
   * Swap panels: scope selectors <-> replacement mapping
   * ============================================================ */

  function isReplacementKind(kind) {
    return (kind || "").toString().trim() === "REPLACEMENT";
  }

  function getPrefixFromCard(card) {
    return (card.getAttribute("id") || "").replace(/^examrule-card-/, "");
  }

  function clearSelect(el) {
    if (!el) return;
    // prefer setting to empty string; works with empty_label option
    el.value = "";
    // Some browsers need a change to update UI bindings:
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function toggleKindPanels(card) {
    if (!card) return;

    const prefix = getPrefixFromCard(card);
    const kindSel = qs(card, `select[name="${prefix}-kind"]`);
    const kind = normalizeKind(kindSel ? kindSel.value : "");

    const repl = isReplacementKind(kind);

    // Show/hide blocks
    qsa(card, '[data-scope-selectors="1"]').forEach((el) => {
      el.style.display = repl ? "none" : "";
    });
    qsa(card, '[data-replacement-selectors="1"]').forEach((el) => {
      el.style.display = repl ? "" : "none";
    });

    // Prevent hidden stale values:
    const bucketSel = qs(card, `select[name="${prefix}-bucket"]`);
    const specSel = qs(card, `select[name="${prefix}-specialization"]`);
    const fromSel = qs(
      card,
      `select[name="${prefix}-replacement_from_bucket"]`
    );
    const toSel = qs(card, `select[name="${prefix}-replacement_to_bucket"]`);

    if (repl) {
      // replacement mode: clear scope selectors
      if (bucketSel && bucketSel.value) clearSelect(bucketSel);
      if (specSel && specSel.value) clearSelect(specSel);
    } else {
      // normal mode: clear replacement mapping selects
      if (fromSel && fromSel.value) clearSelect(fromSel);
      if (toSel && toSel.value) clearSelect(toSel);
    }

    // scope summary only makes sense when NOT replacement
    updateScopeSummary(card);
  }

  /* ============================================================
   * Badge syncing
   * ============================================================ */

  function updateScopeSummary(card) {
    if (!card) return;

    const prefix = getPrefixFromCard(card);
    const host = card.querySelector(
      `[data-scope-summary][data-prefix="${CSS.escape(prefix)}"]`
    );
    if (!host) return;

    const i18n = getI18n(card);
    const kindSel = qs(card, `select[name="${prefix}-kind"]`);
    const kind = normalizeKind(kindSel ? kindSel.value : "");

    if (isReplacementKind(kind)) {
      host.textContent =
        (i18n.ui && i18n.ui.replacement_mapping) ||
        t("Replacement mapping");
      return;
    }

    const bucketSel = qs(card, `select[name="${prefix}-bucket"]`);
    const specSel = qs(card, `select[name="${prefix}-specialization"]`);

    const bucketSet = !!(bucketSel && bucketSel.value);
    const specSet = !!(specSel && specSel.value);

    let text =
      (i18n.ui && i18n.ui.scope_global) || t("Global (no filters)");
    if (bucketSet && !specSet) {
      text = (i18n.ui && i18n.ui.scope_bucket) || t("Bucket only");
    } else if (!bucketSet && specSet) {
      text =
        (i18n.ui && i18n.ui.scope_spec) || t("Specialization only");
    } else if (bucketSet && specSet) {
      text =
        (i18n.ui && i18n.ui.scope_both) ||
        t("Bucket + specialization");
    }

    host.textContent = text;
  }

  function updateBadges(card) {
    if (!card) return;

    const prefix = getPrefixFromCard(card);
    const badges = qs(card, `#examrule-badges-${CSS.escape(prefix)}`);
    if (!badges) return;

    const keyInp = qs(card, `input[name="${prefix}-key"]`);
    const kindSel = qs(card, `select[name="${prefix}-kind"]`);
    const sevSel = qs(card, `select[name="${prefix}-severity"]`);

    const keyV = keyInp ? keyInp.value || "—" : "—";
    const kindV = kindSel ? kindSel.value || "—" : "—";
    const sevV = sevSel ? sevSel.value || "—" : "—";

    const keySpan = qs(badges, "[data-badge='key']");
    const kindSpan = qs(badges, "[data-badge='kind']");
    const sevSpan = qs(badges, "[data-badge='severity']");

    if (keySpan) keySpan.textContent = keyV || "—";
    if (sevSpan) sevSpan.textContent = sevV || "—";

    // Replacement hint: show "REPLACEMENT • FROM → TO"
    if (kindSpan) {
      if (kindV === "REPLACEMENT") {
        const fromSel = qs(
          card,
          `select[name="${prefix}-replacement_from_bucket"]`
        );
        const toSel = qs(
          card,
          `select[name="${prefix}-replacement_to_bucket"]`
        );

        const fromLbl =
          fromSel && fromSel.selectedOptions && fromSel.selectedOptions[0]
            ? (fromSel.selectedOptions[0].textContent || "").trim()
            : "";

        const toLbl =
          toSel && toSel.selectedOptions && toSel.selectedOptions[0]
            ? (toSel.selectedOptions[0].textContent || "").trim()
            : "";

        if (fromLbl && toLbl) {
          kindSpan.textContent = `REPLACEMENT • ${fromLbl} → ${toLbl}`;
        } else if (fromLbl && !toLbl) {
          kindSpan.textContent = `REPLACEMENT • ${fromLbl} → —`;
        } else if (!fromLbl && toLbl) {
          kindSpan.textContent = `REPLACEMENT • — → ${toLbl}`;
        } else {
          kindSpan.textContent = "REPLACEMENT";
        }
      } else {
        kindSpan.textContent = kindV || "—";
      }
    }
  }

  /* ============================================================
   * Params editor (friendly editor -> hidden JSON)
   * ============================================================ */

  function findHiddenParamsInput(card, prefix) {
    let inp = qs(card, `input[name="${prefix}-params_jsonb"]`);
    if (inp) return inp;
    inp = qs(card, `#id_${CSS.escape(prefix)}-params_jsonb`);
    return inp;
  }

  function renderBoolField(field, value) {
    const wrap = document.createElement("label");
    wrap.className =
      "flex items-center gap-3 text-sm text-base-700 dark:text-base-100 cursor-pointer select-none";

    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = !!value;
    cb.className = unfoldSwitchCls;
    cb.setAttribute("data-exam-param-key", field.key);
    cb.setAttribute("data-exam-param-type", "bool");

    const txt = document.createElement("span");
    txt.textContent = field.label || field.key;

    wrap.appendChild(txt);
    wrap.appendChild(cb);
    return wrap;
  }

  function renderIntField(field, value) {
    const wrap = document.createElement("div");
    wrap.className = "space-y-1";

    const lbl = document.createElement("div");
    lbl.className = "text-xs text-base-500";
    lbl.textContent = field.label || field.key;

    const inp = document.createElement("input");
    inp.type = "number";
    inp.step = "1";
    if (field.min != null) inp.min = String(field.min);
    inp.value = (value ?? "").toString();
    inp.className = unfoldInputCls;
    inp.setAttribute("data-exam-param-key", field.key);
    inp.setAttribute("data-exam-param-type", "int");

    wrap.appendChild(lbl);
    wrap.appendChild(inp);
    return wrap;
  }

  function renderTextField(field, value) {
    const wrap = document.createElement("div");
    wrap.className = "space-y-1";

    const lbl = document.createElement("div");
    lbl.className = "text-xs text-base-500";
    lbl.textContent = field.label || field.key;

    const inp = document.createElement("input");
    inp.type = "text";
    inp.value = (value ?? "").toString();
    inp.className = unfoldInputCls;
    inp.setAttribute("data-exam-param-key", field.key);
    inp.setAttribute("data-exam-param-type", "text");

    wrap.appendChild(lbl);
    wrap.appendChild(inp);
    return wrap;
  }

  function renderSelectField(field, value) {
    const wrap = document.createElement("div");
    wrap.className = "space-y-1";

    const lbl = document.createElement("div");
    lbl.className = "text-xs text-base-500";
    lbl.textContent = field.label || field.key;

    const sel = document.createElement("select");
    sel.className = unfoldSelectCls;
    sel.setAttribute("data-exam-param-key", field.key);
    sel.setAttribute("data-exam-param-type", "select");

    const choices = Array.isArray(field.choices) ? field.choices : [];
    choices.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c && c.value != null ? String(c.value) : "";
      opt.textContent = c && c.label != null ? String(c.label) : opt.value;
      sel.appendChild(opt);
    });

    sel.value = (value ?? "").toString();

    wrap.appendChild(lbl);
    wrap.appendChild(sel);
    return wrap;
  }

  function serializeParamsFromUI(fsRoot) {
    const out = {};

    qsa(fsRoot, "[data-exam-param-key]").forEach((el) => {
      const key = el.getAttribute("data-exam-param-key");
      const typ = el.getAttribute("data-exam-param-type") || "text";
      if (!key) return;

      if (typ === "bool") {
        out[key] = !!el.checked;
        return;
      }
      if (typ === "int") {
        const raw = (el.value ?? "").toString().trim();
        const n = raw === "" ? null : parseInt(raw, 10);
        out[key] = Number.isFinite(n) ? n : null;
        return;
      }
      out[key] = (el.value ?? "").toString();
    });

    Object.keys(out).forEach((k) => {
      if (out[k] === null) delete out[k];
    });

    return out;
  }

  function writeHiddenParams(card, prefix, obj) {
    const hidden = findHiddenParamsInput(card, prefix);
    if (!hidden) return;
    hidden.value = JSON.stringify(obj || {});
  }

  function renderParamsEditor(card) {
    const fsRoot = qs(card, "[data-exam-params]");
    if (!fsRoot) return;

    const prefix = fsRoot.getAttribute("data-prefix");
    if (!prefix) return;

    const fieldsHost = qs(fsRoot, "[data-exam-params-fields]");
    if (!fieldsHost) return;

    const kindSel = qs(card, `select[name="${prefix}-kind"]`);
    const kind = normalizeKind(
      (kindSel && kindSel.value) || fsRoot.getAttribute("data-kind") || ""
    );

    const i18n = getI18n(card);
    const i18nSchema = (i18n.schema && i18n.schema[kind]) || {};
    const schema = SCHEMA[kind] || {
      title: "Exam rule parameters",
      fields: [],
    };

    const initialObj = safeJsonParse(
      fsRoot.getAttribute("data-initial") || "{}",
      {}
    );
    const merged = mergeWithDefaults(kind, initialObj);

    fieldsHost.innerHTML = "";

    if (!schema.fields || schema.fields.length === 0) {
      const empty = document.createElement("div");
      empty.className = "text-xs text-base-500";
      empty.textContent =
        (i18n.ui && i18n.ui.no_params) ||
        t("No parameters for this kind.");
      fieldsHost.appendChild(empty);
      writeHiddenParams(card, prefix, merged);
      return;
    }

    const title = document.createElement("div");
    title.className = "text-sm font-medium text-base-700 dark:text-base-100";
    title.textContent =
      i18nSchema.title ||
      t(schema.title || "") ||
      (i18n.ui && i18n.ui.parameters) ||
      t("Parameters");
    fieldsHost.appendChild(title);

    const grid = document.createElement("div");
    grid.className = "grid grid-cols-12 gap-3";
    fieldsHost.appendChild(grid);

    schema.fields.forEach((f) => {
      const col = document.createElement("div");
      col.className = "col-span-12 md:col-span-6";
      const v = merged[f.key];
      const labelOverride =
        (i18nSchema.fields && i18nSchema.fields[f.key]) || null;
      const field = labelOverride
        ? { ...f, label: labelOverride }
        : { ...f, label: t(f.label || f.key) };

      if (field.type === "bool") col.appendChild(renderBoolField(field, v));
      else if (field.type === "int") col.appendChild(renderIntField(field, v));
      else if (field.type === "select") {
        const choicesOverride =
          i18nSchema.choices && i18nSchema.choices[field.key];
        const selectField =
          Array.isArray(field.choices)
            ? {
                ...field,
                choices: field.choices.map((c) => ({
                  ...c,
                  label: choicesOverride
                    ? choicesOverride[c.value]
                    : t(c.label || c.value),
                })),
              }
            : field;
        col.appendChild(renderSelectField(selectField, v));
      } else col.appendChild(renderTextField(field, v));

      grid.appendChild(col);
    });

    writeHiddenParams(card, prefix, merged);
    fsRoot.setAttribute("data-kind", kind);
    fsRoot.setAttribute("data-initial", JSON.stringify(merged));
  }

  function handleParamsChange(e) {
    const el = e.target.closest("[data-exam-param-key]");
    if (!el) return;

    const fsRoot = el.closest("[data-exam-params]");
    if (!fsRoot) return;

    const card = el.closest("details.examrule-card");
    if (!card) return;

    const prefix = fsRoot.getAttribute("data-prefix");
    if (!prefix) return;

    const obj = serializeParamsFromUI(fsRoot);
    writeHiddenParams(card, prefix, obj);
    fsRoot.setAttribute("data-initial", JSON.stringify(obj));
  }

  function handleKindChange(e) {
    const sel = e.target.closest('select[name$="-kind"]');
    if (!sel) return;

    const card = sel.closest("details.examrule-card");
    if (!card) return;

    updateBadges(card);

    // swap panels + clear hidden stale values
    toggleKindPanels(card);

    const prefix = getPrefixFromCard(card);
    const fsRoot = qs(card, "[data-exam-params]");
    if (fsRoot) {
      const kind = normalizeKind(sel.value);
      const merged = getDefaults(kind);
      fsRoot.setAttribute("data-kind", kind);
      fsRoot.setAttribute("data-initial", JSON.stringify(merged));
      writeHiddenParams(card, prefix, merged);
    }

    renderParamsEditor(card);
  }

  /* ============================================================
   * Init
   * ============================================================ */

  function initExamRuleCard(card) {
    if (!card || card.dataset.examruleInit === "1") return;
    card.dataset.examruleInit = "1";

    // important: swap UI based on initial kind
    toggleKindPanels(card);

    updateScopeSummary(card);
    updateBadges(card);
    renderParamsEditor(card);
  }

  function initAll(root) {
    qsa(root || document, "details.examrule-card").forEach(initExamRuleCard);
  }

  /* ============================================================
   * Delegated handlers
   * ============================================================ */

  document.addEventListener("input", handleParamsChange, true);
  document.addEventListener("change", handleParamsChange, true);
  document.addEventListener("change", handleKindChange, true);

  // Badge updates
  document.addEventListener(
    "input",
    (e) => {
      const t = e.target;
      if (!t || !t.name) return;

      const card = t.closest("details.examrule-card");
      if (!card) return;

      // key typing should update header badge immediately
      if (/-key$/.test(t.name)) updateBadges(card);
    },
    true
  );

  document.addEventListener(
    "change",
    (e) => {
      const t = e.target;
      if (!t || !t.name) return;

      const card = t.closest("details.examrule-card");
      if (!card) return;

      // badge updates
      if (
        /-severity$/.test(t.name) ||
        /-kind$/.test(t.name) ||
        /-replacement_from_bucket$/.test(t.name) ||
        /-replacement_to_bucket$/.test(t.name)
      ) {
        updateBadges(card);
      }

      // scope summary (only visible when not replacement)
      if (/-bucket$/.test(t.name) || /-specialization$/.test(t.name)) {
        updateScopeSummary(card);
      }
    },
    true
  );

  /* ============================================================
   * Boot + HTMX re-init
   * ============================================================ */

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => initAll(document));
  } else {
    initAll(document);
  }

  (function bindHtmxReinit() {
    if (!window.htmx) return;

    const attach = () => {
      const target = document.body || document.documentElement;
      if (!target) return;

      target.addEventListener("htmx:afterSwap", (e) =>
        initAll(e.target || document)
      );
      target.addEventListener("htmx:load", (e) =>
        initAll(e.target || document)
      );
    };

    if (!document.body) {
      document.addEventListener("DOMContentLoaded", attach, { once: true });
    } else {
      attach();
    }
  })();
})();
