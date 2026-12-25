"""python -m unittest  (repo kökünden; model gerekmez)"""
import os
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import dokum as d  # noqa: E402

PARCA = [(0.0, 3.2, " Bugün entropiden  başlıyoruz."), (3.4, 6.0, "Isı sıcaktan soğuğa akar."), (9.0, 12.5, "Peki neden?"), (12.6, 12.7, "  "), (3725.25, 3727.0, "ENTROPİ artar.")]


class Dokum(unittest.TestCase):
    def test_saatler(self):
        self.assertEqual(d.saat(3725.9), "01:02:05")
        self.assertEqual(d.srt_saat(3725.25), "01:02:05,250")
        self.assertEqual(d.srt_saat(59.9996), "00:01:00,000")

    def test_paragraf_ve_srt(self):
        with tempfile.TemporaryDirectory() as t:
            kok = os.path.join(t, "ders")
            self.assertEqual(d.dok(iter(PARCA), 3727, kok), 4)
            with open(kok + ".txt", encoding="utf-8") as f:
                self.assertEqual(f.read(), "[00:00:00] Bugün entropiden başlıyoruz. Isı sıcaktan soğuğa akar.\n\n[00:00:09] Peki neden?\n\n[01:02:05] ENTROPİ artar.\n")
            with open(kok + ".srt", encoding="utf-8") as f:
                self.assertIn("4\n01:02:05,250 --> 01:02:07,000\nENTROPİ artar.", f.read())

    def test_uzun_konusma_cumle_sonunda_bolunur(self):
        p = d.Paragraf()
        cikan = [p.ekle(i * 5, i * 5 + 4.9, f"cümle {i}" + ("." if i % 2 else "")) for i in range(40)]
        cikan = [x for x in cikan if x]
        self.assertGreaterEqual(len(cikan), 2)
        self.assertTrue(all(x.endswith(".") for x in cikan))

    def test_yarida_kesilirse_dokum_kalir(self):
        def bozuk():
            yield from PARCA[:3]
            raise RuntimeError("elektrik gitti")
        with tempfile.TemporaryDirectory() as t:
            kok = os.path.join(t, "ders")
            with self.assertRaises(RuntimeError):
                d.dok(bozuk(), 10, kok)
            with open(kok + ".txt", encoding="utf-8") as f:
                self.assertIn("Bugün entropiden", f.read())

    def test_arama(self):
        m = "[00:00:00] Bugün entropiden başlıyoruz. Isı akar.\n\n[01:02:05] ENTROPİ artar, entropi azalmaz.\n"
        self.assertEqual([z for z, _ in d.ara(m, "entropi")], ["00:00:00", "01:02:05", "01:02:05"])
        self.assertEqual(len(d.ara(m, "isi")), 1)
        self.assertEqual(d.ara(m, "basınç"), [])
        self.assertEqual([g for _, g in d.ara("[00:00:01] Entropi değişimi. Isıdan söz ettik.", "ısı")], ["Entropi değişimi. Isıdan söz ettik."])

    def test_arama_srt_cumlenin_zamanini_verir(self):
        with tempfile.TemporaryDirectory() as t:
            kok = os.path.join(t, "ders")
            d.dok(iter(PARCA), 3727, kok)
            with open(kok + ".srt", encoding="utf-8") as f:
                m = f.read()
        self.assertEqual(d.ara(m, "ısı"), [("00:00:03", "Isı sıcaktan soğuğa akar.")])
        self.assertEqual([z for z, _ in d.ara(m, "entropi")], ["00:00:00", "01:02:05"])

    def test_dokum_yoksa_uyarir(self):
        with tempfile.TemporaryDirectory() as t:
            y = os.path.join(t, "a.mp3")
            open(y, "wb").close()
            r = subprocess.run([sys.executable, os.path.join(KOK, "dokum.py"), "--ara", "ısı", y], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 1)
            self.assertIn("önce dökümü çıkarın", r.stderr)

    def test_komut_arama(self):
        with tempfile.TemporaryDirectory() as t:
            y = os.path.join(t, "a.txt")
            with open(y, "w", encoding="utf-8") as f:
                f.write("[00:10:00] Isı kapasitesi\n")
            r = subprocess.run([sys.executable, os.path.join(KOK, "dokum.py"), "--ara", "ısı", y], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual((r.returncode, r.stdout.strip()), (0, "00:10:00  Isı kapasitesi"))


if __name__ == "__main__":
    unittest.main()
