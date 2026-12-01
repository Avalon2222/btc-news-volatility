"""
Tes untuk src/deteksi.py. Jalankan:  python -m pytest tests/ -v

Pola tiap tes: SIAPKAN data kecil yang bisa dihitung di kepala -> PANGGIL fungsi
-> PERIKSA hasilnya. Kalau nanti kamu mengubah rumus, tes ini yang memberi tahu
apakah ada yang rusak.
"""

import numpy as np
import pandas as pd
import pytest

from src import deteksi
from src.muat_data import muat_berita, muat_harga


def buat_harga(closes, mulai="2024-01-01"):
    """Membuat DataFrame harga mini dari daftar angka close."""
    tanggal = pd.date_range(mulai, periods=len(closes), freq="D")
    return pd.DataFrame({"tanggal": tanggal, "close": closes})


def test_return_harian_sederhana():
    df = deteksi.hitung_return(buat_harga([100, 110, 99]))
    assert pd.isna(df["return_pct"].iloc[0])          # hari pertama tidak punya "kemarin"
    assert df["return_pct"].iloc[1] == pytest.approx(10.0)
    assert df["return_pct"].iloc[2] == pytest.approx(-10.0)


def test_volatilitas_tidak_memasukkan_hari_ini():
    # 10 hari datar (return 0) lalu satu hari lompat 50%.
    harga = [100] * 11 + [150]
    df = deteksi.hitung_volatilitas(buat_harga(harga), jendela=5)
    # Volatilitas di hari lompatan dihitung dari 5 hari SEBELUMNYA (semua 0),
    # jadi harus 0, bukan terpengaruh lompatan itu sendiri.
    assert df["volatilitas_pct"].iloc[-1] == pytest.approx(0.0)


def test_deteksi_menangkap_hari_lompatan():
    # Pasar "tenang": naik turun 1%, lalu tiba-tiba +15%.
    closes = [100]
    for i in range(40):
        closes.append(closes[-1] * (1.01 if i % 2 == 0 else 0.99))
    closes.append(closes[-1] * 1.15)
    hasil = deteksi.deteksi_pergerakan(buat_harga(closes), ambang_z=2.5, jendela=30)
    assert len(hasil) == 1
    assert hasil["arah"].iloc[0] == "naik"
    assert hasil["tanggal"].iloc[0] == pd.Timestamp("2024-01-01") + pd.Timedelta(days=41)


def test_ambang_lebih_tinggi_lebih_sedikit_titik():
    harga = muat_harga()
    sedikit = deteksi.deteksi_pergerakan(harga, ambang_z=3.5)
    banyak = deteksi.deteksi_pergerakan(harga, ambang_z=2.0)
    assert len(sedikit) < len(banyak)


def test_cocokkan_berita_dalam_toleransi():
    pergerakan = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-01-10", "2024-06-01"]),
        "return_pct": [5.0, -6.0],
        "arah": ["naik", "turun"],
    })
    berita = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-01-11"]),   # selisih 1 hari dari pergerakan pertama
        "judul": ["ETF disetujui"],
        "kategori": ["regulasi"],
        "penjelasan": ["SEC setuju"],
        "sumber_url": ["https://contoh.org"],
    })
    hasil = deteksi.cocokkan_berita(pergerakan, berita, toleransi_hari=1)
    assert hasil["judul"].iloc[0] == "ETF disetujui"
    assert hasil["selisih_hari"].iloc[0] == 1
    assert hasil["judul"].iloc[1] == "Penyebab belum tercatat"   # jujur kalau tidak ada
    assert hasil["kategori"].iloc[1] == "belum tercatat"


def test_dataset_berita_valid():
    berita = muat_berita()      # muat_berita() melempar error kalau kategori salah ketik
    assert len(berita) >= 50
    assert berita["tanggal"].is_monotonic_increasing
    assert berita["judul"].str.len().min() > 5


