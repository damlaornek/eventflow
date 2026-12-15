"use strict";

(() => {
  const normalize = (value) => value.toLocaleLowerCase("tr-TR").trim();

  const filterEvents = (events, query, category) => {
    const normalizedQuery = normalize(query);
    return events.filter((event) => {
      const matchesCategory = !category || event.category === category;
      const matchesQuery = !normalizedQuery || normalize(`${event.title} ${event.club}`).includes(normalizedQuery);
      return matchesCategory && matchesQuery;
    });
  };

  window.EventFlowEventFilters = { filterEvents };

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.querySelector("[data-events-page]");
    if (!page) return;

    const search = page.querySelector("[data-event-search]");
    const searchForm = page.querySelector("[data-event-search-form]");
    const cards = [...page.querySelectorAll("[data-event-card]")];
    const sections = [...page.querySelectorAll("[data-event-section]")];
    const emptyState = page.querySelector("[data-empty-state]");
    const resultCount = page.querySelector("[data-result-count]");
    const notice = page.querySelector("[data-interaction-notice]");
    const chips = [...page.querySelectorAll("[data-category-filters] [data-category]")];
    let selectedCategory = page.querySelector('[data-category-filters] [aria-pressed="true"]')?.dataset.category || "";

    const cardData = cards.map((card) => ({
      element: card,
      category: card.dataset.category,
      title: card.querySelector("[data-event-title]")?.dataset.eventTitle || card.querySelector("h3")?.textContent || "",
      club: card.querySelector(".event-card__club, .event-row__club")?.textContent || "",
    }));

    const updateResults = () => {
      const visible = new Set(filterEvents(cardData, search.value, selectedCategory).map((event) => event.element));
      cards.forEach((card) => { card.hidden = !visible.has(card); });
      sections.forEach((section) => {
        section.hidden = !section.querySelector("[data-event-card]:not([hidden])");
      });
      emptyState.hidden = visible.size > 0;
      resultCount.textContent = `${visible.size} demo etkinlik${visible.size === 1 ? "" : ""}`;
    };

    chips.forEach((chip) => chip.addEventListener("click", () => {
      selectedCategory = chip.dataset.category;
      chips.forEach((item) => item.setAttribute("aria-pressed", String(item === chip)));
      updateResults();
    }));

    search.addEventListener("input", updateResults);
    searchForm.addEventListener("submit", (event) => {
      event.preventDefault();
      updateResults();
    });

    page.querySelector("[data-reset-filters]").addEventListener("click", () => {
      search.value = "";
      selectedCategory = "";
      chips.forEach((chip, index) => chip.setAttribute("aria-pressed", String(index === 0)));
      updateResults();
      search.focus();
    });

    document.addEventListener("click", (event) => {
      const clubsLink = event.target.closest("a[href='/clubs']");
      if (!clubsLink) return;

      event.preventDefault();
      notice.textContent = "Kulüp keşif sayfası sonraki geliştirme aşamasında hazırlanacak.";
      notice.hidden = false;
      notice.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });

    updateResults();
  });
})();
