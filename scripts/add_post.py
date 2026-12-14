"""Umut Defteri yardımcı betiği. Claude Code, YAZAR.md talimatını izlerken bunu kullanır.

    python scripts/add_post.py tur                    # bugünkü yazı türünü ve son yazıları gösterir
    python scripts/add_post.py ekle data/taslak.json  # taslağı denetler, görsel bulur, yayına ekler
    python scripts/add_post.py gorsel "old bakery"    # yalnızca ücretsiz görsel aramayı dener

Yalnızca Python standart kütüphanesini kullanır.
"""
from __future__ import annotations

import json
import random
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_FILE = ROOT / "data" / "posts.json"
USER_AGENT = "UmutDefteriBot/1.0 (+static blog; image search)"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def config() -> dict:
    return load_json(ROOT / "config.json")


def load_posts() -> list[dict]:
    return load_json(POSTS_FILE, [])


TR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")


def slugify(text: str, limit: int = 60) -> str:
    s = text.translate(TR_MAP).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:limit].rstrip("-") or "yazi"


# ---------------------------------------------------------------- görsel
LICENSE_URLS = {
    "cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "pdm": "https://creativecommons.org/publicdomain/mark/1.0/",
}


def sized_url(url: str, width: int) -> str:
    """Wikimedia görsellerinin dev orijinali yerine küçültülmüş sürümünü kullan."""
    m = re.match(r"https://upload\.wikimedia\.org/wikipedia/commons/(\w)/(\w\w)/([^/]+)$", url)
    if m:
        a, b, name = m.groups()
        return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{a}/{b}/{name}/{width}px-{name}"
    return url


