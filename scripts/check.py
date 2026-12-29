#!/usr/bin/env python3
"""Yayından önce verileri denetler. Hata bulursa durur, böylece yayındaki site değişmez."""
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATS = {"konuk", "yaris", "ders", "tartisma", "portre", "zihin", "rekor", "gundem"}
LISTS = {"tempo", "yavas", "jazz", "klasik", "oneri"}
errors = []


def load(name):
    try:
        return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
    except Exception as e:
        sys.exit(f"::error::data/{name} okunamadı: {e}")


def need(ok, msg):
    if not ok:
        errors.append(msg)


eps, songs, meta = load("episodes.json"), load("songs.json"), load("meta.json")
need(len(eps) >= 147, f"Bölüm sayısı azalmış: {len(eps)}")
for i, e in enumerate(eps):
    tag = f"Bölüm {e[0] if isinstance(e, list) and e else '?'}"
    try:
        need(len(e) == 12, f"{tag}: 12 sütun olmalı")
        need(e[0] == len(eps) - i, f"{tag}: numara sırası bozuk ya da eksik bölüm var")
        need(isinstance(e[1], str) and e[1], f"{tag}: başlık boş")
        date.fromisoformat(e[2])
        need(isinstance(e[3], int) and e[3] > 0, f"{tag}: süre hatalı")
        need(re.fullmatch(r"\d+", e[4]), f"{tag}: Buzzsprout id hatalı")
        need(re.fullmatch(r"([\w-]{11})?", e[5]), f"{tag}: YouTube id hatalı")
        need(e[6] in CATS, f"{tag}: bilinmeyen kategori {e[6]!r}")
        need(e[7] in CATS | {""}, f"{tag}: bilinmeyen ikinci kategori {e[7]!r}")
        need(all(isinstance(x, str) for x in e[8] + e[9]) and isinstance(e[10], str), f"{tag}: konuk, yarış ya da not hatalı")
        need(all(x in meta["races"] for x in e[9]), f"{tag}: yarış data/meta.json içinde yok")
        need(isinstance(e[11], int) and 0 <= e[11] < e[3], f"{tag}: ana konu saniyesi hatalı")
    except Exception as err:
        errors.append(f"{tag}: {err}")
nos = {e[0] for e in eps if isinstance(e, list) and e}
for s in songs:
    ok = len(s) == 6 and s[0] in nos and s[1] in LISTS and s[2] and s[3] and isinstance(s[4], int) and re.fullmatch(r"(\w{22})?", s[5])
    need(ok, f"Hatalı şarkı satırı: {s}")
need({"updated", "guests", "races"} <= set(meta), "data/meta.json eksik")
if errors:
    print("\n".join(f"::error::{e}" for e in errors[:20]))
    sys.exit(1)
print(f"Veriler sağlam: {len(eps)} bölüm, {len(songs)} şarkı.")
