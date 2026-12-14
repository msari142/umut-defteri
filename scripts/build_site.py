"""data/posts.json dosyasından statik blog sitesini public/ klasörüne üretir.

Kullanım:  python scripts/build_site.py
Ek paket gerektirmez (yalnızca Python standart kütüphanesi).
"""
from __future__ import annotations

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
    def __init__(self, cfg: dict, posts: list[dict]):
        self.cfg = cfg
        self.s = cfg["site"]
        self.posts = sorted(posts, key=lambda p: p["published"], reverse=True)
        self.cats = {c["slug"]: c for c in cfg["categories"]}
        self.now = datetime.now(TR_TZ)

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

    def cover(self, p: dict, root: str, big: bool = False) -> str:
        """Yalnızca gerçek bir fotoğraf varsa kapak gösterilir; yoksa hiç yer kaplamaz."""
        img = p.get("image")
        if not img:
            return ""
        src = img["src"] if big else img["thumb"]
        # Fotoğraf yüklenemezse kapak alanı tamamen kaldırılır.
        return (f'<div class="cover{" big" if big else ""}">'
                f'<img src="{escape(src)}" alt="" loading="{"eager" if big else "lazy"}" decoding="async" '
                f'referrerpolicy="no-referrer" onerror="this.parentNode.remove()"></div>')

    def credit(self, p: dict) -> str:
        img = p.get("image")
        if not img:
            return ""
        return (f'<figcaption class="credit">Temsili görsel: '
                f'<a href="{escape(img["landing"])}" target="_blank" rel="noopener nofollow">'
                f'{escape(img["title"][:80] or "Görsel")}</a> · {escape(img["creator"][:60])} · '
                f'<a href="{escape(img["license_url"])}" target="_blank" rel="noopener nofollow">'
                f'{escape(img["license"])}</a></figcaption>')

    def card(self, p: dict, root: str) -> str:
        href = f"{root}yazi/{p['id']}.html"
        return (f'<article class="post-card" data-cat="{p["category"]}">'
                f'<a class="stretch" href="{href}" aria-label="{escape(p["title"])}"></a>'
                f'{self.cover(p, root)}'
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
             canonical: str = "", extra_head: str = "", og_image: str = "") -> str:
        s = self.s
        full = f"{title} · {s['name']}" if title != s["name"] else f"{s['name']} · {s['tagline']}"
        act = ' class="active"'
        nav = f'<a href="{root}index.html"{act if active == "home" else ""}>Tümü</a>' + "".join(
            f'<a href="{root}tur/{c["slug"]}.html"{act if c["slug"] == active else ""}>'
            f'<span aria-hidden="true">{c["emoji"]}</span> {escape(c["name"])}</a>'
            for c in self.cfg["categories"])
        canon = f'<link rel="canonical" href="{escape(canonical)}">' if canonical else ""
        ogi = f'<meta property="og:image" content="{escape(og_image)}">' if og_image else ""
        return f"""<!DOCTYPE html>
<html lang="{s['language']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(full)}</title>
<meta name="description" content="{escape(description)}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:site_name" content="{escape(s['name'])}">
{ogi}
<meta name="theme-color" content="#fbf4ea" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1c1713" media="(prefers-color-scheme: dark)">
{canon}
<link rel="alternate" type="application/rss+xml" title="{escape(s['name'])}" href="{root}rss.xml">
<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Nunito+Sans:opsz,wght@6..12,400;6..12,600;6..12,700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}assets/style.css">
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
  <p class="footer-links"><a href="{root}hakkinda.html">Bu defter nasıl yazılıyor?</a> · <a href="{root}rss.xml">RSS</a></p>
</div></footer>
<script src="{root}assets/app.js" defer></script>
</body>
</html>
"""

    # ---------------- sayfalar
    def home(self) -> str:
        greet = f"""<section class="hello wrap-narrow">
  <p class="hello-greet" data-greet>Merhaba 👋</p>
  <h1>{escape(self.s['tagline'])}</h1>
  <p class="hello-sub">{escape(self.s['description'])}</p>
</section>"""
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
        if p.get("image"):
            ld["image"] = p["image"]["src"]
        body = f"""<article class="post wrap-narrow" style="--c:{c['color']}">
  <header class="post-head">
    {self.chip(p, root)}
    <h1>{escape(p['title'])}</h1>
    <p class="post-spot">{escape(p['spot'])}</p>
    <div class="post-meta"><time datetime="{p['published']}">{fmt_date(p['published'])}</time><span>· {reading_min(p)} dk okuma</span></div>
  </header>
  {f'<figure class="post-figure">{self.cover(p, root, big=True)}{self.credit(p)}</figure>' if p.get("image") else '<div class="post-divider" aria-hidden="true">' + escape(p.get("emoji") or "✦") + '</div>'}
  <div class="post-body">{paras}</div>
  <aside class="lesson"><h2><span aria-hidden="true">💡</span> Bu hikâyeden aklımızda kalan</h2><p>{escape(p.get('lesson', ''))}</p></aside>
  <div class="tags">{tags}</div>
  <div class="share-row">
    <span>Bu hikâye birinin gününü güzelleştirebilir:</span>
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
                         og_image=p["image"]["src"] if p.get("image") else "",
                         extra_head=f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')

    def about(self) -> str:
        body = f"""<article class="post wrap-narrow">
<header class="post-head"><h1>Bu defter nasıl yazılıyor?</h1>
<p class="post-spot">{escape(self.s['name'])}, her gün birkaç yeni sayfa açan, kendi kendine yazılan bir hikâye defteri.</p></header>
<div class="post-body">
<p>Günde birkaç kez, bir yapay zekâ asistanı (Claude) dünyanın dört bir yanındaki güvenilir yayınlarda ilham verici, düşündüren ya da gülümseten gerçek hikâyeler arar. Seçtiği hikâyeyi kaynaklarından doğrular, ardından Türk okura uygun, sıcak bir dille kendi cümleleriyle yeniden yazar.</p>
<p>Her yazının altında, bilgilerin alındığı orijinal kaynaklar listelenir. Hikâyenin tamamını ve orijinal fotoğraflarını oradan inceleyebilirsiniz.</p>
<p>Yazılardaki görseller temsilidir. Hikâyedeki kişileri göstermezler ve herkesin özgürce kullanabileceği lisanslara sahip arşivlerden (Wikimedia Commons ve benzerleri) alınırlar. Fotoğrafçının adı ve lisansı her görselin altında yazar.</p>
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
        urls = ["index.html"] + [f"tur/{c['slug']}.html" for c in self.cfg["categories"]] + \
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
    site = Site(cfg, posts)
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC_DIR, OUT / "assets")
    write(OUT / "index.html", site.home())
    write(OUT / "hakkinda.html", site.about())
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