def test_ringkasan_data_asli():
    harga = muat_harga()
    berita = muat_berita()
    pergerakan = deteksi.cocokkan_berita(deteksi.deteksi_pergerakan(harga), berita)
    r = deteksi.ringkasan(pergerakan)
    assert r["total"] == r["naik"] + r["turun"]
    assert 0 <= r["persen_terjelaskan"] <= 100
    assert r["terjelaskan"] > r["total"] / 2       # mayoritas titik punya penjelasan


def test_pasar_datar_tidak_menghasilkan_titik():
    # Harga sama terus: return 0, volatilitas 0 -> z-score tidak terdefinisi,
    # jadi tidak boleh ada hari yang dianggap signifikan (dan tidak boleh error).
    hasil = deteksi.deteksi_pergerakan(buat_harga([100] * 50), ambang_z=2.5, jendela=30)
    assert hasil.empty


def test_deteksi_arah_turun():
    closes = [100]
    for i in range(40):
        closes.append(closes[-1] * (1.01 if i % 2 == 0 else 0.99))
    closes.append(closes[-1] * 0.85)   # crash 15%
    hasil = deteksi.deteksi_pergerakan(buat_harga(closes), ambang_z=2.5, jendela=30)
    assert len(hasil) == 1
    assert hasil["arah"].iloc[0] == "turun"
    assert hasil["z_score"].iloc[0] < 0


def test_cocokkan_berita_tanpa_dataset():
    pergerakan = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-01-10"]),
        "return_pct": [5.0],
        "arah": ["naik"],
    })
    berita = pd.DataFrame(columns=["tanggal", "judul", "kategori", "penjelasan", "sumber_url"])
    hasil = deteksi.cocokkan_berita(pergerakan, berita)
    assert hasil["judul"].iloc[0] == "Penyebab belum tercatat"
    assert hasil["sumber_url"].iloc[0] == ""


def test_cocokkan_berita_memilih_yang_terdekat():
    pergerakan = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-03-05"]),
        "return_pct": [-7.0],
        "arah": ["turun"],
    })
    berita = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-03-04", "2024-03-05"]),
        "judul": ["Berita kemarin", "Berita hari ini"],
        "kategori": ["makro", "regulasi"],
        "penjelasan": ["a", "b"],
        "sumber_url": ["https://a.org", "https://b.org"],
    })
    hasil = deteksi.cocokkan_berita(pergerakan, berita, toleransi_hari=1)
    assert hasil["judul"].iloc[0] == "Berita hari ini"
    assert hasil["selisih_hari"].iloc[0] == 0


def test_ringkasan_kosong():
    r = deteksi.ringkasan(pd.DataFrame())
    assert r == {"total": 0, "naik": 0, "turun": 0, "terjelaskan": 0, "persen_terjelaskan": 0.0}


def test_z_score_pasar_datar_jadi_nan_bukan_inf():
    # Harga tidak bergerak sama sekali -> volatilitas 0. Z-score harus NaN,
    # bukan inf, supaya hari itu tidak ikut terdeteksi sebagai lonjakan.
    df = deteksi.hitung_z_score(buat_harga([100] * 8), jendela=3)
    assert not df["z_score"].isin([float("inf"), float("-inf")]).any()
    assert df["z_score"].iloc[4:].isna().all()


def test_z_score_sama_dengan_return_dibagi_volatilitas():
    df = deteksi.hitung_z_score(buat_harga([100, 102, 99, 101, 120]), jendela=3)
    baris = df.iloc[-1]
    assert baris["z_score"] == pytest.approx(baris["return_pct"] / baris["volatilitas_pct"])
    assert baris["z_score"] > 2.5  # lompatan ~19% jauh di atas gejolak normal


def test_z_score_mengurutkan_tanggal_dulu():
    acak = buat_harga([100, 102, 99, 101, 120]).sample(frac=1, random_state=0)
    df = deteksi.hitung_z_score(acak, jendela=3)
    assert df["tanggal"].is_monotonic_increasing
    assert df["close"].iloc[-1] == 120


