"use strict";

(() => {
  const UNIVERSITY_DOMAIN = "anadolu.edu.tr";
  const isUniversityEmail = (email) => {
    const domain = email.trim().toLocaleLowerCase("tr-TR").split("@").pop();
    return domain === UNIVERSITY_DOMAIN || domain.endsWith(`.${UNIVERSITY_DOMAIN}`);
  };

  const validateAuth = (mode, values) => {
    const errors = {};
    if (mode === "register" && !values.name.trim()) errors.name = "Ad ve soyad alanını doldur.";
    if (!values.email.trim()) errors.email = "E-posta adresini gir.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email.trim())) errors.email = "Geçerli bir e-posta adresi gir.";
    else if (mode === "register" && !isUniversityEmail(values.email)) errors.email = "Kayıt için Anadolu Üniversitesi e-posta adresi kullanmalısın.";
    if (!values.password) errors.password = "Parolanı gir.";
    else if (mode === "register" && values.password.length < 8) errors.password = "Parola en az 8 karakter olmalı.";
    if (mode === "register" && values.password !== values.passwordConfirm) errors.password_confirm = "Parolalar eşleşmiyor.";
    if (mode === "register" && !values.terms) errors.terms = "Devam etmek için kullanım koşullarını onayla.";
    return errors;
  };

  window.EventFlowAuth = { validateAuth, isUniversityEmail };

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.querySelector("[data-auth-page]");
    if (!page) return;
    const form = page.querySelector("[data-auth-form]");
    const feedback = page.querySelector("[data-auth-feedback]");
    const inputs = [...form.querySelectorAll("input")];

    page.querySelectorAll("[data-password-toggle]").forEach((toggle) => toggle.addEventListener("click", () => {
      const input = document.getElementById(toggle.getAttribute("aria-controls"));
      const reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      toggle.textContent = reveal ? "Gizle" : "Göster";
      toggle.setAttribute("aria-label", reveal ? "Parolayı gizle" : "Parolayı göster");
      toggle.setAttribute("aria-pressed", String(reveal));
      input.focus();
    }));

    const clearErrors = () => {
      form.querySelectorAll("[data-field-error]").forEach((message) => { message.textContent = ""; });
      inputs.forEach((input) => input.removeAttribute("aria-invalid"));
      feedback.hidden = true;
      feedback.classList.remove("auth-feedback--error");
      feedback.textContent = "";
    };

    let submitting = false;
    const validateAndSubmit = async () => {
      if (submitting) return;
      clearErrors();
      const mode = form.dataset.authMode;
      const values = {
        name: form.elements.name?.value || "",
        email: form.elements.email?.value || "",
        password: form.elements.password?.value || "",
        passwordConfirm: form.elements.password_confirm?.value || "",
        terms: form.elements.terms?.checked || false,
      };
      const errors = validateAuth(mode, values);
      Object.entries(errors).forEach(([field, message]) => {
        const error = form.querySelector(`[data-field-error="${field}"]`);
        const input = form.elements[field];
        if (error) error.textContent = message;
        if (input && input.type !== "checkbox") input.setAttribute("aria-invalid", "true");
      });
      if (Object.keys(errors).length) {
        feedback.textContent = "Lütfen işaretli alanları kontrol et.";
        feedback.classList.add("auth-feedback--error");
        feedback.hidden = false;
        const firstInvalid = form.querySelector('[aria-invalid="true"]');
        firstInvalid?.focus();
        return;
      }

      const submitButton = page.querySelector("[data-auth-submit]");
      const payload = { email: values.email.trim(), password: values.password };
      if (form.dataset.loginRole) payload.login_role = form.dataset.loginRole;
      if (mode === "register") {
        payload.full_name = values.name.trim();
        payload.role = "student";
        payload.accepted_terms = values.terms;
      }

      submitting = true;
      submitButton.disabled = true;
      try {
        const response = await fetch(mode === "register" ? "/register" : "/login", {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify(payload),
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
          const messages = result.errors || [result.error || "İşlem tamamlanamadı. Bilgilerini kontrol edip tekrar dene."];
          feedback.textContent = messages.join(" ");
          feedback.classList.add("auth-feedback--error");
          feedback.hidden = false;
          return;
        }

        feedback.textContent = result.message || "İşlem başarılı. Yönlendiriliyorsun.";
        feedback.hidden = false;
        const destinations = {
          student: "/events",
          club_manager: "/manager",
          coordinator: "/coordinator",
        };
        const returnTo = new URLSearchParams(window.location.search).get("next") || "";
        const safeEventPath = /^\/events\/\d+$/.test(returnTo) ? returnTo : "";
        window.location.assign(safeEventPath && result.user?.role === "student"
          ? safeEventPath
          : destinations[result.user?.role] || "/events");
      } catch (_error) {
        feedback.textContent = "Sunucuya şu anda ulaşılamıyor. Lütfen biraz sonra tekrar dene.";
        feedback.classList.add("auth-feedback--error");
        feedback.hidden = false;
      } finally {
        submitting = false;
        submitButton.disabled = false;
      }
    };

    inputs.forEach((input) => input.addEventListener("input", () => {
      const field = input.name;
      const error = form.querySelector(`[data-field-error="${field}"]`);
      if (error) error.textContent = "";
      input.removeAttribute("aria-invalid");
      feedback.hidden = true;
    }));
    form.querySelector('[name="terms"]')?.addEventListener("change", () => {
      form.querySelector('[data-field-error="terms"]').textContent = "";
      feedback.hidden = true;
    });
    page.querySelector("[data-auth-submit]").addEventListener("click", validateAndSubmit);
    form.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        validateAndSubmit();
      }
    });
  });
})();
