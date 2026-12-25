# ders-dokum

Ders, toplantı ya da röportaj kaydını zaman damgalı yazıya döken, sonra içinde kelime aratan küçük bir Python aracı. Kayıt bilgisayarınızda kalır. İnternet yalnız ilk çalıştırmada, modeli indirirken gerekir.

```
$ python dokum.py ders.mp3
$ python dokum.py --ara sınav ders.mp3
00:00:13  Burası sınavda çıkar, not alın.
00:00:33  Sınav tarihi de o gün belli olur.
2 yerde geçiyor
```

## Kurulum

Python 3.10 ya da üstü gerekir.

```bash
git clone <bu reponun adresi>
cd ders-dokum
pip install -r requirements.txt
```

Tanımayı açık kaynak [faster-whisper](https://github.com/SYSTRAN/faster-whisper) yapar. İlk çalıştırmada `small` modeli iner, yaklaşık 460 MB.

## Kullanım

```bash
python dokum.py ders.mp3                          # ders.txt ve ders.srt yazar
python dokum.py ders.mp3 --dil tr                 # dili kendiniz verin
python dokum.py ders.mp3 --model large-v3-turbo   # daha doğru, daha yavaş
python dokum.py --ara entropi ders.mp3            # kelime hangi anda geçiyor
```

mp3, m4a, ogg, opus, wav, mp4 ve mkv dosyalarını doğrudan okur.

| Dosya | İçinde ne var |
|---|---|
| `ders.txt` | Okumak için. Paragraf paragraf, her paragrafın başında saat |
| `ders.srt` | Cümle cümle, başlangıç ve bitiş zamanıyla. Videoya altyazı olarak da eklenir |

Arama büyük küçük harfe bakmaz, Türkçe karakter yazmasanız da bulur: `isi` yazınca `ısı` da çıkar. Kelimenin ekli hâllerini de getirir (`sınav`, `sınavda`).

## Ne kadar sürüyor

60 dakikalık bir kayıt, Intel i7-10750H işlemcili bir dizüstünde `small` modelle 27 dakikada bitti. Ekran kartı kullanılmadı, ölçüm sırasında bilgisayarda başka işler de çalışıyordu. Bu tek bir ölçüm, kayıt da kısa konuşmaların art arda eklenmesiyle hazırlandı. Sizin bilgisayarınızda ve kaydınızda süre değişir.

Döküm yazıldıkça diske işlenir. Yarıda keserseniz o ana kadarki kısım durur.

## Bilmekte fayda var

- Döküm hatasız değildir. Özel adlar, formüller ve gürültülü kayıtlar en çok yanlış çıkan yerlerdir. Not olarak kullanmadan önce önemli yerleri kayıttan dinleyin.
- Konuşan kişileri ayırmaz.
- Cümlenin saati, önünde sessizlik varsa birkaç saniye erken görünebilir.
- Dersi ya da toplantıyı kaydetmeden önce konuşanlardan izin alın.

## Testler

```bash
python -m unittest
```

MIT lisansı.
