"use strict";

(() => {
  const STATUS = {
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
    const error = page.querySelector("[data-management-error]") || page.querySelector("[data-detail-error]");
    if (error) {
      error.textContent = message;
      error.hidden = false;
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

  const renderEvent = (event) => {
    const card = createElement("article", "management-card");
    const main = createElement("div", "management-card__main");
    main.append(createElement("h2", "", event.title || "İsimsiz etkinlik"));
    const status = STATUS[event.status] || { label: event.status || "Bilinmiyor", style: "draft" };
    const meta = createElement("div", "management-card__meta");
    meta.append(
      createElement("span", "", event.club_name || "Kulüp bilgisi yok"),
      createElement("span", "", formatDateTime(event.starts_at)),
      createElement("span", `status status--${status.style}`, status.label),
    );
    main.append(createElement("p", "", event.location || "Konum belirtilmedi"), meta);
    const actions = createElement("div", "management-card__actions");
    const detail = createElement("a", "button button--secondary", "Detayları incele");
    detail.href = `/coordinator/events/${encodeURIComponent(event.id)}`;
    actions.append(detail);
    card.append(main, actions);
    return card;
  };

  const initEvents = async (page) => {
    const result = await jsonRequest("/api/events");
    const events = Array.isArray(result.events) ? result.events : [];
    const filter = page.dataset.statusFilter;
    const visible = events.filter((event) => filter === "reviewed"
      ? ["approved", "rejected"].includes(event.status)
      : event.status === "pending");
    const list = page.querySelector("[data-coordinator-event-list]");
    list.replaceChildren(...visible.map(renderEvent));
    page.querySelector("[data-event-count]").textContent = `${visible.length} etkinlik`;
    page.querySelector("[data-events-empty]").hidden = visible.length > 0;
    if (!visible.length && filter === "reviewed") {
      page.querySelector("[data-events-empty-title]").textContent = "Değerlendirilmiş etkinlik bulunmuyor.";
      page.querySelector("[data-events-empty-description]").textContent = "Onaylanan veya reddedilen kayıtlar burada görünecek.";
    }
    page.querySelector("[data-management-content]").hidden = false;
  };

  const initEventDetail = async (page) => {
    const eventId = page.dataset.eventId;
    const result = await jsonRequest(`/api/events/${encodeURIComponent(eventId)}`);
    const event = result.event;
    document.title = `${event.title} | EventFlow`;
    page.querySelector("[data-event-title]").textContent = event.title || "Etkinlik";
    page.querySelector("[data-event-club]").textContent = event.club_name || "Kulüp bilgisi yok";
    page.querySelector("[data-event-status]").textContent = STATUS[event.status]?.label || event.status || "Bilinmiyor";
    page.querySelector("[data-event-start]").textContent = formatDateTime(event.starts_at);
    page.querySelector("[data-event-location]").textContent = event.location || "Belirtilmedi";
    page.querySelector("[data-event-capacity]").textContent = event.capacity === null || event.capacity === undefined
      ? "Belirtilmedi"
      : `${event.accepted_count || 0} / ${event.capacity}`;
    page.querySelector("[data-event-description]").textContent = event.description || "Açıklama eklenmemiş.";

    const canReview = event.status === "pending";
    page.querySelector("[data-review-actions]").hidden = !canReview;
    if (event.rejection_reason) {
      page.querySelector("[data-rejection-display]").hidden = false;
      page.querySelector("[data-rejection-value]").textContent = event.rejection_reason;
    }
    page.querySelector("[data-detail-content]").hidden = false;

    const submitReview = async (status, rejectionReason = "") => {
      const buttons = [...page.querySelectorAll("[data-review-action], [data-submit-rejection]")];
      buttons.forEach((button) => { button.disabled = true; });
      try {
        const review = await jsonRequest(`/api/events/${encodeURIComponent(eventId)}/review`, {
          method: "POST",
          body: JSON.stringify({ status, rejection_reason: rejectionReason }),
        });
        const success = page.querySelector("[data-review-success]");
        success.textContent = review.message || "Etkinlik değerlendirildi.";
        success.hidden = false;
        page.querySelector("[data-review-actions]").hidden = true;
        page.querySelector("[data-review-form]").hidden = true;
        page.querySelector("[data-event-status]").textContent = STATUS[status]?.label || status;
        if (status === "rejected" && rejectionReason) {
          page.querySelector("[data-rejection-display]").hidden = false;
          page.querySelector("[data-rejection-value]").textContent = rejectionReason;
        }
      } catch (error) {
        showError(page, error.message);
        buttons.forEach((button) => { button.disabled = false; });
      }
    };

    page.querySelector('[data-review-action="approved"]').addEventListener("click", () => submitReview("approved"));
    page.querySelector('[data-review-action="rejected"]').addEventListener("click", () => {
      page.querySelector("[data-review-form]").hidden = false;
      page.querySelector("[data-rejection-reason]").focus();
    });
    page.querySelector("[data-submit-rejection]").addEventListener("click", () => {
      const reasonField = page.querySelector("[data-rejection-reason]");
      const reason = reasonField.value.trim();
      const reasonError = page.querySelector("[data-rejection-error]");
      if (!reason) {
        reasonError.textContent = "Reddetme gerekçesi zorunludur.";
        reasonField.setAttribute("aria-invalid", "true");
        reasonField.focus();
        return;
      }
      reasonError.textContent = "";
      reasonField.removeAttribute("aria-invalid");
      submitReview("rejected", reason);
    });
    page.querySelector("[data-delete-event]")?.addEventListener("click", async () => {
      if (!window.confirm("Bu etkinliği kalıcı olarak silmek istiyor musunuz?")) return;
      try {
        await jsonRequest(`/api/events/${encodeURIComponent(eventId)}`, { method: "DELETE" });
        window.location.assign("/coordinator/events?status=reviewed");
      } catch (error) {
        showError(page, error.message);
      }
    });
  };

  const initPage = async (page, load, loadingSelector, contentSelector) => {
    const loading = page.querySelector(loadingSelector);
    try {
      await load(page);
      const content = page.querySelector(contentSelector);
      if (content) content.hidden = false;
    } catch (error) {
      showError(page, error.message || "İçerik yüklenemedi.");
    } finally {
      if (loading) loading.hidden = true;
    }
  };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-coordinator-dashboard]").forEach((page) => initPage(page, initDashboard, "[data-dashboard-loading]", "[data-dashboard-content]"));
    document.querySelectorAll("[data-coordinator-events]").forEach((page) => initPage(page, initEvents, "[data-management-loading]", "[data-management-content]"));
    document.querySelectorAll("[data-coordinator-event-detail]").forEach((page) => initPage(page, initEventDetail, "[data-detail-loading]", "[data-detail-content]"));
  });
})();
