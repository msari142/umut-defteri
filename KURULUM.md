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
- **Görseller:** Site fotoğrafsız, sade bir okuma düzeni kullanır; her yazıyı küçük bir emoji temsil eder.

Zamanlanmış görevler yalnızca **bilgisayar açıkken ve Claude uygulaması çalışırken** yapılır. Uygulama kapalıyken zamanı gelen bir yazı, uygulama açılınca yazılır.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `YAZAR.md` | Claude'un her yazıda izlediği talimat (üslup, araştırma kuralları) |
| `config.json` | Site adı, sloganı, yazı türleri, renkleri ve Türkiye hikâyelerinin oranı (`turkiye_orani`, şu an 0.8 = %80) |
| `data/posts.json` | Yayımlanmış tüm yazılar |
| `scripts/add_post.py` | Taslağı denetler ve yazıyı ekler |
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
python scripts/add_post.py tur                          # bugünkü yazı türünü gösterir
python scripts/build_site.py                            # siteyi public/ klasörüne üretir
```
