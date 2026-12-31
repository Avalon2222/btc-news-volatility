"""
app.py - Bitcoin vs Berita Dunia
=================================
Jalankan dengan:   streamlit run app.py

Alur besar file ini (baca dari atas ke bawah):
  1. Import + konfigurasi halaman + warna
  2. Muat data (harga BTC + berita) dengan cache
  3. Sidebar: rentang tanggal, ambang deteksi, filter kategori
  4. Deteksi pergerakan signifikan -> cocokkan dengan berita
  5. Tampilkan: kartu angka -> tab chart / daftar titik / statistik / berita / cara kerja

Catatan gaya: tiap bagian punya komentar "APA" dan "KENAPA". Istilah asing?
Cek docs/BELAJAR.md.
"""

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import (
    aksesibel, cuplikan, deteksi, dua_periode, ekspor_excel, glosarium, halaman_cetak, kamus_data, kesegaran,
    klasemen, konsentrasi, korelasi, laporan, mulai_cepat, paket_data, panduan, pencarian, penyaring, sebaran,
    sitasi, tabel_silang, tautan, tren_periode,
)
from src.ambil_harga import perbarui_csv
from src.muat_data import muat_berita, muat_harga

# ----------------------------------------------------------------------------
# 0. KONFIGURASI HALAMAN & WARNA
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Bitcoin vs Berita Dunia", page_icon="₿", layout="wide")

# Satu kategori = satu warna + satu bentuk marker. Urutannya TETAP supaya warna
# tidak berubah saat kategori difilter. Bentuk marker membantu pembaca buta warna.
KATEGORI = {
    "trump_politik_as": {"label": "Trump & politik AS", "warna": "#eb6834", "simbol": "circle"},
    "the_fed_makro":    {"label": "The Fed & makroekonomi", "warna": "#1baf7a", "simbol": "diamond"},
    "geopolitik":       {"label": "Geopolitik", "warna": "#eda100", "simbol": "square"},
    "regulasi":         {"label": "Regulasi kripto", "warna": "#e87ba4", "simbol": "triangle-up"},
    "kripto_internal":  {"label": "Internal kripto (bursa, ETF, halving)", "warna": "#6250d6", "simbol": "star"},
    "belum tercatat":   {"label": "Penyebab belum tercatat", "warna": "#9a9892", "simbol": "x"},
}
WARNA_HARGA = "#2a78d6"
WARNA_NAIK, WARNA_TURUN = "#1baf7a", "#e34948"
TEMPLATE = "plotly_white"


def rapikan(fig: go.Figure, tinggi: int = 420) -> go.Figure:
    """Gaya seragam semua grafik: grid tipis, margin kecil, legenda di atas."""
    fig.update_layout(
        template=TEMPLATE,
        height=tinggi,
        margin=dict(l=10, r=20, t=70, b=10),
        title=dict(y=0.98, yanchor="top", x=0, xanchor="left", font=dict(size=15)),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None),
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif"),
        hoverlabel=dict(bgcolor="white", font_size=13),
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#eceae5", zeroline=False)
    return fig


def label_kategori(k: str) -> str:
    return KATEGORI.get(k, KATEGORI["belum tercatat"])["label"]


def format_usd(x: float) -> str:
    return f"${x:,.0f}"


# ----------------------------------------------------------------------------
# 1. MUAT DATA (dengan cache supaya tidak baca CSV tiap klik)
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Memuat semua berkas data…")
def muat_tabel_pencarian():
    """Semua berkas tabel di data/ sebagai teks, dimuat sekali untuk kotak 🔍 Cari di semua data."""
    return pencarian.muat_semua()


@st.cache_data(show_spinner="Memuat berkas data berwaktu…")
def muat_tabel_periode():
    """Berkas data yang punya kolom waktu, dimuat sekali untuk 📆 Bandingkan dua periode dan 📈 Tren per periode."""
    return dua_periode.muat_berkas_waktu()

@st.cache_data(show_spinner="Memuat berkas data berkategori…")
def muat_tabel_klasemen():
    """Berkas data yang punya kolom kategori, dimuat sekali untuk 🏆 Klasemen."""
    return klasemen.muat_berkas_kategori()


@st.cache_data(show_spinner="Memuat berkas data untuk disaring…")
def muat_tabel_penyaring():
    """Berkas data yang punya kolom yang bisa disaring, dimuat sekali untuk 🎛️ Saring tabel per kolom."""
    return penyaring.muat_berkas_tabel()

@st.cache_data(show_spinner="Memuat berkas data untuk tabel silang…")
def muat_tabel_silang():
    """Berkas data yang punya minimal dua sumbu kategori, dimuat sekali untuk 🧮 Tabel silang."""
    return tabel_silang.muat_berkas_silang()


@st.cache_data(show_spinner="Memuat berkas data untuk korelasi…")
def muat_tabel_korelasi():
    """Berkas data yang punya pasangan kolom angka, dimuat sekali untuk 🔗 Korelasi dua kolom."""
    return korelasi.muat_berkas_korelasi()


@st.cache_data(show_spinner="Memuat berkas data untuk sebaran…")
def muat_tabel_sebaran():
    """Berkas data yang punya kolom angka, dimuat sekali untuk 📐 Sebaran & pencilan."""
    return sebaran.muat_berkas_sebaran()


@st.cache_data(show_spinner="Menyiapkan paket data…")
def muat_paket_data(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + ZIP paket data; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    isi = paket_data.daftar_isi()
    return isi, paket_data.buat_zip(isi)


@st.cache_data(show_spinner="Memuat berkas data untuk dicetak…")
def muat_tabel_cetak(tanda: tuple) -> dict[str, pd.DataFrame]:
    """Semua berkas tabel di data/ untuk 🖨️ Halaman cetak; ``tanda`` berubah begitu isi foldernya berubah."""
    return ekspor_excel.muat_tabel_semua()


@st.cache_data(show_spinner="Menyusun halaman cetak…", max_entries=20)
def susun_halaman_cetak(tanda: tuple, berkas: str, kolom: tuple[str, ...], baris: int, tanggal) -> str:
    """HTML halaman cetak; disimpan supaya ringkasan kolomnya tidak dihitung ulang di setiap klik."""
    return halaman_cetak.buat_html(berkas, muat_tabel_cetak(tanda)[berkas], list(kolom), baris, tanggal)


@st.cache_data(show_spinner="Menyusun buku kerja Excel…")
def muat_ekspor_excel(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + buku kerja Excel semua tabel; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    tabel = ekspor_excel.muat_tabel_semua()
    return ekspor_excel.daftar_isi(tabel), ekspor_excel.buat_excel(tabel)


@st.cache_data(show_spinner="Menyusun kamus data…")
def muat_kamus_data():
    """Ringkasan setiap kolom di semua berkas data, dibuat sekali untuk 📒 Kamus data."""
    return kamus_data.buat_kamus()


@st.cache_data
def _muat_semua():
    return muat_harga(), muat_berita()


harga_semua, berita_semua = _muat_semua()

# ----------------------------------------------------------------------------
# 2. SIDEBAR
# ----------------------------------------------------------------------------
with st.sidebar:
    # APA: nilai awal filter bisa datang dari URL, dibaca sekali per sesi. MENGAPA: tautan yang dibagikan
    # membuka tampilan yang sama, dan URL rusak cukup diabaikan.
    if "params_awal" not in st.session_state:
        st.session_state.params_awal = st.query_params.to_dict()
    params_url = st.session_state.params_awal

    st.header("⚙️ Pengaturan")

    tgl_min, tgl_maks = harga_semua["tanggal"].min().date(), harga_semua["tanggal"].max().date()
    rentang = st.slider(
        "Rentang tanggal",
        min_value=tgl_min, max_value=tgl_maks,
        value=(date(2024, 1, 1), tgl_maks),
        format="MMM YYYY",
        help="Geser untuk zoom ke periode tertentu. Deteksi tetap dihitung dari seluruh data.",
    )

    st.subheader("Detection")
    ambang_z = st.slider(
        "Ambang z-score |z| ≥", 1.5, 4.0, tautan.baca_angka(params_url, "z", 1.5, 4.0, deteksi.AMBANG_Z_DEFAULT), 0.1,
        help="Berapa kali lipat dari gejolak normal supaya sebuah hari dianggap signifikan. "
             "Makin kecil, makin banyak titik.",
    )
    jendela = st.slider(
        "Jendela volatilitas (hari)", 10, 90, tautan.baca_angka(params_url, "jendela", 10, 90, deteksi.JENDELA_DEFAULT), 5,
        help="Berapa hari ke belakang untuk mengukur 'gejolak normal'.",
    )
    toleransi = st.slider(
        "Toleransi tanggal berita (± hari)", 0, 3,
        tautan.baca_angka(params_url, "toleransi", 0, 3, deteksi.TOLERANSI_HARI_DEFAULT),
        help="Berita boleh selisih berapa hari dari tanggal pergerakan. Pasar kripto 24 jam, "
             "berita malam di AS sering baru terlihat di candle esok hari (UTC).",
    )

    st.subheader("Display")
    kategori_pilih = st.multiselect(
        "Kategori penyebab",
        options=list(KATEGORI.keys()),
        default=tautan.baca_daftar(params_url, "kategori", list(KATEGORI.keys()), list(KATEGORI.keys())),
        format_func=label_kategori,
    )
    skala_log = st.toggle("Log scale", value=tautan.baca_saklar(params_url, "log", False),
                          help="Berguna kalau rentang panjang: kenaikan 7k→70k kelihatan proporsional.")
    # APA: filter aktif ditulis ke URL. MENGAPA: alamat halaman bisa disalin untuk membagikan tampilan ini;
    # nilai bawaan tidak ditulis supaya tautan tetap pendek.
    nilai_url = {"z": ambang_z, "jendela": jendela, "toleransi": toleransi, "kategori": kategori_pilih, "log": skala_log}
    bawaan_url = {"z": deteksi.AMBANG_Z_DEFAULT, "jendela": deteksi.JENDELA_DEFAULT, "toleransi": deteksi.TOLERANSI_HARI_DEFAULT,
                  "kategori": list(KATEGORI.keys()), "log": False}
    tautan.terapkan(st.query_params, tautan.buat_params(nilai_url, bawaan_url), list(bawaan_url))
    st.caption("🔗 Filter tersimpan di alamat halaman. Salin URL untuk membagikan tampilan ini.")

    mode_belajar = st.toggle("🎓 Learning mode", value=False,
                             help="Tampilkan penjelasan rumus + kode di bawah tiap grafik.")

    st.divider()
    if st.button("🔄 Update harga dari Yahoo Finance", width="stretch"):
        try:
            with st.spinner("Mengambil harga..."):
                baru = perbarui_csv()
            st.cache_data.clear()
            st.success(f"Berhasil: {len(baru)} hari, terakhir {baru['tanggal'].max().date()}")
            st.rerun()
        except Exception as e:  # noqa: BLE001 - tampilkan apa pun errornya ke pengguna
            st.error(f"Gagal update ({type(e).__name__}). App tetap pakai CSV lokal.")
    st.caption(f"Data harga: {tgl_min} → {tgl_maks} ({len(harga_semua):,} hari). "
               f"Berita: {len(berita_semua)} peristiwa.")

# ----------------------------------------------------------------------------
# 3. HITUNG: deteksi -> cocokkan berita -> filter
# ----------------------------------------------------------------------------
harga_lengkap = deteksi.hitung_z_score(harga_semua, jendela)          # semua hari + kolom z_score
titik_semua = deteksi.deteksi_pergerakan(harga_semua, ambang_z, jendela)
titik_semua = deteksi.cocokkan_berita(titik_semua, berita_semua, toleransi)

mulai, akhir = pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1])
harga = harga_lengkap[(harga_lengkap["tanggal"] >= mulai) & (harga_lengkap["tanggal"] <= akhir)]
titik = titik_semua[
    (titik_semua["tanggal"] >= mulai) & (titik_semua["tanggal"] <= akhir)
    & (titik_semua["kategori"].isin(kategori_pilih))
].reset_index(drop=True)
berita = berita_semua[(berita_semua["tanggal"] >= mulai) & (berita_semua["tanggal"] <= akhir)]

