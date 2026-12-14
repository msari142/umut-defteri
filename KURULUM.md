# Umut Defteri: Nasıl Çalışır?

İnternette ilham verici, düşündüren ve bazen güldüren gerçek hikâyeleri kendisi araştırıp Türkçe olarak yeniden yazan bir blog. Claude Pro üyeliğiyle çalışır; ek API ücreti yoktur.

## Düzen

```
Claude uygulaması (zamanlanmış görev, günde 5 kez)
   └─ YAZAR.md talimatını izler: araştırır → yazar → data/posts.json'a ekler → GitHub'a gönderir
GitHub Actions
   └─ her gönderimde siteyi üretir ve GitHub Pages'te yayınlar (ücretsiz)
```

- **Yazar:** Bilgisayarınızdaki Claude uygulamasında, Claude Code'un zamanlanmış görevi. Her çalışma Pro kullanım limitinizden harcar.
- **Yayın:** GitHub Pages, ücretsiz.
- **Görseller:** Openverse arşivinden (Wikimedia Commons ve benzerleri) serbest lisanslı temsili görseller. Fotoğrafçı ve lisans her görselin altında yazar. Yabancı sitelerin telifli fotoğrafları kullanılmaz.

Zamanlanmış görevler yalnızca **bilgisayar açıkken ve Claude uygulaması çalışırken** yapılır. Uygulama kapalıyken zamanı gelen bir yazı, uygulama açılınca yazılır.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `YAZAR.md` | Claude'un her yazıda izlediği talimat (üslup, araştırma kuralları) |
| `config.json` | Site adı, sloganı, yazı türleri ve renkleri |
| `data/posts.json` | Yayımlanmış tüm yazılar |
| `scripts/add_post.py` | Taslağı denetler, görsel bulur, yazıyı ekler |
| `scripts/build_site.py` | Siteyi `public/` klasörüne üretir |
| `static/` | Tasarım (CSS), etkileşimler (JS), simge |
| `.github/workflows/hikaye.yml` | GitHub'daki yayın işi |

## Sık yapılacaklar

- **Yazı saatlerini veya sayısını değiştirmek:** Claude uygulamasında zamanlanmış görevler listesinden "Umut Defteri" görevini düzenleyin ya da bana söyleyin.
- **Hemen bir yazı daha:** Görev listesinde "Run now".
- **Bir yazıyı kaldırmak:** Bana söyleyin; `data/posts.json` dosyasından silip gönderirim.
- **Üslubu değiştirmek:** `YAZAR.md` dosyasını düzenleyin ya da bana tarif edin.

## Kendi bilgisayarınızda deneme

```
python scripts/add_post.py gorsel "old bakery bread"   # ücretsiz görsel aramayı dener
python scripts/build_site.py                            # siteyi public/ klasörüne üretir
```
