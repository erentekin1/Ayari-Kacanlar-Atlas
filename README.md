# Ayarı Kaçanlar bölüm atlası

[Ayarı Kaçanlar](https://ayarikacanlar.buzzsprout.com/1355662) podcast'inin bölümlerini kategoriye, konuğa, yarışa ve önerilen şarkıya göre gösteren tek sayfalık site. Resmî olmayan dinleyici çalışmasıdır.

## Nasıl güncellenir?

`.github/workflows/guncelle.yml` her gün podcast akışına bakar. Yeni bölüm varsa `data/` altına ekler, kaydeder ve siteyi yayınlar. `main` dalına yaptığın her push da siteyi yayınlar.

## Kurulum

1. Bu klasörü bir GitHub reposunun `main` dalına yükle.
2. **Settings > Pages > Build and deployment > Source**: **GitHub Actions** seç.
3. **Settings > Secrets and variables > Actions** altına gizli anahtarları ekle (hepsi isteğe bağlı).
4. **Actions > Güncelle ve yayınla > Run workflow** ile ilk çalıştırmayı yap.

| Secret | Ne işe yarar | Yoksa |
|---|---|---|
| `ANTHROPIC_API_KEY` | Kategori, konuk, yarış ve notu Claude belirler | Kaba tahmin yapılır, bölüm `pending` listesinde bekler |
| `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` | Yeni şarkılar eklenir | Şarkılar güncellenmez |

Varsayılan model `claude-sonnet-5-6`. Değiştirmek için aynı sayfadaki **Variables** sekmesine `CLAUDE_MODEL` ekle.

## Elle düzeltme

`data/episodes.json` içinde her satır bir bölümdür:

```
[no, başlık, tarih, süre (sn), Buzzsprout id, YouTube id, kategori, ikinci kategori, [konuklar], [yarışlar], not, ana konunun başladığı saniye]
```

Kategoriler: `konuk`, `yaris`, `ders`, `tartisma`, `portre`, `zihin`, `rekor`, `gundem`. Betik var olan bölümlerin üzerine yazmaz, düzeltmelerin kalır. `pending` listesindeki bir bölümü elle düzelttiysen numarasını `data/meta.json` içindeki `pending` listesinden sil.

`data/songs.json`: `[bölüm, liste, şarkı, sanatçı, süre (sn), Spotify id]`. Listeler: `tempo`, `yavas`, `jazz`, `klasik`, `oneri`.

`data/meta.json`: konukların grubu (`sporcu`, `uzman`, `topluluk`) ve yarış mesafeleri.

## Bilgisayarında açma

```
python3 -m http.server 8000
```

Sonra `http://localhost:8000` adresini aç. `index.html` dosyasına çift tıklamak çalışmaz, çünkü tarayıcı veri dosyalarını okumaz.
