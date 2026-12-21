"use strict";

document.addEventListener("DOMContentLoaded", async () => {
  const page = document.querySelector("[data-event-detail-page]");
  if (!page) return;

  const eventId = page.dataset.eventId;
  const loading = page.querySelector("[data-event-loading]");
  const content = page.querySelector("[data-event-content]");
  const errorNotice = page.querySelector("[data-event-error]");
  const applyButton = page.querySelector("[data-apply-button]");
  const notice = page.querySelector("[data-apply-notice]");
  let currentUser = null;

  const showApplyNotice = (message, isError = false) => {
    notice.textContent = message;
    notice.classList.toggle("notice--error", isError);
    notice.hidden = false;
    applyButton.setAttribute("aria-describedby", notice.id || "apply-notice");
  };

  const formatDate = (value, options) => {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Belirtilmedi";
    return new Intl.DateTimeFormat("tr-TR", options).format(date);
  };

  try {
    const response = await fetch(`/api/events/${encodeURIComponent(eventId)}`, {
      headers: { Accept: "application/json" },
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || "Etkinlik bilgileri yüklenemedi.");

    const event = result.event;
    document.title = `${event.title} | EventFlow`;
    page.querySelector("[data-event-title]").textContent = event.title || "Etkinlik";
    page.querySelector("[data-event-status]").textContent = event.status === "approved" ? "Onaylandı" : event.status;
    page.querySelector("[data-event-club]").textContent = event.club_name || "Kulüp bilgisi yok";
    page.querySelector("[data-event-club-name]").textContent = event.club_name || "Kulüp bilgisi yok";
    page.querySelector("[data-event-description-title]").textContent = `${event.title || "Etkinlik"} hakkında`;
    page.querySelector("[data-event-description]").textContent = event.description || "Açıklama eklenmemiş.";
    page.querySelector("[data-event-date]").textContent = formatDate(event.starts_at, { dateStyle: "long" });
    page.querySelector("[data-event-time]").textContent = formatDate(event.starts_at, { timeStyle: "short" });
    page.querySelector("[data-event-location]").textContent = event.location || "Belirtilmedi";

    if (event.capacity === null || event.capacity === undefined) {
      page.querySelector("[data-event-capacity-row]").hidden = true;
    } else {
      page.querySelector("[data-event-capacity]").textContent = `${event.capacity} kişi`;
      page.querySelector("[data-event-accepted]").textContent = `${event.accepted_count || 0} kişi`;
    }
    if (event.capacity === null || event.capacity === undefined) {
      page.querySelector("[data-event-accepted-row]").hidden = true;
    } else {
      page.querySelector("[data-event-accepted-row]").hidden = false;
    }

    const meResponse = await fetch("/api/me", { headers: { Accept: "application/json" } });
    if (meResponse.ok) {
      const me = await meResponse.json().catch(() => ({}));
      currentUser = me.user || null;
    } else if (meResponse.status !== 401) {
      throw new Error("Oturum bilgisi kontrol edilemedi. Lütfen sayfayı yenile.");
    }

    if (!currentUser) {
      applyButton.textContent = "Giriş yaparak başvur";
      applyButton.disabled = false;
    } else if (currentUser.role === "student") {
      applyButton.textContent = "Etkinliğe başvur";
      applyButton.disabled = false;
    } else {
      applyButton.textContent = "Öğrenci hesabıyla başvurulabilir";
      applyButton.disabled = true;
    }

    content.hidden = false;
    applyButton.addEventListener("click", async () => {
      if (!currentUser) {
        const returnTo = `/events/${encodeURIComponent(eventId)}`;
        window.location.assign(`/login?next=${encodeURIComponent(returnTo)}`);
        return;
      }
      if (currentUser.role !== "student") return;

      applyButton.disabled = true;
      notice.hidden = true;
      try {
        const applyResponse = await fetch(`/api/events/${encodeURIComponent(eventId)}/apply`, {
          method: "POST",
          credentials: "same-origin",
          headers: { Accept: "application/json" },
        });
        const applyResult = await applyResponse.json().catch(() => ({}));
        if (!applyResponse.ok) {
          const message = applyResult.error || applyResult.errors?.join(" ") || "Başvurun gönderilemedi.";
          const duplicate = /zaten başvurmuş/i.test(message);
          showApplyNotice(duplicate ? "Bu etkinliğe zaten başvurmuşsun." : message, !duplicate);
          if (duplicate) applyButton.textContent = "Zaten başvurdun";
          else applyButton.disabled = false;
          return;
        }

        showApplyNotice(applyResult.message || "Başvurun alındı.");
        applyButton.textContent = "Başvurun alındı";
      } catch (_error) {
        showApplyNotice("Başvurun gönderilirken sunucuya ulaşılamadı. Lütfen tekrar dene.", true);
        applyButton.disabled = false;
      }
    });
  } catch (error) {
    errorNotice.textContent = error.message || "Etkinlik yüklenirken bir hata oluştu.";
    errorNotice.hidden = false;
  } finally {
    loading.hidden = true;
  }
});
