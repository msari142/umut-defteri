"""Günün sözü ve haftanın kitapları için yardımcı betik. Claude Code, SOZ.md ve KITAP.md talimatlarını izlerken bunu kullanır.

    python scripts/extras.py soz-durum                         # bugünün sözü var mı, son sözler neler
    python scripts/extras.py soz-ekle data/soz_taslak.json     # sözü denetler ve bugünün sözü olarak ekler
    python scripts/extras.py kitap-durum                       # mevcut listeyi gösterir
    python scripts/extras.py kitap-yaz data/kitap_taslak.json  # kitap listesini denetler ve yayına alır

Yalnızca Python standart kütüphanesini kullanır.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
QUOTES_FILE = ROOT / "data" / "quotes.json"
BOOKS_FILE = ROOT / "data" / "books.json"
TR_TZ = timezone(timedelta(hours=3))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def norm(s: str) -> str:
    return " ".join(s.lower().replace("’", "'").split())


def valid_sources(items, minimum: int) -> str | None:
    if not isinstance(items, list) or not all(
            isinstance(s, dict) and s.get("ad") and str(s.get("url", "")).startswith("http") for s in items):
        return "kaynaklar listesi; her kaynakta 'ad' ve 'http' ile başlayan 'url' olmalı"
    if len({domain(s["url"]) for s in items}) < minimum:
        return f"en az {minimum} FARKLI siteden kaynak gerekli"
    return None


# ---------------------------------------------------------------- günün sözü
def soz_durum() -> int:
    quotes = load(QUOTES_FILE, [])
    today = datetime.now(TR_TZ).date().isoformat()
    print(f"BUGÜN: {today}")
    print("BUGÜNÜN SÖZÜ: " + ("VAR, yeni söz ekleme." if any(q["date"] == today for q in quotes) else "YOK"))
    print("\nSON SÖZLER (aynı sözü ya da aynı kitabı tekrar seçme):")
    for q in quotes[:60]:
        print(f"- {q['book']} / {q['author']}: {q['text'][:70]}")
    if not quotes:
        print("- (henüz söz yok)")
    return 0


def soz_ekle(path_s: str) -> int:
    path = Path(path_s)
    try:
        d = load(path, None)
    except json.JSONDecodeError as e:
        print(f"HATA: Taslak geçerli JSON değil: {e}")
        return 1
    if d is None:
        print(f"HATA: {path} bulunamadı.")
        return 1
    errors = [f"'{k}' alanı eksik ya da boş" for k in ("soz", "kitap", "yazar", "dil")
              if not isinstance(d.get(k), str) or not d[k].strip()]
    if not errors:
        if len(d["soz"]) > 300:
            errors.append("söz en fazla 300 karakter olmalı (kısa bir alıntı)")
        if d["dil"] not in ("turkce", "ceviri"):
            errors.append("dil 'turkce' ya da 'ceviri' olmalı")
        if d["dil"] == "ceviri" and not str(d.get("cevirmen", "")).strip():
            errors.append("çeviri kitaplarda 'cevirmen' alanı doldurulmalı")
        err = valid_sources(d.get("kaynaklar"), 2)
        if err:
            errors.append(err)
    if errors:
        print("HATA: Taslak düzeltilmeli:\n- " + "\n- ".join(errors))
        return 1

    quotes = load(QUOTES_FILE, [])
    today = datetime.now(TR_TZ).date().isoformat()
    if any(q["date"] == today for q in quotes):
        print("Bugünün sözü zaten var; eklenmedi.")
        path.unlink()
        return 0
    if any(norm(q["text"]) == norm(d["soz"]) for q in quotes):
        print("HATA: Bu söz daha önce paylaşılmış; başka bir söz seçin.")
        return 1
    quotes.insert(0, {
        "date": today,
        "text": d["soz"].strip().strip('"“”'),
        "book": d["kitap"].strip(),
        "author": d["yazar"].strip(),
        "translator": str(d.get("cevirmen", "")).strip(),
        "publisher": str(d.get("yayinevi", "")).strip(),
        "language": d["dil"],
        "note": str(d.get("not", "")).strip(),
        "sources": [{"name": s["ad"].strip(), "url": s["url"].strip()} for s in d["kaynaklar"]],
    })
    save(QUOTES_FILE, quotes[:400])
    path.unlink()
    print(f"EKLENDİ: {d['kitap']} / {d['yazar']}")
    return 0


# ---------------------------------------------------------------- haftanın kitapları
def kitap_durum() -> int:
    data = load(BOOKS_FILE, None)
    if not data:
        print("Henüz liste yok.")
        return 0
    print(f"SON GÜNCELLEME: {data['updated']}  DÖNEM: {data['period']}")
    for b in data["books"]:
        print(f"{b['rank']}. {b['title']} / {b['author']} ({len(b['sources'])} kaynak)")
    return 0


def kitap_yaz(path_s: str) -> int:
    path = Path(path_s)
    try:
        d = load(path, None)
    except json.JSONDecodeError as e:
        print(f"HATA: Taslak geçerli JSON değil: {e}")
        return 1
    if d is None:
        print(f"HATA: {path} bulunamadı.")
        return 1
    errors = []
    if not isinstance(d.get("donem"), str) or not d["donem"].strip():
        errors.append("'donem' alanı gerekli (ör. '14 – 20 Aralık 2026')")
    books = d.get("kitaplar")
    if not isinstance(books, list) or not (5 <= len(books) <= 10):
        errors.append("'kitaplar' 5 ile 10 arasında (hedef 10) kitap içermeli")
        books = []
    seen = set()
    for i, b in enumerate(books, 1):
        where = f"{i}. kitap"
        for k in ("ad", "yazar", "dil", "aciklama"):
            if not isinstance(b.get(k), str) or not b[k].strip():
                errors.append(f"{where}: '{k}' eksik")
        if b.get("dil") not in ("turkce", "ceviri"):
            errors.append(f"{where}: dil 'turkce' ya da 'ceviri' olmalı")
        if b.get("dil") == "ceviri" and not str(b.get("cevirmen", "")).strip():
            errors.append(f"{where}: çeviri kitapta 'cevirmen' gerekli")
        if len(str(b.get("aciklama", ""))) > 220:
            errors.append(f"{where}: açıklama en fazla 220 karakter olmalı")
        err = valid_sources(b.get("kaynaklar"), 2)
        if err:
            errors.append(f"{where}: {err}")
        key = norm(str(b.get("ad", "")))
        if key in seen:
            errors.append(f"{where}: aynı kitap iki kez var")
        seen.add(key)
    if errors:
        print("HATA: Taslak düzeltilmeli:\n- " + "\n- ".join(errors))
        return 1

    data = {
        "updated": datetime.now(TR_TZ).date().isoformat(),
        "period": d["donem"].strip(),
        "method": str(d.get("yontem", "")).strip(),
        "books": [{
            "rank": i,
            "title": b["ad"].strip(),
            "author": b["yazar"].strip(),
            "translator": str(b.get("cevirmen", "")).strip(),
            "publisher": str(b.get("yayinevi", "")).strip(),
            "language": b["dil"],
            "genre": str(b.get("tur", "")).strip(),
            "description": b["aciklama"].strip(),
            "sources": [{"name": s["ad"].strip(), "url": s["url"].strip()} for s in b["kaynaklar"]],
        } for i, b in enumerate(books, 1)],
    }
    save(BOOKS_FILE, data)
    path.unlink()
    print(f"YAZILDI: {len(data['books'])} kitap")
    return 0


def main() -> int:
    a = sys.argv[1:]
    cmds = {"soz-durum": (soz_durum, 0), "soz-ekle": (soz_ekle, 1),
            "kitap-durum": (kitap_durum, 0), "kitap-yaz": (kitap_yaz, 1)}
    if a and a[0] in cmds and len(a) - 1 == cmds[a[0]][1]:
        return cmds[a[0]][0](*a[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
