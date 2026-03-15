(function () {
  function initInlineToggles(container) {
    function rowFor(el) {
      return el.closest(".inline-related");
    }

    function toggleRow(row) {
      if (!row) return;
      const typeEl = row.querySelector('[name$="-metric_type"]');
      if (!typeEl) return;

      const metricType = typeEl.value;
      const bucket = row.querySelector(".field-bucket");
      const selector = row.querySelector(".field-selector_params");
      const agg = row.querySelector(".field-aggregation");
      const valueField = row.querySelector(".field-value_field");
      const distinct = row.querySelector(".field-distinct");
      const roundTo = row.querySelector(".field-round_to");

      const showBucket = metricType === "bucket_lp_sum";
      const showSelector = metricType === "selector";

      if (bucket) bucket.style.display = showBucket ? "" : "none";
      if (selector) selector.style.display = showSelector ? "" : "none";
      if (agg) agg.style.display = showSelector ? "" : "none";
      if (valueField) valueField.style.display = showSelector ? "" : "none";
      if (distinct) distinct.style.display = showSelector ? "" : "none";
      if (roundTo) roundTo.style.display = showSelector ? "" : "none";
    }

    container.querySelectorAll(".inline-related").forEach(toggleRow);

    container.addEventListener("change", function (event) {
      if (
        event.target &&
        event.target.name &&
        event.target.name.endsWith("-metric_type")
      ) {
        toggleRow(rowFor(event.target));
      }
    });

    const observer = new MutationObserver((mutations) => {
      mutations.forEach((mutation) => {
        mutation.addedNodes.forEach((node) => {
          if (node.nodeType === 1 && node.classList.contains("inline-related")) {
            toggleRow(node);
          }
        });
      });
    });

    observer.observe(container, { childList: true, subtree: true });
  }

  function initMetricsFallback() {
    if (window.htmx && typeof window.htmx.ajax === "function") {
      return;
    }

    const poSelect = document.getElementById("id_po_version");
    const metricsContainer = document.getElementById("metrics-container");
    if (!poSelect || !metricsContainer) {
      return;
    }

    const emptyStateHTML = metricsContainer.innerHTML;

    function renderEmptyState() {
      metricsContainer.innerHTML = emptyStateHTML;
    }

    function loadMetrics(poValue) {
      if (!poValue) {
        renderEmptyState();
        return;
      }

      const params = new URLSearchParams({ po_version: poValue });
      const url = `/create-metrics?${params.toString()}`;

      fetch(url, {
        headers: {
          "HX-Request": "true",
          "X-Requested-With": "XMLHttpRequest",
        },
      })
        .then((response) => {
          if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
          }
          return response.text();
        })
        .then((html) => {
          metricsContainer.innerHTML = html;
        })
        .catch((error) => {
          metricsContainer.innerHTML = `
            <div class="rounded-default border border-red-300 bg-red-50 p-6 text-sm text-red-700 dark:border-red-600 dark:bg-red-900/20 dark:text-red-200">
              Unable to load metrics (${error.message}). Please try again.
            </div>
          `;
        });
    }

    poSelect.addEventListener("change", (event) => {
      loadMetrics(event.target.value);
    });

    if (poSelect.value) {
      loadMetrics(poSelect.value);
    } else {
      renderEmptyState();
    }
  }
    function removeEmptyStateFor(node) {
    if (!node || node.nodeType !== 1) return;

    // metrics
    const metricsWrap = node.closest("#metrics-inline");
    if (metricsWrap) {
      const empty = metricsWrap.querySelector("#metrics-empty-state");
      if (empty) empty.remove();
    }

    // constraints
    const constraintsWrap = node.closest("#constraints-inline");
    if (constraintsWrap) {
      const empty = constraintsWrap.querySelector("#constraints-empty-state");
      if (empty) empty.remove();
    }

    // examrules
    const examrulesWrap = node.closest("#examrules-inline");
    if (examrulesWrap) {
      const empty = examrulesWrap.querySelector("#examrules-empty-state");
      if (empty) empty.remove();
    }
  }

  function initEmptyStateAutoHide() {
    if (!window.htmx) return;

    // Called after HTMX swaps content (including beforeend appends)
    document.body.addEventListener("htmx:afterSwap", function (e) {
      // e.target is usually the swap target; for beforeend it can be the inserted node
      removeEmptyStateFor(e.target);
    });

    // Some swaps settle in two phases; this makes it bulletproof
    document.body.addEventListener("htmx:afterSettle", function (e) {
      removeEmptyStateFor(e.target);
    });
  }


  function bootstrap() {
    initInlineToggles(document);
    initMetricsFallback();
    initEmptyStateAutoHide(); 

    document.body.addEventListener("metrics-formset-loaded", () => {
      initInlineToggles(document);
    });
    ["#metrics-inline", "#constraints-inline", "#examrules-inline"].forEach((sel) => {
      const wrap = document.querySelector(sel);
      if (!wrap) return;
      // if there is any card, remove empty state
      if (wrap.querySelector("details.metric-card, details.constraint-card, details.examrule-card")) {
        wrap.querySelector("#metrics-empty-state, #constraints-empty-state, #examrules-empty-state")?.remove();
      }
    });

  }

  if (document.readyState !== "loading") bootstrap();
  else document.addEventListener("DOMContentLoaded", bootstrap);
})();