def test_isi_kosong_hanya_baris_tanpa_berita():
    df = pd.DataFrame({"tanggal": pd.to_datetime(["2024-03-05", "2024-03-06"]),
                       "judul": ["ETF disetujui", None], "kategori": ["regulasi", None],
                       "penjelasan": ["Ada beritanya.", None], "sumber_url": ["https://contoh", None]})
    hasil = deteksi._isi_kosong(df)
    assert hasil.loc[0, "judul"] == "ETF disetujui" and hasil.loc[0, "sumber_url"] == "https://contoh"
    assert hasil.loc[1, "judul"] == "Penyebab belum tercatat"
    assert hasil.loc[1, "kategori"] == "belum tercatat"
    assert "LATIHAN.md" in hasil.loc[1, "penjelasan"]
    assert hasil.loc[1, "sumber_url"] == ""


def test_cocokkan_berita_abaikan_tanggal_berita_rusak():
    """Satu berita bertanggal kosong tidak boleh membuat berita lain ikut tidak cocok."""
    pergerakan = pd.DataFrame({"tanggal": pd.to_datetime(["2024-03-05"]), "return_pct": [8.0], "arah": ["naik"]})
    berita = pd.DataFrame({
        "tanggal": pd.to_datetime([None, "2024-03-05"]),
        "judul": ["Tanpa tanggal", "ETF disetujui"],
        "kategori": ["makro", "regulasi"],
        "penjelasan": ["a", "b"],
        "sumber_url": ["", "https://b.org"],
    })
    hasil = deteksi.cocokkan_berita(pergerakan, berita)
    assert hasil["judul"].iloc[0] == "ETF disetujui"


def test_cocokkan_berita_semua_tanggal_rusak():
    pergerakan = pd.DataFrame({"tanggal": pd.to_datetime(["2024-03-05"]), "return_pct": [8.0], "arah": ["naik"]})
    berita = pd.DataFrame({"tanggal": pd.to_datetime([None]), "judul": ["x"], "kategori": ["makro"],
                           "penjelasan": ["a"], "sumber_url": [""]})
    hasil = deteksi.cocokkan_berita(pergerakan, berita)
    assert hasil["kategori"].iloc[0] == "belum tercatat"


def test_ringkasan_tanpa_kolom_kategori():
    """Pergerakan yang belum dicocokkan dengan berita tetap bisa diringkas."""
    pergerakan = pd.DataFrame({"arah": ["naik", "turun", "turun"]})
    r = deteksi.ringkasan(pergerakan)
    assert r == {"total": 3, "naik": 1, "turun": 2, "terjelaskan": 0, "persen_terjelaskan": 0.0}


def test_jendela_pendek_mulai_mendeteksi_lebih_awal():
    closes = [100 + (i % 2) for i in range(12)] + [130]
    harga = buat_harga(closes)
    # Dengan jendela 30 hari, 13 hari data belum cukup untuk punya volatilitas sama sekali.
    assert deteksi.deteksi_pergerakan(harga, jendela=30).empty
    pendek = deteksi.deteksi_pergerakan(harga, jendela=5)
    assert pendek["tanggal"].tolist() == [harga["tanggal"].iloc[-1]]
    assert pendek["arah"].iloc[0] == "naik"


def test_hitung_return_tidak_mengubah_dataframe_asli():
    harga = buat_harga([100, 110, 99])[::-1]          # sengaja terbalik
    salinan = harga.copy()
    hasil = deteksi.hitung_return(harga)
    pd.testing.assert_frame_equal(harga, salinan)
    assert hasil["tanggal"].is_monotonic_increasing
    assert hasil["return_pct"].iloc[1:].round(6).tolist() == [10.0, -10.0]


def test_hitung_volatilitas_hitung_return_sendiri_bila_belum_ada():
    harga = buat_harga([100 + i for i in range(10)])
    hasil = deteksi.hitung_volatilitas(harga, jendela=3)
    assert "return_pct" in hasil.columns
    # Butuh 3 return + geser 1 hari: baris ke-0..3 belum punya volatilitas.
    assert hasil["volatilitas_pct"].iloc[:4].isna().all()
    assert hasil["volatilitas_pct"].iloc[4:].notna().all()


