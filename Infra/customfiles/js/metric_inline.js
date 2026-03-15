(function () {
  function debounce(fn, ms) {
    let t;
    return (...a) => {
      clearTimeout(t);
      t = setTimeout(() => fn.apply(null, a), ms);
    };
  }

  function updateSelectorCard(row) {
    const typeEl = row.querySelector('[name$="-metric_type"], #id_metric_type');
    const card = row.querySelector('[id^="selector-card-"]');
    if (!typeEl || !card) return;

    const show = String(typeEl.value) === "selector";
    const inner = card.firstElementChild; // the <div> that wraps <details>
    if (inner) inner.classList.toggle("hidden", !show);

    const details = card.querySelector("details");
    if (details) details.open = show;
  }

  function textOrDash(v) {
    return v == null || String(v).trim() === "" ? "—" : String(v);
  }

  function updateBadges(row) {
    const badges = row.querySelector('[id^="metric-badges-"]');
    if (!badges) return;

    const typeEl = row.querySelector('[name$="-metric_type"], #id_metric_type');
    const aggEl = row.querySelector('[name$="-aggregation"]');
    const valEl = row.querySelector('[name$="-value_field"]');
    const distinctEl = row.querySelector('[name$="-distinct"]');

    const typeText = typeEl
      ? typeEl.options[typeEl.selectedIndex]?.text || typeEl.value
      : "—";
    const aggText = aggEl
      ? aggEl.options
        ? aggEl.options[aggEl.selectedIndex]?.text || aggEl.value
        : aggEl.value
      : "—";
    const valText = valEl ? valEl.value : "—";
    const isDistinct = !!(
      distinctEl &&
      ((distinctEl.type === "checkbox" && distinctEl.checked) ||
        String(distinctEl.value) === "true")
    );

    badges.innerHTML =
      `<span>${textOrDash(typeText)}</span><span aria-hidden>•</span>` +
      `<span>${textOrDash(aggText)}</span><span aria-hidden>•</span>` +
      `<span>${textOrDash(valText)}</span>` +
      (isDistinct ? `<span class="ml-2">distinct</span>` : ``);
  }

  function initRow(row) {
    if (!row) return;
    if (row.dataset.metricInlineInit === "1") return;
    row.dataset.metricInlineInit = "1";
    // initial state
    updateSelectorCard(row);
    updateBadges(row);

    // listeners
    const typeEl = row.querySelector('[name$="-metric_type"], #id_metric_type');
    const aggEl = row.querySelector('[name$="-aggregation"]');
    const valEl = row.querySelector('[name$="-value_field"]');
    const distinctEl = row.querySelector('[name$="-distinct"]');

    typeEl &&
      typeEl.addEventListener("change", () => {
        updateSelectorCard(row);
        updateBadges(row);
      });
    aggEl &&
      aggEl.addEventListener("change", () => {
        updateBadges(row);
      });
    distinctEl &&
      distinctEl.addEventListener("change", () => {
        updateBadges(row);
      });
    valEl &&
      valEl.addEventListener(
        "input",
        debounce(() => {
          updateBadges(row);
        }, 300)
      );
  }

  function initAll(scope) {
    (scope || document)
      .querySelectorAll('[data-inline-object="metric"]')
      .forEach(initRow);
  }

  const runWhenReady = (fn) => {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", fn, { once: true });
    } else {
      fn();
    }
  };

  runWhenReady(() => {
    initAll(document);
  });

  // When “Add metric” injects new HTML with HTMX, re-init the new chunk
  document.addEventListener("htmx:afterSwap", (e) => {
    initAll(e.target || document);
  });
})();
