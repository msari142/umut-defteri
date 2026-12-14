"""Umut Defteri yardımcı betiği. Claude Code, YAZAR.md talimatını izlerken bunu kullanır.

    python scripts/add_post.py tur                    # bugünkü yazı türünü ve son yazıları gösterir
    python scripts/add_post.py ekle data/taslak.json  # taslağı denetler ve yayına ekler

Yalnızca Python standart kütüphanesini kullanır.
"""
from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_FILE = ROOT / "data" / "posts.json"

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


# ---------------------------------------------------------------- komutlar
REGIONS = ("turkiye", "dunya")


def pick_region(cfg: dict, posts: list[dict]) -> str:
    """Türkiye ve dünya hikâyelerini düzenli sırayla dağıt (varsayılan %80 Türkiye: 4 Türkiye, 1 dünya).

    Oran 0.5 ile 1 arasında olmalı. k = her dünya hikâyesine düşen Türkiye hikâyesi sayısı.
    """
    ratio = cfg.get("turkiye_orani", 0.8)
    if ratio >= 1:
        return "turkiye"
    k = max(1, round(ratio / (1 - ratio)))
    recent = [p.get("region", "dunya") for p in posts[:k]]
    return "turkiye" if "dunya" in recent or len(recent) < k else "dunya"


def cmd_tur() -> int:
    """Son yazılarda en az kullanılan türü seçer ve tekrar etmemek için son yazıları listeler."""
    cfg, posts = config(), load_posts()
    recent = Counter(p["category"] for p in posts[:10])
    least = min(recent.get(c["slug"], 0) for c in cfg["categories"])
    cat = random.choice([c for c in cfg["categories"] if recent.get(c["slug"], 0) == least])
    region = pick_region(cfg, posts)
    print(f"BUGÜNKÜ TÜR: {cat['slug']} ({cat['name']})")
    print(f"TÜRÜN TARİFİ: {cat['description']}")
    print(f"BÖLGE: {region} ({'Türkiye’den bir hikâye, Türkçe kaynaklardan' if region == 'turkiye' else 'Dünyadan bir hikâye, yabancı kaynaklardan'})")
    print("\nSON YAZILAR (bu hikâyeleri tekrar yazma):")
    for p in posts[:40]:
        print(f"- {p['title']} | {', '.join(s['url'] for s in p['sources'])}")
    if not posts:
        print("- (henüz yazı yok)")
    return 0


REQUIRED = {"baslik": str, "spot": str, "paragraflar": list, "ders": str, "kategori": str,
            "etiketler": list, "emoji": str, "bolge": str, "kaynaklar": list}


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
        if d["bolge"] not in REGIONS:
            errors.append("bolge 'turkiye' ya da 'dunya' olmalı")
        if d["bolge"] == "turkiye" and len(d["kaynaklar"]) < 2:
            errors.append("Türkiye hikâyelerinde en az 2 ayrı kaynak gerekli")
        if len(d["baslik"]) > 100:
            errors.append("başlık 100 karakteri geçmemeli")
    if errors:
        print("HATA: Taslak düzeltilmeli:\n- " + "\n- ".join(errors))
        return 1

    known = {s["url"].rstrip("/") for p in posts for s in p["sources"]}
    if any(s["url"].rstrip("/") in known for s in d["kaynaklar"]):
        print("HATA: Bu kaynak daha önce kullanılmış; başka bir hikâye seçin.")
        return 1

    now = datetime.now(timezone.utc)
    post = {
        "id": f"{now:%Y%m%d-%H%M}-{slugify(d['baslik'])}",
        "title": d["baslik"].strip(),
        "spot": d["spot"].strip(),
        "body": [p.strip() for p in d["paragraflar"] if p.strip()],
        "lesson": d["ders"].strip(),
        "category": d["kategori"],
        "region": d["bolge"],
        "tags": [t.strip().lower() for t in d["etiketler"] if t.strip()][:5],
        "emoji": d["emoji"].strip()[:4] or "✨",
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
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
