"""
Tes untuk src/muat_data.py dan bagian parsing src/ambil_harga.py.

Semua tes di sini OFFLINE: CSV dibuat di folder sementara (tmp_path) dan
respons Yahoo dipalsukan, jadi tes tetap jalan walau internet mati.
"""

import pandas as pd
import pytest

from src import ambil_harga
from src.muat_data import muat_berita, muat_harga

KOLOM_BERITA = "tanggal,judul,kategori,penjelasan,sumber_url\n"


def test_muat_harga_diurutkan_dan_tanggal_jadi_datetime(tmp_path):
    csv = tmp_path / "harga.csv"
    csv.write_text(
        "tanggal,open,high,low,close,volume\n"
        "2024-01-03,3,3,3,3,1\n"
        "2024-01-01,1,1,1,1,1\n"
        "2024-01-02,2,2,2,2,1\n"
    )
    df = muat_harga(csv)
    assert pd.api.types.is_datetime64_any_dtype(df["tanggal"])
    assert df["close"].tolist() == [1, 2, 3]
    assert df.index.tolist() == [0, 1, 2]


def test_muat_harga_format_tanggal_campur_zona_waktu(tmp_path):
    csv = tmp_path / "harga.csv"
    csv.write_text(
        "tanggal,close\n"
        "2024-01-01,100\n"
        "2024-01-02 00:00:00+00:00,110\n"
    )
    df = muat_harga(csv)
    assert df["tanggal"].dt.tz is None
    assert df["tanggal"].tolist() == list(pd.to_datetime(["2024-01-01", "2024-01-02"]))


