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
