"""Laporan dan pemeriksaan kualitas data harga dan berita.

Fungsi murni (tanpa Streamlit) supaya mudah diuji: memeriksa kesehatan tabel harga dan berita, menyusun laporan
Markdown dari titik signifikan, dan membuat teks ringkas yang siap dibagikan.
"""
from __future__ import annotations

import pandas as pd

from src import deteksi


def cek_kualitas(harga: pd.DataFrame, berita: pd.DataFrame) -> pd.DataFrame:
    """Pemeriksaan kualitas harga dan berita: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | float | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    catat("Hari harga", len(harga), len(harga) == 0)
    catat("Berita tercatat", len(berita), len(berita) == 0)
    if harga.empty:
        return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])

    tanggal = pd.to_datetime(harga["tanggal"], errors="coerce")
    dobel = int(tanggal.duplicated().sum())
    catat("Tanggal harga ganda", dobel, dobel > 0)

    close = pd.to_numeric(harga["close"], errors="coerce")
    close_aneh = int((close.isna() | (close <= 0)).sum())
    catat("Harga close kosong atau ≤ 0", close_aneh, close_aneh > 0)

    jeda = tanggal.sort_values().diff().dt.days
    bolong = int((jeda > 3).sum())
    catat("Celah lebih dari 3 hari di deret harga", bolong, bolong > 0)

    if not berita.empty:
        tgl_berita = pd.to_datetime(berita["tanggal"], errors="coerce")
        tgl_rusak = int(tgl_berita.isna().sum())
        catat("Tanggal berita tidak valid", tgl_rusak, tgl_rusak > 0)
        luar = int(((tgl_berita < tanggal.min()) | (tgl_berita > tanggal.max())).sum())
        catat("Berita di luar rentang harga", luar, luar > 0)
        tanpa_url = int(berita["sumber_url"].fillna("").astype(str).str.strip().eq("").sum())
        catat("Berita tanpa URL sumber", tanpa_url, tanpa_url > 0)
        kategori_kosong = int(berita["kategori"].fillna("").astype(str).str.strip().eq("").sum())
        catat("Berita tanpa kategori", kategori_kosong, kategori_kosong > 0)

    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])