def test_muat_berita_kolom_hilang_langsung_error(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text("tanggal,judul,kategori\n2024-01-01,Tes,geopolitik\n")
    with pytest.raises(ValueError, match="Kolom hilang"):
        muat_berita(csv)


def test_muat_berita_kategori_salah_ketik_ketahuan(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + "2024-01-01,Tes,geopolitk,Salah ketik,\n")
    with pytest.raises(ValueError, match="geopolitk"):
        muat_berita(csv)


def test_muat_berita_tanggal_salah_ketik_sebut_barisnya(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(
        KOLOM_BERITA
        + "2024-01-01,A,geopolitik,Benar,\n"
        + "2024-13-45,B,regulasi,Bulan 13,\n"
    )
    with pytest.raises(ValueError, match=r"baris: \[3\]"):
        muat_berita(csv)


def test_muat_berita_url_kosong_jadi_string_kosong(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(
        KOLOM_BERITA
        + "2024-02-01,B,regulasi,Penjelasan B,\n"
        + "2024-01-01,A,geopolitik,Penjelasan A,https://contoh.id\n"
    )
    df = muat_berita(csv)
    assert df["judul"].tolist() == ["A", "B"]          # urut tanggal
    assert df.loc[1, "sumber_url"] == ""                # bukan NaN


def test_ke_unix_pakai_utc():
    assert ambil_harga._ke_unix("1970-01-02") == 86400


class _ResponsPalsu:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


def test_ambil_harga_yahoo_merapikan_respons(monkeypatch):
    hari = 86400
    data = {
        "chart": {
            "result": [
                {
                    # hari ke-2 dobel, hari ke-3 close kosong (belum ditutup)
                    "timestamp": [0, hari, hari + 60, 2 * hari],
                    "indicators": {
                        "quote": [
                            {
                                "open": [1.111, 2.0, 2.0, 3.0],
                                "high": [1.5, 2.5, 2.5, 3.5],
                                "low": [0.9, 1.9, 1.9, 2.9],
                                "close": [1.234, 2.346, 2.346, None],
                                "volume": [10, None, None, 30],
                            }
                        ]
                    },
                }
            ]
        }
    }
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(data))

    df = ambil_harga.ambil_harga_yahoo("1970-01-01", "1970-01-05")

    assert len(df) == 2                                  # dobel dibuang, close kosong dibuang
    assert df["close"].tolist() == [1.23, 2.35]          # dibulatkan 2 desimal
    assert df["volume"].tolist() == [10, 0]              # volume kosong jadi 0
    assert str(df["volume"].dtype) == "int64"
    assert df["tanggal"].dt.hour.eq(0).all()             # jam dinolkan


def test_perbarui_csv_buang_candle_hari_ini(monkeypatch, tmp_path):
    palsu = pd.DataFrame({"tanggal": pd.to_datetime(["2026-11-07", "2026-11-08", "2026-11-09"]),
                          "open": [1.0, 2.0, 3.0], "high": [1.0, 2.0, 3.0], "low": [1.0, 2.0, 3.0],
                          "close": [1.0, 2.0, 3.0], "volume": [1, 2, 3]})
    monkeypatch.setattr(ambil_harga, "ambil_harga_yahoo", lambda: palsu)
    path = tmp_path / "btc.csv"
    df = ambil_harga.perbarui_csv(path, hari_ini=pd.Timestamp("2026-11-09"))
    assert df["tanggal"].dt.strftime("%Y-%m-%d").tolist() == ["2026-11-07", "2026-11-08"]
    assert pd.read_csv(path)["tanggal"].tolist() == ["2026-11-07", "2026-11-08"]


def test_muat_berita_kategori_kosong_sebut_nomor_baris(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(
        KOLOM_BERITA
        + "2024-01-01,A,geopolitik,Penjelasan A,\n"
        + "2024-01-02,B,,Lupa isi kategori,\n"
    )
    with pytest.raises(ValueError, match=r"Kategori kosong.*\[3\]"):
        muat_berita(csv)


def test_ambil_harga_yahoo_tolak_rentang_terbalik(monkeypatch):
    def jangan_dipanggil(*a, **k):
        raise AssertionError("request tidak boleh dikirim kalau rentang tanggal salah")

    monkeypatch.setattr(ambil_harga.requests, "get", jangan_dipanggil)
    with pytest.raises(ValueError, match="setelah 'mulai'"):
        ambil_harga.ambil_harga_yahoo("2024-05-01", "2024-01-01")


def test_muat_harga_kolom_close_hilang_langsung_error(tmp_path):
    csv = tmp_path / "harga.csv"
    csv.write_text("tanggal,open,high,low,volume\n2024-01-01,1,1,1,1\n")
    with pytest.raises(ValueError, match="close"):
        muat_harga(csv)


def test_muat_berita_terima_path_string(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + "2024-01-01,Tes,geopolitk,Salah ketik,\n")
    # Pesan error memakai nama file; dulu path string membuat AttributeError, bukan ValueError.
    with pytest.raises(ValueError, match="berita.csv"):
        muat_berita(str(csv))


def test_muat_berita_tanpa_kolom_tanggal_pesan_jelas(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text("judul,kategori,penjelasan,sumber_url\nTes,geopolitik,Tanpa tanggal,\n")
    with pytest.raises(ValueError, match=r"Kolom hilang.*tanggal"):
        muat_berita(csv)


def test_ambil_harga_yahoo_respons_error_dan_kosong(monkeypatch):
    galat = {"chart": {"result": None, "error": {"code": "Not Found", "description": "No data found"}}}
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(galat))
    with pytest.raises(ValueError, match="Not Found"):
        ambil_harga.ambil_harga_yahoo("2024-01-01", "2024-01-05")

    tanpa_candle = {"chart": {"result": [{"meta": {}, "indicators": {"quote": [{}]}}], "error": None}}
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(tanpa_candle))
    df = ambil_harga.ambil_harga_yahoo("2024-01-01", "2024-01-05")
    assert df.empty and list(df.columns) == ["tanggal", "open", "high", "low", "close", "volume"]


def test_perbarui_csv_tidak_menimpa_dengan_data_kosong(monkeypatch, tmp_path):
    path = tmp_path / "btc.csv"
    path.write_text("tanggal,close\n2026-11-07,1.0\n")
    kosong = pd.DataFrame(columns=["tanggal", "open", "high", "low", "close", "volume"])
    kosong["tanggal"] = pd.to_datetime(kosong["tanggal"])
    monkeypatch.setattr(ambil_harga, "ambil_harga_yahoo", lambda: kosong)
    with pytest.raises(ValueError, match="tidak ditimpa"):
        ambil_harga.perbarui_csv(path, hari_ini=pd.Timestamp("2026-11-09"))
    assert path.read_text() == "tanggal,close\n2026-11-07,1.0\n"


def test_muat_berita_kategori_dirapikan_spasi_dan_huruf(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + '2024-01-01,A," Geopolitik ",Spasi,\n2024-01-02,B,REGULASI,Kapital,\n')
    df = muat_berita(csv)
    assert df["kategori"].tolist() == ["geopolitik", "regulasi"]


def test_muat_berita_kategori_spasi_saja_dianggap_kosong(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + '2024-01-01,A,"  ",Kosong,\n')
    with pytest.raises(ValueError, match="Kategori kosong"):
        muat_berita(csv)


def test_muat_berita_semua_url_kosong_tanpa_warning(tmp_path):
    import warnings

    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + "2024-01-01,A,geopolitik,Tanpa sumber,\n")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        df = muat_berita(csv)
    assert df["sumber_url"].tolist() == [""]


def test_muat_berita_tanggal_berzona_waktu_jadi_utc(tmp_path):
    from src import deteksi

    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + "2024-03-06T23:00:00+07:00,A,geopolitik,WIB,\n2024-03-09,B,regulasi,Polos,\n")
    df = muat_berita(csv)
    assert df["tanggal"].dt.tz is None
    assert df["tanggal"].dt.strftime("%Y-%m-%d %H:%M").tolist() == ["2024-03-06 16:00", "2024-03-09 00:00"]
    gerak = pd.DataFrame({"tanggal": [pd.Timestamp("2024-03-06")], "arah": ["naik"]})
    assert deteksi.cocokkan_berita(gerak, df)["judul"].tolist() == ["A"]