def test_data_asli_punya_titik_naik_dan_turun():
    harga = muat_harga()
    pergerakan = deteksi.deteksi_pergerakan(harga)
    assert {"naik", "turun"} <= set(pergerakan["arah"])
    assert (pergerakan["z_score"].abs() >= deteksi.AMBANG_Z_DEFAULT).all()
    # Tanggal pergerakan selalu ada di data harga, tidak ada tanggal karangan.
    assert set(pergerakan["tanggal"]) <= set(harga["tanggal"])


@pytest.mark.parametrize("jendela", [0, 1])
def test_jendela_terlalu_kecil_ditolak(jendela):
    # std dari 1 angka selalu NaN, jadi z-score-nya kosong semua tanpa peringatan.
    with pytest.raises(ValueError, match="jendela minimal 2"):
        deteksi.hitung_volatilitas(buat_harga([100, 101, 102]), jendela=jendela)


def test_return_buang_tanggal_dobel():
    df = pd.DataFrame({"tanggal": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-02", "2024-01-03"]),
                       "close": [100, 105, 110, 121]})
    hasil = deteksi.hitung_return(df)
    assert len(hasil) == 3
    assert hasil["return_pct"].iloc[1] == pytest.approx(10.0)   # pakai baris terakhir (110)
    assert hasil["return_pct"].iloc[2] == pytest.approx(10.0)


@pytest.mark.parametrize("ambang", [0, -1])
def test_ambang_z_harus_positif(ambang):
    with pytest.raises(ValueError, match="ambang_z"):
        deteksi.deteksi_pergerakan(buat_harga([100] * 40), ambang_z=ambang)


def test_hitung_return_buang_tanggal_kosong():
    df = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-01-01", None, "2024-01-02"]),
        "close": [100.0, 5.0, 110.0],
    })
    hasil = deteksi.hitung_return(df)
    assert len(hasil) == 2
    assert hasil["tanggal"].notna().all()
    assert hasil["return_pct"].iloc[1] == pytest.approx(10.0)


def test_ringkasan_kategori_kosong_tidak_terjelaskan():
    pergerakan = pd.DataFrame({
        "arah": ["naik", "turun", "naik"],
        "kategori": ["regulasi", None, "belum tercatat"],
    })
    r = deteksi.ringkasan(pergerakan)
    assert r["terjelaskan"] == 1
    assert r["persen_terjelaskan"] == pytest.approx(33.3)


def test_close_kosong_atau_nol_tidak_jadi_return_tak_hingga():
    df = pd.DataFrame({
        "tanggal": pd.date_range("2024-01-01", periods=5),
        "close": [100.0, 0.0, 110.0, None, 121.0],
    })
    hasil = deteksi.hitung_return(df)
    assert list(hasil["tanggal"].dt.day) == [1, 3, 5]
    assert hasil["return_pct"].iloc[1:].round(6).tolist() == [10.0, 10.0]
    assert np.isfinite(hasil["return_pct"].iloc[1:]).all()


def test_cocokkan_berita_berjam_dihitung_per_hari_kalender():
    # Berita malam hari setelah pergerakan tetap terhitung selisih 1 hari, bukan 1,96 hari.
    pergerakan = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-03-05"]),
        "return_pct": [8.0],
        "arah": ["naik"],
    })
    berita = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-03-06 23:00"]),
        "judul": ["Pengumuman malam"],
        "kategori": ["regulasi"],
        "penjelasan": ["a"],
        "sumber_url": [""],
    })
    hasil = deteksi.cocokkan_berita(pergerakan, berita, toleransi_hari=1)
    assert hasil["judul"].iloc[0] == "Pengumuman malam"
    assert hasil["selisih_hari"].iloc[0] == 1


