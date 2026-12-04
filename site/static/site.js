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

// ---- App (PWA). Nothing below changes the website in a normal browser tab.
(function () {
  // Service worker: offline reading and (later) push notifications. Only our own files are cached.
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(function () {});
    });
  }

  // "App installieren" buttons (on /app/): Android/desktop Chrome offer a real install dialog.
  var deferred = null;
  window.addEventListener("beforeinstallprompt", function (ev) {
    ev.preventDefault();
    deferred = ev;
    document.querySelectorAll(".app-install-wrap").forEach(function (el) { el.hidden = false; });
  });
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-app-install]");
    if (!b || !deferred) return;
    deferred.prompt();
    deferred.userChoice.finally(function () { deferred = null; });
  });

  // Installed app only: a small bar at the bottom (iPhone apps have no browser back button).
  var standalone = (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
    window.navigator.standalone === true;
  if (!standalone) return;
  document.documentElement.classList.add("is-app");
  function ready(fn) { document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", fn) : fn(); }
  ready(function () {
    var bar = document.createElement("nav");
    bar.className = "app-bar";
    bar.setAttribute("aria-label", "App");
    var items = [
      ["back", "←", "Zurück"],
      ["home", "⌂", "Aktuell"],
      ["share", "↗", "Teilen"],
      ["reload", "↻", "Neu laden"]
    ];
    if (!navigator.share) items.splice(2, 1);
    items.forEach(function (it) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.dataset.act = it[0];
      btn.innerHTML = '<span aria-hidden="true">' + it[1] + "</span>" + it[2];
      bar.appendChild(btn);
    });
    bar.addEventListener("click", function (ev) {
      var b = ev.target.closest("button");
      if (!b) return;
      var act = b.dataset.act;
      if (act === "back") { if (history.length > 1) history.back(); else location.href = "/"; }
      else if (act === "home") location.href = "/";
      else if (act === "reload") location.reload();
      else if (act === "share") {
        var t = document.querySelector("h1");
        navigator.share({ title: t ? t.textContent : document.title, url: location.href.split("?")[0] }).catch(function () {});
      }
    });
    document.body.appendChild(bar);
  });
})();

// Article video: the YouTube player is only loaded after a click (no request to YouTube before that).
document.addEventListener("click", function (ev) {
  var b = ev.target.closest ? ev.target.closest(".yt-play") : null;
  if (!b) return;
  var box = b.parentNode, id = box.getAttribute("data-yt");
  if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return;
  ev.preventDefault();   // without this script the link simply opens the video on YouTube
  var f = document.createElement("iframe");
  f.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&rel=0&playsinline=1";
  f.title = "Video zum Artikel";
  f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
  f.allowFullscreen = true;
  f.loading = "lazy";
  box.innerHTML = "";
  box.appendChild(f);
});
