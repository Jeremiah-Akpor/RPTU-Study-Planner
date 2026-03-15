// customfiles/js/inline_delete.js

(function () {
  const DEBUG = false; // flip to true if you want console logs

  function dlog(...args) {
    if (DEBUG) console.log("[rules:delete]", ...args);
  }

  /**
   * Global change handler for any visible "Delete" toggle.
   *
   * - uiToggle: <input data-inline-delete-toggle="1">
   * - hidden DELETE: <input type="checkbox" name="...-DELETE">
   * - card: <details.metric-card> or <details.constraint-card>
   */
  function handleDeleteToggle(event) {
    const uiToggle = event.target.closest("[data-inline-delete-toggle='1']");
    if (!uiToggle) return;

    // Find the enclosing card
    const card = uiToggle.closest("details.metric-card, details.constraint-card, details.examrule-card");
    if (!card) {
      dlog("no card found for uiToggle", uiToggle);
      return;
    }

    // Resolve the real hidden DELETE field
    const hiddenId = uiToggle.getAttribute("data-hidden-delete-id");
    let hiddenDelete = null;

    if (hiddenId) {
      // hiddenId is like "id_constraints-2-DELETE"
      hiddenDelete = card.querySelector("#" + hiddenId);
    }

    if (!hiddenDelete) {
      // Fallback: last resort, look for any *-DELETE in this card
      hiddenDelete = card.querySelector('input[type="checkbox"][name$="-DELETE"]');
    }

    if (!hiddenDelete) {
      dlog("no hidden DELETE checkbox in card", card);
      return;
    }

    // Sync hidden DELETE with UI toggle
    hiddenDelete.checked = uiToggle.checked;

    // Update visual state
    card.setAttribute("data-deleted", uiToggle.checked ? "1" : "0");

    dlog("toggled delete", {
      cardId: card.id,
      prefixInput: card.querySelector('input[name="prefix"]')?.value,
      uiChecked: uiToggle.checked,
      hiddenName: hiddenDelete.name,
      hiddenChecked: hiddenDelete.checked,
    });

    // Prevent weird bubbling from toggling <details> if any
    event.stopPropagation();
  }

  // Attach ONE global change listener (captures existing + future elements)
  document.addEventListener("change", handleDeleteToggle, true);
})();