def test_cocokkan_berita_index_dobel_tidak_saling_timpa():
    # Gabungan dua hasil deteksi lewat pd.concat punya label index dobel.
    a = pd.DataFrame({"tanggal": pd.to_datetime(["2024-03-05"]), "return_pct": [8.0], "arah": ["naik"]})
    b = pd.DataFrame({"tanggal": pd.to_datetime(["2024-09-01"]), "return_pct": [-9.0], "arah": ["turun"]})
    pergerakan = pd.concat([a, b])
    berita = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-03-05"]),
        "judul": ["ETF disetujui"],
        "kategori": ["regulasi"],
        "penjelasan": ["a"],
        "sumber_url": [""],
    })
    hasil = deteksi.cocokkan_berita(pergerakan, berita)
    assert hasil["judul"].tolist() == ["ETF disetujui", "Penyebab belum tercatat"]
    assert hasil.index.tolist() == [0, 0]


@pytest.mark.parametrize("toleransi", [-1, float("nan")])
def test_toleransi_hari_negatif_ditolak(toleransi):
    # Sebelumnya toleransi negatif diam-diam membuat semua pergerakan "belum tercatat".
    pergerakan = pd.DataFrame({"tanggal": pd.to_datetime(["2024-03-05"]), "return_pct": [8.0], "arah": ["naik"]})
    with pytest.raises(ValueError, match="toleransi_hari"):
        deteksi.cocokkan_berita(pergerakan, pd.DataFrame(), toleransi_hari=toleransi)


def test_return_konstan_tidak_dianggap_signifikan():
    # Naik tepat 1% tiap hari: volatilitas sebenarnya nol, sisa pembulatan tidak boleh jadi z-score raksasa.
    df = pd.DataFrame({"tanggal": pd.date_range("2024-01-01", periods=80),
                       "close": [100 * 1.01 ** i for i in range(80)]})
    assert deteksi.deteksi_pergerakan(df).empty
    assert deteksi.hitung_z_score(df)["z_score"].isna().all()


def test_muat_berita_tanggal_sama_tetap_urutan_csv(tmp_path):
    baris = [{"tanggal": f"2024-01-0{i % 3 + 1}", "judul": f"J{i:02d}", "kategori": "geopolitik",
              "penjelasan": "x", "sumber_url": ""} for i in range(60)]
    path = tmp_path / "berita.csv"
    pd.DataFrame(baris).to_csv(path, index=False)
    df = muat_berita(path)
    hari_pertama = df[df["tanggal"] == "2024-01-01"]["judul"].tolist()
    assert hari_pertama == sorted(hari_pertama)


def test_return_buang_close_tak_hingga():
    df = pd.DataFrame({"tanggal": pd.date_range("2024-01-01", periods=4), "close": [100.0, np.inf, 110.0, 121.0]})
    hasil = deteksi.hitung_return(df)
    assert len(hasil) == 3
    assert np.isfinite(hasil["return_pct"].dropna()).all()
    assert hasil["return_pct"].iloc[1] == pytest.approx(10.0)


def test_jendela_harus_bilangan_bulat():
    df = pd.DataFrame({"tanggal": pd.date_range("2024-01-01", periods=10), "close": range(100, 110)})
    for salah in (2.5, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="bilangan bulat"):
            deteksi.hitung_volatilitas(df, salah)
    for benar in (3.0, np.int64(3)):
        hasil = deteksi.hitung_volatilitas(df, benar)
        assert hasil["volatilitas_pct"].notna().sum() == 6


def test_cocokkan_berita_tanggal_berzona_waktu_tidak_error():
    # Berita yang dibuat langsung (tidak lewat muat_berita) bisa membawa zona waktu.
    pergerakan = pd.DataFrame({"tanggal": pd.to_datetime(["2024-03-05"]), "close": [1.0],
                               "return_pct": [5.0], "arah": ["naik"]})
    berita = pd.DataFrame({"tanggal": pd.to_datetime(["2024-03-06T01:00:00+07:00"]),
                           "judul": ["ETF disetujui"], "kategori": ["regulasi"],
                           "penjelasan": [""], "sumber_url": [""]})
    hasil = deteksi.cocokkan_berita(pergerakan, berita)
    assert hasil.loc[0, "judul"] == "ETF disetujui"
    assert hasil.loc[0, "selisih_hari"] == 0   # 01:00 WIB = 5 Maret 18:00 UTC

    # Pergerakan berzona waktu juga diterima.
    pergerakan["tanggal"] = pergerakan["tanggal"].dt.tz_localize("UTC")
    assert deteksi.cocokkan_berita(pergerakan, berita).loc[0, "judul"] == "ETF disetujui"


