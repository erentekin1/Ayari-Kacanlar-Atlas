#!/usr/bin/env python3
"""Podcast akışını okur, yeni bölümleri ve şarkıları data/ altına ekler.

Yalnızca Python standart kütüphanesini kullanır. Yeni bölümün kategorisi
aşağıdaki RULES listesine göre atanır. Ortam değişkenleri (isteğe bağlı):
  SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET  yeni şarkılar
"""
import base64
import datetime as dt
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from zoneinfo import ZoneInfo

FEED = os.environ.get("FEED_URL") or "https://rss.buzzsprout.com/1355662.rss"
YT_FEED = os.environ.get("YT_FEED_URL") or (
    "https://www.youtube.com/feeds/videos.xml?playlist_id=PLmeXj1kzDX2VWFYoayBLA4TPlw0bzicsT")
DATA = Path(os.environ.get("DATA_DIR") or Path(__file__).resolve().parent.parent / "data")
TZ = ZoneInfo("Europe/Istanbul")

PLAYLISTS = {
    "tempo": "4zUcfqAORtPnVyYnOXnbj9",
    "yavas": "1x771IlESCCFykHSGpKmVI",
    "jazz": "7JEriWXfgEeeyQUFcYBhIa",
    "klasik": "5IDJx4fyw59aw4pSPVgnhQ",
}
# Kategori kuralları: başlıkta geçen kelime 3, açıklamada geçen 1 puan. En yüksek puan kazanır.
RULES = {
    "yaris": r"yarışı\b|yarışlar\b|yarışın|maratonu\b|marathons?\b|ultra\b|backyard|spartathlon|triatlonlar|klasikler|parkrun|edisyon|parkur",
    "ders": r"antrenman|zone ?2|vo2|laktat|eşi[kğ]|pacing|tempo|nabız|heart rate|hrv|beslenme|overtraining|fizyoloji|biyoloji|bilimsel|teknoloji|cihaz|ayakkabılar|yorgunluk|yorulma",
    "tartisma": r"etik|etiği|doping|protesto|boykot|ekonomi|sektör|tüketim|çevre|kültürü|tartışma|cinsiyet|güvenli|kaza|hile|karşılaştır|goat|g\.o\.a\.t",
    "portre": r"hikaye|hikâye|efsane|halkı|dönem|serisi|kültür|hayatı|karakter|aile|dönenler|moruk|isim",
    "zihin": r"motivasyon|hedefler|hırs|sürekli|sürdür|zihin|zihinsel|mental|felsefe|psikoloji|rahatsız|zorlamak|kötü gün|dnf|farkındalık|denge",
    "rekor": r"rekor|fkt|en hızlı|everesting|streaking|sınırlar|sub ?\d|iki saat|deneme|büyük mesafe",
    "gundem": r"olimpiyat|haberler|dinleyici|biterken|canlı yayın|soru|gelişmeler|tanışma|pandemi|kulağımıza",
}
TITLES = r"(?:(?:Prof|Doç|Dr|Uzm|Op)\.?\s*|Psikiyatr\s+|Spor Psikoloğu\s+|Triatlon Hakemi\s+|Antrenör\s+)*"
NAME = r"((?:[A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]+)(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]+){1,3})"
HOSTS = {"Mert Derman"}

# Sütunlar, episodes.json
NO, TITLE, DATE, SECS, BUZZ, YT, CAT, CAT2, GUESTS, RACES, NOTE, MAIN = range(12)


def warn(msg):
    print(f"::warning::{msg}")


