"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const applyButton = document.querySelector("[data-apply-button]");
  const notice = document.querySelector("[data-apply-notice]");
  if (!applyButton || !notice) return;

  applyButton.addEventListener("click", () => {
    notice.textContent = "Başvuru yapabilmek için giriş yapman gerekir. Giriş ve başvuru sistemi henüz kullanıma açık değil.";
    notice.hidden = false;
    applyButton.setAttribute("aria-describedby", "apply-notice");
  });
});
