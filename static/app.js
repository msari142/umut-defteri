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

  // Telefonda: aşağı kaydırınca başlığı gizle, yukarı kaydırınca göster; başa dön düğmesi
  var header = document.querySelector(".site-header");
  var toTop = document.createElement("button");
  toTop.className = "to-top";
  toTop.type = "button";
  toTop.setAttribute("aria-label", "Başa dön");
  toTop.textContent = "↑";
  toTop.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
  document.body.appendChild(toTop);
  var lastY = window.scrollY, ticking = false;
  window.addEventListener("scroll", function () {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () {
      var y = window.scrollY;
      if (header && window.innerWidth <= 640) {
        if (y > lastY + 6 && y > 140) header.classList.add("gizli");
        else if (y < lastY - 6 || y < 140) header.classList.remove("gizli");
      } else if (header) {
        header.classList.remove("gizli");
      }
      toTop.classList.toggle("gorunur", y > 900);
      lastY = y;
      ticking = false;
    });
  }, { passive: true });

  // Seçili tür menüde görünür olsun (telefonda yatay kaydırmalı menü)
  var active = document.querySelector(".cat-nav a.active");
  if (active && active.scrollIntoView) active.scrollIntoView({ block: "nearest", inline: "center" });

  // Android uygulamasında paylaşma ve kopyalama telefonun kendi özellikleriyle çalışır
  var app = window.UmutApp;
  var copyText = function (t) {
    if (app) { app.kopyala(t); return Promise.resolve(); }
    return navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject();
  };
  if (app && !navigator.share) {
    navigator.share = function (d) { app.paylas(d.title || "", d.url || ""); return Promise.resolve(); };
  }

  // Telefonun kendi paylaşım menüsü varsa onu kullan
  if (navigator.share) root.classList.add("paylasim-var");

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
      if (kind === "native" && navigator.share) { navigator.share({ title: title, url: url }).catch(function () {}); return; }
      if (kind === "wa") window.open("https://wa.me/?text=" + encodeURIComponent(title + " " + url), "_blank", "noopener");
      if (kind === "x") window.open("https://x.com/intent/post?text=" + encodeURIComponent(title) + "&url=" + encodeURIComponent(url), "_blank", "noopener");
      if (kind === "copy") {
        copyText(url).then(function () {
          b.textContent = "Kopyalandı ✓";
          setTimeout(function () { b.textContent = "Bağlantıyı kopyala"; }, 2000);
        });
      }
    });
  });

  // Sözü kopyala: "söz" — Kitap, Yazar
  document.querySelectorAll("[data-copy-quote]").forEach(function (b) {
    b.addEventListener("click", function () {
      var card = b.closest(".quote-card");
      var text = "“" + card.querySelector("blockquote").innerText.trim() + "” — " +
        card.querySelector("cite").innerText.trim() + ", " + card.querySelector("figcaption span").innerText.split(" · ")[0];
      copyText(text).then(function () {
        b.textContent = "Kopyalandı ✓";
        setTimeout(function () { b.textContent = "Sözü kopyala"; }, 2000);
      });
    });
  });
})();
