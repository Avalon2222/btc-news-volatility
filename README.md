# ₿ Bitcoin vs Berita Dunia

[![tests](https://github.com/Avalon2222/btc-news-volatility/actions/workflows/tests.yml/badge.svg)](https://github.com/Avalon2222/btc-news-volatility/actions/workflows/tests.yml) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://btc-news-volatility.streamlit.app)

> Chart interaktif harga Bitcoin yang **otomatis menandai hari-hari bergejolak**, lalu memasangkannya dengan
> berita besar dunia: pernyataan Trump, keputusan The Fed, perang, regulasi, sampai bursa kripto yang bangkrut.
> Arahkan kursor ke titik untuk lihat penyebabnya, klik untuk detail dan sumber.
> Dibangun dengan Python, pandas, Plotly, dan Streamlit.

## 🇬🇧 In English

**Did the news move Bitcoin, or did Twitter just say so?** An interactive Bitcoin price chart that flags statistically unusual days with a rolling z-score and pairs each one with a curated dataset of 102 major world events (2020–2026): Fed decisions, Trump statements, wars, regulation, exchange collapses.

- **Hover** a flagged point to see the likely cause, click it for the full story and source link.
- **Measure** which news categories move the price most often, and by how much.
- **Count** the big moves that have no clear news behind them at all.
- **Tune** the detection threshold, volatility window, and date tolerance live.

**Built with:** Python, pandas, NumPy, Plotly, Streamlit  
**Data:** Daily BTC-USD prices from Yahoo Finance and a hand-curated event list with a source for every event  
**Engineering:** Tested anomaly-detection module, CI on GitHub Actions, and a learning mode with formulas and code

*The rest of this README is in Indonesian.*

**🚀 Coba langsung di browser:** [btc-news-volatility.streamlit.app](https://btc-news-volatility.streamlit.app)

![Chart utama](docs/screenshots/02_hover.png)

## Kenapa project ini ada?

Setiap kali harga Bitcoin melonjak atau anjlok, lini masa penuh orang yang "tahu" penyebabnya: Trump membuat pernyataan,
The Fed naikkan bunga, ada perang. Tapi klaim itu jarang dicek balik ke data. Project ini mencoba menjawabnya
secara sistematis:

1. **Hari mana saja** harga Bitcoin bergerak jauh di luar kebiasaannya?
2. **Ada berita besar apa** di hari-hari itu?
3. **Kategori berita mana** yang paling sering, dan paling besar, menggoyang harga?
4. Berapa banyak gerakan besar yang **tidak** punya penjelasan berita yang jelas?

Hasilnya bukan ramalan harga, tapi alat untuk membaca hubungan antara berita dan pasar dengan lebih jujur.

## 🚀 Mulai dari sini

**Berita apa yang ada di balik hari-hari paling liar harga Bitcoin?** Buka aplikasinya, lalu coba tiga langkah ini:

1. **📈 Chart**: Klik titik berwarna di grafik untuk membaca berita di balik pergerakan harga hari itu.
2. **📋 Flagged days**: Telusuri daftar hari ekstrem, lalu pilih satu tanggal untuk melihat detailnya.
3. **📊 Stats**: Cek apakah gerakan harga besar biasanya berlanjut atau berbalik seminggu kemudian.

Langkah yang sama juga tampil di aplikasi, di expander **🚀 Mulai dari sini** di atas deretan tab.

## Fitur

| Tab | Isi |
|---|---|
| 📈 Chart | Garis harga + titik berwarna per kategori penyebab. Hover = ringkasan berita, klik = kartu detail + link sumber. Ukuran titik mengikuti seberapa ekstrem gerakannya |
| 📋 Flagged days | Tabel semua pergerakan signifikan di rentang yang dipilih, bisa diurutkan dan di-download sebagai CSV |
| 📊 Stats | Jumlah titik per kategori, rata-rata besar gerakan per kategori, 15 berita dengan reaksi terbesar, jumlah hari ekstrem per tahun |
| 📰 All news | 102 peristiwa 2020–2026 beserta reaksi harga di hari itu, walau kecil |
| 🧭 How it works | Diagram alur data, sumber, dan daftar keterbatasan |
| 🎓 Learning mode | Toggle di sidebar: tiap grafik dapat penjelasan rumus + potongan kode |

Semua parameter deteksi (ambang z-score, jendela volatilitas, toleransi tanggal) bisa digeser lewat slider dan
seluruh dashboard langsung dihitung ulang.

![Detail titik](docs/screenshots/03_klik_detail.png)
![Statistik](docs/screenshots/05_statistik.png)

## Cara menjalankan

```bash
git clone https://github.com/Avalon2222/btc-news-volatility.git
cd btc-news-volatility
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501`. Jalankan tes dengan `python -m pytest tests/ -v`.
Perbarui data harga dengan `python -m src.ambil_harga` (atau tombol di sidebar). Snapshot di `data/` juga diperbarui otomatis setiap Senin lewat GitHub Actions (`.github/workflows/perbarui-data.yml`).

## Cara kerja (ringkas)

```mermaid
flowchart LR
    Y[Yahoo Finance BTC-USD] -->|src/ambil_harga.py| H[data/btc_harga_harian.csv]
    H --> D[src/deteksi.py<br/>return → volatilitas → z-score]
    D --> C[cocokkan_berita<br/>±1 hari]
    B[data/berita_besar.csv<br/>102 peristiwa, dikurasi manual] --> C
    C --> A[app.py<br/>Streamlit + Plotly]
```

Inti deteksinya tiga baris pandas:

```python
df["return_pct"]      = df["close"].pct_change() * 100                      # % perubahan dari kemarin
df["volatilitas_pct"] = df["return_pct"].rolling(30).std().shift(1)         # gejolak "normal" 30 hari sebelumnya
df["z_score"]         = df["return_pct"] / df["volatilitas_pct"]            # berapa kali lipat dari normal?
titik = df[df["z_score"].abs() >= 2.5]
```

Kenapa z-score dan bukan sekadar "turun 5%"? Karena 5% di 2020 itu hari biasa, sedangkan 5% di 2025 itu
berita utama. Z-score menyesuaikan ambang dengan kondisi pasar saat itu. Penjelasan lengkap ada di
[docs/BELAJAR.md](docs/BELAJAR.md).

## Temuan menarik (ambang |z| ≥ 2,5, 2020–Okt 2026)

- Ada **104 hari** dengan pergerakan ekstrem dari 2.496 hari data; **sekitar 77%** di antaranya bisa
  dipasangkan dengan berita besar di dataset.
- Kategori **The Fed & makroekonomi** paling sering muncul: Bitcoin bergerak searah dengan saham teknologi
  AS jauh lebih sering daripada yang diduga narasi "emas digital".
- Gerakan harian terbesar sejak 2020 tetap **crash COVID 12 Maret 2020 (−37%)**. Di era ETF (2024+)
  gerakan ekstrem jarang lebih dari ±10%, tapi **likuidasi** jadi penguat utama: 10 Oktober 2025
  (ancaman tarif 100% ke China) dan 5 Februari 2026 (crash saham tech) keduanya diperbesar oleh posisi
  leverage yang dipaksa tutup.
- Banyak berita "besar" ternyata **tidak** menggerakkan harga, misalnya halving 2024 dan pemangkasan bunga
  September 2025: pasar sudah menghitungnya duluan (*priced in*).

Angka di atas berubah kalau slider digeser, dan itu memang tujuannya.

## Struktur folder

```
btc-news-volatility/
├── app.py                  # dashboard Streamlit (tampilan)
├── src/
│   ├── ambil_harga.py      # unduh harga dari Yahoo Finance
│   ├── muat_data.py        # baca + validasi CSV
│   └── deteksi.py          # return, volatilitas, z-score, pencocokan berita
├── data/
│   ├── btc_harga_harian.csv
│   ├── berita_besar.csv    # dataset berita, mudah ditambah
│   └── SUMBER_DATA.md
├── tests/test_deteksi.py
└── docs/
    ├── BELAJAR.md          # panduan belajar langkah demi langkah
    ├── LATIHAN.md          # 9 latihan bertingkat
    └── screenshots/
```

## Keterbatasan

- **Korelasi bukan sebab-akibat.** Berita yang berdekatan tanggalnya adalah penjelasan yang paling masuk akal,
  bukan bukti. Sering ada beberapa faktor sekaligus.
- Dataset berita dikurasi manual dan bisa bias ke berita berbahasa Inggris yang terkenal. Titik abu-abu
  menandai gerakan besar yang belum ada catatannya.
- Harga harian menyembunyikan flash crash yang pulih di hari yang sama.
- Bukan saran investasi.

## 📒 Kamus data

Setiap kolom di berkas CSV dan JSON folder `data/` dirangkum otomatis: jenis (angka bulat, angka desimal, tanggal,
boolean, kategori, atau teks), jumlah baris terisi, nilai unik, nilai terkecil dan terbesar, serta beberapa contoh.
Bagian **📒 Kamus data** di tab penjelasan menampilkannya per berkas dan bisa diunduh sebagai Markdown; salinan
yang sudah dibuat tersimpan di [`docs/KAMUS_DATA.md`](docs/KAMUS_DATA.md). Jenisnya ditebak dari isinya, jadi
kolom berisi `ya/tidak` tercatat sebagai boolean dan kolom tanggal berformat ISO 8601 tercatat sebagai tanggal.

Setelah data berubah, perbarui kamusnya:

```bash
python -m src.kamus_data          # tulis ulang docs/KAMUS_DATA.md
python -m src.kamus_data --cek    # pastikan berkas dan kolomnya masih sama (keluar 1 kalau beda)
```

## 🔗 Korelasi dua kolom

Di tab penjelasan ada ekspander **🔗 Korelasi dua kolom**. Pilih satu berkas data lalu satu pasangan kolom angka;
hasilnya diagram pencar dengan garis tren dan dua ukuran sekaligus. **Pearson** mengukur hubungan garis lurus dan mudah
tertarik satu nilai ekstrem, **Spearman** memakai peringkat sehingga lebih tahan. Kalau keduanya jauh berbeda, ringkasannya
mengingatkan untuk melihat grafiknya dulu. Semua pasangan di berkas itu diurutkan dari yang paling erat dan bisa diunduh
sebagai CSV.

Dari terminal:

```bash
python -m src.korelasi                                  # berkas dan kolom contoh
python -m src.korelasi data/btc_harga_harian.csv   # semua pasangan kolom angka
python -m src.korelasi data/btc_harga_harian.csv close volume
```

Semua logikanya murni di `src/korelasi.py` dan diuji di `tests/test_korelasi.py`. Hanya baris yang kedua kolomnya terisi
yang dihitung, dan jumlah baris yang dilewati selalu disebut. Korelasi tidak membuktikan sebab-akibat: dua kolom bisa
searah hanya karena sama-sama dipengaruhi hal lain, misalnya waktu atau ukuran.

## 📐 Sebaran & pencilan

Di tab penjelasan ada ekspander **📐 Sebaran & pencilan**. Pilih satu berkas data dan satu kolom angka; ringkasannya
memakai minimum, kuartil 1, median, kuartil 3, dan maksimum, yang tidak mudah tergeser satu nilai ekstrem seperti
rata-rata. Baris yang nilainya di bawah `Q1 - k × IQR` atau di atas `Q3 + k × IQR` (aturan Tukey, `k` = 1,5 untuk
pencilan umum atau 3 untuk pencilan ekstrem) ditandai sebagai pencilan, diurutkan dari yang paling jauh dari median,
dan bisa diunduh sebagai CSV untuk dicek satu per satu. Histogramnya menandai median dan kedua pagar.

Dari terminal:

```bash
python -m src.sebaran                                   # berkas dan kolom contoh
python -m src.sebaran data/btc_harga_harian.csv volume   # kolom lain di berkas mana pun
python -m src.sebaran data/btc_harga_harian.csv volume --pengali 3
```

Semua logikanya murni di `src/sebaran.py` dan diuji di `tests/test_sebaran.py`. Kuartil dihitung dengan interpolasi
linear seperti bawaan pandas, nilai yang tepat di pagar tidak dihitung sebagai pencilan, dan sel yang kosong atau bukan
angka tidak ikut dihitung tetapi jumlahnya selalu disebut di ringkasan. Pencilan bukan berarti salah: bisa salah ketik,
kejadian luar biasa, atau memang begitu datanya.

## 🧮 Tabel silang

Di tab penjelasan ada ekspander **🧮 Tabel silang**. Pilih satu berkas data lalu dua kolom kategori, satu untuk baris
dan satu untuk kolom; tiap sel berisi jumlah baris, total, atau rata-rata satu kolom angka untuk pasangan kategori itu.
Kolom tanggal ikut ditawarkan sebagai sumbu tahun. Paling banyak 6, 12, atau 25 kategori per sumbu yang dipertahankan;
sisanya dilipat menjadi satu baris atau kolom "lainnya" supaya jumlah di tepi tabel tetap utuh. Angkanya bisa dibaca
sebagai persen dari total, per baris, atau per kolom, digambar sebagai peta panas, dan diunduh sebagai CSV.

Dari terminal:

```bash
python -m src.tabel_silang                      # berkas contoh dengan pasangan kolom contoh
python -m src.tabel_silang data/berita_besar.csv kategori "tanggal (tahun)"  # jumlah baris per pasangan kategori
python -m src.tabel_silang data/berita_besar.csv kategori "tanggal (tahun)" --persen baris
```

Semua logikanya murni di `src/tabel_silang.py` dan diuji di `tests/test_tabel_silang.py`. Sumbu kategori memakai
aturan yang sama dengan 🏆 Klasemen, ditambah kolom angka bulat dengan sedikit nilai berbeda (tahun, kuartal). Sumbu
angka diurutkan menaik dan yang dilipat adalah nilai-nilai paling awal; sumbu lain diurutkan dari jumlah terbesar.
Baris yang salah satu kategorinya kosong tidak dihitung, tetapi jumlahnya selalu disebut di ringkasan.

## 🎛️ Saring tabel per kolom

Di tab penjelasan ada ekspander **🎛️ Saring tabel per kolom**. Pilih satu berkas data lalu kolom yang ingin disaring:
kolom angka disaring dengan penggeser rentang, kolom kategori dengan daftar nilai, dan kolom teks dengan potongan kata.
Semua syarat berlaku sekaligus, jumlah baris yang lolos selalu dilaporkan (juga kalau nol), dan hasilnya bisa diunduh
sebagai CSV lengkap walau layar hanya menampilkan 200 baris pertama.

Dari terminal, syarat ditulis sebagai teks pendek: `kolom=a..b` (rentang angka), `kolom=a|b` (salah satu nilai), dan
`kolom~kata` (mengandung potongan teks):

```bash
python -m src.penyaring                        # berkas contoh dengan syarat contoh
python -m src.penyaring data/berita_besar.csv  # tanpa syarat: jenis dan isi tiap kolom
python -m src.penyaring data/berita_besar.csv "kategori=regulasi" "tanggal~2024"
```

Semua logikanya murni di `src/penyaring.py` dan diuji di `tests/test_penyaring.py`. Jenis kolom dikenali dari isinya
(angka kalau 80 % selnya terbaca sebagai angka, kategori kalau nilai berbedanya 30 atau kurang, selebihnya teks), sel
kosong tidak pernah lolos syarat, dan pencocokan teks tidak peka huruf besar maupun aksen, sama seperti pencarian
global.

## ⚖️ Konsentrasi

Di tab penjelasan ada ekspander **⚖️ Konsentrasi**. Klasemen menunjukkan siapa yang terbesar, bagian ini menjawab
seberapa besar kendalinya: berapa kategori yang cukup untuk mencapai 80 % dari total (targetnya bisa diganti 50 atau 90 %),
lengkap dengan diagram Pareto dan unduh CSV. Sebarannya dirangkum dengan indeks Herfindahl-Hirschman (HHI), yaitu jumlah
kuadrat pangsa, dari mendekati 0 (tersebar) sampai 10.000 (semuanya milik satu kategori).

Dari terminal:

```bash
python -m src.konsentrasi                                # berkas dan ukuran bawaan
python -m src.konsentrasi data/berita_besar.csv kategori   # menurut jumlah baris
python -m src.konsentrasi data/berita_besar.csv --target 50
```

Semua logikanya murni di `src/konsentrasi.py` dan diuji di `tests/test_konsentrasi.py`. Sebutan "tersebar" (di bawah
1.000), "cukup terpusat", dan "terpusat" (1.800 ke atas) mengikuti patokan pedoman merger Amerika Serikat edisi 2023,
jadi untuk data selain pasar anggap sebagai gambaran kasar. Angkanya hanya menggambarkan isi berkas data di repo ini:
kategori yang tidak tercatat tentu tidak ikut terhitung.

## 🏆 Klasemen

Di tab penjelasan ada ekspander **🏆 Klasemen**. Pilih satu berkas data, kolom kategorinya (misalnya negara atau
provinsi), dan ukurannya: total, rata-rata, atau maksimum satu kolom angka, atau sekadar jumlah baris. Kategori lalu
diurutkan dari yang terbesar (atau terkecil) dalam grafik batang dan tabel, lengkap dengan pangsanya terhadap total;
kategori di luar daftar dilipat menjadi satu baris supaya totalnya tetap utuh.
Bawaannya `kategori` menurut jumlah baris pada `berita_besar.csv`, sepuluh teratas.

Dari terminal:

```bash
python -m src.klasemen                       # berkas contoh, kategori dan ukuran bawaan, 10 teratas
python -m src.klasemen data/berita_besar.csv kategori "jumlah baris" - 5 terbawah
```

Semua logikanya murni di `src/klasemen.py` dan diuji di `tests/test_klasemen.py`. Kolom kategori dikenali dari isinya
(teks dengan 2–500 nilai berbeda; tautan, pengenal, dan keterangan panjang dilewati), peringkat memakai aturan
kompetisi (nilai sama berbagi posisi dan posisi berikutnya dilompati), dan baris tanpa kategori dihitung lalu
dilaporkan, bukan dibuang diam-diam.

## 📈 Tren per periode

Di tab penjelasan ada ekspander **📈 Tren per periode**. Membandingkan dua periode bisa menyesatkan kalau salah satunya
kebetulan ekstrem, jadi bagian ini menampilkan seluruh perjalanannya: total, rata-rata, atau jumlah baris untuk setiap
tahun, bulan, minggu, hari, atau jam, lengkap dengan rata-rata bergerak dan unduh CSV. Datanya bisa dipersempit ke satu
kelompok saja. Bawaannya rata-rata `open` per tahun pada `btc_harga_harian.csv`.

Dari terminal:

```bash
python -m src.tren_periode                     # berkas dan ukuran bawaan
python -m src.tren_periode data/btc_harga_harian.csv tanggal --ukuran "jumlah baris" --jendela 5
```

Semua logikanya murni di `src/tren_periode.py` dan diuji di `tests/test_tren_periode.py`. Periode tanpa baris tetap
ditampilkan: nilainya 0 untuk total dan jumlah baris, kosong untuk rata-rata. Kalau data periode terakhir belum sampai
ujung periodenya, periode itu digambar pucat dan tidak ikut dibandingkan, supaya tahun yang baru berjalan tidak terbaca
sebagai penurunan. Untuk kolom yang hanya berisi tahun, penuh tidaknya tahun terakhir tidak bisa diketahui dari datanya.

## 📆 Bandingkan dua periode

Di tab penjelasan ada ekspander **📆 Bandingkan dua periode**. Pilih satu berkas data, kolom waktunya, dan satuan
periode (tahun, bulan, minggu, hari, atau jam), lalu dua periode ditampilkan berdampingan: jumlah baris serta total
dan rata-rata tiap kolom angka, dengan selisih dan persentase perubahannya. Bawaannya dua periode terakhir yang ada
datanya, misalnya `2025` dan `2026` pada `btc_harga_harian.csv`.

Dari terminal:

```bash
python -m src.dua_periode                      # berkas contoh, dua periode terakhir
python -m src.dua_periode data/btc_harga_harian.csv tanggal tahun 2025 2026
```

Semua logikanya murni di `src/dua_periode.py` dan diuji di `tests/test_dua_periode.py`. Kolom waktu dikenali dari
isinya (tanggal ISO, tahun, atau stempel waktu Unix), kolom pengenal seperti id, kode, IMO, dan MMSI serta koordinat
sengaja tidak dijumlahkan, dan periode yang kosong tidak ditawarkan supaya perbandingannya selalu punya isi.

## 🔍 Cari di semua data

Pertanyaan yang paling sering muncul saat membuka folder `data/` adalah "kata ini ada di berkas mana?". Bagian
**🔍 Cari di semua data** di tab penjelasan menjawabnya dengan satu kotak: ketik kata atau angka (minimal 2
karakter), lalu semua berkas CSV dan JSON di `data/` diperiksa sekaligus tanpa peka huruf besar maupun aksen.
Hasilnya berupa tabel berkas yang cocok (jumlah baris cocok, total baris, kolom tempat kata itu muncul) dan
beberapa contoh baris dengan kata kuncinya ditebalkan.

Logikanya ada di `src/pencarian.py` dan bisa dipakai langsung dari Python:

```python
from src import pencarian

for cocokan in pencarian.cari_di_data("Indonesia"):
    print(cocokan.berkas, cocokan.baris_cocok, cocokan.nama_kolom)
```

## 🔄 Apa yang berubah sejak cuplikan terakhir

Berkas di `data/` bisa berubah tanpa terasa, apalagi yang diperbarui otomatis. `data/cuplikan_data.json`
menyimpan cuplikan setiap berkas data pada satu titik waktu: jumlah baris, daftar kolom, ukuran, dan sidik
SHA-256 isinya. Bagian **🔄 Apa yang berubah sejak cuplikan terakhir** di tab penjelasan membandingkan data
yang sedang dipakai aplikasi dengan cuplikan itu, lalu menandai berkas yang baru, hilang, bertambah atau
berkurang baris, dan kolom yang berubah.

Setelah data baru diperiksa, perbarui cuplikannya:

```bash
python -m src.cuplikan          # tulis cuplikan baru
python -m src.cuplikan --cek    # hanya tampilkan perbedaan (keluar 1 kalau ada yang berubah)
```

## 🖨️ Halaman cetak

Mencetak aplikasinya langsung dari peramban ikut membawa menu dan tombol. Bagian **🖨️ Halaman cetak** menyusun satu
berkas data menjadi halaman A4 yang bersih: ringkasan setiap kolom, tabel dengan judul kolom yang berulang di setiap
lembar, dan sumber datanya. Kolom dan jumlah barisnya bisa dipilih, dan kertasnya otomatis mendatar untuk tabel lebar.
Unduh berkas `.html`-nya, buka di peramban, lalu cetak atau simpan sebagai PDF.

Dari terminal:

```bash
python -m src.halaman_cetak data/btc_harga_harian.csv
python -m src.halaman_cetak data/btc_harga_harian.csv --kolom "tanggal,open,high" --baris 50 --keluar cetak.html
```

Kalau hanya sebagian baris atau kolom yang dicetak, halamannya menyebutkan berapa dari keseluruhannya. Logikanya ada di
`src/halaman_cetak.py` dan diuji di `tests/test_halaman_cetak.py`.

## 📗 Ekspor ke Excel

Lebih nyaman mengolah angka di spreadsheet? Bagian **📗 Ekspor ke Excel** di aplikasi menyediakan satu buku kerja
`.xlsx` berisi semua berkas tabel di `data/`: lembar **Daftar isi** di depan (nama lembar, berkas asal, jumlah baris
dan kolom, lengkap dengan tautan ke tiap lembar), lalu satu lembar per berkas dengan baris judul yang dibekukan dan
lebar kolom yang disesuaikan. Isi JSON bersarang ditulis sebagai teks, dan tabel yang melebihi batas baris Excel
dipotong dengan catatan di daftar isi. Isi yang sama selalu menghasilkan berkas yang sama persis.

Buku kerja yang sama bisa dibuat dan diperiksa dari terminal:

```bash
python -m src.ekspor_excel                       # tulis btc-news-volatility-semua-tabel.xlsx
python -m src.ekspor_excel --cek btc-news-volatility-semua-tabel.xlsx   # cocokkan isi lembar dengan data/ saat ini
```

## 📦 Paket data lengkap

Ingin mengolah ulang angkanya sendiri? Bagian **📦 Paket data lengkap** di aplikasi menyediakan satu ZIP berisi
semua berkas di `data/`, ditambah `docs/KAMUS_DATA.md`, `data/SUMBER_DATA.md`, `CITATION.cff`, dan `LICENSE`.
Di dalamnya ada `BACA_DULU.txt` dan `MANIFEST.csv` yang mencatat jumlah baris, ukuran, dan sidik SHA-256 setiap
berkas. Isi yang sama selalu menghasilkan ZIP yang sama persis, jadi dua unduhan mudah dibandingkan.

Paket yang sama bisa dibuat dan diperiksa dari terminal:

```bash
python -m src.paket_data                     # tulis btc-news-volatility-paket-data.zip
python -m src.paket_data --cek btc-news-volatility-paket-data.zip   # cocokkan isi ZIP dengan MANIFEST.csv
```

## 📚 Cara mengutip

Kalau angka, grafik, atau kode dari proyek ini kamu pakai di tulisan, presentasi, atau laporan, kutip seperti ini (gaya APA):

> Avalon2222. (2026). Bitcoin vs Berita Dunia [Perangkat lunak]. GitHub. https://github.com/Avalon2222/btc-news-volatility. Aplikasi web: https://btc-news-volatility.streamlit.app.

Versi BibTeX, kutipan untuk setiap sumber data, dan tombol unduh `.bib` ada di aplikasi, bagian **📚 Cara mengutip** (satu tempat dengan glosarium). GitHub juga membaca [`CITATION.cff`](CITATION.cff), jadi tombol **Cite this repository** di sidebar repo langsung memberi format APA dan BibTeX.

Yang paling penting tetap sumber aslinya. Sebutkan juga:

- [Yahoo Finance: harga harian BTC-USD](https://finance.yahoo.com/quote/BTC-USD/), Yahoo Finance
- [Peristiwa besar dunia yang menyertai pergerakan Bitcoin](https://github.com/Avalon2222/btc-news-volatility/blob/main/data/SUMBER_DATA.md), Avalon2222. Lisensi: MIT

## 🔢 Format angka ringkas

Angka besar lebih enak dibaca dalam bentuk ringkas. Modul `src/angka_singkat.py` menyediakan helper kecil
yang bisa dipakai di mana saja:

| Fungsi | Contoh | Hasil |
|---|---|---|
| `singkat(nilai)` | `singkat(2_500_000)` | `2,5 jt` |
| `ribuan(nilai, desimal)` | `ribuan(1234.5, 2)` | `1.234,50` |
| `persen_dari(bagian, total)` | `persen_dari(25, 200)` | `12,5%` |
| `format_tabel(df)` | semua kolom angka | teks siap tampil |

Satuan yang dipakai: `rb` (ribu), `jt` (juta), `M` (miliar), `T` (triliun). Nilai kosong ditampilkan sebagai `–`.
Coba langsung dari terminal:

```bash
python -m src.angka_singkat 1234567
# 1,2 jt	1.234.567
```

## Lisensi

MIT. Data harga milik Yahoo Finance; dataset berita boleh dipakai ulang dengan menyebut repo ini.
