"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const page = document.querySelector("[data-profile-page]");
  if (!page) return;

  const error = page.querySelector("[data-profile-error]");
  const success = page.querySelector("[data-profile-success]");
  const show = (element, message) => {
    element.textContent = message;
    element.hidden = false;
  };
  const clear = () => {
    error.hidden = true;
    success.hidden = true;
  };

  page.querySelector("[data-profile-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    clear();
    const form = event.currentTarget;
    try {
      const response = await fetch("/api/profile", {
        method: "PUT",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ full_name: form.elements.full_name.value }),
      });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.error || result.errors?.join(" ") || "Profil güncellenemedi.");
      show(success, result.message || "Profil güncellendi.");
    } catch (saveError) {
      show(error, saveError.message);
    }
  });

  page.querySelector("[data-password-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    clear();
    const form = event.currentTarget;
    try {
      const response = await fetch("/api/profile/password", {
        method: "PUT",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          current_password: form.elements.current_password.value,
          new_password: form.elements.new_password.value,
        }),
      });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.error || result.errors?.join(" ") || "Şifre değiştirilemedi.");
      form.reset();
      show(success, result.message || "Şifre güncellendi.");
    } catch (saveError) {
      show(error, saveError.message);
    }
  });
});
