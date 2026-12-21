"use strict";

(() => {
  const normalize = (value) => value.toLocaleLowerCase("tr-TR").trim();
  const filterClubs = (clubs, query, area) => {
    const term = normalize(query);
    return clubs.filter((club) => {
      const areas = Array.isArray(club.areas) ? club.areas : club.areas.split("|");
      return (!area || areas.includes(area)) && (!term || normalize(`${club.name} ${club.description} ${areas.join(" ")}`).includes(term));
    });
  };
  window.EventFlowClubFilters = { filterClubs };

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.querySelector("[data-clubs-page]");
    if (!page) return;
    const search = page.querySelector("[data-club-search]");
    const form = page.querySelector("[data-club-search-form]");
    const cards = [...page.querySelectorAll("[data-club-card]")];
    const chips = [...page.querySelectorAll("[data-club-filters] [data-area]")];
    const empty = page.querySelector("[data-club-empty]");
    const count = page.querySelector("[data-club-count]");
    let selectedArea = page.querySelector('[data-club-filters] [aria-pressed="true"]')?.dataset.area || "";
    const data = cards.map((card) => ({ element: card, name: card.querySelector("h3")?.textContent || "", description: card.querySelector(".club-card__description")?.textContent || "", areas: card.dataset.areas }));

    const update = () => {
      const shown = new Set(filterClubs(data, search.value, selectedArea).map((item) => item.element));
      cards.forEach((card) => { card.hidden = !shown.has(card); });
      empty.hidden = shown.size > 0;
      count.textContent = `${shown.size} kulüp`;
    };
    chips.forEach((chip) => chip.addEventListener("click", () => {
      selectedArea = chip.dataset.area;
      chips.forEach((item) => item.setAttribute("aria-pressed", String(item === chip)));
      update();
    }));
    search.addEventListener("input", update);
    form.addEventListener("submit", (event) => { event.preventDefault(); update(); });
    page.querySelector("[data-reset-club-filters]").addEventListener("click", () => {
      search.value = "";
      selectedArea = "";
      chips.forEach((chip, index) => chip.setAttribute("aria-pressed", String(index === 0)));
      update();
      search.focus();
    });
    update();
  });
})();
