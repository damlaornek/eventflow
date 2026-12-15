"use strict";

(() => {
  const filterApplications = (applications, filter) => applications.filter((application) => !filter || filter === "all" || application.status === filter);
  window.EventFlowApplicationFilters = { filterApplications };

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.querySelector("[data-applications-page]");
    if (!page) return;
    const cards = [...page.querySelectorAll("[data-application-card]")];
    const filters = [...page.querySelectorAll("[data-application-filter]")];
    const empty = page.querySelector("[data-applications-empty]");
    const visibleCount = page.querySelector("[data-visible-count]");
    const records = cards.map((element) => ({ element, status: element.dataset.status }));
    let selected = page.dataset.selectedFilter || "all";

    const update = () => {
      const visible = new Set(filterApplications(records, selected).map((application) => application.element));
      cards.forEach((card) => { card.hidden = !visible.has(card); });
      empty.hidden = visible.size > 0;
      visibleCount.textContent = `${visible.size} başvuru`;
    };
    filters.forEach((filter) => filter.addEventListener("click", () => {
      selected = filter.dataset.applicationFilter;
      filters.forEach((item) => item.setAttribute("aria-pressed", String(item === filter)));
      update();
    }));
    update();
  });
})();