# ----------------------------------------------------------------------------
# 4. JUDUL + KARTU ANGKA
# ----------------------------------------------------------------------------
st.title("₿ Bitcoin vs Berita Dunia")
st.markdown(
    "Chart harga Bitcoin dengan **titik otomatis** di hari-hari pergerakan ekstrem. "
    "Arahkan kursor ke titik untuk melihat berita besarnya; **klik** titik untuk detail dan sumber. "
    "Titik abu-abu = pergerakan besar yang penyebabnya belum tercatat di dataset."
)

ring = deteksi.ringkasan(titik)
terakhir = harga_semua.iloc[-1]
sebelum = harga_semua.iloc[-2]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Harga terakhir", format_usd(terakhir["close"]),
          f"{(terakhir['close'] / sebelum['close'] - 1) * 100:+.2f}% vs kemarin")
k2.metric("Titik signifikan (rentang ini)", ring["total"], f"{ring['naik']} naik · {ring['turun']} turun",
          delta_color="off")
k3.metric("Punya penjelasan berita", f"{ring['persen_terjelaskan']:.0f}%",
          f"{ring['terjelaskan']} dari {ring['total']}", delta_color="off")
if not titik.empty:
    ekstrem = titik.loc[titik["return_pct"].abs().idxmax()]
    k4.metric("Gerakan terbesar", f"{ekstrem['return_pct']:+.1f}%",
              f"{ekstrem['tanggal'].date()} · {ekstrem['judul'][:40]}", delta_color="off")
else:
    k4.metric("Gerakan terbesar", "—")

# APA: tanggal terakhir tiap dataset + umurnya, ringkasannya tampil di sidebar.
# MENGAPA: pembaca langsung tahu seberapa baru data yang dilihat, dan pipeline pembaruan
# yang macet cepat terlihat.
KESEGARAN = [
    kesegaran.ringkas_dataset("Harga BTC harian", harga_semua["tanggal"], "mingguan"),
    kesegaran.ringkas_dataset("Peristiwa besar (kurasi)", berita_semua["tanggal"], "bulanan"),
]
st.sidebar.caption(kesegaran.teks_lencana(KESEGARAN[0]))
tampil_tips = st.sidebar.toggle("💡 Tips per tab", value=True,
                                 help="Satu tips singkat di atas setiap tab, berganti setiap hari.")


def tampilkan_tip(label: str) -> None:
    """Satu tips singkat di atas tab, berganti setiap hari (lihat src/panduan.py)."""
    tip = panduan.tip_hari_ini(label) if tampil_tips else None
    if tip:
        st.caption(panduan.teks_tip(tip))


LABEL_TAB = ["📈 Chart", "📋 Flagged days", "📊 Stats", "📰 All news", "🧭 How it works"]
# APA: tiga langkah pertama untuk pengunjung baru (lihat src/mulai_cepat.py). MENGAPA: aplikasi ini punya
# banyak tab; pengunjung yang baru datang langsung tahu harus mulai dari mana.
with st.expander(mulai_cepat.JUDUL, expanded=False):
    st.markdown(mulai_cepat.teks_mulai(LABEL_TAB))
tab_chart, tab_daftar, tab_stat, tab_berita, tab_cara = st.tabs(LABEL_TAB)

