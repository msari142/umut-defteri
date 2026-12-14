"""data/posts.json dosyasından statik blog sitesini public/ klasörüne üretir.

Kullanım:  python scripts/build_site.py
Ek paket gerektirmez (yalnızca Python standart kütüphanesi).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Önizleme için başka bir veri dosyası / çıktı klasörü verilebilir.
DATA_FILE = Path(os.environ.get("HABER_DATA", ROOT / "data" / "posts.json"))
STATIC_DIR = ROOT / "static"
OUT = Path(os.environ.get("HABER_OUT", ROOT / "public"))

TR_TZ = timezone(timedelta(hours=3))
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def local(iso: str) -> datetime:
    return datetime.fromisoformat(iso).astimezone(TR_TZ)


def fmt_date(iso: str) -> str:
    d = local(iso)
    return f"{d.day} {AYLAR[d.month - 1]} {d.year}"


def day_label(iso: str, today: datetime) -> str:
    d = local(iso).date()
    if d == today.date():
        return "Bugün"
    if d == (today - timedelta(days=1)).date():
        return "Dün"
    return f"{d.day} {AYLAR[d.month - 1]} {GUNLER[d.weekday()]}"


def reading_min(p: dict) -> int:
    words = sum(len(x.split()) for x in p["body"]) + len(p["spot"].split()) + len(p.get("lesson", "").split())
    return max(1, round(words / 200))


class Site:
    def __init__(self, cfg: dict, posts: list[dict], quotes: list[dict] | None = None, books: dict | None = None):
        self.cfg = cfg
        self.quotes = quotes or []
        self.books = books or {}
        self.s = cfg["site"]
        self.posts = sorted(posts, key=lambda p: p["published"], reverse=True)
        self.cats = {c["slug"]: c for c in cfg["categories"]}
        self.now = datetime.now(TR_TZ)
        # CSS/JS değişince tarayıcıların eski kopyayı kullanmaması için sürüm etiketi
        h = hashlib.sha1()
        for f in sorted(STATIC_DIR.iterdir()):
            h.update(f.read_bytes())
        self.ver = h.hexdigest()[:8]

    def cat(self, slug: str) -> dict:
        return self.cats.get(slug) or {"slug": slug, "name": slug, "emoji": "✨", "color": "#d9733b"}

    def abs_url(self, path: str) -> str:
        base = self.s.get("url", "").rstrip("/")
        return f"{base}/{path}" if base else ""

    # ---------------- parçalar
    def chip(self, p: dict, root: str) -> str:
        c = self.cat(p["category"])
        return (f'<a class="chip" style="--c:{c["color"]}" href="{root}tur/{c["slug"]}.html">'
                f'<span aria-hidden="true">{c["emoji"]}</span> {escape(c["name"])}</a>')

    def card(self, p: dict, root: str) -> str:
        href = f"{root}yazi/{p['id']}.html"
        return (f'<article class="post-card" data-cat="{p["category"]}">'
                f'<a class="stretch" href="{href}" aria-label="{escape(p["title"])}"></a>'
                f'<div class="post-card-body">{self.chip(p, root)}'
                f'<span class="post-emoji" aria-hidden="true">{escape(p.get("emoji") or "")}</span>'
                f'<h2><a href="{href}">{escape(p["title"])}</a></h2>'
                f'<p>{escape(p["spot"])}</p>'
                f'<div class="post-meta"><time datetime="{p["published"]}">{fmt_date(p["published"])}</time>'
                f'<span>· {reading_min(p)} dk okuma</span><span class="read-more">Devamını oku →</span></div>'
                f'</div></article>')

    def feed(self, posts: list[dict], root: str) -> str:
        out, last = [], None
        for p in posts:
            label = day_label(p["published"], self.now)
            if label != last:
                out.append(f'<div class="day-divider"><span>{escape(label)}</span></div>')
                last = label
            out.append(self.card(p, root))
        return f'<div class="feed" data-feed>{"".join(out)}</div>'

    def page(self, *, root: str, title: str, description: str, body: str, active: str = "",
             canonical: str = "", extra_head: str = "") -> str:
        s = self.s
        full = f"{title} · {s['name']}" if title != s["name"] else f"{s['name']} · {s['tagline']}"
        act = ' class="active"'
        nav = f'<a href="{root}index.html"{act if active == "home" else ""}>Tümü</a>' + "".join(
            f'<a href="{root}tur/{c["slug"]}.html"{act if c["slug"] == active else ""}>'
            f'<span aria-hidden="true">{c["emoji"]}</span> {escape(c["name"])}</a>'
            for c in self.cfg["categories"])
        nav += (f'<a class="nav-extra" href="{root}kitaplar.html"{act if active == "kitaplar" else ""}>'
                f'<span aria-hidden="true">📚</span> Yılın Kitapları</a>')
        canon = f'<link rel="canonical" href="{escape(canonical)}">' if canonical else ""
        return f"""<!DOCTYPE html>
