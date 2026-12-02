"""Tes src/laporan.py: cek kualitas, laporan Markdown, teks bagikan."""
import pandas as pd

from src import deteksi, laporan
from src.muat_data import muat_berita, muat_harga
from tests.test_deteksi import buat_harga


def _idx(hasil: pd.DataFrame) -> pd.DataFrame:
    return hasil.set_index("pemeriksaan")


def _titik():
    harga, berita = muat_harga(), muat_berita()
    return deteksi.cocokkan_berita(deteksi.deteksi_pergerakan(harga), berita), harga


def test_cek_kualitas_data_asli():
    harga, berita = muat_harga(), muat_berita()
    hasil = _idx(laporan.cek_kualitas(harga, berita))
    assert hasil.loc["Hari harga", "nilai"] == str(len(harga))
    assert hasil.loc["Tanggal harga ganda", "status"] == "ok"
    assert hasil.loc["Harga close kosong atau ≤ 0", "status"] == "ok"
    assert hasil.loc["Tanggal berita tidak valid", "status"] == "ok"
    assert hasil.loc["Berita tanpa URL sumber", "status"] == "ok"


def test_cek_kualitas_menangkap_masalah():
    harga = buat_harga([100, 110, 0, 120, 130])
    harga.loc[4, "tanggal"] = harga.loc[3, "tanggal"] + pd.Timedelta(days=10)
    harga.loc[1, "tanggal"] = harga.loc[0, "tanggal"]
    berita = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-01-02", "2030-01-01", pd.NaT]),
        "judul": ["a", "b", "c"], "kategori": ["makro", "", "makro"], "penjelasan": ["", "", ""],
        "sumber_url": ["https://x", "", "https://y"],
    })
    hasil = _idx(laporan.cek_kualitas(harga, berita))
    assert hasil.loc["Tanggal harga ganda", "nilai"] == "1"
    assert hasil.loc["Harga close kosong atau ≤ 0", "nilai"] == "1"
    assert hasil.loc["Celah lebih dari 3 hari di deret harga", "nilai"] == "1"
    assert hasil.loc["Tanggal berita tidak valid", "nilai"] == "1"
    assert hasil.loc["Berita di luar rentang harga", "nilai"] == "1"
    assert hasil.loc["Berita tanpa URL sumber", "status"] == "perhatian"
    assert hasil.loc["Berita tanpa kategori", "nilai"] == "1"


def test_cek_kualitas_kosong():
    hasil = laporan.cek_kualitas(buat_harga([]), muat_berita().iloc[0:0])
    assert len(hasil) == 2 and (hasil["status"] == "perhatian").all()


def test_laporan_markdown_lengkap():
    titik, harga = _titik()
    rentang = (harga["tanggal"].min(), harga["tanggal"].max())
    teks = laporan.laporan_markdown(titik, rentang, lambda k: k.upper())
    r = deteksi.ringkasan(titik)
    assert teks.startswith("# Bitcoin vs Berita Dunia: ")
    assert f"Pergerakan signifikan: **{r['total']}** (naik {r['naik']}, turun {r['turun']})" in teks
    assert "## 5 pergerakan terbesar" in teks and "## Kategori penyebab" in teks
    assert "| GEOPOLITIK |" in teks  # label dipakai untuk nama kategori


def test_laporan_markdown_kosong():
    titik, harga = _titik()
    teks = laporan.laporan_markdown(titik.iloc[0:0], ("2024-01-01", "2024-02-01"))
    assert "Pergerakan signifikan: **0**" in teks and "Tidak ada titik" in teks


def test_teks_bagikan_lengkap_dan_dipotong():
    titik, harga = _titik()
    rentang = (harga["tanggal"].min(), harga["tanggal"].max())
    teks = laporan.teks_bagikan(titik, rentang)
    r = deteksi.ringkasan(titik)
    assert f"{r['total']} hari pergerakan ekstrem ({r['naik']} naik, {r['turun']} turun)" in teks
    assert "Terbesar" in teks and teks.endswith("#Bitcoin #data") and len(teks) <= 280
    pendek = laporan.teks_bagikan(titik, rentang, batas=50)
    assert len(pendek) <= 50 and pendek.endswith("…")


def test_teks_bagikan_kosong():
    titik, _ = _titik()
    assert "tidak ada pergerakan ekstrem" in laporan.teks_bagikan(titik.iloc[0:0], ("2024-01-01", "2024-02-01"))