def find_image(query: str) -> dict | None:
    """Openverse'te ticari kullanıma izin veren (CC0, CC BY, CC BY-SA, kamu malı) görsel ara."""
    params = urllib.parse.urlencode({
        "q": query, "license_type": "commercial", "page_size": 20,
        "aspect_ratio": "wide", "size": "large", "mature": "false",
    })
    req = urllib.request.Request(f"https://api.openverse.org/v1/images/?{params}",
                                 headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            results = json.loads(resp.read())["results"]
    except Exception as e:
        print(f"  ! Görsel araması başarısız: {type(e).__name__}: {e}")
        return None
    words = [w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2]

    def relevance(r: dict) -> int:
        text = " ".join([r.get("title") or ""] + [t.get("name", "") for t in r.get("tags") or []]).lower()
        return sum(1 for w in words if w in text)

    candidates = []
    for r in results:
        w, h = r.get("width") or 0, r.get("height") or 0
        if w < 1000 or not h or not (1.25 <= w / h <= 2.2):
            continue
        if r.get("license") not in ("cc0", "pdm", "by", "by-sa"):
            continue
        score = relevance(r)
        if score * 2 >= len(words):  # arama kelimelerinin en az yarısı başlık/etiketlerde geçsin
            candidates.append((score, r))
    if not candidates:
        return None
    r = max(candidates, key=lambda x: x[0])[1]
    lic, ver = r["license"], r.get("license_version") or ""
    return {
        # Wikimedia, orijinalinden büyük küçük resim üretmez; genişliği sınırla.
        "src": sized_url(r["url"], min(1600, r["width"] - 1)),
        "thumb": sized_url(r["url"], 800),
        "title": r.get("title") or "",
        "creator": r.get("creator") or "Bilinmiyor",
        "license": ("Kamu malı" if lic in ("cc0", "pdm") else f"CC {lic.upper()} {ver}").strip(),
        "license_url": LICENSE_URLS.get(lic, f"https://creativecommons.org/licenses/{lic}/{ver}/"),
        "landing": r.get("foreign_landing_url") or r["url"],
    }


# ---------------------------------------------------------------- komutlar
def cmd_tur() -> int:
    """Son yazılarda en az kullanılan türü seçer ve tekrar etmemek için son yazıları listeler."""
    cfg, posts = config(), load_posts()
    recent = Counter(p["category"] for p in posts[:10])
    least = min(recent.get(c["slug"], 0) for c in cfg["categories"])
    cat = random.choice([c for c in cfg["categories"] if recent.get(c["slug"], 0) == least])
    print(f"BUGÜNKÜ TÜR: {cat['slug']} ({cat['name']})")
    print(f"TÜRÜN TARİFİ: {cat['description']}")
    print("\nSON YAZILAR (bu hikâyeleri tekrar yazma):")
    for p in posts[:40]:
        print(f"- {p['title']} | {', '.join(s['url'] for s in p['sources'])}")
    if not posts:
        print("- (henüz yazı yok)")
    return 0


REQUIRED = {"baslik": str, "spot": str, "paragraflar": list, "ders": str, "kategori": str,
            "etiketler": list, "emoji": str, "gorsel_arama": str, "kaynaklar": list}


def cmd_ekle(draft_path: str) -> int:
    cfg, posts = config(), load_posts()
    path = Path(draft_path)
    try:
        d = load_json(path)
    except json.JSONDecodeError as e:
        print(f"HATA: Taslak geçerli JSON değil: {e}")
        return 1
    if d is None:
        print(f"HATA: {path} bulunamadı.")
        return 1

    errors = [f"'{k}' alanı eksik ya da türü yanlış" for k, t in REQUIRED.items()
              if not isinstance(d.get(k), t)]
    if not errors:
        valid = {c["slug"] for c in cfg["categories"]}
        if d["kategori"] not in valid:
            errors.append(f"kategori şunlardan biri olmalı: {', '.join(sorted(valid))}")
        if not (4 <= len(d["paragraflar"]) <= 10):
            errors.append("paragraflar 4-10 arası olmalı")
        if not d["kaynaklar"] or not all(isinstance(s, dict) and str(s.get("url", "")).startswith("http")
                                         and s.get("ad") for s in d["kaynaklar"]):
            errors.append("en az bir kaynak gerekli; her kaynakta 'ad' ve 'http' ile başlayan 'url' olmalı")
        if len(d["baslik"]) > 100:
            errors.append("başlık 100 karakteri geçmemeli")
    if errors:
        print("HATA: Taslak düzeltilmeli:\n- " + "\n- ".join(errors))
        return 1

    known = {s["url"].rstrip("/") for p in posts for s in p["sources"]}
    if any(s["url"].rstrip("/") in known for s in d["kaynaklar"]):
        print("HATA: Bu kaynak daha önce kullanılmış; başka bir hikâye seçin.")
        return 1

    image = find_image(d["gorsel_arama"])
    print(f"Görsel: {image['landing'] if image else 'bulunamadı, renkli çizim kullanılacak'}")

    now = datetime.now(timezone.utc)
    post = {
        "id": f"{now:%Y%m%d-%H%M}-{slugify(d['baslik'])}",
        "title": d["baslik"].strip(),
        "spot": d["spot"].strip(),
        "body": [p.strip() for p in d["paragraflar"] if p.strip()],
        "lesson": d["ders"].strip(),
        "category": d["kategori"],
        "tags": [t.strip().lower() for t in d["etiketler"] if t.strip()][:5],
        "emoji": d["emoji"].strip()[:4] or "✨",
        "image": image,
        "sources": [{"name": s["ad"].strip(), "url": s["url"].strip()} for s in d["kaynaklar"]],
        "published": now.isoformat(),
    }
    posts.insert(0, post)
    POSTS_FILE.write_text(json.dumps(posts[: cfg.get("keep_last_posts", 500)], ensure_ascii=False, indent=1),
                          encoding="utf-8")
    path.unlink()
    print(f"EKLENDİ: {post['title']}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["tur"]:
        return cmd_tur()
    if args[:1] == ["ekle"] and len(args) == 2:
        return cmd_ekle(args[1])
    if args[:1] == ["gorsel"] and len(args) == 2:
        print(json.dumps(find_image(args[1]), ensure_ascii=False, indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