# ----------------------------------------------------------------------------
# 5A. TAB CHART: garis harga + titik berwarna per kategori
# ----------------------------------------------------------------------------
with tab_chart:
    tampilkan_tip(LABEL_TAB[0])
    # ---- Kartu detail titik yang diklik (dibaca dari state widget chart di bawah) ----
    # Streamlit menyimpan hasil klik di st.session_state["chart_utama"], jadi kita bisa
    # menampilkan kartunya DI ATAS chart supaya langsung terlihat tanpa scroll.
    dipilih = None
    state = st.session_state.get("chart_utama")
    poin = state.selection.points if state and state.selection else []
    poin_titik = [p for p in poin if p.get("customdata")]
    if poin_titik:
        tgl_klik = pd.Timestamp(poin_titik[0]["x"]).normalize()
        cocok = titik[titik["tanggal"] == tgl_klik]
        dipilih = cocok.iloc[0] if not cocok.empty else None

    if dipilih is None:
        st.info("👆 Klik salah satu titik di chart untuk membaca penyebabnya. "
                "Atau pakai tab **Flagged days** untuk memilih dari tabel.")
    else:
        warna = KATEGORI.get(dipilih["kategori"], KATEGORI["belum tercatat"])["warna"]
        arah_ikon = "📈" if dipilih["arah"] == "naik" else "📉"
        with st.container(border=True):
            st.markdown(
                f"<span style='background:{warna};color:white;padding:2px 10px;border-radius:12px;"
                f"font-size:0.85em'>{label_kategori(dipilih['kategori'])}</span>",
                unsafe_allow_html=True,
            )
            st.subheader(f"{arah_ikon} {dipilih['judul']}")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Tanggal", f"{dipilih['tanggal']:%d %b %Y}")
            c2.metric("Return harian", f"{dipilih['return_pct']:+.2f}%")
            c3.metric("Z-score", f"{dipilih['z_score']:+.1f}",
                      help="Gerak hari itu dibagi volatilitas 'normal' periode sebelumnya")
            c4.metric("Harga tutup", format_usd(dipilih["close"]))
            st.write(dipilih["penjelasan"])
            if dipilih["sumber_url"]:
                st.markdown(f"🔗 Sumber: [{dipilih['sumber_url'][:70]}...]({dipilih['sumber_url']})")
            if dipilih["selisih_hari"] and int(dipilih["selisih_hari"]) > 0:
                st.caption(f"Catatan: tanggal berita selisih {int(dipilih['selisih_hari'])} hari "
                           f"dari tanggal pergerakan (beda zona waktu / reaksi pasar tertunda).")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=harga["tanggal"], y=harga["close"], mode="lines", name="Harga penutupan (USD)",
        line=dict(color=WARNA_HARGA, width=2),
        hoverinfo="skip",   # hover garis dimatikan supaya tidak "merebut" tooltip dari titik di atasnya
    ))
    # Satu trace per kategori supaya legendanya bisa diklik untuk sembunyi/tampil.
    for kode, gaya in KATEGORI.items():
        sub = titik[titik["kategori"] == kode]
        if sub.empty:
            continue
        ukuran = 9 + sub["z_score"].abs().clip(upper=8) * 1.3   # makin ekstrem makin besar, min 9px
        fig.add_trace(go.Scatter(
            x=sub["tanggal"], y=sub["close"], mode="markers", name=gaya["label"],
            marker=dict(color=gaya["warna"], size=ukuran, symbol=gaya["simbol"],
                        line=dict(color="white", width=2)),
            customdata=sub[["judul", "return_pct", "z_score", "kategori"]].assign(
                kategori=lambda d: d["kategori"].map(label_kategori)).to_numpy(),
            selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=0.55)),
            hovertemplate="<b>%{customdata[0]}</b><br>%{x|%d %b %Y} · %{customdata[3]}"
                          "<br>Close %{y:$,.0f} · Return <b>%{customdata[1]:+.1f}%</b> (z = %{customdata[2]:.1f})"
                          "<br><i>Klik titik untuk detail & sumber</i><extra></extra>",
        ))
    fig.update_yaxes(title="Harga BTC (USD)", type="log" if skala_log else "linear", tickprefix="$")
    rapikan(fig, tinggi=520)
    fig.update_layout(title=f"Harga Bitcoin {rentang[0]:%b %Y} – {rentang[1]:%b %Y}, "
                            f"{len(titik)} titik signifikan (|z| ≥ {ambang_z})",
                      hovermode="closest", dragmode="pan",
                      legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="left", x=0),
                      margin=dict(l=10, r=20, t=50, b=10))
    fig.update_xaxes(showspikes=True, spikemode="across", spikethickness=1, spikecolor="#c3c2b7",
                     spikedash="solid", spikesnap="data")

    aksesibel.tampilkan_grafik(st, "g1", fig, width="stretch", on_select="rerun",
                    selection_mode="points", key="chart_utama")

    # ---- Grafik kedua: volatilitas (BUKAN sumbu ganda, sengaja dipisah) ----
    st.markdown("#### Gejolak pasar dari waktu ke waktu")
    fig_vol = go.Figure()
    fig_vol.add_trace(go.Scatter(
        x=harga["tanggal"], y=harga["volatilitas_pct"], mode="lines",
        name=f"Volatilitas {jendela} hari (std return, %)", line=dict(color=WARNA_HARGA, width=2),
        fill="tozeroy", fillcolor="rgba(42,120,214,0.10)",
        hovertemplate="%{x|%d %b %Y}<br>Volatilitas %{y:.2f}%<extra></extra>",
    ))
    fig_vol.update_yaxes(title="Std return harian (%)", ticksuffix="%")
    rapikan(fig_vol, tinggi=260)
    fig_vol.update_layout(title=f"Volatilitas bergulir {jendela} hari: 'ukuran normal' yang jadi pembagi z-score",
                          showlegend=False)
    aksesibel.tampilkan_grafik(st, "g2", fig_vol, width="stretch")

    if mode_belajar:
        with st.expander("🎓 Learning mode: bagaimana titik-titik ini ditemukan?", expanded=True):
            st.markdown(
                r"""
**Langkah 1. Return harian** = seberapa persen harga berubah dari kemarin.

$$r_t = \frac{close_t - close_{t-1}}{close_{t-1}} \times 100$$

**Langkah 2. Volatilitas** = standar deviasi return selama N hari *sebelum* hari ini.
Ini "ukuran gejolak normal" pasar saat itu.

**Langkah 3. Z-score** = return hari ini dibagi volatilitas: *"hari ini gerak berapa kali lipat dari biasanya?"*

$$z_t = \frac{r_t}{\sigma_{t-1,\,N}}$$

**Langkah 4.** Kalau $|z_t| \ge$ ambang (slider di kiri), hari itu jadi titik di chart.

Kenapa tidak pakai aturan "turun lebih dari 5%" saja? Karena 5% di 2020 (pasar sangat bergejolak) itu biasa,
sedangkan 5% di 2025 itu kejadian besar. Lihat grafik volatilitas di atas: tingginya beda jauh antar tahun.
Z-score otomatis menyesuaikan.

```python
# src/deteksi.py (inti)
df["return_pct"]      = df["close"].pct_change() * 100
df["volatilitas_pct"] = df["return_pct"].rolling(jendela).std().shift(1)   # .shift(1) = pakai data SEBELUM hari ini
df["z_score"]         = df["return_pct"] / df["volatilitas_pct"]
signifikan = df[df["z_score"].abs() >= ambang_z]
```

**Langkah 5. Cocokkan dengan berita.** Untuk tiap titik, cari berita di `data/berita_besar.csv`
yang tanggalnya paling dekat. Kalau selisihnya ≤ toleransi (default 1 hari) → itu "penyebabnya".
Kalau tidak ada → ditandai abu-abu "belum tercatat". **Kita tidak mengarang penyebab.**
                """
            )

# ----------------------------------------------------------------------------
# 5B. TAB DAFTAR TITIK
# ----------------------------------------------------------------------------
with tab_daftar:
    tampilkan_tip(LABEL_TAB[1])
    st.markdown(f"**{len(titik)} pergerakan signifikan** di rentang {rentang[0]} – {rentang[1]}. "
                "Urutkan dengan klik judul kolom.")
    if titik.empty:
        st.warning("Tidak ada titik di rentang/kategori ini. Coba turunkan ambang z-score.")
    else:
        tampil = deteksi.tambah_return_lanjutan(titik, harga_lengkap)[
            ["tanggal", "close", "return_pct", "lanjut_1h_pct", "lanjut_7h_pct", "z_score", "kategori", "judul", "sumber_url"]
        ].copy()
        tampil["kategori"] = tampil["kategori"].map(label_kategori)
        st.dataframe(
            tampil.sort_values("tanggal", ascending=False),
            width="stretch", hide_index=True, height=420,
            column_config={
                "tanggal": st.column_config.DateColumn("Tanggal", format="DD MMM YYYY"),
                "close": st.column_config.NumberColumn("Close (USD)", format="$%,.0f"),
                "return_pct": st.column_config.NumberColumn("Return", format="%+.1f%%"),
                "lanjut_1h_pct": st.column_config.NumberColumn("+1 hari", format="%+.1f%%",
                                                               help="Perubahan dari close hari itu ke close besoknya."),
                "lanjut_7h_pct": st.column_config.NumberColumn("+7 hari", format="%+.1f%%",
                                                               help="Berlanjut atau berbalik dalam seminggu?"),
                "z_score": st.column_config.NumberColumn("Z-score", format="%+.1f"),
                "kategori": "Kategori",
                "judul": st.column_config.TextColumn("Penyebab (berita)", width="large"),
                "sumber_url": st.column_config.LinkColumn("Sumber", display_text="buka"),
            },
        )
        st.download_button("⬇️ Download tabel ini (CSV)", tampil.to_csv(index=False).encode(),
                           "titik_signifikan.csv", "text/csv")
        st.download_button("📝 Unduh laporan Markdown", laporan.laporan_markdown(titik, rentang, label_kategori).encode("utf-8"),
                           "laporan_bitcoin_berita.md", "text/markdown",
                           help="Angka utama, pergerakan terbesar, dan kategori penyebab di rentang ini dalam format Markdown.")
        with st.expander("📣 Teks ringkas untuk dibagikan"):
            st.caption("Satu paragraf (maks. 280 karakter) yang merangkum rentang saat ini. Salin dari kotak di bawah.")
            st.code(laporan.teks_bagikan(titik, rentang), language=None)
        with st.expander("🩺 Cek kualitas data (harga dan berita)"):
            st.caption("Pemeriksaan otomatis: tanggal ganda, harga kosong, celah di deret harga, berita tanpa tanggal/URL/kategori. "
                       "Baris berstatus *perhatian* perlu dicek sebelum angka dikutip.")
            st.dataframe(laporan.cek_kualitas(harga_semua, berita_semua), width="stretch", hide_index=True)

        st.markdown("#### Baca detail satu titik")
        opsi = {f"{r.tanggal:%d %b %Y}  ·  {r.return_pct:+.1f}%  ·  {r.judul}": i
                for i, r in titik.sort_values("tanggal", ascending=False).iterrows()}
        pilihan = st.selectbox("Pilih tanggal", list(opsi.keys()))
        d = titik.loc[opsi[pilihan]]
        with st.container(border=True):
            st.markdown(f"**{label_kategori(d['kategori'])}** · {d['tanggal']:%d %B %Y} · "
                        f"return **{d['return_pct']:+.2f}%** (z = {d['z_score']:+.1f})")
            st.write(d["penjelasan"])
            if d["sumber_url"]:
                st.markdown(f"🔗 [{d['sumber_url']}]({d['sumber_url']})")

