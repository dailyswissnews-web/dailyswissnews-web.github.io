// "Cookie-Einstellungen" link: reopens Google's consent message (Privacy & messaging CMP).
document.addEventListener("click", function (ev) {
  var a = ev.target.closest && ev.target.closest(".cmp-open");
  if (!a) return;
  ev.preventDefault();
  window.googlefc = window.googlefc || {};
  window.googlefc.callbackQueue = window.googlefc.callbackQueue || [];
  window.googlefc.callbackQueue.push(function () {
    if (window.googlefc.showRevocationMessage) window.googlefc.showRevocationMessage();
  });
});

// Today's date in the header (the page itself is static, so the date is set in the browser).
(function () {
  var el = document.querySelector("[data-today]");
  if (!el) return;
  try {
    el.textContent = new Date().toLocaleDateString("de-CH", {
      weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Zurich"
    });
  } catch (e) { /* old browser: leave empty */ }
})();