def test_perbarui_csv_hari_ini_dengan_jam_tetap_buang_candle_berjalan(monkeypatch, tmp_path):
    palsu = pd.DataFrame({"tanggal": pd.to_datetime(["2026-11-08", "2026-11-09"]),
                          "open": [1.0, 2.0], "high": [1.0, 2.0], "low": [1.0, 2.0],
                          "close": [1.0, 2.0], "volume": [1, 2]})
    monkeypatch.setattr(ambil_harga, "ambil_harga_yahoo", lambda: palsu)
    df = ambil_harga.perbarui_csv(tmp_path / "btc.csv", hari_ini=pd.Timestamp("2026-11-09 10:30"))
    assert df["tanggal"].dt.strftime("%Y-%m-%d").tolist() == ["2026-11-08"]


def test_perbarui_csv_hari_ini_berzona_waktu(monkeypatch, tmp_path):
    palsu = pd.DataFrame({"tanggal": pd.to_datetime(["2026-11-08", "2026-11-09"]),
                          "open": [1.0, 2.0], "high": [1.0, 2.0], "low": [1.0, 2.0],
                          "close": [1.0, 2.0], "volume": [1, 2]})
    monkeypatch.setattr(ambil_harga, "ambil_harga_yahoo", lambda: palsu)
    # 9 November 03:00 WIB masih 8 November 20:00 UTC, jadi candle 8 November belum final.
    hari_ini = pd.Timestamp("2026-11-09 03:00", tz="Asia/Jakarta")
    with pytest.raises(ValueError, match="kosong"):
        ambil_harga.perbarui_csv(tmp_path / "btc.csv", hari_ini=hari_ini)
    hari_ini = pd.Timestamp("2026-11-09 08:00", tz="Asia/Jakarta")
    df = ambil_harga.perbarui_csv(tmp_path / "btc.csv", hari_ini=hari_ini)
    assert df["tanggal"].dt.strftime("%Y-%m-%d").tolist() == ["2026-11-08"]


def test_muat_harga_tanggal_dobel_urutan_file_tetap(tmp_path):
    csv = tmp_path / "harga.csv"
    baris = ["tanggal,close"] + [f"2024-01-01,{i + 1}" for i in range(200)]
    csv.write_text("\n".join(baris) + "\n")
    df = muat_harga(csv)
    assert df["close"].tolist() == list(range(1, 201))


def test_muat_harga_baris_rusak_dibuang(tmp_path):
    csv = tmp_path / "harga.csv"
    csv.write_text("tanggal,close\n2024-01-01,100\n2024-01-02,-\nbukan tanggal,105\n2024-01-03,110\n")
    df = muat_harga(csv)
    assert pd.api.types.is_float_dtype(df["close"])
    assert df["close"].tolist() == [100.0, 110.0]


def test_ambil_harga_yahoo_kolom_volume_tidak_dikirim(monkeypatch):
    hari = 86400
    data = {"chart": {"result": [{
        "timestamp": [0, hari],
        "indicators": {"quote": [{"open": [1.0, 2.0], "high": [1.5, 2.5], "low": [0.9, 1.9], "close": [1.2, 2.3]}]},
    }]}}
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(data))
    df = ambil_harga.ambil_harga_yahoo("1970-01-01", "1970-01-05")
    assert df["close"].tolist() == [1.2, 2.3]
    assert df["volume"].tolist() == [0, 0]


def test_ambil_harga_yahoo_candle_dobel_ambil_yang_terbaru(monkeypatch):
    hari = 86400
    data = {"chart": {"result": [{
        "timestamp": [0, hari, hari + 5 * 3600],
        "indicators": {"quote": [{"open": [1.0, 2.0, 2.0], "high": [1.0, 2.0, 2.5], "low": [1.0, 2.0, 1.9],
                                  "close": [1.0, 2.0, 2.4], "volume": [1, 2, 3]}]},
    }]}}
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(data))
    df = ambil_harga.ambil_harga_yahoo("1970-01-01", "1970-01-05")
    assert df["close"].tolist() == [1.0, 2.4]


def test_muat_harga_buang_close_tak_hingga(tmp_path):
    csv = tmp_path / "harga.csv"
    csv.write_text("tanggal,close\n2024-01-01,100\n2024-01-02,inf\n2024-01-03,-inf\n2024-01-04,105\n")
    df = muat_harga(csv)
    assert df["close"].tolist() == [100.0, 105.0]


def test_muat_berita_judul_kosong_ditolak(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + "2024-01-01,A,geopolitik,Ada judul,\n2024-01-02,,geopolitik,Lupa judul,\n")
    with pytest.raises(ValueError, match=r"Judul kosong.*\[3\]"):
        muat_berita(csv)


def test_muat_berita_penjelasan_kosong_jadi_string_kosong(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(KOLOM_BERITA + "2024-01-01,A,geopolitik,,\n2024-01-02,B,geopolitik, Ada isi ,\n")
    df = muat_berita(csv)
    assert df["penjelasan"].tolist() == ["", "Ada isi"]


def test_ambil_harga_yahoo_timestamp_null_dibuang(monkeypatch):
    hari = 86400
    data = {"chart": {"result": [{
        "timestamp": [0, None, 2 * hari],
        "indicators": {"quote": [{"open": [1.0, 2.0, 3.0], "high": [1.0, 2.0, 3.0], "low": [1.0, 2.0, 3.0],
                                  "close": [1.0, 2.0, 3.0], "volume": [1, 2, 3]}]},
    }]}}
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(data))
    df = ambil_harga.ambil_harga_yahoo("1970-01-01", "1970-01-05")
    assert df["close"].tolist() == [1.0, 3.0]
    assert df["tanggal"].notna().all()


def test_muat_berita_url_berspasi_dirapikan(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(
        KOLOM_BERITA
        + "2024-01-01,A,geopolitik,Satu,   \n"
        + '2024-01-02,B,regulasi,Dua," https://contoh.id/b "\n'
    )
    df = muat_berita(csv)
    assert df["sumber_url"].tolist() == ["", "https://contoh.id/b"]


def test_muat_berita_url_tanpa_skema_diberi_https(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(
        KOLOM_BERITA
        + "2024-01-01,A,geopolitik,Satu,www.reuters.com/a\n"
        + "2024-01-02,B,regulasi,Dua,http://contoh.id/b\n"
    )
    df = muat_berita(csv)
    assert df["sumber_url"].tolist() == ["https://www.reuters.com/a", "http://contoh.id/b"]


def test_ambil_harga_yahoo_kolom_kutipan_lebih_pendek(monkeypatch):
    hari = 86400
    data = {"chart": {"result": [{
        "timestamp": [0, hari, 2 * hari],
        "indicators": {"quote": [{
            "open": [1.0, 2.0, 3.0], "high": [1.0, 2.0, 3.0], "low": [1.0, 2.0, 3.0],
            "close": [1.0, 2.0, 3.0], "volume": [10, 20],
        }]},
    }]}}
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(data))
    df = ambil_harga.ambil_harga_yahoo("1970-01-01", "1970-01-05")
    assert df["close"].tolist() == [1.0, 2.0, 3.0]
    assert df["volume"].tolist() == [10, 20, 0]


def test_muat_berita_baris_dobel_dihitung_sekali(tmp_path):
    csv = tmp_path / "berita.csv"
    csv.write_text(
        KOLOM_BERITA
        + "2024-01-10,ETF disetujui,regulasi,SEC setuju,\n"
        + "2024-01-10, ETF disetujui ,Regulasi,Salinan,\n"
        + "2024-01-10,Berita lain,geopolitik,,\n"
    )
    df = muat_berita(csv)
    assert df["judul"].tolist() == ["ETF disetujui", "Berita lain"]
    assert df["penjelasan"].tolist() == ["SEC setuju", ""]


def test_muat_harga_tanggal_berjam_disamakan_ke_hari(tmp_path):
    csv = tmp_path / "harga.csv"
    csv.write_text("tanggal,close\n2024-01-01,100\n2024-01-02 00:00:00,105\n2024-01-02 15:30:00,110\n")
    df = muat_harga(csv)
    assert df["tanggal"].tolist() == list(pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-02"]))
    assert df.drop_duplicates("tanggal", keep="last")["close"].tolist() == [100, 110]


def test_header_csv_dengan_bom_spasi_dan_huruf_besar_tetap_terbaca(tmp_path):
    harga = tmp_path / "harga.csv"
    harga.write_bytes("\ufeffTanggal, Close ,volume\n2024-01-01,100,1\n2024-01-02,110,1\n".encode("utf-8"))
    df = muat_harga(harga)
    assert df["close"].tolist() == [100, 110]
    berita = tmp_path / "berita.csv"
    berita.write_bytes(
        "\ufeffTANGGAL,Judul,Kategori,Penjelasan,Sumber_URL\n2024-01-01,Uji,geopolitik,,\n".encode("utf-8")
    )
    assert muat_berita(berita)["judul"].tolist() == ["Uji"]


@pytest.mark.parametrize("respons", [{"chart": {"result": [None]}}, {"chart": {"result": None, "error": {"code": "x"}}}, {}])
def test_ambil_harga_yahoo_respons_tanpa_hasil_pesan_jelas(monkeypatch, respons):
    monkeypatch.setattr(ambil_harga.requests, "get", lambda *a, **k: _ResponsPalsu(respons))
    with pytest.raises(ValueError, match="Yahoo tidak mengirim data"):
        ambil_harga.ambil_harga_yahoo("1970-01-01", "1970-01-05")


def test_perbarui_csv_tidak_membuang_riwayat_lama(monkeypatch, tmp_path):
    path = tmp_path / "btc.csv"
    path.write_text(
        "tanggal,open,high,low,close,volume\n"
        "2026-11-05,1.0,1.0,1.0,1.0,1\n"
        "2026-11-06,2.0,2.0,2.0,2.0,2\n"
        "2026-11-07,3.0,3.0,3.0,3.5,3\n"
    )
    # Unduhan hanya membawa dua hari, dan mengoreksi candle 7 November.
    baru = pd.DataFrame({"tanggal": pd.to_datetime(["2026-11-07", "2026-11-08"]),
                         "open": [3.0, 4.0], "high": [3.0, 4.0], "low": [3.0, 4.0],
                         "close": [3.0, 4.0], "volume": [3, 4]})
    monkeypatch.setattr(ambil_harga, "ambil_harga_yahoo", lambda: baru)
    df = ambil_harga.perbarui_csv(path, hari_ini=pd.Timestamp("2026-11-09"))
    assert df["tanggal"].dt.strftime("%Y-%m-%d").tolist() == ["2026-11-05", "2026-11-06", "2026-11-07", "2026-11-08"]
    assert df["close"].tolist() == [1.0, 2.0, 3.0, 4.0]
    assert len(pd.read_csv(path)) == 4