# ----------------------------------------------------------------------------
# 5C. TAB STATISTIK
# ----------------------------------------------------------------------------
with tab_stat:
    tampilkan_tip(LABEL_TAB[2])
    if titik.empty:
        st.warning("Tidak ada titik untuk dihitung.")
    else:
        temuan = deteksi.temuan_cepat(titik, label_kategori)
        if temuan:
            st.markdown("**Temuan cepat:**\n" + "\n".join(f"- {k}" for k in temuan))
        kol1, kol2 = st.columns(2)

        # Berapa titik per kategori? (urutan & warna tetap mengikuti KATEGORI)
        hitung = titik["kategori"].value_counts().reindex(list(KATEGORI.keys())).dropna()
        fig_kat = go.Figure(go.Bar(
            x=hitung.values, y=[label_kategori(k) for k in hitung.index], orientation="h",
            marker=dict(color=[KATEGORI[k]["warna"] for k in hitung.index], cornerradius=4),
            text=hitung.values, textposition="outside",
            hovertemplate="%{y}: %{x} titik<extra></extra>",
        ))
        fig_kat.update_yaxes(autorange="reversed")
        fig_kat.update_xaxes(range=[0, hitung.max() * 1.25], title="Jumlah titik signifikan")
        rapikan(fig_kat, 360)
        fig_kat.update_layout(title="Penyebab apa yang paling sering membuat BTC bergejolak?", showlegend=False)
        aksesibel.tampilkan_grafik(kol1, "g3", fig_kat, width="stretch")

        # Rata-rata besar gerakan per kategori (nilai mutlak)
        rata = titik.groupby("kategori")["return_pct"].agg(lambda s: s.abs().mean()).reindex(hitung.index)
        fig_rata = go.Figure(go.Bar(
            x=rata.values, y=[label_kategori(k) for k in rata.index], orientation="h",
            marker=dict(color=[KATEGORI[k]["warna"] for k in rata.index], cornerradius=4),
            text=[f"{v:.1f}%" for v in rata.values], textposition="outside",
            hovertemplate="%{y}: rata-rata |return| %{x:.1f}%<extra></extra>",
        ))
        fig_rata.update_yaxes(autorange="reversed")
        fig_rata.update_xaxes(range=[0, rata.max() * 1.25], title="Rata-rata |return| harian (%)")
        rapikan(fig_rata, 360)
        fig_rata.update_layout(title="Kategori mana yang gerakannya paling besar?", showlegend=False)
        aksesibel.tampilkan_grafik(kol2, "g4", fig_rata, width="stretch")

        # 15 berita dengan reaksi harga terbesar (naik = hijau, turun = merah)
        top = titik.reindex(titik["return_pct"].abs().sort_values(ascending=False).index).head(15)
        top = top[top["kategori"] != "belum tercatat"]
        fig_top = go.Figure(go.Bar(
            x=top["return_pct"], y=[f"{t:%d %b %Y} · {j[:48]}" for t, j in zip(top["tanggal"], top["judul"])],
            orientation="h",
            marker=dict(color=[WARNA_NAIK if v > 0 else WARNA_TURUN for v in top["return_pct"]], cornerradius=4),
            text=[f"{v:+.1f}%" for v in top["return_pct"]], textposition="outside",
            customdata=top["kategori"].map(label_kategori),
            hovertemplate="%{y}<br>Return %{x:+.1f}%<br>%{customdata}<extra></extra>",
        ))
        fig_top.update_yaxes(autorange="reversed", tickfont=dict(size=11))
        batas = top["return_pct"].abs().max() * 1.3
        fig_top.update_xaxes(range=[-batas, batas], title="Return harian (%)", ticksuffix="%", zeroline=True,
                             zerolinecolor="#c3c2b7")
        rapikan(fig_top, 520)
        fig_top.update_layout(title="Berita mana yang reaksinya paling besar? (hijau naik, merah turun)",
                              showlegend=False, margin=dict(l=10, r=20, t=70, b=10))
        aksesibel.tampilkan_grafik(st, "g5", fig_top, width="stretch")

        # Setelah hari ekstrem, harga berlanjut atau berbalik dalam 7 hari?
        bb = deteksi.berlanjut_atau_berbalik(titik, harga_lengkap, 7)
        if not bb.empty:
            st.markdown("**Seminggu kemudian: gerakannya berlanjut atau berbalik?**")
            st.dataframe(
                bb.assign(kategori=bb["kategori"].map(label_kategori)),
                hide_index=True, width="stretch",
                column_config={
                    "kategori": "Kategori",
                    "berlanjut": st.column_config.NumberColumn("Berlanjut searah"),
                    "berbalik": st.column_config.NumberColumn("Berbalik arah"),
                    "persen_berlanjut": st.column_config.ProgressColumn("Persen berlanjut", format="%.0f%%",
                                                                        min_value=0, max_value=100),
                },
            )
            st.caption("Dibandingkan close hari kejadian dengan close 7 hari sesudahnya. Di bawah 50% berarti pasar "
                       "lebih sering membalik gerakan awal (overreaction).")

        rekor = deteksi.rekor_beruntun(harga)
        r1, r2 = st.columns(2)
        for kolom_rekor, kunci, judul in ((r1, "naik", "Naik beruntun terpanjang"), (r2, "turun", "Turun beruntun terpanjang")):
            r = rekor[kunci]
            if r is None:
                kolom_rekor.metric(judul, "-")
            else:
                kolom_rekor.metric(judul, f"{r['hari']} hari",
                                   f"{r['total_pct']:+.1f}% · {r['mulai']:%d %b %Y} – {r['selesai']:%d %b %Y}",
                                   delta_color="normal" if kunci == "naik" else "inverse")
        st.caption("Dihitung dari harga dalam rentang tanggal yang dipilih. Hari dengan perubahan tepat 0% memutus rentetan.")

        # Titik per tahun
        per_tahun = titik.groupby(titik["tanggal"].dt.year).size()
        fig_thn = go.Figure(go.Bar(
            x=per_tahun.index.astype(str), y=per_tahun.values,
            marker=dict(color=WARNA_HARGA, cornerradius=4), text=per_tahun.values, textposition="outside",
            hovertemplate="%{x}: %{y} titik<extra></extra>",
        ))
        fig_thn.update_yaxes(range=[0, per_tahun.max() * 1.25], title="Jumlah titik")
        rapikan(fig_thn, 300)
        fig_thn.update_layout(title="Berapa hari ekstrem per tahun? (ambang z-score menyesuaikan gejolak, "
                                    "jadi angkanya bisa dibandingkan antar tahun)", showlegend=False)
        aksesibel.tampilkan_grafik(st, "g6", fig_thn, width="stretch")

        # Hari apa paling sering ekstrem? BTC buka 7 hari, jadi akhir pekan ikut dihitung.
        per_hari = deteksi.per_hari_dalam_minggu(titik)
        fig_hari = go.Figure([
            go.Bar(name="Naik", x=per_hari["hari"], y=per_hari["naik"], marker=dict(color=WARNA_NAIK, cornerradius=4),
                   hovertemplate="%{x}: %{y} naik<extra></extra>"),
            go.Bar(name="Turun", x=per_hari["hari"], y=per_hari["turun"], marker=dict(color=WARNA_TURUN, cornerradius=4),
                   hovertemplate="%{x}: %{y} turun<extra></extra>"),
        ])
        fig_hari.update_layout(barmode="stack", title="Hari apa BTC paling sering bergerak ekstrem?")
        fig_hari.update_yaxes(title="Jumlah titik")
        rapikan(fig_hari, 300)
        aksesibel.tampilkan_grafik(st, "g7", fig_hari, width="stretch")

        if mode_belajar:
            with st.expander("🎓 Learning mode: groupby dalam satu baris", expanded=True):
                st.code(
                    'hitung = titik["kategori"].value_counts()                     # berapa titik per kategori\n'
                    'rata   = titik.groupby("kategori")["return_pct"].agg(lambda s: s.abs().mean())\n'
                    'per_tahun = titik.groupby(titik["tanggal"].dt.year).size()   # .dt.year ambil tahunnya saja',
                    language="python",
                )
                st.markdown("Hati-hati menafsirkan: **korelasi bukan sebab-akibat**. Berita yang kita pasangkan "
                            "adalah *penjelasan yang paling masuk akal*, bukan bukti. Baca bagian 'Keterbatasan' "
                            "di tab How it works.")

# ----------------------------------------------------------------------------
# 5D. TAB SEMUA BERITA
# ----------------------------------------------------------------------------
with tab_berita:
    tampilkan_tip(LABEL_TAB[3])
    st.markdown(f"**{len(berita)} peristiwa** di rentang ini, dari total {len(berita_semua)} di "
                "`data/berita_besar.csv`. Kolom *reaksi* = return BTC di hari itu (apa pun besarnya).")
    reaksi = harga_lengkap.set_index("tanggal")["return_pct"]
    tampil_b = berita.copy()
    tampil_b["reaksi_pct"] = tampil_b["tanggal"].map(reaksi)
    tampil_b["kategori"] = tampil_b["kategori"].map(label_kategori)
    st.dataframe(
        tampil_b[["tanggal", "kategori", "judul", "reaksi_pct", "penjelasan", "sumber_url"]]
        .sort_values("tanggal", ascending=False),
        width="stretch", hide_index=True, height=520,
        column_config={
            "tanggal": st.column_config.DateColumn("Tanggal", format="DD MMM YYYY"),
            "kategori": "Kategori",
            "judul": st.column_config.TextColumn("Peristiwa", width="medium"),
            "reaksi_pct": st.column_config.NumberColumn("Reaksi BTC", format="%+.1f%%"),
            "penjelasan": st.column_config.TextColumn("Penjelasan", width="large"),
            "sumber_url": st.column_config.LinkColumn("Sumber", display_text="buka"),
        },
    )
    st.caption("Mau menambah berita? Edit CSV-nya saja, tidak perlu sentuh kode. Lihat docs/LATIHAN.md.")

