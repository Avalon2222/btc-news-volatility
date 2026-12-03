"""Glosarium istilah volatilitas harga Bitcoin.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'Return harian': (
        'Perubahan harga penutupan dari satu hari ke hari berikutnya, dalam persen.'
    ),
    'Volatilitas': (
        'Seberapa besar harga naik-turun. Di sini diukur dengan simpangan baku return.'
    ),
    'Simpangan baku': (
        'Ukuran sebaran data di sekitar rata-ratanya. Makin besar, makin liar pergerakan harga.'
    ),
    'Z-score': (
        'Berapa simpangan baku sebuah return menjauh dari rata-rata. |z| di atas ambang dianggap pergerakan ekstrem.'
    ),
    'Jendela bergulir': (
        'Jumlah hari ke belakang yang dipakai untuk menghitung rata-rata dan simpangan baku setiap hari.'
    ),
    'Ambang z': (
        'Batas nilai |z| agar sebuah hari ditandai sebagai lonjakan.'
    ),
    'Toleransi': (
        'Selisih hari maksimum antara lonjakan harga dan berita agar keduanya dianggap berhubungan.'
    ),
    'Lonjakan': (
        'Hari dengan return yang tidak biasa menurut ambang z.'
    ),
    'Harga penutupan': (
        'Harga terakhir pada akhir hari (UTC) yang dipakai sebagai harga harian.'
    ),
    'Kategori berita': (
        'Kelompok berita, misalnya regulasi, peretasan, atau adopsi institusi.'
    ),
    'Korelasi bukan sebab': (
        'Berita yang terjadi bersamaan dengan lonjakan belum tentu menjadi penyebabnya.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti
