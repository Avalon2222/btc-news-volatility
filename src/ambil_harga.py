"""
ambil_harga.py - Mengunduh harga Bitcoin harian dari Yahoo Finance.

Kenapa Yahoo Finance?
  - Gratis dan TIDAK butuh API key (CoinGecko gratis hanya memberi 365 hari,
    Binance diblokir di beberapa negara, CryptoCompare sekarang minta key).
  - Datanya harian (open/high/low/close/volume) sejak 2014.

Cara pakai dari terminal (memperbarui data/btc_harga_harian.csv):
    python -m src.ambil_harga

Cara pakai dari kode:
    from src.ambil_harga import ambil_harga_yahoo
    df = ambil_harga_yahoo("2020-01-01")
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

URL_YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD"
# Yahoo menolak request tanpa User-Agent "mirip browser".
HEADER = {"User-Agent": "Mozilla/5.0 (btc-news-volatility; belajar Python)"}
PATH_CSV = Path(__file__).resolve().parent.parent / "data" / "btc_harga_harian.csv"


def _ke_unix(tanggal: str) -> int:
    """'2020-01-01' -> detik sejak 1970 (format yang diminta Yahoo)."""
    dt = datetime.strptime(tanggal, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def _sepanjang(nilai: list | None, n: int) -> list:
    """Kolom kutipan Yahoo disamakan panjangnya dengan timestamp.

    Kolom yang kurang panjang (candle terakhir belum punya volume) dulu membuat DataFrame
    gagal dibuat ("All arrays must be of the same length"); sisanya diisi kosong.
    """
    nilai = list(nilai or [])
    return (nilai + [None] * n)[:n]


def ambil_harga_yahoo(mulai: str = "2020-01-01", sampai: str | None = None) -> pd.DataFrame:
    """Unduh harga harian BTC-USD dan kembalikan DataFrame rapi.

    Kolom hasil: tanggal, open, high, low, close, volume.
    Melempar exception kalau internet mati / Yahoo berubah, jadi pemanggil
    (app.py) bisa fallback ke CSV lokal.
    """
    akhir = _ke_unix(sampai) if sampai else int(datetime.now(tz=timezone.utc).timestamp())
    if akhir <= _ke_unix(mulai):
        raise ValueError(f"Tanggal 'sampai' harus setelah 'mulai' ({mulai})")
    params = {"interval": "1d", "period1": _ke_unix(mulai), "period2": akhir}
    r = requests.get(URL_YAHOO, params=params, headers=HEADER, timeout=20)
    r.raise_for_status()

    chart = r.json().get("chart") or {}
    # Yahoo membalas {"result": null, "error": {...}} untuk simbol/rentang yang tidak valid; bentuk
    # lain yang pernah muncul adalah {"result": [null]}, yang dulu jatuh sebagai AttributeError.
    hasil = (chart.get("result") or [None])[0]
    if not isinstance(hasil, dict):
        raise ValueError(f"Yahoo tidak mengirim data: {chart.get('error') or 'respons kosong'}")
    if not hasil.get("timestamp"):
        # Rentang tanpa candle sama sekali: kolom timestamp tidak dikirim.
        return pd.DataFrame(columns=["tanggal", "open", "high", "low", "close", "volume"])
    kutipan = ((hasil.get("indicators") or {}).get("quote") or [{}])[0] or {}
    n = len(hasil["timestamp"])
    # Yahoo kadang tidak mengirim satu kolom (misalnya volume); kolom itu diisi kosong
    # alih-alih membuat seluruh unduhan gagal dengan KeyError.
    df = pd.DataFrame(
        {
            "tanggal": pd.to_datetime(hasil["timestamp"], unit="s").normalize(),
            **{k: _sepanjang(kutipan.get(k), n) for k in ("open", "high", "low", "close", "volume")},
        }
    )
    # Yahoo kadang mengirim candle hari yang sama dua kali (00:00 dan jam live); yang terakhir
    # paling baru. Sama seperti hitung_return, ambil baris terakhir per tanggal.
    # Timestamp null dari Yahoo menjadi NaT; baris itu tidak punya tanggal dan tidak boleh ikut disimpan.
    df = (df.dropna(subset=["tanggal", "close"]).sort_values("tanggal", kind="mergesort")
            .drop_duplicates("tanggal", keep="last"))
    for kolom in ["open", "high", "low", "close"]:
        df[kolom] = df[kolom].astype(float).round(2)
    df["volume"] = df["volume"].fillna(0).astype("int64")
    return df.reset_index(drop=True)


def perbarui_csv(path: Path = PATH_CSV, hari_ini: pd.Timestamp | None = None) -> pd.DataFrame:
    """Unduh ulang lalu timpa CSV snapshot di folder data/.

    Candle hari ini (UTC) belum ditutup, jadi angkanya masih berubah. Baris itu tidak ikut disimpan
    supaya snapshot hanya berisi hari yang sudah final.
    """
    hari_ini = pd.Timestamp(hari_ini) if hari_ini is not None else pd.Timestamp.now(tz="UTC").tz_localize(None)
    # Candle hari ini berlabel 00:00, jadi batasnya harus awal hari; "2026-11-09 10:00" tetap membuang candle 9 November.
    if hari_ini.tzinfo is not None:
        # Tanggal candle Yahoo tanpa zona waktu (UTC); "hari ini" versi WIB disamakan dulu ke UTC.
        hari_ini = hari_ini.tz_convert("UTC").tz_localize(None)
    hari_ini = hari_ini.normalize()
    df = ambil_harga_yahoo()
    df = df[df["tanggal"] < hari_ini].reset_index(drop=True)
    if df.empty:
        # Jangan timpa snapshot yang ada dengan file kosong; app.py butuh CSV ini sebagai cadangan.
        raise ValueError("Unduhan harga kosong, CSV lama tidak ditimpa")
    path = Path(path)
    if path.exists():
        # Unduhan yang terpotong (Yahoo kadang hanya mengirim beberapa bulan terakhir) dulu menimpa
        # seluruh riwayat sejak 2020. Riwayat lama dipertahankan; untuk tanggal yang sama, candle
        # baru yang menang karena Yahoo sesekali mengoreksi angka lama.
        lama = pd.read_csv(path)
        lama["tanggal"] = pd.to_datetime(lama["tanggal"], errors="coerce").dt.normalize()
        lama = lama.dropna(subset=["tanggal"])
        df = (pd.concat([lama[df.columns], df], ignore_index=True)
                .drop_duplicates("tanggal", keep="last")
                .sort_values("tanggal", kind="mergesort")
                .reset_index(drop=True))
    df.to_csv(path, index=False)
    return df


if __name__ == "__main__":
    data = perbarui_csv()
    print(f"OK: {len(data)} baris disimpan ke {PATH_CSV}")
    print(data.tail(3).to_string(index=False))
