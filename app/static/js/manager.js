"use strict";

(() => {
  const STATUS = {
    submitted: { label: "Beklemede", style: "pending" },
    pending: { label: "Onay bekliyor", style: "pending" },
    approved: { label: "Onaylandı", style: "approved" },
    rejected: { label: "Reddedildi", style: "rejected" },
  };

  const createElement = (tag, className, text) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  };

  const formatDateTime = (value) => {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Tarih belirtilmedi";
    return new Intl.DateTimeFormat("tr-TR", { dateStyle: "medium", timeStyle: "short" }).format(date);
  };

  const jsonRequest = async (url, options = {}) => {
    const response = await fetch(url, {
      credentials: "same-origin",
      headers: { Accept: "application/json", ...(options.body ? { "Content-Type": "application/json" } : {}) },
      ...options,
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || result.errors?.join(" ") || "İstek tamamlanamadı.");
    return result;
  };

  const showError = (page, message) => {
    const error = page.querySelector("[data-management-error]");
    if (error) {
      error.textContent = message;
      error.hidden = false;
    }
  };

  const renderEvent = (event, page) => {
    const card = createElement("article", "management-card");
    const main = createElement("div", "management-card__main");
    const title = createElement("h2", "", event.title || "İsimsiz etkinlik");
    const meta = createElement("div", "management-card__meta");
    meta.append(
      createElement("span", "", formatDateTime(event.starts_at)),
      createElement("span", "", event.location || "Konum belirtilmedi"),
    );
    if (event.club_name) meta.append(createElement("span", "", event.club_name));
    const status = STATUS[event.status] || { label: event.status || "Bilinmiyor", style: "draft" };
    main.append(title, createElement("p", "", event.description || "Açıklama eklenmemiş."), meta);

    const actions = createElement("div", "management-card__actions");
    actions.append(createElement("span", `status status--${status.style}`, status.label));
    const edit = createElement("a", "button button--secondary", "Düzenle");
    edit.href = `/manager/events/${encodeURIComponent(event.id)}/edit`;
    const applications = createElement("a", "button button--secondary", "Başvurular");
    applications.href = `/manager/events/${encodeURIComponent(event.id)}/applications`;
    const remove = createElement("button", "button button--danger", "Sil");
    remove.type = "button";
    remove.addEventListener("click", async () => {
      if (!window.confirm(`“${event.title}” etkinliği silinsin mi?`)) return;
      remove.disabled = true;
      try {
        const result = await jsonRequest(`/api/events/${encodeURIComponent(event.id)}`, { method: "DELETE" });
        const success = page.querySelector("[data-management-success]");
        success.textContent = result.message || "Etkinlik silindi.";
        success.hidden = false;
        await loadEvents(page);
      } catch (error) {
        showError(page, error.message);
        remove.disabled = false;
      }
    });
    actions.append(edit, applications, remove);
    card.append(main, actions);
    return card;
  };

  const loadEvents = async (page) => {
    const result = await jsonRequest("/api/events");
    const events = Array.isArray(result.events) ? result.events : [];
    const list = page.querySelector("[data-manager-event-list]");
    list.replaceChildren(...events.map((event) => renderEvent(event, page)));
    page.querySelector("[data-event-count]").textContent = `${events.length} etkinlik`;
    page.querySelector("[data-manager-events-empty]").hidden = events.length > 0;
  };

  const renderApplication = (application, event, page) => {
    const card = createElement("article", "management-card");
    const main = createElement("div", "management-card__main");
    main.append(
      createElement("h2", "", event.title || application.event_title || `Etkinlik #${application.event_id}`),
      createElement("p", "", application.student_name || `Öğrenci #${application.student_id}`),
    );
    const meta = createElement("div", "management-card__meta");
    meta.append(createElement("span", "", `Başvuru #${application.id}`), createElement("span", "", formatDateTime(application.created_at)));
    main.append(meta);

    const status = STATUS[application.status] || { label: application.status || "Bilinmiyor", style: "draft" };
    const actions = createElement("div", "management-card__actions");
    actions.append(createElement("span", `status status--${status.style}`, status.label));
    if (application.status === "submitted") {
      [["approved", "Kabul et", ""], ["rejected", "Reddet", "button--danger"]].forEach(([nextStatus, label, style]) => {
        const button = createElement("button", `button ${style}`.trim(), label);
        button.type = "button";
        button.addEventListener("click", async () => {
          button.disabled = true;
          button.textContent = nextStatus === "approved" ? "Kabul ediliyor..." : "Reddediliyor...";
          try {
            const result = await jsonRequest(`/api/applications/${encodeURIComponent(application.id)}/status`, {
              method: "POST",
              body: JSON.stringify({ status: nextStatus }),
            });
            const success = page.querySelector("[data-management-success]");
            success.textContent = result.message || "Başvuru durumu güncellendi.";
            success.hidden = false;
            await loadApplications(page);
          } catch (error) {
            showError(page, error.message);
            button.disabled = false;
            button.textContent = label;
          }
        });
        actions.append(button);
      });
    }
    card.append(main, actions);
    return card;
  };

  const loadApplications = async (page) => {
    const eventsResult = await jsonRequest("/api/events");
    let events = Array.isArray(eventsResult.events) ? eventsResult.events : [];
    const selectedEventId = page.dataset.eventId;
    if (selectedEventId) {
      const ownedEvent = events.find((event) => String(event.id) === selectedEventId);
      if (!ownedEvent) {
        await jsonRequest(`/api/events/${encodeURIComponent(selectedEventId)}`);
        throw new Error("Bu etkinlik kulübüne ait değil veya bulunamadı.");
      }
      events = [ownedEvent];
    }

    const groups = await Promise.all(events.map(async (event) => {
      const result = await jsonRequest(`/api/events/${encodeURIComponent(event.id)}/applications`);
      return (Array.isArray(result.applications) ? result.applications : []).map((application) => ({ application, event }));
    }));
    const applications = groups.flat();
    const list = page.querySelector("[data-manager-application-list]");
    list.replaceChildren(...applications.map(({ application, event }) => renderApplication(application, event, page)));
    page.querySelector("[data-application-count]").textContent = `${applications.length} başvuru`;
    page.querySelector("[data-manager-applications-empty]").hidden = applications.length > 0;
    if (selectedEventId && events[0]) {
      page.querySelector("[data-applications-heading]").textContent = `${events[0].title} başvuruları`;
    }
  };

  const initDashboard = async (page) => {
    const result = await jsonRequest("/api/dashboard/summary");
    ["total_events", "pending_events", "approved_events", "total_applications"].forEach((key) => {
      const target = page.querySelector(`[data-summary="${key}"]`);
      if (target) target.textContent = String(result[key] ?? 0);
    });
    page.querySelector("[data-dashboard-content]").hidden = false;
  };

  const initPage = async (page, load) => {
    const loading = page.querySelector("[data-management-loading]") || page.querySelector("[data-dashboard-loading]");
    try {
      await load(page);
      const content = page.querySelector("[data-management-content]") || page.querySelector("[data-dashboard-content]");
      if (content) content.hidden = false;
    } catch (error) {
      showError(page, error.message || "İçerik yüklenemedi.");
    } finally {
      if (loading) loading.hidden = true;
    }
  };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-manager-dashboard]").forEach((page) => initPage(page, initDashboard));
    document.querySelectorAll("[data-manager-events]").forEach((page) => initPage(page, loadEvents));
    document.querySelectorAll("[data-manager-applications]").forEach((page) => initPage(page, loadApplications));
  });
})();
