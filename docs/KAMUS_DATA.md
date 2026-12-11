# 📒 Kamus data · Bitcoin vs Berita Dunia

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:03 WIB dengan `python -m src.kamus_data`. 2 berkas data, 11 kolom, 2.634 baris. Jenis kolom: 1 angka bulat, 4 angka desimal, 2 tanggal, 1 kategori, 3 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `berita_besar.csv` | 102 | 5 | 1 tanggal, 1 kategori, 3 teks |
| `btc_harga_harian.csv` | 2.532 | 6 | 1 angka bulat, 4 angka desimal, 1 tanggal |

## `berita_besar.csv`

102 baris · 5 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `tanggal` | tanggal | 102 | 102 | 2020-03-08 | 2026-10-29 | 2020-03-08 · 2020-03-12 · 2020-03-15 |
| `judul` | teks | 102 | 102 |  |  | Perang harga minyak Saudi-Rusia di teng… · Crash COVID-19 'Black Thursday' · The Fed pangkas bunga ke 0% dan QE tak… |
| `kategori` | kategori | 102 | 5 |  |  | the_fed_makro · kripto_internal · regulasi |
| `penjelasan` | teks | 102 | 102 |  |  | Arab Saudi memangkas harga minyak dan m… · Pandemi membuat semua aset berisiko dij… · Rapat darurat Minggu malam: suku bunga… |
| `sumber_url` | teks | 102 | 76 |  |  | https://en.wikipedia.org/wiki/2020_Russ… · https://en.wikipedia.org/wiki/2020_stoc… · https://www.federalreserve.gov/newseven… |

## `btc_harga_harian.csv`

2.532 baris · 6 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `tanggal` | tanggal | 2.532 | 2.532 | 2020-01-01 | 2026-12-06 | 2020-01-01 · 2020-01-02 · 2020-01-03 |
| `open` | angka desimal | 2.532 | 2.531 | 5002.58 | 124752.14 | 7194.89 · 7202.55 · 6984.43 |
| `high` | angka desimal | 2.532 | 2.532 | 5331.83 | 126198.07 | 7254.33 · 7212.16 · 7413.72 |
| `low` | angka desimal | 2.532 | 2.531 | 4106.98 | 123196.05 | 7174.94 · 6935.27 · 6915 |
| `close` | angka desimal | 2.532 | 2.532 | 4970.79 | 124752.53 | 7200.17 · 6985.47 · 7344.88 |
| `volume` | angka bulat | 2.532 | 2.532 | 5331172801 | 350967941479 | 18565664997 · 20802083465 · 28111481032 |