def test_cocokkan_berita_lewati_berita_tanpa_judul():
    pergerakan = pd.DataFrame({"tanggal": pd.to_datetime(["2024-01-10"]), "return_pct": [5.0], "arah": ["naik"]})
    berita = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-01-10", "2024-01-11"]),
        "judul": [None, "ETF disetujui"],
        "kategori": ["regulasi", "regulasi"],
        "penjelasan": ["", "SEC setuju"],
        "sumber_url": ["", "https://contoh.org"],
    })
    hasil = deteksi.cocokkan_berita(pergerakan, berita, toleransi_hari=1)
    assert hasil["judul"].iloc[0] == "ETF disetujui"
    assert hasil["selisih_hari"].iloc[0] == 1


def test_volatilitas_return_sudah_ada_tetap_urut_tanggal():
    urut = deteksi.hitung_return(buat_harga([100, 102, 99, 101, 120, 118]))
    acak = urut.sample(frac=1, random_state=1)
    hasil = deteksi.hitung_volatilitas(acak, jendela=3)
    assert hasil["tanggal"].is_monotonic_increasing
    pembanding = deteksi.hitung_volatilitas(urut, jendela=3)
    assert hasil["volatilitas_pct"].tolist()[3:] == pytest.approx(pembanding["volatilitas_pct"].tolist()[3:], nan_ok=True)


def test_hitung_return_close_berupa_teks_tetap_dihitung():
    df = buat_harga(["100", "110", "-", "99"])
    hasil = deteksi.hitung_return(df)
    assert hasil["close"].tolist() == [100.0, 110.0, 99.0]
    assert hasil["return_pct"].iloc[1] == pytest.approx(10.0)


def test_per_hari_dalam_minggu_tujuh_hari_dan_arah():
    pergerakan = pd.DataFrame({
        # 2024-01-01 Senin, 2024-01-06 Sabtu, 2024-01-07 Minggu
        "tanggal": pd.to_datetime(["2024-01-01", "2024-01-08", "2024-01-06", "2024-01-07"]),
        "arah": ["naik", "turun", "turun", "naik"],
    })
    hasil = deteksi.per_hari_dalam_minggu(pergerakan)
    assert list(hasil["hari"]) == deteksi.NAMA_HARI
    senin = hasil.iloc[0]
    assert (senin["naik"], senin["turun"], senin["total"]) == (1, 1, 2)
    assert hasil.loc[5, "turun"] == 1 and hasil.loc[6, "naik"] == 1
    assert int(hasil["total"].sum()) == 4


def test_per_hari_dalam_minggu_kosong():
    hasil = deteksi.per_hari_dalam_minggu(pd.DataFrame({"tanggal": pd.Series([], dtype="datetime64[ns]"), "arah": []}))
    assert list(hasil["total"]) == [0] * 7


def test_tambah_return_lanjutan_berlanjut_dan_kosong():
    harga = buat_harga([100, 110, 121, 100, 100, 100, 100, 88])  # 2024-01-01 .. 2024-01-08
    titik = pd.DataFrame({"tanggal": pd.to_datetime(["2024-01-01", "2024-01-07"])})
    hasil = deteksi.tambah_return_lanjutan(titik, harga, hari=(1, 7))
    assert hasil["lanjut_1h_pct"].iloc[0] == pytest.approx(10.0)
    assert hasil["lanjut_7h_pct"].iloc[0] == pytest.approx(-12.0)
    assert hasil["lanjut_1h_pct"].iloc[1] == pytest.approx(-12.0)
    assert np.isnan(hasil["lanjut_7h_pct"].iloc[1])  # 7 hari sesudahnya belum ada data