def get(url, headers=None, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "ayari-kacanlar-atlas", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def child(node, name, ns=""):
    """İlk alt öğe: yerel ad ve isteğe bağlı ad alanı parçasıyla."""
    for c in node:
        space, _, local = c.tag.rpartition("}")
        if local == name and (ns in space.lower() if ns else not space):
            return c
    return None


def text(node, name, ns=""):
    c = child(node, name, ns)
    return (c.text or "").strip() if c is not None else ""


def seconds(s):
    total = 0
    for part in s.split(":"):
        total = total * 60 + int(float(part))
    return total


def main_start(item, length):
    """Şarkı kısmından sonraki işaret, yani ana konunun başladığı saniye. Yoksa 0."""
    c = child(item, "chapters", "podcast")
    if c is None or not c.get("url"):
        return 0
    try:
        ch = json.loads(get(c.get("url")))["chapters"]
        song = next((i for i, x in enumerate(ch) if re.search(r"şarkı|müzik|playlist", x["title"], re.I)), None)
        if song is not None:
            hit = ch[song + 1] if song + 1 < len(ch) else None
        else:
            hit = next((x for x in ch if re.search("konu", x["title"], re.I)), None)
        start = int(hit["startTime"]) if hit else 0
        return start if 0 < start < length else 0
    except Exception as e:
        warn(f"Bölüm işaretleri okunamadı: {e}")
        return 0


def read_feed():
    out = []
    for item in ET.fromstring(get(FEED)).iter("item"):
        raw = text(item, "title")
        m = re.match(r"Bölüm\s+(\d+)\s*[-–]?\s*(.*)", raw, re.S)
        no = text(item, "episode", "itunes") or (m[1] if m else "")
        buzz = re.sub(r"\D", "", text(item, "guid"))
        if not no.isdigit() or not buzz:
            warn(f"Bölüm numarası okunamadı, atlandı: {raw[:80]}")
            continue
        desc = text(item, "encoded") or text(item, "description")
        desc = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", desc))).strip()
        out.append({
            "no": int(no), "title": re.sub(r"\s+", " ", m[2] if m else raw).strip(), "desc": desc, "buzz": buzz,
            "date": parsedate_to_datetime(text(item, "pubDate")).astimezone(TZ).date().isoformat(),
            "secs": seconds(text(item, "duration", "itunes") or "0"), "item": item,
        })
    return out


def youtube_ids():
    try:
        ids = {}
        for e in ET.fromstring(get(YT_FEED)).iter("{http://www.w3.org/2005/Atom}entry"):
            vid = text(e, "videoId", "youtube")
            m = re.search(r"Bölüm\s+(\d+)", text(e, "title", "atom"))
            if m and re.fullmatch(r"[\w-]{11}", vid):
                ids[int(m[1])] = vid
        return ids
    except Exception as e:
        warn(f"YouTube akışı okunamadı: {e}")
        return {}


def classify(ep, meta):
    """Kategori, ikinci kategori, konuklar ve yarışlar. Kaba bir tahmindir, elle düzeltilebilir."""
    title, desc = ep["title"], ep["desc"]
    both = title + " . " + desc
    guests = []
    for pat, src in ((TITLES + NAME + r"\s+ile\b", title), (r"Konuk:?\s+" + TITLES + NAME, title),
                     (TITLES + NAME + r"(?:['’]\w+)?\s+ile\s+(?:\S+\s+){0,6}?(?:sohbet|konuş|söyleş)", desc),
                     (r"[Kk]onuğumuz\s+" + TITLES + NAME, desc)):
        for m in re.finditer(pat, src):
            if m[1] not in guests and m[1] not in HOSTS and m[1] not in meta["races"]:
                guests.append(m[1])
        if guests:
            break
    guest = guests or re.search(r"\bkonu(?:ğumuz|ğumla|ğum|k aldık|k ettik|kla)\b", both, re.I)
    races = [r for r in meta["races"] if re.search(re.escape(r.split(" ")[0] if r != "4 Deserts" else r), title, re.I)]
    score = {k: 3 * len(re.findall(p, title, re.I)) + len(re.findall(p, desc, re.I)) for k, p in RULES.items()}
    if races:
        score["yaris"] += 4
    best = max(score, key=score.get)
    strong = {k: 3 * len(re.findall(p, title, re.I)) for k, p in RULES.items()}
    if guest:
        second = best if strong[best] or (races and best == "yaris") else ""
        return "konuk", second, guests, races
    return (best if score[best] else "gundem"), "", [], races


def new_songs(eps, songs):
    cid, sec = os.environ.get("SPOTIFY_CLIENT_ID"), os.environ.get("SPOTIFY_CLIENT_SECRET")
    if not (cid and sec):
        return []
    known = {(s[1], s[5]) for s in songs}
    days = [(dt.date.fromisoformat(e[DATE]), e[NO]) for e in eps]
    today = dt.datetime.now(TZ).date()
    found = []
    try:
        auth = base64.b64encode(f"{cid}:{sec}".encode()).decode()
        tok = json.loads(get("https://accounts.spotify.com/api/token", {
            "Authorization": "Basic " + auth, "Content-Type": "application/x-www-form-urlencoded",
        }, b"grant_type=client_credentials"))["access_token"]
        for name, pid in PLAYLISTS.items():
            url = f"https://api.spotify.com/v1/playlists/{pid}/items?limit=50"
            while url:
                page = json.loads(get(url, {"Authorization": "Bearer " + tok}))
                for it in page["items"]:
                    t = it.get("item") or it.get("track")
                    if not t or not t.get("id") or (name, t["id"]) in known:
                        continue
                    day = dt.datetime.fromisoformat(it["added_at"].replace("Z", "+00:00")).astimezone(TZ).date()
                    gap, no = min((abs((d - day).days), n) for d, n in days)
                    # Şarkı bölümden önce eklenmiş olabilir: yeni bölüm için on gün bekle
                    if gap > 7 and (today - day).days < 10:
                        continue
                    title = re.sub(r"\s*- (?:\d{4} )?Remaster(?:ed)?(?: Version| \d{4})?$", "", t["name"])
                    known.add((name, t["id"]))
                    found.append([no, name, title, ", ".join(a["name"] for a in t["artists"]),
                                  t["duration_ms"] // 1000, t["id"]])
                url = page.get("next")
    except Exception as e:
        warn(f"Spotify okunamadı, şarkılar atlandı: {e}")
        return []
    return found


def write_rows(name, rows):
    body = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)
    (DATA / name).write_text("[\n" + body + "\n]\n", encoding="utf-8")


def main():
    eps = json.loads((DATA / "episodes.json").read_text(encoding="utf-8"))
    songs = json.loads((DATA / "songs.json").read_text(encoding="utf-8"))
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    before = json.dumps([eps, songs, meta], ensure_ascii=False)
    feed = read_feed()
    if not feed:
        sys.exit("Akışta hiç bölüm bulunamadı, veriler değiştirilmedi.")
    have = {e[NO] for e in eps}
    log, fresh = [], []

    for ep in sorted((e for e in feed if e["no"] not in have), key=lambda e: e["no"]):
        row = [ep["no"], ep["title"], ep["date"], ep["secs"], ep["buzz"], "", "gundem", "", [], [], "",
               main_start(ep["item"], ep["secs"])]
        row[CAT], row[CAT2], row[GUESTS], row[RACES] = classify(ep, meta)
        eps.append(row)
        log.append(f"Yeni bölüm {ep['no']}: {ep['title']} ({row[CAT]})")
        fresh.append(f"- **{ep['no']}. {ep['title']}**: kategori `{row[CAT]}`"
                     + (f", ikinci `{row[CAT2]}`" if row[CAT2] else "")
                     + f", konuk: {', '.join(row[GUESTS]) or 'yok'}, yarış: {', '.join(row[RACES]) or 'yok'}")

    if any(not e[YT] for e in eps):
        ids = youtube_ids()
        for e in eps:
            if not e[YT] and e[NO] in ids:
                e[YT] = ids[e[NO]]
                log.append(f"Bölüm {e[NO]} YouTube linki eklendi")

    eps.sort(key=lambda e: -e[NO])
    added = new_songs(eps, songs)
    if added:
        songs = sorted(songs + added, key=lambda s: -s[0])
        log.append(f"{len(added)} yeni şarkı")

    if json.dumps([eps, songs, meta], ensure_ascii=False) == before:
        print("Yeni bir şey yok.")
        return
    meta["updated"] = dt.datetime.now(TZ).date().isoformat()
    write_rows("episodes.json", eps)
    write_rows("songs.json", songs)
    (DATA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\n".join(log))
    if fresh and os.environ.get("REPORT"):
        Path(os.environ["REPORT"]).write_text(
            "Yeni bölüm eklendi. Kategori otomatik tahmin edildi, yanlışsa `data/episodes.json` içinde düzelt.\n\n"
            + "\n".join(fresh) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
