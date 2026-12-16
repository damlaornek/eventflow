"use strict";

(() => {
  const normalize = (value) => String(value || "").toLocaleLowerCase("tr-TR").trim();
  const filterEvents = (events, query) => {
    const term = normalize(query);
    return events.filter((event) => !term || normalize([
      event.title,
      event.club_name,
      event.description,
      event.location,
    ].join(" ")).includes(term));
  };

  const formatDateTime = (value) => {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Tarih bilgisi yok";
    return new Intl.DateTimeFormat("tr-TR", {
      dateStyle: "long",
      timeStyle: "short",
    }).format(date);
  };

  const createElement = (tag, className, text) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  };

  const createEventCard = (event) => {
    const article = createElement("article", "event-card event-card--featured");
    const visual = createElement("a", "event-card__visual");
    visual.href = `/events/${encodeURIComponent(event.id)}`;
    visual.setAttribute("aria-label", `${event.title} etkinliği hakkında bilgi`);

    const image = createElement("img");
    image.src = "/static/images/events/community.svg";
    image.alt = "";
    image.width = 800;
    image.height = 520;
    image.loading = "lazy";
    visual.append(image, createElement("span", "event-card__category", "Etkinlik"));

    const body = createElement("div", "event-card__body");
    body.append(createElement("p", "event-card__club", event.club_name || "Kulüp bilgisi yok"));

    const heading = createElement("h3");
    const titleLink = createElement("a", "", event.title || "İsimsiz etkinlik");
    titleLink.href = visual.href;
    heading.append(titleLink);

    const meta = createElement("div", "event-card__meta");
    const when = createElement("span");
    when.append(createElement("span", "", "▦"), document.createTextNode(` ${formatDateTime(event.starts_at)}`));
    const where = createElement("span");
    where.append(createElement("span", "", "⌖"), document.createTextNode(` ${event.location || "Konum bilgisi yok"}`));
    meta.append(when, where);

    const more = createElement("a", "event-card__more", "Detayları incele →");
    more.href = visual.href;
    body.append(heading, meta, more);
    article.append(visual, body);
    return article;
  };

  window.EventFlowEventFilters = { filterEvents };

  document.addEventListener("DOMContentLoaded", async () => {
    const page = document.querySelector("[data-events-page]");
    if (!page) return;

    const search = page.querySelector("[data-event-search]");
    const searchForm = page.querySelector("[data-event-search-form]");
    const list = page.querySelector("[data-event-list]");
    const loading = page.querySelector("[data-events-loading]");
    const results = page.querySelector("[data-events-results]");
    const emptyState = page.querySelector("[data-empty-state]");
    const resultCount = page.querySelector("[data-result-count]");
    const errorNotice = page.querySelector("[data-events-error]");
    const emptyTitle = page.querySelector("[data-empty-title]");
    const emptyDescription = page.querySelector("[data-empty-description]");
    const initialQuery = new URLSearchParams(window.location.search).get("q") || "";
    search.value = initialQuery;
    let events = [];

    const updateResults = () => {
      const visibleEvents = filterEvents(events, search.value);
      list.replaceChildren(...visibleEvents.map(createEventCard));
      resultCount.textContent = `${visibleEvents.length} etkinlik`;
      emptyState.hidden = visibleEvents.length > 0;
      if (events.length === 0) {
        emptyTitle.textContent = "Henüz yayınlanmış etkinlik bulunmuyor.";
        emptyDescription.textContent = "Onaylanan etkinlikler burada görüntülenecek.";
        emptyState.querySelector("[data-reset-filters]").hidden = true;
      } else {
        emptyTitle.textContent = "Aramana uygun etkinlik bulamadık.";
        emptyDescription.textContent = "Farklı bir kelime deneyebilir veya aramayı temizleyebilirsin.";
        emptyState.querySelector("[data-reset-filters]").hidden = false;
      }
    };

    search.addEventListener("input", updateResults);
    searchForm.addEventListener("submit", (event) => {
      event.preventDefault();
      updateResults();
    });
    page.querySelector("[data-reset-filters]").addEventListener("click", () => {
      search.value = "";
      updateResults();
      search.focus();
    });

    try {
      const response = await fetch("/api/events", { headers: { Accept: "application/json" } });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.error || "Etkinlikler şu anda yüklenemiyor.");
      events = Array.isArray(result.events) ? result.events : [];
      results.hidden = false;
      updateResults();
    } catch (error) {
      errorNotice.textContent = error.message || "Etkinlikler yüklenirken bir hata oluştu.";
      errorNotice.hidden = false;
      results.hidden = false;
      emptyState.hidden = true;
    } finally {
      loading.hidden = true;
    }
  });
})();
