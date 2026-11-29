"""
muat_data.py - Membaca dua file data proyek ini.

  data/btc_harga_harian.csv : harga BTC-USD harian (snapshot dari Yahoo Finance)
  data/berita_besar.csv     : daftar peristiwa besar dunia yang disusun manual

Dipisah dari app.py supaya bisa dipakai juga oleh tes dan notebook.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

FOLDER_DATA = Path(__file__).resolve().parent.parent / "data"
KATEGORI_VALID = {"trump_politik_as", "the_fed_makro", "geopolitik", "regulasi", "kripto_internal"}


def _baca_csv(path: Path | str) -> pd.DataFrame:
    """read_csv yang toleran terhadap header hasil edit spreadsheet.

    Excel menyimpan "UTF-8 dengan BOM" sehingga kolom pertama terbaca "\ufefftanggal", dan header
    " Close" atau "TANGGAL" dulu langsung ditolak sebagai "kolom hilang" padahal datanya ada.
    """
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = [str(k).strip().lower() for k in df.columns]
    return df


def muat_harga(path: Path | None = None) -> pd.DataFrame:
    """Baca CSV harga. Kolom: tanggal (datetime), open, high, low, close, volume."""
    path = path or FOLDER_DATA / "btc_harga_harian.csv"
    df = _baca_csv(path)
    kurang = {"tanggal", "close"} - set(df.columns)
    if kurang:
        raise ValueError(f"Kolom hilang di {Path(path).name}: {sorted(kurang)}")
    # Snapshot lama ("2024-01-01") bisa tercampur unduhan baru yang membawa zona waktu
    # ("2024-01-02 00:00:00+00:00"). Samakan ke UTC lalu buang zonanya supaya bisa dibandingkan
    # dengan tanggal berita yang tanpa zona waktu.
    df["tanggal"] = pd.to_datetime(df["tanggal"], format="ISO8601", utc=True, errors="coerce").dt.tz_localize(None)
    # Candle harian berlabel jam ("2024-01-02 15:30", unduhan live) harus satu hari dengan "2024-01-02 00:00";
    # kalau tidak, hari itu punya dua candle dan return antar keduanya palsu.
    df["tanggal"] = df["tanggal"].dt.normalize()
    # Satu sel close rusak ("-", "null") jangan sampai membuat seluruh kolom jadi teks; candle
    # tanpa tanggal atau close yang valid dibuang di sini.
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    # "inf" lolos to_numeric; candle seperti itu sama rusaknya dengan sel kosong.
    df["close"] = df["close"].where(df["close"].abs() != float("inf"))
    df = df.dropna(subset=["tanggal", "close"])
    # Sort stabil: kalau tanggal dobel (snapshot lama + unduhan baru), urutan aslinya harus tetap,
    # karena hitung_return mengambil baris TERAKHIR sebagai versi terbaru.
    return df.sort_values("tanggal", kind="mergesort").reset_index(drop=True)


def muat_berita(path: Path | None = None) -> pd.DataFrame:
    """Baca CSV berita dan validasi isinya biar salah ketik ketahuan cepat.

    Kolom wajib: tanggal, judul, kategori, penjelasan, sumber_url
    """
    path = Path(path or FOLDER_DATA / "berita_besar.csv")   # path boleh berupa string
    # Tanggal diubah setelah cek kolom: parse_dates di read_csv langsung error dengan pesan pandas
    # yang membingungkan kalau kolom tanggal tidak ada.
    df = _baca_csv(path)
    wajib = {"tanggal", "judul", "kategori", "penjelasan", "sumber_url"}
    kurang = wajib - set(df.columns)
    if kurang:
        raise ValueError(f"Kolom hilang di {path.name}: {sorted(kurang)}")
    # Tanggal berzona waktu ("2024-03-06T23:00:00+07:00") disamakan ke UTC lalu zonanya dibuang, sama
    # seperti harga. Tanpa ini, kolom berzona waktu gagal dikurangi tanggal candle di cocokkan_berita,
    # dan campuran berzona/tanpa zona membuat pandas error "Mixed timezones".
    tanggal = pd.to_datetime(df["tanggal"], errors="coerce", format="mixed", utc=True).dt.tz_localize(None)
    rusak = tanggal.isna()
    if rusak.any():
        baris = [int(i) + 2 for i in df.index[rusak]]  # +2: header dan nomor baris mulai dari 1
        raise ValueError(f"Tanggal kosong atau tidak valid di {path.name}, baris: {baris}")
    df["tanggal"] = tanggal
    # " Geopolitik" hasil edit manual di spreadsheet tetap kategori yang sama.
    df["kategori"] = df["kategori"].map(lambda k: k.strip().lower() or None if isinstance(k, str) else None)
    kosong = df["kategori"].isna()
    if kosong.any():
        baris = [int(i) + 2 for i in df.index[kosong]]  # +2: header dan nomor baris mulai dari 1
        raise ValueError(f"Kategori kosong di {path.name}, baris: {baris}")
    # Judul kosong tampil sebagai "nan" di kartu berita dan tooltip; sama seperti kategori, tolak dengan nomor barisnya.
    judul = df["judul"].map(lambda j: j.strip() if isinstance(j, str) else "")
    if (judul == "").any():
        baris = [int(i) + 2 for i in df.index[judul == ""]]
        raise ValueError(f"Judul kosong di {path.name}, baris: {baris}")
    df["judul"] = judul
    asing = set(df["kategori"].unique()) - KATEGORI_VALID
    if asing:
        raise ValueError(
            f"Kategori tidak dikenal di {path.name}: {sorted(asing)}. "
            f"Pilihan: {sorted(KATEGORI_VALID)}"
        )
    # Kolom yang kosong semua dibaca sebagai float; ubah ke object dulu supaya fillna("") tidak memicu warning.
    # Spasi sisa edit spreadsheet dibuang: URL "   " lolos cek `if sumber_url` di app.py dan tampil
    # sebagai link kosong, sedangkan " https://..." membuat link markdown tidak terbaca.
    df["sumber_url"] = df["sumber_url"].map(lambda u: u.strip() if isinstance(u, str) else "")
    # "www.reuters.com/..." tanpa https:// dibaca Streamlit sebagai link relatif ke app sendiri.
    df["sumber_url"] = df["sumber_url"].map(
        lambda u: f"https://{u}" if u and "://" not in u and not u.startswith("mailto:") else u
    )
    # Penjelasan boleh kosong, tetapi jangan tampil sebagai "nan" di kartu berita.
    df["penjelasan"] = df["penjelasan"].map(lambda p: p.strip() if isinstance(p, str) else "")
    # Berita yang tercatat dua kali (tanggal dan judul sama, mis. hasil salin-tempel di spreadsheet)
    # cukup dihitung sekali; kalau tidak, jumlah berita per kategori ikut dobel.
    df = df.drop_duplicates(["tanggal", "judul"], keep="first")
    # Sort stabil: berita bertanggal sama tetap mengikuti urutan di CSV, karena cocokkan_berita
    # memilih yang pertama saat selisihnya seri. Quicksort bawaan mengacak urutan itu.
    return df.sort_values("tanggal", kind="mergesort").reset_index(drop=True)
