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


def laporan_markdown(titik: pd.DataFrame, rentang: tuple, label=str, n_teratas: int = 5) -> str:
    """Laporan Markdown: angka utama, pergerakan terbesar, dan sebaran kategori penyebab."""
    awal, akhir = pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1])
    baris = [f"# Bitcoin vs Berita Dunia: {awal:%d %b %Y} – {akhir:%d %b %Y}", ""]
    r = deteksi.ringkasan(titik)
    baris += [
        f"- Pergerakan signifikan: **{r['total']}** (naik {r['naik']}, turun {r['turun']})",
        f"- Terjelaskan oleh berita tercatat: **{r['terjelaskan']}** ({r['persen_terjelaskan']:.0f}%)",
    ]
    if titik.empty:
        baris += ["", "_Tidak ada titik di rentang ini._"]
        return "\n".join(baris)
    for kalimat in deteksi.temuan_cepat(titik, label):
        baris.append(f"- {kalimat}")
    besar = titik.assign(_abs=titik["return_pct"].abs()).sort_values(["_abs", "tanggal"], ascending=[False, True], kind="mergesort").head(n_teratas)
    baris += ["", f"## {len(besar)} pergerakan terbesar", "", "| Tanggal | Return | Z-score | Penyebab |", "|---|---|---|---|"]
    for t in besar.itertuples():
        judul = t.judul if isinstance(t.judul, str) and t.judul.strip() else "belum tercatat"
        baris.append(f"| {pd.Timestamp(t.tanggal):%d %b %Y} | {t.return_pct:+.1f}% | {t.z_score:+.1f} | {judul} |")
    kategori = titik["kategori"].fillna("belum tercatat").value_counts()
    baris += ["", "## Kategori penyebab", "", "| Kategori | Titik |", "|---|---|"]
    baris += [f"| {label(k)} | {v} |" for k, v in kategori.items()]
    baris += ["", "_Sumber: harga Yahoo Finance, berita dikurasi manual; diolah di Bitcoin vs Berita Dunia._"]
    return "\n".join(baris)


def teks_bagikan(titik: pd.DataFrame, rentang: tuple, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) yang merangkum rentang saat ini, siap ditempel ke media sosial."""
    awal, akhir = pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1])
    r = deteksi.ringkasan(titik)
    if r["total"] == 0:
        return f"Bitcoin vs Berita Dunia {awal:%b %Y}–{akhir:%b %Y}: tidak ada pergerakan ekstrem di rentang ini."
    terbesar = titik.loc[titik["return_pct"].abs().idxmax()]
    teks = (
        f"Bitcoin vs Berita Dunia {awal:%b %Y}–{akhir:%b %Y}: {r['total']} hari pergerakan ekstrem ({r['naik']} naik, {r['turun']} turun), "
        f"{r['persen_terjelaskan']:.0f}% punya berita penyebab. Terbesar {terbesar['return_pct']:+.1f}% pada "
        f"{pd.Timestamp(terbesar['tanggal']):%d %b %Y}. #Bitcoin #data"
    )
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks
