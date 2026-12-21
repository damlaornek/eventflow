"use strict";

document.addEventListener("DOMContentLoaded", async () => {
  const page = document.querySelector("[data-manager-event-form]");
  const form = page?.querySelector("[data-event-form]");
  if (!page || !form) return;
  const eventId = page.dataset.eventId;
  const loading = page.querySelector("[data-form-loading]");
  const content = page.querySelector("[data-form-content]");
  const errorNotice = page.querySelector("[data-form-error]");
  const successNotice = page.querySelector("[data-form-success]");
  const submitButton = page.querySelector("[data-form-submit]");
  const startsAtField = form.elements.starts_at;
  const formatLocalDateTime = (date) => {
    const pad = (value) => String(value).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
  };
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  tomorrow.setHours(0, 0, 0, 0);
  startsAtField.min = formatLocalDateTime(tomorrow);

  const showError = (message) => {
    errorNotice.textContent = message;
    errorNotice.hidden = false;
    successNotice.hidden = true;
  };

  try {
    if (eventId) {
      loading.hidden = false;
      content.hidden = true;
      const response = await fetch(`/api/events/${encodeURIComponent(eventId)}`, {
        headers: { Accept: "application/json" },
      });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.error || "Etkinlik bilgileri yüklenemedi.");

      form.elements.title.value = result.event.title || "";
      form.elements.description.value = result.event.description || "";
      form.elements.location.value = result.event.location || "";
      form.elements.starts_at.value = (result.event.starts_at || "").slice(0, 16);
      form.elements.capacity.value = result.event.capacity ?? "";
      content.hidden = false;
    }

    form.querySelectorAll("input, textarea").forEach((field) => field.addEventListener("input", () => {
      field.removeAttribute("aria-invalid");
      const fieldError = form.querySelector(`[data-field-error="${field.name}"]`);
      if (fieldError) fieldError.textContent = "";
      errorNotice.hidden = true;
      successNotice.hidden = true;
    }));

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      errorNotice.hidden = true;
      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }

      const payload = {
        title: form.elements.title.value.trim(),
        description: form.elements.description.value.trim(),
        location: form.elements.location.value.trim(),
        starts_at: form.elements.starts_at.value,
      };
      if (form.elements.capacity.value !== "") {
        const capacity = Number(form.elements.capacity.value);
        if (!Number.isInteger(capacity) || capacity < 1) {
          form.elements.capacity.setAttribute("aria-invalid", "true");
          showError("Kontenjan en az 1 olan tam sayı olmalıdır.");
          form.elements.capacity.focus();
          return;
        }
        payload.capacity = capacity;
      } else if (!eventId) {
        payload.capacity = "";
      }

      if (!payload.title || !payload.description || !payload.location) {
        showError("Etkinlik adı, açıklama ve konum alanlarını doldur.");
        return;
      }

      submitButton.disabled = true;
      submitButton.textContent = "Kaydediliyor...";
      try {
        const response = await fetch(eventId ? `/api/events/${encodeURIComponent(eventId)}` : "/api/events", {
          method: eventId ? "PUT" : "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify(payload),
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(result.error || result.errors?.join(" ") || "Etkinlik kaydedilemedi.");

        successNotice.textContent = result.message || "Etkinlik kaydedildi.";
        successNotice.hidden = false;
        submitButton.textContent = "Kaydedildi";
        const backLink = document.createElement("a");
        backLink.className = "button button--secondary";
        backLink.href = "/manager/events";
        backLink.textContent = "Etkinliklerime dön";
        form.querySelector(".management-form__footer").append(backLink);
      } catch (saveError) {
        showError(saveError.message || "Etkinlik kaydedilirken hata oluştu.");
        submitButton.disabled = false;
        submitButton.textContent = eventId ? "Değişiklikleri kaydet" : "Değerlendirmeye gönder";
      }
    });
  } catch (loadError) {
    showError(loadError.message || "Etkinlik bilgileri yüklenemedi.");
    content.hidden = true;
  } finally {
    loading.hidden = true;
  }
});