def test_tambah_return_lanjutan_tanggal_berzona():
    harga = buat_harga([100, 50])
    titik = pd.DataFrame({"tanggal": pd.to_datetime(["2024-01-01"]).tz_localize("UTC")})
    assert deteksi.tambah_return_lanjutan(titik, harga, hari=(1,))["lanjut_1h_pct"].iloc[0] == pytest.approx(-50.0)


def test_berlanjut_atau_berbalik_per_kategori():
    harga = buat_harga([100, 110, 120, 90, 80, 70, 60])
    titik = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-07"]),
        "return_pct": [10.0, 9.1, -25.0, -14.3],
        "kategori": ["regulasi", "regulasi", "hack", "hack"],
    })
    hasil = deteksi.berlanjut_atau_berbalik(titik, harga, hari=1).set_index("kategori")
    # 2 Jan naik lalu naik lagi (berlanjut); 3 Jan naik lalu turun (berbalik); 4 Jan turun lalu turun (berlanjut).
    # 7 Jan adalah hari terakhir data, jadi belum bisa dinilai.
    assert hasil.loc["regulasi", "berlanjut"] == 1 and hasil.loc["regulasi", "berbalik"] == 1
    assert hasil.loc["regulasi", "persen_berlanjut"] == pytest.approx(50.0)
    assert hasil.loc["hack", "berlanjut"] == 1 and hasil.loc["hack", "berbalik"] == 0


def test_berlanjut_atau_berbalik_kosong_dan_hari_tidak_sah():
    harga = buat_harga([100, 110])
    assert deteksi.berlanjut_atau_berbalik(pd.DataFrame(columns=["tanggal", "return_pct"]), harga).empty
    with pytest.raises(ValueError):
        deteksi.berlanjut_atau_berbalik(pd.DataFrame(columns=["tanggal", "return_pct"]), harga, hari=0)


def test_rekor_beruntun_naik_dan_turun():
    # Return: +, +, +, -, -, 0, +
    harga = buat_harga([100, 101, 102, 104, 100, 96, 96, 97])
    rekor = deteksi.rekor_beruntun(harga)
    assert rekor["naik"]["hari"] == 3
    assert rekor["naik"]["mulai"] == pd.Timestamp("2024-01-02")
    assert rekor["naik"]["total_pct"] == pytest.approx(4.0)
    assert rekor["turun"]["hari"] == 2
    assert rekor["turun"]["selesai"] == pd.Timestamp("2024-01-06")
    assert rekor["turun"]["total_pct"] == pytest.approx(-7.6923, abs=1e-3)


def test_rekor_beruntun_tanpa_hari_turun():
    rekor = deteksi.rekor_beruntun(buat_harga([100, 110, 120]))
    assert rekor["naik"]["hari"] == 2 and rekor["turun"] is None
    assert deteksi.rekor_beruntun(buat_harga([100])) == {"naik": None, "turun": None}


def test_temuan_cepat_titik():
    titik = pd.DataFrame({
        "tanggal": pd.to_datetime(["2024-03-01", "2024-03-05", "2024-04-10"]),
        "return_pct": [12.0, -15.5, -8.0],
        "arah": ["naik", "turun", "turun"],
        "kategori": ["etf", "hack", "belum tercatat"],
    })
    kalimat = deteksi.temuan_cepat(titik)
    assert kalimat[0] == "3 hari ekstrem: 2 turun dan 1 naik; 67% sudah punya berita pendamping."
    assert kalimat[1] in {"Penyebab yang paling sering tercatat: etf (1 kali).", "Penyebab yang paling sering tercatat: hack (1 kali)."}
    berlabel = deteksi.temuan_cepat(titik, label=str.upper)
    assert berlabel[1].split(": ")[1] in {"ETF (1 kali).", "HACK (1 kali)."}
    assert kalimat[2] == "Gerakan terbesar: -15.5% pada 05-03-2024."
    assert deteksi.temuan_cepat(titik.iloc[0:0]) == []