# ----------------------------------------------------------------------------
# 5E. TAB CARA KERJA
# ----------------------------------------------------------------------------
with tab_cara:
    tampilkan_tip(LABEL_TAB[4])
    # APA: cakupan dan umur setiap dataset. MENGAPA: rincian dari lencana 🕒 di sidebar.
    with st.expander("📅 Cakupan & kesegaran data"):
        st.caption("Tanggal terakhir tiap dataset dibanding hari ini. Status mengikuti jadwal pembaruan sumbernya: "
                   "🟢 sesuai jadwal, 🟡 mulai terlambat, 🔴 jauh lewat jadwal, ⚪ arsip yang memang tidak diperbarui.")
        st.dataframe(kesegaran.tabel_kesegaran(KESEGARAN), hide_index=True, width="stretch")
    # APA: kamus data per berkas dan kolom. MENGAPA: jenis, isi kosong, dan rentang tiap kolom kelihatan tanpa membuka
    # berkasnya; dokumen Markdown-nya bisa diunduh.
    with st.expander(kamus_data.JUDUL):
        st.caption(kamus_data.PENGANTAR)
        kamus = muat_kamus_data()
        if not kamus:
            st.info(kamus_data.TANPA_DATA)
        else:
            st.caption(kamus_data.teks_ringkasan(kamus))
            st.dataframe(pd.DataFrame(kamus_data.tabel_berkas(kamus)), hide_index=True, width="stretch")
            pilihan_kamus = st.selectbox("Berkas", [b.nama for b in kamus], key="kamus_berkas")
            berkas_kamus = next(b for b in kamus if b.nama == pilihan_kamus)
            st.dataframe(pd.DataFrame(kamus_data.tabel_kolom(berkas_kamus)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh kamus data (.md)", kamus_data.teks_markdown(kamus),
                               kamus_data.NAMA_BERKAS, "text/markdown", key="unduh_kamus")
    # APA: korelasi dua kolom angka. MENGAPA: "apakah X naik kalau Y naik?" sering dijawab dengan perasaan; dua ukuran yang
    # berdampingan plus diagram pencarnya menunjukkan kapan jawabannya kuat dan kapan hanya ditarik satu nilai ekstrem.
    with st.expander(korelasi.JUDUL):
        st.caption(korelasi.PENGANTAR)
        kr_tabel = muat_tabel_korelasi()
        if not kr_tabel:
            st.info(korelasi.TANPA_DATA)
        else:
            kr_nama = list(kr_tabel)
            kr_berkas = st.selectbox(
                "Berkas data", kr_nama, key="korelasi_berkas",
                index=kr_nama.index(korelasi.BERKAS_CONTOH) if korelasi.BERKAS_CONTOH in kr_nama else 0,
            )
            kr_df = kr_tabel[kr_berkas]
            kr_pasangan = korelasi.semua_pasangan(kr_df, korelasi.kolom_angka(kr_df))
            kr_opsi = [k.label for k in kr_pasangan]
            kr_contoh = " × ".join(korelasi.CONTOH)
            kr_pilihan = st.selectbox("Pasangan kolom (paling erat di atas)", kr_opsi, key="korelasi_pasangan",
                                      index=kr_opsi.index(kr_contoh) if kr_contoh in kr_opsi else 0)
            kr_hasil = kr_pasangan[kr_opsi.index(kr_pilihan)]
            st.caption(korelasi.teks_ringkasan(kr_hasil))
            aksesibel.tampilkan_grafik(st, "korelasi", korelasi.grafik(kr_df, kr_hasil, template=TEMPLATE),
                                       deskripsi=korelasi.deskripsi(kr_df, kr_hasil), width="stretch",
                                       key="grafik_korelasi")
            st.dataframe(pd.DataFrame(korelasi.tabel_pasangan(kr_pasangan)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh semua pasangan (.csv)", korelasi.csv_pasangan(kr_pasangan),
                               "korelasi_pasangan.csv", "text/csv", key="unduh_korelasi")
    # APA: sebaran satu kolom angka dan baris yang menyimpang. MENGAPA: satu nilai ekstrem cukup untuk menggeser rata-rata
    # dan skala grafik; median, kuartil, dan daftar pencilan menunjukkan baris mana yang perlu dicek lebih dulu.
    with st.expander(sebaran.JUDUL):
        st.caption(sebaran.PENGANTAR)
        sb_tabel = muat_tabel_sebaran()
        if not sb_tabel:
            st.info(sebaran.TANPA_DATA)
        else:
            sb_nama = list(sb_tabel)
            sb_berkas = st.selectbox(
                "Berkas data", sb_nama, key="sebaran_berkas",
                index=sb_nama.index(sebaran.BERKAS_CONTOH) if sebaran.BERKAS_CONTOH in sb_nama else 0,
            )
            sb_df = sb_tabel[sb_berkas]
            sb_opsi = sebaran.kolom_angka(sb_df)
            sb_awal = sebaran.kolom_bawaan(sb_df)
            sb_kiri, sb_kanan = st.columns(2)
            sb_kolom = sb_kiri.selectbox("Kolom angka", sb_opsi, key="sebaran_kolom",
                                         index=sb_opsi.index(sb_awal) if sb_awal in sb_opsi else 0)
            sb_pengali = sb_kanan.radio("Batas pencilan", sebaran.PILIHAN_PENGALI, horizontal=True,
                                        key="sebaran_pengali", format_func=sebaran.format_pengali)
            sb_hasil = sebaran.ringkas(sb_df, sb_kolom, sb_pengali)
            st.caption(sebaran.teks_ringkasan(sb_hasil))
            aksesibel.tampilkan_grafik(st, "sebaran", sebaran.grafik(sb_df, sb_hasil, template=TEMPLATE),
                                       width="stretch", key="grafik_sebaran")
            st.dataframe(pd.DataFrame(sebaran.tabel_statistik(sb_hasil)), hide_index=True, width="stretch")
            sb_luar = sebaran.pencilan(sb_df, sb_hasil)
            if sb_luar.empty:
                st.info(sebaran.TANPA_PENCILAN)
            else:
                st.dataframe(sb_luar, hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh baris pencilan (.csv)", sebaran.csv_pencilan(sb_df, sb_hasil),
                                   sebaran.nama_berkas_csv(sb_berkas, sb_hasil), "text/csv", key="unduh_pencilan")
    # APA: tabel silang dua kolom kategori. MENGAPA: "berapa per X per Y?" butuh dua sumbu sekaligus, dan di spreadsheet
    # ini berarti pivot table manual yang mudah salah; di sini jumlah di tepi selalu utuh walau kategorinya dilipat.
    with st.expander(tabel_silang.JUDUL):
        st.caption(tabel_silang.PENGANTAR)
        ts_tabel = muat_tabel_silang()
        if not ts_tabel:
            st.info(tabel_silang.TANPA_DATA)
        else:
            ts_nama = list(ts_tabel)
            ts_berkas = st.selectbox(
                "Berkas data", ts_nama, key="silang_berkas",
                index=ts_nama.index(tabel_silang.BERKAS_CONTOH) if tabel_silang.BERKAS_CONTOH in ts_nama else 0,
            )
            ts_df = ts_tabel[ts_berkas]
            ts_baris_awal, ts_kolom_awal, ts_ukuran_awal, ts_angka_awal = tabel_silang.bawaan(ts_df)
            ts_sumbu = tabel_silang.kolom_silang(ts_df)
            ts_kiri, ts_kanan = st.columns(2)
            ts_baris = ts_kiri.selectbox("Baris", ts_sumbu, key="silang_baris", index=ts_sumbu.index(ts_baris_awal))
            ts_opsi_kolom = [s for s in ts_sumbu if s != ts_baris]
            ts_kolom = ts_kanan.selectbox("Kolom", ts_opsi_kolom, key="silang_kolom",
                                          index=ts_opsi_kolom.index(ts_kolom_awal) if ts_kolom_awal in ts_opsi_kolom else 0)
            ts_opsi_ukuran = tabel_silang.ukuran_tersedia(ts_df)
            ts_ukuran = ts_kiri.selectbox("Isi sel", ts_opsi_ukuran, key="silang_ukuran",
                                          index=ts_opsi_ukuran.index(ts_ukuran_awal))
            ts_angka = None
            if ts_ukuran != tabel_silang.BARIS:
                ts_opsi_angka = tabel_silang.kolom_angka(ts_df)
                ts_angka = ts_kanan.selectbox("Kolom angka", ts_opsi_angka, key="silang_angka",
                                              index=ts_opsi_angka.index(ts_angka_awal) if ts_angka_awal in ts_opsi_angka else 0)
            ts_maks = st.radio("Kategori per sumbu", tabel_silang.PILIHAN_MAKS, horizontal=True, key="silang_maks",
                               index=tabel_silang.PILIHAN_MAKS.index(tabel_silang.MAKS_KATEGORI))
            ts_hasil = tabel_silang.hitung(ts_df, ts_baris, ts_kolom, ts_ukuran, ts_angka, ts_maks)
            st.caption(tabel_silang.teks_ringkasan(ts_hasil))
            ts_mode = st.radio("Tampilan", tabel_silang.tampilan_tersedia(ts_hasil), horizontal=True, key="silang_tampilan")
            st.dataframe(tabel_silang.tabel_teks(ts_hasil, ts_mode), hide_index=True, width="stretch")
            if ts_hasil.jumlah_data:
                aksesibel.tampilkan_grafik(st, "silang", tabel_silang.grafik(ts_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_silang")
            st.download_button("⬇️ Unduh tabel silang (.csv)", tabel_silang.csv_silang(ts_hasil, ts_mode),
                               tabel_silang.nama_berkas_csv(ts_berkas, ts_hasil, ts_mode), "text/csv", key="unduh_silang")
    # APA: saring baris satu berkas data dengan syarat per kolom. MENGAPA: "tunjukkan hanya baris yang ..." adalah langkah
    # pertama sebelum menghitung apa pun, dan hasilnya harus bisa dibawa pulang sebagai CSV, bukan hanya dilihat di layar.
    with st.expander(penyaring.JUDUL):
        st.caption(penyaring.PENGANTAR)
        ps_tabel = muat_tabel_penyaring()
        if not ps_tabel:
            st.info(penyaring.TANPA_DATA)
        else:
            ps_nama = list(ps_tabel)
            ps_berkas = st.selectbox(
                "Berkas data", ps_nama, key="saring_berkas",
                index=ps_nama.index(penyaring.BERKAS_CONTOH) if penyaring.BERKAS_CONTOH in ps_nama else 0,
            )
            ps_df = ps_tabel[ps_berkas]
            ps_jenis = penyaring.jenis_kolom(ps_df)
            ps_kolom = st.multiselect("Kolom yang disaring", list(ps_jenis), key="saring_kolom",
                                      placeholder="pilih satu kolom atau lebih")
            ps_syarat = []
            for ps_k in ps_kolom:
                ps_seri = ps_df[ps_k]
                if ps_jenis[ps_k] == penyaring.ANGKA:
                    ps_bawah, ps_atas = penyaring.rentang(ps_seri)
                    if penyaring.bulat(ps_seri):
                        ps_bawah, ps_atas = int(ps_bawah), int(ps_atas)
                    if ps_bawah == ps_atas:
                        st.caption(f"{ps_k}: semua nilainya {penyaring.format_angka(ps_bawah)}, tidak perlu disaring.")
                        continue
                    ps_pilih = st.slider(f"{ps_k} (angka)", ps_bawah, ps_atas, (ps_bawah, ps_atas),
                                         key=f"saring_nilai_{ps_k}")
                    ps_syarat.append(penyaring.syarat_rentang(ps_k, *ps_pilih))
                elif ps_jenis[ps_k] == penyaring.KATEGORI:
                    ps_pilih = st.multiselect(f"{ps_k} (kategori)", penyaring.pilihan(ps_seri),
                                              key=f"saring_nilai_{ps_k}", placeholder="semua nilai")
                    if ps_pilih:
                        ps_syarat.append(penyaring.syarat_pilihan(ps_k, ps_pilih))
                else:
                    ps_kata = st.text_input(f"{ps_k} (teks)", key=f"saring_nilai_{ps_k}", placeholder="potongan kata")
                    if ps_kata.strip():
                        ps_syarat.append(penyaring.syarat_teks(ps_k, ps_kata))
            ps_hasil = penyaring.terapkan(ps_df, ps_syarat)
            st.caption(penyaring.teks_ringkasan(len(ps_df), len(ps_hasil), ps_syarat))
            if ps_syarat:
                st.dataframe(pd.DataFrame(penyaring.tabel_syarat(ps_syarat)), hide_index=True, width="stretch")
            st.dataframe(penyaring.tabel_tampil(ps_hasil), hide_index=True, width="stretch")
            if len(ps_hasil) > penyaring.MAKS_TAMPIL:
                st.caption(f"Hanya {penyaring.MAKS_TAMPIL} baris pertama yang tampil; berkas unduhannya memuat semua baris.")
            st.download_button("⬇️ Unduh hasil saringan (.csv)", penyaring.csv_hasil(ps_hasil),
                               penyaring.nama_berkas_csv(ps_berkas, ps_syarat), "text/csv", key="unduh_saringan")
    # APA: seberapa terpusat satu ukuran di segelintir kategori. MENGAPA: klasemen menunjukkan siapa yang terbesar, tetapi
    # belum menjawab apakah yang terbesar itu menguasai semuanya; diagram Pareto dan HHI menjawabnya dengan angka.
    with st.expander(konsentrasi.JUDUL):
        st.caption(konsentrasi.PENGANTAR)
        ks_tabel = muat_tabel_klasemen()
        if not ks_tabel:
            st.info(konsentrasi.TANPA_DATA)
        else:
            ks_nama = list(ks_tabel)
            ks_berkas = st.selectbox(
                "Berkas data", ks_nama, key="konsentrasi_berkas",
                index=ks_nama.index(konsentrasi.BERKAS_CONTOH) if konsentrasi.BERKAS_CONTOH in ks_nama else 0,
            )
            ks_df = ks_tabel[ks_berkas]
            ks_kategori_awal, ks_ukuran_awal, ks_angka_awal = konsentrasi.bawaan(ks_df)
            ks_opsi_kategori = klasemen.kolom_kategori(ks_df)
            ks_opsi_ukuran = [u for u in konsentrasi.UKURAN if u in klasemen.ukuran_tersedia(ks_df)]
            ks_kiri, ks_kanan = st.columns(2)
            ks_kategori = ks_kiri.selectbox("Kolom kategori", ks_opsi_kategori, key="konsentrasi_kategori",
                                            index=ks_opsi_kategori.index(ks_kategori_awal))
            ks_ukuran = ks_kanan.selectbox("Ukuran", ks_opsi_ukuran, key="konsentrasi_ukuran",
                                           index=ks_opsi_ukuran.index(ks_ukuran_awal))
            ks_angka = None
            if ks_ukuran == konsentrasi.TOTAL:
                ks_opsi_angka = klasemen.kolom_angka(ks_df)
                ks_angka = st.selectbox("Kolom angka", ks_opsi_angka, key="konsentrasi_angka",
                                        index=ks_opsi_angka.index(ks_angka_awal) if ks_angka_awal in ks_opsi_angka else 0)
            ks_target = st.radio("Target pangsa kumulatif (%)", konsentrasi.PILIHAN_TARGET, horizontal=True,
                                 key="konsentrasi_target", index=konsentrasi.PILIHAN_TARGET.index(konsentrasi.TARGET))
            try:
                ks_hasil = konsentrasi.hitung(ks_df, ks_kategori, ks_ukuran, ks_angka, ks_target)
            except ValueError as e:
                st.info(f"Konsentrasi tidak bisa dihitung: {e}.")
            else:
                st.caption(konsentrasi.teks_ringkasan(ks_hasil))
                aksesibel.tampilkan_grafik(st, "konsentrasi", konsentrasi.grafik(ks_hasil, template=TEMPLATE),
                                           deskripsi=konsentrasi.deskripsi(ks_hasil), width="stretch",
                                           key="grafik_konsentrasi")
                st.dataframe(pd.DataFrame(konsentrasi.tabel_kunci(ks_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua kategori (.csv)", konsentrasi.csv_konsentrasi(ks_hasil),
                                   "konsentrasi.csv", "text/csv", key="unduh_konsentrasi")
    # APA: klasemen kategori menurut satu ukuran. MENGAPA: "siapa yang paling besar?" adalah pertanyaan pertama pada
    # tabel apa pun, dan jawabannya tidak boleh bergantung pada pengurutan manual di spreadsheet.
    with st.expander(klasemen.JUDUL):
        st.caption(klasemen.PENGANTAR)
        kl_tabel = muat_tabel_klasemen()
        if not kl_tabel:
            st.info(klasemen.TANPA_DATA)
        else:
            kl_nama = list(kl_tabel)
            kl_berkas = st.selectbox(
                "Berkas data", kl_nama, key="klasemen_berkas",
                index=kl_nama.index(klasemen.BERKAS_CONTOH) if klasemen.BERKAS_CONTOH in kl_nama else 0,
            )
            kl_df = kl_tabel[kl_berkas]
            kl_kategori_awal, kl_ukuran_awal, kl_angka_awal = klasemen.bawaan(kl_df)
            kl_opsi_kategori = klasemen.kolom_kategori(kl_df)
            kl_opsi_ukuran = klasemen.ukuran_tersedia(kl_df)
            kl_kiri, kl_kanan = st.columns(2)
            kl_kategori = kl_kiri.selectbox("Kolom kategori", kl_opsi_kategori, key="klasemen_kategori",
                                            index=kl_opsi_kategori.index(kl_kategori_awal))
            kl_ukuran = kl_kanan.selectbox("Ukuran", kl_opsi_ukuran, key="klasemen_ukuran",
                                           index=kl_opsi_ukuran.index(kl_ukuran_awal))
            kl_angka = None
            if kl_ukuran != klasemen.BARIS:
                kl_opsi_angka = klasemen.kolom_angka(kl_df)
                kl_angka = st.selectbox("Kolom angka", kl_opsi_angka, key="klasemen_angka",
                                        index=kl_opsi_angka.index(kl_angka_awal) if kl_angka_awal in kl_opsi_angka else 0)
            kl_kiri, kl_kanan = st.columns(2)
            kl_n = kl_kiri.radio("Tampilkan", klasemen.PILIHAN_N, horizontal=True, key="klasemen_n",
                                 index=klasemen.PILIHAN_N.index(klasemen.N_BAWAAN))
            kl_arah = kl_kanan.radio("Urutan", klasemen.ARAH, horizontal=True, key="klasemen_arah")
            kl_hasil = klasemen.susun(kl_df, kl_kategori, kl_ukuran, kl_angka, kl_n, kl_arah)
            st.caption(klasemen.teks_ringkasan(kl_hasil))
            if kl_hasil.baris:
                aksesibel.tampilkan_grafik(st, "klasemen", klasemen.grafik(kl_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_klasemen")
                st.dataframe(pd.DataFrame(klasemen.tabel_klasemen(kl_hasil)), hide_index=True, width="stretch")
    # APA: naik turunnya satu ukuran dari periode pertama sampai terakhir. MENGAPA: membandingkan dua periode bisa
    # menyesatkan kalau salah satunya kebetulan ekstrem; di sini kelihatan juga jeda data dan periode yang belum penuh.
    with st.expander(tren_periode.JUDUL):
        st.caption(tren_periode.PENGANTAR)
        tp_tabel = muat_tabel_periode()
        if not tp_tabel:
            st.info(tren_periode.TANPA_DATA)
        else:
            tp_nama = list(tp_tabel)
            tp_berkas = st.selectbox(
                "Berkas data", tp_nama, key="tren_berkas",
                index=tp_nama.index(tren_periode.BERKAS_CONTOH) if tren_periode.BERKAS_CONTOH in tp_nama else 0,
            )
            tp_df = tp_tabel[tp_berkas]
            tp_jenis = dua_periode.kolom_waktu(tp_df)
            tp_ukuran_awal, tp_angka_awal = tren_periode.bawaan(tp_df)
            tp_kiri, tp_kanan = st.columns(2)
            tp_waktu = tp_kiri.selectbox("Kolom waktu", list(tp_jenis), key="tren_waktu")
            tp_opsi_ukuran = tren_periode.ukuran_tersedia(tp_df)
            tp_ukuran = tp_kanan.selectbox("Ukuran", tp_opsi_ukuran, key="tren_ukuran",
                                           index=tp_opsi_ukuran.index(tp_ukuran_awal))
            tp_angka = None
            if tp_ukuran != tren_periode.BARIS:
                tp_opsi_angka = dua_periode.kolom_angka(tp_df)
                tp_angka = st.selectbox("Kolom angka", tp_opsi_angka, key="tren_angka",
                                        index=tp_opsi_angka.index(tp_angka_awal) if tp_angka_awal in tp_opsi_angka else 0)
            tp_kelompok, tp_isi = tren_periode.KELOMPOK_BAWAAN.get(tp_berkas, (tren_periode.SEMUA, None))
            tp_opsi_kelompok = [tren_periode.SEMUA, *klasemen.kolom_kategori(tp_df)]
            tp_kiri, tp_kanan = st.columns(2)
            tp_kelompok = tp_kiri.selectbox("Persempit menurut", tp_opsi_kelompok, key="tren_kelompok",
                                            index=tp_opsi_kelompok.index(tp_kelompok))
            if tp_kelompok != tren_periode.SEMUA:
                tp_opsi_isi = tren_periode.nilai_kelompok(tp_df, tp_kelompok)
                tp_isi = tp_kanan.selectbox("Hanya", tp_opsi_isi, key="tren_isi",
                                            index=tp_opsi_isi.index(tp_isi) if tp_isi in tp_opsi_isi else 0)
                tp_df = tren_periode.pilih_kelompok(tp_df, tp_kelompok, tp_isi)
            tp_satuan_awal = dua_periode.satuan_bawaan(dua_periode.ke_waktu(tp_df[tp_waktu], tp_jenis[tp_waktu]),
                                                       tp_jenis[tp_waktu])
            tp_opsi_satuan = tren_periode.satuan_tersedia(tp_jenis[tp_waktu])
            tp_kiri, tp_kanan = st.columns(2)
            tp_satuan = tp_kiri.radio("Satuan periode", tp_opsi_satuan, horizontal=True, key="tren_satuan",
                                      index=tp_opsi_satuan.index(tp_satuan_awal))
            tp_jendela = tp_kanan.radio("Rata-rata bergerak (periode)", tren_periode.PILIHAN_JENDELA, horizontal=True,
                                        key="tren_jendela", index=tren_periode.PILIHAN_JENDELA.index(tren_periode.JENDELA),
                                        help="1 berarti tanpa rata-rata bergerak")
            try:
                tp_hasil = tren_periode.susun(tp_df, tp_waktu, tp_satuan, tp_ukuran, tp_angka, tp_jendela)
            except ValueError as e:
                st.info(f"Tren tidak bisa dihitung: {e}.")
            else:
                st.caption(tren_periode.teks_ringkasan(tp_hasil))
                aksesibel.tampilkan_grafik(st, "tren_periode", tren_periode.grafik(tp_hasil, template=TEMPLATE),
                                           deskripsi=tren_periode.deskripsi(tp_hasil), width="stretch",
                                           key="grafik_tren_periode")
                st.dataframe(pd.DataFrame(tren_periode.tabel_tren(tp_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua periode (.csv)", tren_periode.csv_tren(tp_hasil),
                                   "tren_per_periode.csv", "text/csv", key="unduh_tren")
    # APA: dua periode dari satu berkas data berdampingan. MENGAPA: pertanyaan "dibanding periode sebelumnya naik
    # atau turun?" bisa dijawab langsung dari data yang ada, tanpa mengunduh dan mengolahnya di spreadsheet.
    with st.expander(dua_periode.JUDUL):
        st.caption(dua_periode.PENGANTAR)
        bp_tabel = muat_tabel_periode()
        if not bp_tabel:
            st.info(dua_periode.TANPA_DATA)
        else:
            bp_nama = list(bp_tabel)
            bp_berkas = st.selectbox(
                "Berkas data", bp_nama, key="periode_berkas",
                index=bp_nama.index(dua_periode.BERKAS_CONTOH) if dua_periode.BERKAS_CONTOH in bp_nama else 0,
            )
            bp_df = bp_tabel[bp_berkas]
            bp_jenis = dua_periode.kolom_waktu(bp_df)
            bp_kolom = st.selectbox("Kolom waktu", list(bp_jenis), key="periode_kolom")
            bp_waktu = dua_periode.ke_waktu(bp_df[bp_kolom], bp_jenis[bp_kolom])
            bp_satuan = st.radio(
                "Satuan periode", dua_periode.SATUAN, horizontal=True, key="periode_satuan",
                index=dua_periode.SATUAN.index(dua_periode.satuan_bawaan(bp_waktu, bp_jenis[bp_kolom])),
            )
            bp_daftar = dua_periode.daftar_periode(bp_waktu, bp_satuan)
            bp_bawaan = dua_periode.periode_bawaan(bp_daftar)
            if bp_bawaan is None:
                st.info(dua_periode.TANPA_DATA)
            else:
                bp_label = [p.label for p in bp_daftar]
                bp_kiri, bp_kanan = st.columns(2)
                bp_a = dua_periode.cari_periode(bp_daftar, bp_kiri.selectbox(
                    "Periode A", bp_label, index=bp_label.index(bp_bawaan[0].label), key="periode_a"))
                bp_b = dua_periode.cari_periode(bp_daftar, bp_kanan.selectbox(
                    "Periode B", bp_label, index=bp_label.index(bp_bawaan[1].label), key="periode_b"))
                bp_baris = dua_periode.bandingkan(bp_df, bp_kolom, bp_a, bp_b)
                st.caption(dua_periode.teks_ringkasan(bp_baris, bp_a.label, bp_b.label))
                st.dataframe(pd.DataFrame(dua_periode.tabel_banding(bp_baris, bp_a.label, bp_b.label)),
                             hide_index=True, width="stretch")
    # APA: satu kotak pencarian untuk semua berkas data. MENGAPA: pertanyaan "kata ini ada di berkas mana?" tidak perlu
    # membuka berkas satu per satu.
    with st.expander(pencarian.JUDUL):
        st.caption(pencarian.PENGANTAR)
        kata_cari = st.text_input("Kata kunci", placeholder=f"contoh: {pencarian.CONTOH}", key="cari_data")
        if kata_cari.strip():
            tabel_cari = muat_tabel_pencarian()
            hasil_cari = pencarian.cari(tabel_cari, kata_cari)
            (st.success if hasil_cari else st.info)(pencarian.teks_ringkasan(hasil_cari, kata_cari, len(tabel_cari)))
            if hasil_cari:
                st.dataframe(pd.DataFrame(pencarian.tabel_hasil(hasil_cari)), hide_index=True, width="stretch")
                for cocokan in hasil_cari:
                    st.markdown(pencarian.contoh_markdown(cocokan, kata_cari))
    with st.expander(cuplikan.JUDUL):
        st.caption(cuplikan.PENGANTAR)
        cuplikan_lama = cuplikan.muat_cuplikan()
        if cuplikan_lama is None:
            st.info(cuplikan.TANPA_CUPLIKAN)
        else:
            daftar_perubahan = cuplikan.bandingkan(cuplikan_lama, cuplikan.buat_cuplikan())
            pesan = st.warning if cuplikan.ada_perubahan(daftar_perubahan) else st.success
            pesan(cuplikan.teks_ringkasan(daftar_perubahan, cuplikan_lama.get("dibuat")))
            st.dataframe(pd.DataFrame(cuplikan.tabel_perubahan(daftar_perubahan)), hide_index=True, width="stretch")

    # APA: satu berkas data sebagai halaman HTML A4 yang siap dicetak. MENGAPA: mencetak aplikasinya langsung ikut
    # membawa menu dan tombol, dan tabelnya terpotong di tepi layar.
    with st.expander(halaman_cetak.JUDUL):
        st.caption(halaman_cetak.PENGANTAR)
        tabel_cetak = muat_tabel_cetak(paket_data.tanda_isi())
        if not tabel_cetak:
            st.info(halaman_cetak.TANPA_DATA)
        else:
            hc_nama = list(tabel_cetak)
            hc_berkas = st.selectbox(
                "Berkas data", hc_nama, key="cetak_berkas",
                index=hc_nama.index(halaman_cetak.BERKAS_CONTOH) if halaman_cetak.BERKAS_CONTOH in hc_nama else 0,
            )
            hc_df = tabel_cetak[hc_berkas]
            hc_kolom = st.multiselect("Kolom yang dicetak", list(hc_df.columns), halaman_cetak.kolom_bawaan(hc_df),
                                      key="cetak_kolom")
            hc_baris = st.radio("Baris pertama yang dicetak", halaman_cetak.PILIHAN_BARIS, horizontal=True,
                                index=halaman_cetak.PILIHAN_BARIS.index(halaman_cetak.BARIS_BAWAAN), key="cetak_baris")
            try:
                hc_cetak = halaman_cetak.siapkan(hc_df, hc_kolom, hc_baris)
            except ValueError as e:
                st.info(f"Halaman belum bisa dibuat: {e}.")
            else:
                st.caption(halaman_cetak.teks_ringkasan(hc_df, hc_cetak))
                st.download_button("⬇️ Unduh halaman cetak (.html)",
                                   susun_halaman_cetak(paket_data.tanda_isi(), hc_berkas, tuple(hc_kolom), hc_baris,
                                                       sitasi.hari_ini()),
                                   halaman_cetak.nama_berkas_html(hc_berkas), "text/html", key="unduh_cetak")

    # APA: semua berkas tabel di data/ dalam satu buku kerja Excel, satu lembar per berkas plus lembar Daftar isi.
    # MENGAPA: banyak orang lebih nyaman mengolah angka di spreadsheet daripada membuka belasan CSV satu per satu.
    with st.expander(ekspor_excel.JUDUL):
        st.caption(ekspor_excel.PENGANTAR)
        daftar_excel, buku_excel = muat_ekspor_excel(paket_data.tanda_isi())
        st.caption(ekspor_excel.teks_ringkasan(daftar_excel))
        if daftar_excel:
            st.dataframe(ekspor_excel.tabel_daftar(daftar_excel), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh semua tabel (.xlsx)", buku_excel, ekspor_excel.nama_berkas_excel(),
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="unduh_excel")

    # APA: semua berkas data plus kamus, sumber, sitasi, dan lisensi dalam satu ZIP. MENGAPA: orang yang ingin
    # mengolah ulang angkanya cukup mengunduh sekali, lalu bisa mengecek keasliannya lewat MANIFEST.csv.
    with st.expander(paket_data.JUDUL):
        st.caption(paket_data.PENGANTAR)
        isi_paket, zip_paket = muat_paket_data(paket_data.tanda_isi())
        st.caption(paket_data.teks_ringkasan(isi_paket))
        st.dataframe(pd.DataFrame(paket_data.tabel_isi(isi_paket)), hide_index=True, width="stretch")
        if isi_paket:
            st.download_button("⬇️ Unduh paket data (.zip)", zip_paket, paket_data.nama_berkas_zip(), "application/zip",
                               key="unduh_paket_data")

    # APA: glosarium yang bisa dicari. MENGAPA: banyak singkatan teknis; pembaca baru bisa langsung mencari artinya.
    with st.expander(sitasi.JUDUL):
        st.markdown(sitasi.PENGANTAR)
        gaya_sitasi = st.radio("Gaya kutipan", sitasi.GAYA, horizontal=True, key="gaya_sitasi")
        tanggal_akses = sitasi.hari_ini()
        st.code(sitasi.sitasi_proyek(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.markdown("**Sumber data asli**")
        st.dataframe(pd.DataFrame(sitasi.tabel_sumber()), hide_index=True, width="stretch",
                     column_config={"Tautan": st.column_config.LinkColumn("Tautan")})
        st.code(sitasi.sitasi_sumber(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.download_button("⬇️ Unduh semua kutipan (.bib)", sitasi.berkas_bib(tanggal_akses),
                           sitasi.nama_berkas_bib(), "application/x-bibtex", key="unduh_bib")
    with st.expander("💡 Semua tips"):
        st.caption("Tips yang sama tampil bergiliran di atas setiap tab, satu per hari.")
        st.markdown(panduan.tips_markdown(LABEL_TAB))
    with st.expander("📖 Glosarium istilah"):
        kueri_istilah = st.text_input("Cari istilah", placeholder="contoh: z-score", key="cari_istilah")
        hasil_istilah = glosarium.cari_istilah(kueri_istilah)
        if not hasil_istilah:
            st.caption("Istilah tidak ditemukan. Coba kata lain.")
        for istilah, arti in hasil_istilah:
            st.markdown(f"**{istilah}**: {arti}")

    st.graphviz_chart(
        f"""
        digraph {{
          rankdir=LR; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11];
          yahoo [label="Yahoo Finance\\n(BTC-USD harian)", fillcolor="#cde2fb"];
          csvh  [label="data/btc_harga_harian.csv", fillcolor="#cde2fb"];
          csvb  [label="data/berita_besar.csv\\n(disusun manual, {len(berita_semua)} peristiwa)", fillcolor="#fde3d8"];
          det   [label="src/deteksi.py\\nreturn → volatilitas → z-score", fillcolor="#f0efec"];
          coc   [label="cocokkan_berita()\\n±1 hari", fillcolor="#f0efec"];
          app   [label="app.py (Streamlit + Plotly)\\nchart + titik + detail", fillcolor="#d9f3e9"];
          yahoo -> csvh [label="src/ambil_harga.py"]; csvh -> det -> coc -> app; csvb -> coc;
        }}
        """
    )
    st.markdown(
        """
### Sumber data
- **Harga**: Yahoo Finance `BTC-USD`, harga penutupan harian (UTC) sejak 1 Jan 2020. Gratis, tanpa API key.
  Snapshot disimpan di `data/btc_harga_harian.csv`; tombol di sidebar memperbaruinya.
- **Berita**: disusun manual di `data/berita_besar.csv` dari berita arus utama (Reuters, CNBC, Bloomberg,
  CoinDesk), rilis resmi (The Fed, SEC, BLS), dan Wikipedia untuk peristiwa besar. Tiap baris punya link sumber.

### Keterbatasan (penting dibaca)
1. **Korelasi ≠ sebab-akibat.** Berita yang berdekatan tanggalnya *kemungkinan* penyebab, bukan bukti.
   Sering ada beberapa faktor sekaligus (makro + likuidasi + sentimen).
2. **Pemilihan berita subjektif.** Dataset dikurasi satu orang dan bisa bias ke berita yang "terkenal".
   Titik abu-abu menunjukkan ada pergerakan besar yang belum ada catatannya.
3. **Harga harian menyembunyikan intraday.** Crash yang terjadi dan pulih dalam hari yang sama (flash crash)
   bisa tidak terdeteksi.
4. **Zona waktu.** Candle harian Yahoo berbasis UTC; berita sore hari AS masuk ke candle hari berikutnya.
   Karena itu ada toleransi ±1 hari.
5. **Bukan saran investasi.** Ini proyek belajar analisis data.
        """
    )
