(function () {
  function onReady(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  onReady(function () {
    // Sidebar root (Unfold markup can vary slightly)
    const nav =
      document.querySelector("aside nav") ||
      document.querySelector('nav[aria-label="Sidebar"]') ||
      document.querySelector("nav");
    if (!nav) return;

    const links = Array.from(nav.querySelectorAll("a[href]"));
    const byText = (txt) =>
      links.find((a) => a.textContent.trim().toLowerCase() === txt.toLowerCase());

    // Detect admin base from the Dashboard link (e.g., "/rptu-sp-admin/")
    const dashboard = byText("Dashboard");
    const base = dashboard
      ? new URL(dashboard.getAttribute("href"), window.location.origin).pathname
      : "/"; // fallback

    // Parent "Catalog"
    const parentLink = byText("Catalog");
    if (!parentLink) return;
    const parentItem = parentLink.closest("li,div") || parentLink.parentElement;
    if (!parentItem) return;

    // Compute URL prefixes using the detected base (handles custom admin paths)
    const prefixes = [
      `${base}catalog/program/`,
      `${base}catalog/poversion/`,
      `${base}catalog/bucket/`,
      `${base}catalog/specialization/`,
      `${base}catalog/module/`,
      `${base}catalog/modulebucket/`,
      `${base}catalog/specmodule/`,
      `${base}catalog/denylist/`,
      `${base}catalog/crosswalk/`,
    ];

    // Collect children by URL prefix
    const children = [];
    links.forEach((a) => {
      const href = a.getAttribute("href") || "";
      if (prefixes.some((p) => href.startsWith(p))) {
        const item = a.closest("li,div") || a.parentElement;
        if (item && item !== parentItem) children.push(item);
      }
    });

    // Fallback by title text (in case URLs differ)
    if (!children.length) {
      const titles = [
        "Programs",
        "PO Versions",
        "Buckets",
        "Specializations",
        "Modules",
        "Module Buckets",
        "Spec Modules",
        "Deny-List",
        "Crosswalks",
      ].map((t) => t.toLowerCase());

      links.forEach((a) => {
        const txt = a.textContent.trim().toLowerCase();
        if (titles.includes(txt)) {
          const item = a.closest("li,div") || a.parentElement;
          if (item && item !== parentItem) children.push(item);
        }
      });
    }

    if (!children.length) return;

    // Build collapsible container and move children under it
    const group = document.createElement("div");
    group.className = "cp-collapsible";
    children.forEach((item) => group.appendChild(item));

    parentItem.classList.add("cp-catalog-toggle");
    parentItem.after(group);

    // Toggle on click (prevent nav if parent has "#" or empty link)
    parentLink.addEventListener("click", function (e) {
      const href = parentLink.getAttribute("href") || "";
      if (href === "#" || href === "") e.preventDefault();
      const open = group.classList.toggle("open");
      parentItem.classList.toggle("open", open);
    });

    // Auto-open when current path is inside the group
    const current = window.location.pathname;
    if (prefixes.some((p) => current.startsWith(p))) {
      group.classList.add("open");
      parentItem.classList.add("open");
    }
  });
})();