<html lang="{s['language']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-title" content="{escape(s['name'])}">
<meta name="mobile-web-app-capable" content="yes">
<link rel="manifest" href="{root}assets/manifest.webmanifest">
<link rel="apple-touch-icon" href="{root}assets/icon-180.png">
<title>{escape(full)}</title>
<meta name="description" content="{escape(description)}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:site_name" content="{escape(s['name'])}">
<meta name="theme-color" content="#fbf4ea" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1c1713" media="(prefers-color-scheme: dark)">
{canon}
<link rel="alternate" type="application/rss+xml" title="{escape(s['name'])}" href="{root}rss.xml">
<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Nunito+Sans:opsz,wght@6..12,400;6..12,600;6..12,700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}assets/style.css?v={self.ver}">
<script>try{{var t=localStorage.getItem('tema');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
{extra_head}
</head>
<body>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="logo" href="{root}index.html"><span class="logo-mark" aria-hidden="true">☀</span>{escape(s['name'])}</a>
    <button class="theme-toggle" type="button" aria-label="Gece / gündüz modu">
      <span class="icon-sun" aria-hidden="true">☀️</span><span class="icon-moon" aria-hidden="true">🌙</span>
    </button>
  </div>
  <nav class="cat-nav" aria-label="Yazı türleri"><div class="wrap cat-nav-inner">{nav}</div></nav>
</header>
<main>
{body}
</main>
<footer class="site-footer"><div class="wrap">
  <a class="logo small" href="{root}index.html"><span class="logo-mark" aria-hidden="true">☀</span>{escape(s['name'])}</a>
  <p>{escape(s['description'])}</p>
  <p class="footer-links"><a href="{root}hakkinda.html">Bu defter nasıl yazılıyor?</a> · <a href="{root}kitaplar.html">Yılın kitapları</a> · <a href="{root}sozler.html">Söz arşivi</a> · <a href="{root}rss.xml">RSS</a></p>
</div></footer>
<script src="{root}assets/app.js?v={self.ver}" defer></script>
</body>
</html>
"""

    # ---------------- söz ve kitap parçaları
    @staticmethod
    def book_line(x: dict) -> str:
        """Kitap künyesi: Yazar · Çeviri: X · Yayınevi"""
        parts = [escape(x.get("author", ""))]
        if x.get("translator"):
            parts.append(f'Çeviri: {escape(x["translator"])}')
        if x.get("publisher"):
            parts.append(escape(x["publisher"]))
        return " · ".join(p for p in parts if p)

    def quote_card(self, q: dict, root: str, *, label: str = "Günün sözü", big: bool = True) -> str:
        d = datetime.fromisoformat(q["date"])
        when = f'{d.day} {AYLAR[d.month - 1]} {d.year}'
        note = f'<p class="quote-note">{escape(q["note"])}</p>' if q.get("note") and big else ""
        src = " · ".join(f'<a href="{escape(s["url"])}" target="_blank" rel="noopener nofollow">{escape(s["name"])}</a>'
                         for s in q.get("sources", []))
        return (f'<figure class="quote-card{" big" if big else ""}">'
                f'<div class="quote-top"><span class="quote-label">🔖 {escape(label)}</span>'
                f'<time datetime="{q["date"]}">{when}</time></div>'
                f'<blockquote><p>{escape(q["text"])}</p></blockquote>'
                f'<figcaption><cite>{escape(q["book"])}</cite><span>{self.book_line(q)}</span></figcaption>'
                f'{note}'
                f'<div class="quote-foot"><span class="quote-src">Doğrulama: {src}</span>'
                f'<button class="quote-copy" type="button" data-copy-quote>Sözü kopyala</button></div>'
                f'</figure>')

    def quote_ticker(self) -> str:
        """Ana sayfanın köşesinde yavaşça kayan günün sözü şeridi."""
        if not self.quotes:
            return ""
        q = self.quotes[0]
        line = (f'<span class="qt-item"><span class="qt-text">“{escape(q["text"])}”</span>'
                f'<span class="qt-by">{escape(q["book"])} · {escape(q.get("author", ""))}</span>'
                f'<span class="qt-sep" aria-hidden="true">✦</span></span>')
        secs = max(28, round(len(q["text"] + q["book"] + q.get("author", "")) * 0.42))
        return (f'<div class="wrap qt-wrap"><a class="quote-ticker" href="sozler.html" '
                f'aria-label="Günün sözü: {escape(q["text"])} ({escape(q["book"])}, {escape(q.get("author", ""))})">'
                f'<span class="qt-label" aria-hidden="true"><span class="qt-dot"></span>Günün sözü</span>'
                f'<span class="qt-viewport" aria-hidden="true"><span class="qt-track" style="--qt-dur:{secs}s">'
                f'{line}{line}</span></span></a></div>')

    def books_teaser(self) -> str:
        books = self.books.get("books", [])[:3]
        if not books:
            return ""
        items = "".join(f'<li><span class="rank">{b["rank"]}</span><span><strong>{escape(b["title"])}</strong>'
                        f'<small>{escape(b["author"])}</small></span></li>' for b in books)
        return (f'<aside class="books-teaser"><div><h2>📚 Yılın kitapları</h2>'
                f'<p>Son 12 ayda en çok okunan Türkçe kitaplar.</p></div>'
                f'<ol>{items}</ol><a class="books-more" href="kitaplar.html">Listenin tamamı →</a></aside>')

    def books_page(self) -> str:
        data = self.books
        books = data.get("books", [])
        if books:
            d = datetime.fromisoformat(data["updated"])
            items = []
            for b in books:
                lang = "Türkçe" if b["language"] == "turkce" else "Çeviri"
                src = " · ".join(f'<a href="{escape(s["url"])}" target="_blank" rel="noopener nofollow">'
                                 f'{escape(s["name"])}</a>' for s in b["sources"])
                genre = f'<span class="book-tag">{escape(b["genre"])}</span>' if b.get("genre") else ""
                items.append(
                    f'<li class="book"><span class="book-rank">{b["rank"]}</span><div class="book-body">'
                    f'<h2>{escape(b["title"])}</h2><p class="book-line">{self.book_line(b)}</p>'
                    f'<div class="book-tags">{genre}<span class="book-tag lang-{b["language"]}">{lang}</span></div>'
                    f'<p class="book-desc">{escape(b["description"])}</p>'
                    f'<p class="book-src">Doğrulandığı listeler: {src}</p></div></li>')
            method = f'<p class="books-method">{escape(data.get("method", ""))}</p>' if data.get("method") else ""
            content = (f'<p class="books-meta">Dönem: <strong>{escape(data["period"])}</strong> · '
                       f'Son güncelleme: {d.day} {AYLAR[d.month - 1]} {d.year}</p>{method}'
                       f'<ol class="book-list">{"".join(items)}</ol>')
        else:
            content = '<p class="empty">Liste hazırlanıyor, çok yakında burada. 📚</p>'
        body = f"""<section class="hello wrap-narrow">
  <p class="hello-emoji" aria-hidden="true">📚</p>
  <h1>Yılın Kitapları</h1>
  <p class="hello-sub">Son 12 ayda Türkiye'de en çok okunan, Türkçe yazılmış ya da Türkçeye çevrilmiş kitaplar. Her kitap en az iki ayrı listeden doğrulanır; liste her hafta güncellenir.</p>
</section>
<div class="wrap-narrow">{content}</div>"""
        return self.page(root="", title="Yılın Kitapları", body=body, active="kitaplar",
                         description="Son 12 ayın en popüler Türkçe ve Türkçeye çevrilmiş kitapları.",
                         canonical=self.abs_url("kitaplar.html"))

    def quotes_page(self) -> str:
        if self.quotes:
            content = '<div class="quote-list">' + "".join(
                self.quote_card(q, "", label="Bugünün sözü" if i == 0 else "Söz", big=(i == 0))
                for i, q in enumerate(self.quotes)) + "</div>"
        else:
            content = '<p class="empty">İlk söz çok yakında burada. 🔖</p>'
        body = f"""<section class="hello wrap-narrow">
  <p class="hello-emoji" aria-hidden="true">🔖</p>
  <h1>Kitaplardan Sözler</h1>
  <p class="hello-sub">Her gün bir kitaptan, içimizi ısıtan kısa bir alıntı. Sözler kitapların Türkçe baskılarından alınır ve en az iki kaynaktan doğrulanır.</p>
</section>
<div class="wrap-narrow">{content}</div>"""
        return self.page(root="", title="Kitaplardan Sözler", body=body, active="sozler",
                         description="Her gün bir kitaptan kısa bir alıntı.", canonical=self.abs_url("sozler.html"))

    # ---------------- sayfalar
    def home(self) -> str:
        greet = f"""{self.quote_ticker()}<section class="hello wrap-narrow">
  <p class="hello-greet" data-greet>Merhaba 👋</p>
  <h1>{escape(self.s['tagline'])}</h1>
  <p class="hello-sub">{escape(self.s['description'])}</p>
</section>
<div class="wrap-narrow home-extras">{self.books_teaser()}</div>"""
        if not self.posts:
            body = greet + '<p class="empty wrap-narrow">İlk hikâye çok yakında burada olacak. 🌱</p>'
        else:
            body = greet + f'<div class="wrap-narrow">{self.feed(self.posts, "")}</div>'
        return self.page(root="", title=self.s["name"], description=self.s["description"], body=body,
                         active="home", canonical=self.abs_url("index.html"))

    def category(self, c: dict) -> str:
        posts = [p for p in self.posts if p["category"] == c["slug"]]
        head = (f'<section class="hello wrap-narrow" style="--c:{c["color"]}">'
                f'<p class="hello-emoji" aria-hidden="true">{c["emoji"]}</p>'
                f'<h1>{escape(c["name"])}</h1><p class="hello-sub">{escape(c["description"])}</p></section>')
        feed = self.feed(posts, "../") if posts else '<p class="empty">Bu türde henüz yazı yok.</p>'
        return self.page(root="../", title=c["name"], description=c["description"],
                         body=head + f'<div class="wrap-narrow">{feed}</div>', active=c["slug"],
                         canonical=self.abs_url(f"tur/{c['slug']}.html"))

    def post(self, i: int) -> str:
        p, root = self.posts[i], "../"
        c = self.cat(p["category"])
        newer = self.posts[i - 1] if i > 0 else None
        older = self.posts[i + 1] if i + 1 < len(self.posts) else None
        paras = "".join(f"<p>{escape(x)}</p>" for x in p["body"])
        tags = "".join(f'<span class="tag">#{escape(t)}</span>' for t in p.get("tags", []))
        sources = "".join(f'<li><a href="{escape(s["url"])}" target="_blank" rel="noopener nofollow">'
                          f'{escape(s["name"])}</a></li>' for s in p["sources"])
        nav = '<nav class="post-nav">'
        nav += (f'<a class="newer" href="{newer["id"]}.html"><small>← Daha yeni</small>{escape(newer["title"])}</a>'
                if newer else "<span></span>")
        nav += (f'<a class="older" href="{older["id"]}.html"><small>Daha eski →</small>{escape(older["title"])}</a>'
                if older else "<span></span>")
        nav += "</nav>"
        related = [x for x in self.posts if x["category"] == p["category"] and x["id"] != p["id"]][:2]
        related_html = (f'<section class="related"><h2>Bunları da sevebilirsiniz</h2>'
                        f'<div class="related-grid">{"".join(self.card(x, root) for x in related)}</div></section>'
                        if related else "")
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
              "description": p["spot"], "datePublished": p["published"], "inLanguage": "tr",
              "publisher": {"@type": "Organization", "name": self.s["name"]},
              "isBasedOn": [s["url"] for s in p["sources"]]}
        body = f"""<article class="post wrap-narrow" style="--c:{c['color']}">
  <header class="post-head">
    {self.chip(p, root)}
    <h1>{escape(p['title'])}</h1>
    <p class="post-spot">{escape(p['spot'])}</p>
    <div class="post-meta"><time datetime="{p['published']}">{fmt_date(p['published'])}</time><span>· {reading_min(p)} dk okuma</span></div>
  </header>
  <div class="post-divider" aria-hidden="true">{escape(p.get("emoji") or "✦")}</div>
  <div class="post-body">{paras}</div>
  <aside class="lesson"><h2><span aria-hidden="true">💡</span> Bu hikâyeden aklımızda kalan</h2><p>{escape(p.get('lesson', ''))}</p></aside>
  <div class="tags">{tags}</div>
  <div class="share-row">
    <span>Bu hikâye birinin gününü güzelleştirebilir:</span>
    <button class="share-btn native" type="button" data-share="native">Paylaş</button>
    <a class="share-btn wa" data-share="wa" href="#">WhatsApp</a>
    <a class="share-btn x" data-share="x" href="#">X</a>
    <button class="share-btn copy" type="button" data-share="copy">Bağlantıyı kopyala</button>
  </div>
  <aside class="sources"><h3>Kaynaklar</h3><ul>{sources}</ul>
    <p>Bu yazı, yukarıdaki kaynaklardaki bilgilerden yararlanılarak yapay zekâ desteğiyle Türkçe olarak yeniden yazılmıştır.</p></aside>
  {nav}
</article>
<div class="wrap-narrow">{related_html}</div>"""
        return self.page(root=root, title=p["title"], description=p["spot"], body=body, active=p["category"],
                         canonical=self.abs_url(f"yazi/{p['id']}.html"),
                         extra_head=f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')

    def about(self) -> str:
        body = f"""<article class="post wrap-narrow">
<header class="post-head"><h1>Bu defter nasıl yazılıyor?</h1>
<p class="post-spot">{escape(self.s['name'])}, her gün birkaç yeni sayfa açan, kendi kendine yazılan bir hikâye defteri.</p></header>
<div class="post-body">
<p>Günde birkaç kez, bir yapay zekâ asistanı (Claude) dünyanın dört bir yanındaki güvenilir yayınlarda ilham verici, düşündüren ya da gülümseten gerçek hikâyeler arar. Seçtiği hikâyeyi kaynaklarından doğrular, ardından Türk okura uygun, sıcak bir dille kendi cümleleriyle yeniden yazar.</p>
<p>Her yazının altında, bilgilerin alındığı orijinal kaynaklar listelenir. Hikâyenin tamamını ve orijinal fotoğraflarını oradan inceleyebilirsiniz.</p>
<p>Yapay zekâ özenli olsa da hata yapabilir. Bir yanlışlık görürseniz kaynağa göz atmanızı öneririz.</p>
</div></article>"""
        return self.page(root="", title="Hakkında", description="Umut Defteri nasıl yazılıyor?", body=body)

    def rss(self) -> str:
        base = self.s.get("url", "").rstrip("/")
        items = []
        for p in self.posts[:30]:
            link = f"{base}/yazi/{p['id']}.html" if base else p["sources"][0]["url"]
            pub = local(p["published"]).strftime("%a, %d %b %Y %H:%M:%S %z")
            items.append(f"<item><title>{escape(p['title'])}</title><link>{escape(link)}</link>"
                         f"<guid isPermaLink=\"false\">{p['id']}</guid><pubDate>{pub}</pubDate>"
                         f"<description>{escape(p['spot'])}</description></item>")
        return (f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
                f"<title>{escape(self.s['name'])}</title><link>{escape(base)}</link>"
                f"<description>{escape(self.s['description'])}</description><language>tr</language>"
                f"{''.join(items)}</channel></rss>")

    def sitemap(self) -> str:
        base = self.s.get("url", "").rstrip("/")
        if not base:
            return ""
        urls = ["index.html", "kitaplar.html", "sozler.html"] +[f"tur/{c['slug']}.html" for c in self.cfg["categories"]] + \
               [f"yazi/{p['id']}.html" for p in self.posts]
        return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                + "".join(f"<url><loc>{escape(base)}/{u}</loc></url>" for u in urls) + "</urlset>")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    # utf-8-sig: dosya Not Defteri gibi BOM ekleyen bir programla düzenlenmişse de okunur.
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
    posts = json.loads(DATA_FILE.read_text(encoding="utf-8-sig")) if DATA_FILE.exists() else []
    data_dir = DATA_FILE.parent
    qf, bf = data_dir / "quotes.json", data_dir / "books.json"
    quotes = json.loads(qf.read_text(encoding="utf-8-sig")) if qf.exists() else []
    books = json.loads(bf.read_text(encoding="utf-8-sig")) if bf.exists() else {}
    site = Site(cfg, posts, quotes, books)
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC_DIR, OUT / "assets")
    write(OUT / "index.html", site.home())
    write(OUT / "hakkinda.html", site.about())
    write(OUT / "kitaplar.html", site.books_page())
    write(OUT / "sozler.html", site.quotes_page())
    for c in cfg["categories"]:
        write(OUT / "tur" / f"{c['slug']}.html", site.category(c))
    for i, p in enumerate(site.posts):
        write(OUT / "yazi" / f"{p['id']}.html", site.post(i))
    write(OUT / "rss.xml", site.rss())
    sm = site.sitemap()
    if sm:
        write(OUT / "sitemap.xml", sm)
        write(OUT / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {cfg['site']['url'].rstrip('/')}/sitemap.xml\n")
    write(OUT / ".nojekyll", "")
    print(f"Site üretildi: {len(site.posts)} yazı -> {OUT}")


if __name__ == "__main__":
    main()
