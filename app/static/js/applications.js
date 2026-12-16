"use strict";

(() => {
  const STATUS = {
    submitted: { label: "Beklemede", filter: "pending", style: "pending" },
    approved: { label: "Kabul edildi", filter: "accepted", style: "approved" },
    rejected: { label: "Reddedildi", filter: "rejected", style: "rejected" },
  };

  const filterApplications = (applications, filter) => applications.filter((application) => {
    const status = STATUS[application.status];
    return !filter || filter === "all" || status?.filter === filter;
  });
  window.EventFlowApplicationFilters = { filterApplications };

  const createElement = (tag, className, text) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  };

  const formatDate = (value) => {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Tarih bilgisi yok";
    return new Intl.DateTimeFormat("tr-TR", { dateStyle: "medium" }).format(date);
  };

  const createApplicationCard = (application) => {
    const status = STATUS[application.status] || { label: "Bilinmeyen durum", filter: "other", style: "draft" };
    const card = createElement("article", "application-card");
    card.dataset.applicationCard = "";
    card.dataset.status = status.filter;

    const image = createElement("img", "application-card__image");
    image.src = "/static/images/events/community.svg";
    image.alt = "";
    image.width = 148;
    image.height = 112;
    image.loading = "lazy";

    const content = createElement("div", "application-card__content");
    content.append(createElement("span", "application-card__club", `Başvuru #${application.id}`));
    const heading = createElement("h3");
    const eventLink = createElement("a", "", application.event_title || `Etkinlik #${application.event_id}`);
    eventLink.href = `/events/${encodeURIComponent(application.event_id)}`;
    heading.append(eventLink);
    const dates = createElement("div", "application-card__dates");
    const applied = createElement("span");
    applied.append(createElement("b", "", "Başvuru tarihi"), document.createTextNode(formatDate(application.created_at)));
    dates.append(applied);
    content.append(heading, dates);

    const aside = createElement("div", "application-card__aside");
    aside.append(createElement("span", `status status--${status.style}`, status.label));
    const details = createElement("a", "application-card__detail", "Etkinlik detayına git →");
    details.href = eventLink.href;
    aside.append(details);
    card.append(image, content, aside);
    return card;
  };

  document.addEventListener("DOMContentLoaded", async () => {
    const page = document.querySelector("[data-applications-page]");
    if (!page) return;

    const loading = page.querySelector("[data-applications-loading]");
    const content = page.querySelector("[data-applications-content]");
    const error = page.querySelector("[data-applications-error]");
    const list = page.querySelector("[data-application-list]");
    const filters = [...page.querySelectorAll("[data-application-filter]")];
    const empty = page.querySelector("[data-applications-empty]");
    const visibleCount = page.querySelector("[data-visible-count]");
    const records = [];
    let selected = "all";

    const update = () => {
      const visible = filterApplications(records, selected);
      list.replaceChildren(...visible.map(createApplicationCard));
      visibleCount.textContent = `${visible.length} başvuru`;
      empty.hidden = visible.length > 0;
      page.querySelector("[data-applications-empty-title]").textContent = records.length && !visible.length
        ? "Bu durumda başvurun yok."
        : "Henüz başvurun yok.";
      page.querySelector("[data-applications-empty-description]").textContent = records.length && !visible.length
        ? "Başka bir durum seçebilir veya etkinlikleri keşfedebilirsin."
        : "Etkinlikleri keşfederek başvuru geçmişini oluşturabilirsin.";
    };

    filters.forEach((filter) => filter.addEventListener("click", () => {
      selected = filter.dataset.applicationFilter;
      filters.forEach((item) => item.setAttribute("aria-pressed", String(item === filter)));
      update();
    }));

    try {
      const meResponse = await fetch("/api/me", { headers: { Accept: "application/json" } });
      if (meResponse.status === 401) {
        const signIn = createElement("a", "", "Giriş yap");
        signIn.href = "/login";
        error.append(document.createTextNode("Başvurularını görmek için "), signIn, document.createTextNode(".") );
        error.hidden = false;
        return;
      }
      const me = await meResponse.json().catch(() => ({}));
      if (!meResponse.ok) throw new Error(me.error || "Oturum bilgisi kontrol edilemedi.");
      if (me.user?.role !== "student") {
        error.textContent = "Bu sayfa öğrenci hesapları içindir.";
        error.hidden = false;
        return;
      }

      const response = await fetch("/api/my-applications", { headers: { Accept: "application/json" } });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.error || "Başvuruların yüklenemedi.");
      const applications = Array.isArray(result.applications) ? result.applications : [];
      records.push(...applications);

      const counts = { all: applications.length, pending: 0, accepted: 0, rejected: 0 };
      applications.forEach((application) => {
        const status = STATUS[application.status];
        if (status && Object.hasOwn(counts, status.filter)) counts[status.filter] += 1;
      });
      Object.entries(counts).forEach(([key, count]) => {
        const stat = page.querySelector(`[data-application-count="${key}"]`);
        if (stat) stat.textContent = String(count);
        const filterCount = page.querySelector(`[data-filter-count="${key}"]`);
        if (filterCount) filterCount.textContent = String(count);
      });

      content.hidden = false;
      update();
    } catch (requestError) {
      error.textContent = requestError.message || "Başvurular yüklenirken bir hata oluştu.";
      error.hidden = false;
    } finally {
      loading.hidden = true;
    }
  });
})();
