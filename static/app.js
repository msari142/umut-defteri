// Umut Defteri — küçük etkileşimler
(function () {
  var root = document.documentElement;

  // Gece / gündüz modu
  var toggle = document.querySelector(".theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var dark = root.dataset.theme
        ? root.dataset.theme === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      root.dataset.theme = dark ? "light" : "dark";
      try { localStorage.setItem("tema", root.dataset.theme); } catch (e) {}
    });
  }

  // Günün saatine göre selam
  var greet = document.querySelector("[data-greet]");
  if (greet) {
    var h = new Date().getHours();
    greet.textContent = h < 6 ? "İyi geceler 🌙" : h < 12 ? "Günaydın ☀️" : h < 18 ? "Tünaydın 🌤️" : "İyi akşamlar 🌇";
  }

  // Akış: önce 10 yazı göster, aşağı indikçe daha eskilerini aç
  var feed = document.querySelector("[data-feed]");
  if (feed) {
    var PAGE = 10;
    var items = Array.prototype.slice.call(feed.children);
    var shown = 0, cards = 0;
    items.forEach(function (el) {
      if (el.classList.contains("post-card")) cards++;
      if (cards > PAGE) el.hidden = true;
    });
    var btn = document.createElement("button");
    btn.className = "load-more";
    btn.type = "button";
    btn.textContent = "Daha eski hikâyeler ↓";
    var more = function () {
      var opened = 0;
      for (var i = 0; i < items.length; i++) {
        if (!items[i].hidden) continue;
        if (items[i].classList.contains("post-card")) {
          if (opened === PAGE) break;
          opened++;
        }
        items[i].hidden = false;
      }
      if (!items.some(function (el) { return el.hidden; })) { btn.remove(); if (io) io.disconnect(); }
    };
    var io = null;
    if (items.some(function (el) { return el.hidden; })) {
      feed.after(btn);
      btn.addEventListener("click", more);
      if ("IntersectionObserver" in window) {
        io = new IntersectionObserver(function (e) { if (e[0].isIntersecting) more(); }, { rootMargin: "400px" });
        io.observe(btn);
      }
    }
  }

  // Paylaşım
  document.querySelectorAll("[data-share]").forEach(function (b) {
    b.addEventListener("click", function (ev) {
      ev.preventDefault();
      var url = location.href, title = document.title;
      var kind = b.dataset.share;
      if (kind === "wa") window.open("https://wa.me/?text=" + encodeURIComponent(title + " " + url), "_blank", "noopener");
      if (kind === "x") window.open("https://x.com/intent/post?text=" + encodeURIComponent(title) + "&url=" + encodeURIComponent(url), "_blank", "noopener");
      if (kind === "copy" && navigator.clipboard) {
        navigator.clipboard.writeText(url).then(function () {
          b.textContent = "Kopyalandı ✓";
          setTimeout(function () { b.textContent = "Bağlantıyı kopyala"; }, 2000);
        });
      }
    });
  });
})();
