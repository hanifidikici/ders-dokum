"""Ders, toplantı ya da röportaj kaydını zaman damgalı yazıya döker. İlk model indirmesinden sonra internet gerekmez.

  python dokum.py ders.mp3                       ders.txt ve ders.srt yazar
  python dokum.py ders.mp3 --model large-v3-turbo    daha doğru, daha yavaş
  python dokum.py --ara "entropi" ders.mp3       sözcük hangi dakikada geçiyor (dökümden bakar)

Ses, video (mp4, mkv) ve telefon kayıtları (m4a, ogg, opus) doğrudan okunur.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time

PARAGRAF_ARA = 1.6   # saniye: bundan uzun duraklama yeni paragraf
PARAGRAF_UZUN = 45   # saniye: cümle bitince en geç bu sürede böl
KDUZ = str.maketrans("çğıöşüâîûÇĞİIÖŞÜ", "cgiosuaiucgiiosu")


def saat(sn: float) -> str:
    sn = int(sn)
    return f"{sn // 3600:02d}:{sn // 60 % 60:02d}:{sn % 60:02d}"


def srt_saat(sn: float) -> str:
    ms = round(sn * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


class Paragraf:
    """Parçaları duraklama ve cümle sonuna göre paragraflara toplar; bitenleri hemen verir."""

    def __init__(self):
        self.bas = self.son = 0.0
        self.metin: list[str] = []

    def ekle(self, bas: float, son: float, metin: str) -> str | None:
        cikan = None
        if self.metin and (bas - self.son > PARAGRAF_ARA or (bas - self.bas > PARAGRAF_UZUN and self.metin[-1][-1:] in ".?!…")):
            cikan = self.bitir()
        if not self.metin:
            self.bas = bas
        self.metin.append(metin)
        self.son = son
        return cikan

    def bitir(self) -> str | None:
        if not self.metin:
            return None
        s = f"[{saat(self.bas)}] {' '.join(self.metin)}"
        self.metin = []
        return s


def dok(parcalar, sure: float, kok: str, ilerleme=None) -> int:
    """parcalar: (baş, son, metin) akışı. Yazdıkça diske işler: yarıda kesilse de o ana kadarki döküm durur."""
    n, p = 0, Paragraf()
    with open(kok + ".txt", "w", encoding="utf-8") as t, open(kok + ".srt", "w", encoding="utf-8") as s:
        for bas, son, metin in parcalar:
            metin = re.sub(r"\s+", " ", metin).strip()
            if not metin:
                continue
            n += 1
            s.write(f"{n}\n{srt_saat(bas)} --> {srt_saat(son)}\n{metin}\n\n")
            s.flush()
            hazir = p.ekle(bas, son, metin)
            if hazir:
                t.write(hazir + "\n\n")
                t.flush()
            if ilerleme:
                ilerleme(son, sure)
        kalan = p.bitir()
        if kalan:
            t.write(kalan + "\n")
    return n


def parcala(metin: str) -> list[tuple[str, str]]:
    """Döküm dosyasını (zaman, metin) parçalarına ayırır: .srt ise cümle cümle, .txt ise paragraf paragraf."""
    if "-->" in metin:
        return [(z, " ".join(g.split())) for z, g in re.findall(r"^(\d\d:\d\d:\d\d),\d+ --> .*\n((?:.+\n?)+)", metin, re.M)]
    return re.findall(r"^\[(\d\d:\d\d:\d\d)\] (.*)$", metin, re.M)


def ara(metin: str, sozcuk: str, cevre: int = 45) -> list[tuple[str, str]]:
    """Büyük küçük harf ve Türkçe karakter farkına bakmaz: 'isi' yazınca 'ısı' da bulunur.
    Yalnız sözcük başında arar: 'ısı' yazınca 'değişimi' gelmez, 'ısıdan' gelir."""
    out, duz = [], sozcuk.translate(KDUZ).lower()
    for zaman, govde in parcala(metin):
        i, kucuk = -1, govde.translate(KDUZ).lower()
        while (i := kucuk.find(duz, i + 1)) >= 0:
            if i and kucuk[i - 1].isalnum():
                continue
            a, z = max(0, i - cevre), i + len(duz) + cevre
            out.append((zaman, ("…" if a else "") + govde[a:z].strip() + ("…" if z < len(govde) else "")))
    return out


def tani(yol: str, model: str, dil: str | None):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("Önce kurun: pip install -r requirements.txt") from None
    print(f"model hazırlanıyor: {model} (ilk seferde indirilir)", file=sys.stderr)
    m = WhisperModel(model, device="auto", compute_type="int8")
    akis, bilgi = m.transcribe(yol, language=dil, vad_filter=True, condition_on_previous_text=False)
    print(f"{saat(bilgi.duration)} kayıt, dil: {bilgi.language}", file=sys.stderr)
    return ((s.start, s.end, s.text) for s in akis), bilgi.duration


def main(argv: list[str] | None = None) -> int:
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Ses kaydını zaman damgalı yazıya döker.")
    ap.add_argument("dosya", help="ses ya da video dosyası")
    ap.add_argument("--model", default="small", help="tiny, base, small (varsayılan), medium, large-v3-turbo")
    ap.add_argument("--dil", help="tr, en ... (varsayılan: otomatik)")
    ap.add_argument("--ara", metavar="SÖZCÜK", help="dökümde ara, zamanıyla göster")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.dosya):
        print(f"bulunamadı: {a.dosya}", file=sys.stderr)
        return 1
    kok = os.path.splitext(a.dosya)[0]
    if a.ara:
        dokum = next((y for y in (kok + ".srt", kok + ".txt") if os.path.isfile(y)), None)
        if not dokum:
            print(f"önce dökümü çıkarın: python dokum.py {a.dosya}", file=sys.stderr)
            return 1
        with open(dokum, encoding="utf-8") as f:
            b = ara(f.read(), a.ara)
        for z, s in b:
            print(f"{z}  {s}")
        print(f"{len(b)} yerde geçiyor", file=sys.stderr)
        return 0 if b else 1
    t0 = time.perf_counter()
    parcalar, sure = tani(a.dosya, a.model, a.dil)

    def ilerleme(son, sure):
        g = time.perf_counter() - t0
        print(f"\r%{min(100, 100 * son / sure):.0f}  {saat(son)}  geçen {saat(g)}", end="", file=sys.stderr, flush=True)

    n = dok(parcalar, sure, kok, ilerleme if sys.stderr.isatty() else None)
    print(f"\n{n} satır, {saat(time.perf_counter() - t0)} sürdü -> {kok}.txt, {kok}.srt", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
