"""
Aplikasi keuangan di browser (Streamlit): dashboard + CRUD.

Jalankan : streamlit run dashboard.py
Syarat   : satu folder dengan app_keuangan.py. Semua logika dan aturan data
           (cek saldo, kategori sistem, budget) tetap ada di class
           DatabaseKeuangan. File ini hanya berisi tampilan dan form.
"""
import calendar
import sqlite3
from datetime import date, datetime, timedelta
from html import escape

import pandas as pd
import streamlit as st

from app_keuangan import (
    KATEGORI_SISTEM,
    SQL_SALDO,
    AplikasiKeuangan,
    bulan_ini,
    rupiah,
    total_masuk_keluar,
)

st.set_page_config(page_title="Keuangan Pribadi", page_icon="💰", layout="wide")

# ------------------------------------------------------------------
# Tampilan. Palet: hijau hutan (kartu utama), emas (progres), limau (aksen),
# krem (latar). Semua warna kartu ditulis eksplisit supaya tidak bergantung tema.
# ------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* ---------- dasar ---------- */
.stApp, .stMarkdown, [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}
/* font ikon bawaan Streamlit harus tetap dipakai, kalau tidak ikon tampil sebagai teks */
[data-testid="stIconMaterial"], .material-symbols-rounded {
    font-family: 'Material Symbols Rounded' !important;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppDeployButton"] { display: none; }
.block-container { max-width: 1000px; padding-top: 2.2rem; }
h1 { font-size: 2.1rem !important; font-weight: 800 !important; letter-spacing: -0.025em; color: #16261a; }
h2, h3 { color: #16261a; font-weight: 700; letter-spacing: -0.01em; }
[data-testid="stCaptionContainer"] { color: #5d6b55; }

/* ---------- sidebar: menu berbentuk pil, item aktif berwarna limau ---------- */
[data-testid="stSidebar"] { background: #16261a; border-right: none; }
[data-testid="stSidebar"] * { color: #e8efdc !important; }
.brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 18px; margin: 6px 0 22px; }
.brand-tanda { width: 32px; height: 32px; border-radius: 10px; background: #d4ee7e; display: grid; place-items: center; }
[data-testid="stSidebar"] .brand-tanda, [data-testid="stSidebar"] .brand-tanda * { color: #16261a !important; font-weight: 800; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] { gap: 4px; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] { padding: 10px 14px; border-radius: 12px; width: 100%; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child { display: none; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover { background: #22351f; }
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] { background: #d4ee7e; }
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] * { color: #16261a !important; font-weight: 700; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] input,
[data-testid="stSidebar"] [data-testid="stSelectbox"] button {
    color: #16261a !important;
    -webkit-text-fill-color: #16261a !important;
    opacity: 1 !important;
}
/* Streamlit versi lama memakai komponen baseweb */
[data-testid="stSidebar"] [data-baseweb="select"] * {
    color: #16261a !important;
    -webkit-text-fill-color: #16261a !important;
    opacity: 1 !important;
}

/* ---------- kartu utama ---------- */
.hero { position: relative; overflow: hidden; background: #16261a; color: #f3f1e6; border-radius: 20px; padding: 26px 30px; }
.hero::after {
    content: ""; position: absolute; right: -80px; top: -80px; width: 280px; height: 280px; border-radius: 50%;
    background: repeating-radial-gradient(circle, transparent 0 22px, rgba(217, 169, 59, .17) 22px 23px);
    pointer-events: none;
}
.hero > * { position: relative; z-index: 1; }
.hero-atas { display: flex; justify-content: space-between; align-items: center; }
.hero-judul { font-size: 15px; font-weight: 600; opacity: .85; }
.chip { font-size: 13px; font-weight: 700; padding: 5px 13px; border-radius: 999px; }
.chip-aman { background: #d4ee7e; color: #16261a; }
.chip-hati { background: #d9a93b; color: #2a1f05; }
.chip-lewat { background: #e0685a; color: #2b0c08; }
.chip-netral { background: #3a4a3a; color: #e8efdc; }
.hero-label { margin-top: 20px; font-size: 14px; opacity: .7; }
.hero-angka { font-size: 42px; font-weight: 800; letter-spacing: -0.03em; margin: 2px 0 18px; }
.track { height: 10px; background: #2c3d2c; border-radius: 999px; overflow: hidden; }
.isi { height: 100%; background: #d9a93b; border-radius: 999px; }
.isi-lewat { background: #e0685a; }
.hero-baris { display: flex; justify-content: space-between; font-size: 13px; margin-top: 8px; opacity: .8; }
.pills { display: flex; gap: 10px; margin-top: 18px; flex-wrap: wrap; }
.pill { background: #22351f; border-radius: 999px; padding: 7px 15px; font-size: 14px; font-weight: 500; }

/* ---------- kartu: metrik, form, tabel, notifikasi ---------- */
[data-testid="stMetric"], [data-testid="stForm"] {
    background: #ffffff; border: 1px solid #e2e6d3; border-radius: 16px;
}
[data-testid="stMetric"] { padding: 14px 18px; }
[data-testid="stForm"] { padding: 22px 24px; }
[data-testid="stMetricLabel"] { color: #5d6b55; font-size: .85rem; }
[data-testid="stMetricValue"] { font-size: 1.55rem; font-weight: 800; color: #16261a; letter-spacing: -0.02em; }
[data-testid="stDataFrame"] { border: 1px solid #e2e6d3; border-radius: 14px; overflow: hidden; }
[data-testid="stAlert"] { border-radius: 14px; border: none; }

/* ---------- input dan tombol ---------- */
[data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"],
[data-testid="stSelectbox"] [role="group"] {
    background: #f3f6ea; border: 1px solid #d6ddc3; border-radius: 10px;
}
[data-testid="stTextInputRootElement"]:focus-within, [data-testid="stNumberInputContainer"]:focus-within {
    border-color: #2f5d3a; box-shadow: 0 0 0 2px rgba(47, 93, 58, .18);
}
[data-testid^="stBaseButton-primary"] {
    background: #16261a; border: none; border-radius: 10px; font-weight: 700; padding: .5rem 1.2rem;
}
[data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-primary"] * { color: #d4ee7e !important; }
[data-testid^="stBaseButton-primary"]:hover { background: #2f5d3a; }
[data-testid^="stBaseButton-secondary"] {
    background: #ffffff; border: 1px solid #c9d1b4; border-radius: 10px; font-weight: 600; color: #16261a;
}
[data-testid^="stBaseButton-secondary"]:hover { border-color: #2f5d3a; color: #2f5d3a; }

/* ---------- tab dan progres: aksen emas ---------- */
[data-testid="stTab"] { padding: 8px 16px; }
[data-testid="stTab"] p { font-weight: 600; color: #6a7762; }
[data-testid="stTab"][data-selected="true"] p { color: #16261a; font-weight: 700; }
.react-aria-SelectionIndicator { background: #d9a93b !important; height: 3px; border-radius: 3px; }
[data-testid="stProgress"] p { font-weight: 600; color: #16261a; }
[data-testid="stProgressBarTrack"] { background: #e1e7d0; border-radius: 999px; height: 10px; overflow: hidden; }
[data-testid="stProgressBarTrack"] > div { background: #d9a93b; border-radius: 999px; }

/* ---------- bar budget berwarna menurut status ---------- */
.pb { margin: 0 0 16px; }
.pb-label { display: flex; justify-content: space-between; gap: 12px; font-size: 14px; font-weight: 600; color: #16261a; }
.pb-label span:last-child { font-weight: 500; color: #5d6b55; }
.pb-track { height: 10px; background: #e1e7d0; border-radius: 999px; overflow: hidden; margin-top: 6px; }
.pb-isi { height: 100%; border-radius: 999px; }
.pb-aman { background: #6fae4a; }
.pb-hati { background: #d9a93b; }
.pb-lewat { background: #e0685a; }
[data-testid="stMetricValue"] *, [data-testid="stMetricLabel"] * { font-family: 'Plus Jakarta Sans', sans-serif; }

/* ---------- kalender aktivitas ---------- */
.kal { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; }
.kh { text-align: center; font-size: 13px; font-weight: 600; opacity: .6; padding-bottom: 2px; }
.sel { border-radius: 10px; min-height: 58px; padding: 7px 9px; font-size: 14px; font-weight: 700;
       display: flex; flex-direction: column; justify-content: space-between; }
.sel small { font-size: 11px; font-weight: 600; opacity: .75; min-height: 13px; }
.sel-kosong { background: transparent; }
.sel-nol { background: rgba(120, 120, 120, .13); }
.sel-hijau { background: rgba(124, 185, 80, .40); }
.sel-merah { background: rgba(224, 104, 90, .40); }
.sel-hariini { outline: 2px solid #16261a; }
.legenda { font-size: 13px; opacity: .7; margin-top: 10px; }

@media (max-width: 640px) {
    .hero { padding: 20px; }
    .hero-angka { font-size: 32px; }
    .sel { min-height: 44px; padding: 4px 6px; }
    .sel small { display: none; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------
# Koneksi (satu kali per server, bukan tiap klik)
# ------------------------------------------------------------------
@st.cache_resource
def muat_app():
    return AplikasiKeuangan()


app = muat_app()
db = app.db


# ------------------------------------------------------------------
# Fungsi bantu bersama
# ------------------------------------------------------------------
def sapaan():
    jam = datetime.now().hour
    if jam < 11:
        return "Selamat pagi"
    if jam < 15:
        return "Selamat siang"
    if jam < 19:
        return "Selamat sore"
    return "Selamat malam"


NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember"]


def nama_bulan(bulan):
    """'2026-12' -> 'Desember 2026'"""
    tahun, nomor = bulan.split("-")
    return f"{NAMA_BULAN[int(nomor) - 1]} {tahun}"


def ringkas(angka):
    """Angka singkat untuk sel kalender: 480000 -> 480rb, 3000000 -> 3jt."""
    if angka >= 1_000_000:
        return f"{angka / 1_000_000:.1f}".rstrip("0").rstrip(".") + "jt"
    if angka >= 1_000:
        return f"{angka // 1_000}rb"
    return str(angka)


def kirim(pesan, tipe="success"):
    """Simpan pesan supaya tetap tampil setelah halaman dimuat ulang."""
    st.session_state.setdefault("flash", []).append((tipe, pesan))


def tampil_flash():
    for tipe, pesan in st.session_state.pop("flash", []):
        getattr(st, tipe)(pesan)


def eksekusi(aksi, sukses):
    """Jalankan satu operasi database. Galat ditampilkan, kalau berhasil halaman dimuat ulang."""
    try:
        hasil = aksi()
    except ValueError as galat:
        st.error(str(galat))
        return
    except sqlite3.IntegrityError as galat:
        st.error(f"Data melanggar aturan tabel: {galat}")
        return
    kirim(sukses)
    if isinstance(hasil, str) and hasil:  # catat() mengembalikan peringatan budget
        kirim(hasil, "warning")
    st.rerun()


def opsi_dompet():
    """{id: 'Nama (saldo)'} untuk dropdown dompet."""
    df = db.ke_dataframe(SQL_SALDO)
    return {int(r.id): f"{r.nama} ({rupiah(r.saldo)})" for r in df.itertuples()}


def daftar_bulan():
    semua = db.df_transaksi(termasuk_transfer=True)
    bulan = {bulan_ini()} | (set(semua["bulan"]) if not semua.empty else set())
    return sorted(bulan, reverse=True)


def format_uang(df, kolom):
    salinan = df.copy()
    for k in kolom:
        salinan[k] = salinan[k].map(rupiah)
    return salinan


def teks_atau_kosong(nilai):
    return "" if pd.isna(nilai) else str(nilai)


def butuh_dompet():
    if not opsi_dompet():
        st.warning("Belum ada dompet. Buat dulu di halaman Dompet.")
        return False
    return True


# ------------------------------------------------------------------
# Halaman: Dashboard
# ------------------------------------------------------------------
def halaman_dashboard():
    saldo_df = db.ke_dataframe(SQL_SALDO)
    if saldo_df.empty:
        st.title("Dashboard")
        st.info("Belum ada dompet atau transaksi. Isi data contoh, atau buat dompet pertamamu di halaman Dompet.")
        if st.button("Isi data contoh", type="primary"):
            app.menu_demo()
            st.rerun()
        return

    semua_transaksi = db.df_transaksi(termasuk_transfer=True)
    with st.sidebar:
        st.subheader("Periode")
        bulan = st.selectbox("Bulan", daftar_bulan())

    st.title("Dashboard")
    tampil_flash()
    st.caption(f"{sapaan()}. Menampilkan periode {nama_bulan(bulan)}.")
    sembunyi = st.toggle("Sembunyikan saldo", value=False)

    def uang(angka):
        return "Rp ••••••" if sembunyi else rupiah(angka)

    total_saldo = int(saldo_df["saldo"].sum())
    df_bulan = db.df_transaksi(bulan)  # tanpa transfer antar dompet
    masuk, keluar = total_masuk_keluar(df_bulan)
    budget = db.df_budget(bulan)
    tabungan, hutang = db.df_tabungan(), db.df_hutang()
    total_tabungan = int(tabungan["terkumpul"].sum()) if not tabungan.empty else 0
    sisa_hutang = int(hutang["sisa"].sum()) if not hutang.empty else 0

    # ---- Kartu utama
    if budget.empty:
        persen, chip, kelas = 0.0, "Belum ada budget", "netral"
        keterangan = "Atur budget kategori untuk memantau pengeluaran bulan ini"
    else:
        terpakai, batas = int(budget["terpakai"].sum()), int(budget["batas"].sum())
        persen = terpakai / batas * 100
        if persen > 100:
            chip, kelas = "Terlewati", "lewat"
        elif persen >= 80:
            chip, kelas = "Hampir habis", "hati"
        else:
            chip, kelas = "Aman", "aman"
        keterangan = f"Terpakai {uang(terpakai)} dari budget {uang(batas)}"

    lebar = min(persen, 100)
    kelas_isi = "isi isi-lewat" if persen > 100 else "isi"
    st.markdown(
        f"""
        <div class="hero">
          <div class="hero-atas">
            <span class="hero-judul">Sekilas {nama_bulan(bulan)}</span>
            <span class="chip chip-{kelas}">{chip}</span>
          </div>
          <div class="hero-label">Total saldo semua dompet</div>
          <div class="hero-angka">{uang(total_saldo)}</div>
          <div class="track"><div class="{kelas_isi}" style="width:{lebar:.0f}%"></div></div>
          <div class="hero-baris"><span>{keterangan}</span><span>{persen:.0f}%</span></div>
          <div class="pills">
            <span class="pill">Pemasukan {uang(masuk)}</span>
            <span class="pill">Pengeluaran {uang(keluar)}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- Posisi keuangan
    st.write("")
    k1, k2, k3 = st.columns(3)
    k1.metric("Tabungan terkumpul", uang(total_tabungan))
    k2.metric("Sisa hutang", uang(sisa_hutang))
    k3.metric("Kekayaan bersih", uang(total_saldo + total_tabungan - sisa_hutang))

    # ---- Perlu perhatian
    st.subheader("Perlu perhatian")
    bermasalah = budget[budget["status"] != "Aman"] if not budget.empty else budget
    if bermasalah.empty:
        st.success("Semua budget bulan ini masih aman.")
    for b in bermasalah.itertuples():
        if b.status == "Lewat":
            st.error(f"Budget {b.kategori} terlewati {rupiah(b.terpakai - b.batas)} ({b.persen:.0f}%).")
        else:
            st.warning(f"Budget {b.kategori} hampir habis: {b.persen:.0f}% dari {rupiah(b.batas)}.")

    # ---- Transaksi hari ini
    st.subheader("Transaksi hari ini")
    hari = semua_transaksi[semua_transaksi["tanggal"] == date.today().isoformat()]
    if hari.empty:
        st.info("Belum ada transaksi hari ini. Catat lewat halaman Transaksi.")
    else:
        tabel = format_uang(hari[["jenis", "kategori", "jumlah", "dompet", "catatan"]], ["jumlah"])
        tabel["catatan"] = tabel["catatan"].fillna("")
        st.dataframe(tabel, hide_index=True)

    # ---- Aktivitas bulan ini
    st.subheader("Aktivitas bulan ini")
    tampilan = st.radio("Tampilan", ["Status", "Rupiah"], horizontal=True, label_visibility="collapsed")

    tahun, nomor_bulan = (int(x) for x in bulan.split("-"))
    semua_hari = range(1, calendar.monthrange(tahun, nomor_bulan)[1] + 1)
    if df_bulan.empty:
        harian = pd.DataFrame(0, index=semua_hari, columns=["Pemasukan", "Pengeluaran"])
    else:
        harian = (
            df_bulan.assign(hari=df_bulan["tanggal"].str[8:10].astype(int))
            .pivot_table(index="hari", columns="jenis", values="jumlah", aggfunc="sum", fill_value=0)
            .reindex(index=semua_hari, columns=["Pemasukan", "Pengeluaran"], fill_value=0)
        )

    if tampilan == "Rupiah":
        st.bar_chart(harian, color=["#7cb950", "#e0685a"])
        return

    html = "".join(f"<div class='kh'>{h}</div>" for h in ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"])
    for minggu in calendar.monthcalendar(tahun, nomor_bulan):
        for tgl in minggu:
            if tgl == 0:
                html += "<div class='sel sel-kosong'></div>"
                continue
            m, k = int(harian.loc[tgl, "Pemasukan"]), int(harian.loc[tgl, "Pengeluaran"])
            if m == 0 and k == 0:
                warna = "sel-nol"
            elif m >= k:
                warna = "sel-hijau"
            else:
                warna = "sel-merah"
            if date(tahun, nomor_bulan, tgl) == date.today():
                warna += " sel-hariini"
            selisih = m - k
            kecil = "" if selisih == 0 else ("+" if selisih > 0 else "-") + ringkas(abs(selisih))
            html += (f"<div class='sel {warna}' title='Masuk {rupiah(m)}, keluar {rupiah(k)}'>"
                     f"{tgl}<small>{kecil}</small></div>")
    st.markdown(f"<div class='kal'>{html}</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='legenda'>Hijau: pemasukan sama atau lebih besar dari pengeluaran. "
        "Merah: pengeluaran lebih besar. Abu-abu: tidak ada transaksi. "
        "Angka kecil di tiap tanggal adalah selisih harian (rb = ribu, jt = juta).</div>",
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------
# Halaman: Transaksi (Create, Read, Update, Delete)
# ------------------------------------------------------------------
def halaman_transaksi():
    st.title("Transaksi")
    tampil_flash()
    tab_daftar, tab_catat, tab_ubah = st.tabs(["Daftar", "Catat baru", "Ubah atau hapus"])

    # READ
    with tab_daftar:
        c1, c2 = st.columns(2)
        bulan = c1.selectbox("Bulan", ["Semua"] + daftar_bulan(), key="trx_bulan")
        jenis = c2.selectbox("Jenis", ["Semua", "Pemasukan", "Pengeluaran"], key="trx_jenis")
        df = db.df_transaksi(None if bulan == "Semua" else bulan, termasuk_transfer=True)
        if jenis != "Semua":
            df = df[df["jenis"] == jenis]
        if df.empty:
            st.info("Tidak ada transaksi untuk filter ini.")
        else:
            tampil = df.drop(columns=["bulan"])
            st.dataframe(format_uang(tampil, ["jumlah"]), hide_index=True)
            st.download_button(
                "Unduh CSV",
                data=tampil.to_csv(index=False).encode("utf-8"),
                file_name=f"transaksi_{bulan}.csv",
                mime="text/csv",
            )

    # CREATE
    with tab_catat:
        dompet = opsi_dompet()
        if butuh_dompet():
            with st.form("form_catat", clear_on_submit=True):
                jenis = st.radio("Jenis", ["Pengeluaran", "Pemasukan"], horizontal=True)
                id_dompet = st.selectbox("Dompet", list(dompet), format_func=lambda i: dompet[i])
                tanggal = st.date_input("Tanggal", value=date.today())
                kategori = st.text_input("Kategori (mis. Makan, Transport, Gaji)")
                jumlah = st.number_input("Jumlah (Rp)", min_value=0, step=1000)
                catatan = st.text_input("Catatan (boleh kosong)")
                simpan = st.form_submit_button("Simpan transaksi", type="primary")
            ada = db.kategori_dipakai("Pengeluaran") + db.kategori_dipakai("Pemasukan")
            if ada:
                st.caption("Kategori yang pernah dipakai: " + ", ".join(sorted(set(ada))))
            if simpan:
                if not kategori.strip() or jumlah <= 0:
                    st.error("Kategori wajib diisi dan jumlah harus lebih dari 0.")
                else:
                    eksekusi(
                        lambda: db.catat(jenis, tanggal, kategori.strip().title(), int(jumlah),
                                         id_dompet, catatan.strip()),
                        f"{jenis} {rupiah(jumlah)} tercatat.",
                    )

    # UPDATE + DELETE
    with tab_ubah:
        df = db.df_transaksi()
        df = df[~df["kategori"].isin(KATEGORI_SISTEM)]  # Tabungan/Cicilan dikelola dari halamannya
        if df.empty:
            st.info("Belum ada transaksi yang bisa diubah.")
        else:
            baris = df.set_index("id")
            pilih = st.selectbox(
                "Pilih transaksi",
                baris.index.tolist(),
                format_func=lambda i: (f"#{i} | {baris.loc[i, 'tanggal']} | {baris.loc[i, 'kategori']} "
                                       f"| {rupiah(baris.loc[i, 'jumlah'])}"),
            )
            r = baris.loc[pilih]
            st.caption("Tanggal, jenis, dan dompet tidak bisa diubah. Kalau salah, hapus lalu catat ulang.")
            with st.form(f"form_ubah_{pilih}"):
                kategori = st.text_input("Kategori", value=r["kategori"])
                jumlah = st.number_input("Jumlah (Rp)", min_value=1, step=1000, value=int(r["jumlah"]))
                catatan = st.text_input("Catatan", value=teks_atau_kosong(r["catatan"]))
                yakin = st.checkbox("Saya yakin ingin menghapus transaksi ini")
                a, b = st.columns(2)
                simpan = a.form_submit_button("Simpan perubahan", type="primary")
                hapus = b.form_submit_button("Hapus transaksi")
            if simpan:
                eksekusi(
                    lambda: db.ubah_transaksi(int(pilih), kategori.strip().title(), int(jumlah), catatan.strip()),
                    f"Transaksi #{pilih} diperbarui.",
                )
            if hapus:
                if not yakin:
                    st.error("Centang kotak konfirmasi dulu sebelum menghapus.")
                else:
                    eksekusi(lambda: db.hapus_transaksi(int(pilih)), f"Transaksi #{pilih} dihapus.")


# ------------------------------------------------------------------
# Halaman: Dompet
# ------------------------------------------------------------------
def halaman_dompet():
    st.title("Dompet")
    tampil_flash()
    saldo = db.ke_dataframe(SQL_SALDO)
    if saldo.empty:
        st.info("Belum ada dompet. Buat yang pertama lewat tab Tambah.")
    else:
        st.dataframe(
            format_uang(saldo.rename(columns={"saldo_awal": "saldo awal"}), ["saldo awal", "saldo"]),
            hide_index=True,
        )
        st.metric("Total saldo", rupiah(saldo["saldo"].sum()))

    tab_tambah, tab_ubah, tab_transfer, tab_nonaktif = st.tabs(
        ["Tambah", "Ganti nama", "Transfer", "Nonaktifkan"]
    )
    dompet = opsi_dompet()

    with tab_tambah:
        with st.form("form_dompet", clear_on_submit=True):
            nama = st.text_input("Nama dompet (mis. Tunai, Bank BCA, GoPay)")
            saldo_awal = st.number_input("Saldo awal (Rp)", min_value=0, step=10000)
            simpan = st.form_submit_button("Buat dompet", type="primary")
        if simpan:
            if not nama.strip():
                st.error("Nama dompet wajib diisi.")
            else:
                eksekusi(lambda: db.tambah_dompet(nama.strip(), int(saldo_awal)),
                         f"Dompet '{nama.strip()}' dibuat.")

    with tab_ubah:
        if dompet:
            with st.form("form_ganti_nama", clear_on_submit=True):
                id_dompet = st.selectbox("Dompet", list(dompet), format_func=lambda i: dompet[i])
                nama_baru = st.text_input("Nama baru")
                simpan = st.form_submit_button("Simpan nama", type="primary")
            if simpan:
                if not nama_baru.strip():
                    st.error("Nama baru wajib diisi.")
                else:
                    eksekusi(lambda: db.ubah_dompet(id_dompet, nama_baru.strip()),
                             f"Nama dompet diganti menjadi '{nama_baru.strip()}'.")
        else:
            st.info("Belum ada dompet.")

    with tab_transfer:
        if len(dompet) < 2:
            st.info("Transfer butuh minimal dua dompet.")
        else:
            with st.form("form_transfer", clear_on_submit=True):
                dari = st.selectbox("Dari", list(dompet), format_func=lambda i: dompet[i])
                ke = st.selectbox("Ke", list(dompet), format_func=lambda i: dompet[i], index=1)
                jumlah = st.number_input("Jumlah (Rp)", min_value=0, step=10000)
                tanggal = st.date_input("Tanggal", value=date.today())
                simpan = st.form_submit_button("Transfer", type="primary")
            if simpan:
                if jumlah <= 0:
                    st.error("Jumlah harus lebih dari 0.")
                else:
                    eksekusi(lambda: db.transfer(dari, ke, int(jumlah), tanggal),
                             f"Transfer {rupiah(jumlah)} berhasil.")

    with tab_nonaktif:
        if dompet:
            st.caption("Dompet harus berisi saldo 0. Pindahkan dulu sisa saldonya lewat tab Transfer. "
                       "Riwayat transaksinya tetap tersimpan.")
            with st.form("form_nonaktif"):
                id_dompet = st.selectbox("Dompet", list(dompet), format_func=lambda i: dompet[i])
                yakin = st.checkbox("Saya yakin ingin menonaktifkan dompet ini")
                simpan = st.form_submit_button("Nonaktifkan")
            if simpan:
                if not yakin:
                    st.error("Centang kotak konfirmasi dulu.")
                else:
                    eksekusi(lambda: db.nonaktifkan_dompet(id_dompet), "Dompet dinonaktifkan.")
        else:
            st.info("Belum ada dompet.")


# ------------------------------------------------------------------
# Halaman: Budget
# ------------------------------------------------------------------
def halaman_budget():
    st.title("Budget")
    tampil_flash()
    bulan = st.selectbox("Bulan", daftar_bulan(), key="budget_bulan")
    df = db.df_budget(bulan)
    if df.empty:
        st.info(f"Belum ada budget untuk {bulan}.")
    else:
        kelas = {"Aman": "pb-aman", "Hati-hati": "pb-hati", "Lewat": "pb-lewat"}
        for b in df.itertuples():
            st.markdown(
                f"<div class='pb'><div class='pb-label'><span>{escape(b.kategori)}</span>"
                f"<span>{rupiah(b.terpakai)} dari {rupiah(b.batas)} ({b.persen:.0f}%)</span></div>"
                f"<div class='pb-track'><div class='pb-isi {kelas[b.status]}' "
                f"style='width:{min(b.persen, 100):.0f}%'></div></div></div>",
                unsafe_allow_html=True,
            )

    tab_atur, tab_hapus = st.tabs(["Atur budget", "Hapus"])
    with tab_atur:
        st.caption("Kategori yang sudah punya budget di bulan ini akan diperbarui batasnya.")
        with st.form("form_budget", clear_on_submit=True):
            kategori = st.text_input("Kategori pengeluaran")
            batas = st.number_input("Batas pengeluaran (Rp)", min_value=0, step=50000)
            simpan = st.form_submit_button("Simpan budget", type="primary")
        ada = db.kategori_dipakai("Pengeluaran")
        if ada:
            st.caption("Kategori yang pernah dipakai: " + ", ".join(ada))
        if simpan:
            if not kategori.strip() or batas <= 0:
                st.error("Kategori wajib diisi dan batas harus lebih dari 0.")
            elif kategori.strip().title() in KATEGORI_SISTEM:
                st.error("Kategori itu dipakai sistem. Pilih nama lain.")
            else:
                eksekusi(lambda: db.atur_budget(bulan, kategori.strip().title(), int(batas)),
                         f"Budget {kategori.strip().title()} {bulan} = {rupiah(batas)}.")
    with tab_hapus:
        if df.empty:
            st.info("Tidak ada budget untuk dihapus.")
        else:
            with st.form("form_hapus_budget"):
                kategori = st.selectbox("Kategori", df["kategori"].tolist())
                yakin = st.checkbox("Saya yakin ingin menghapus budget ini")
                hapus = st.form_submit_button("Hapus budget")
            if hapus:
                if not yakin:
                    st.error("Centang kotak konfirmasi dulu.")
                else:
                    eksekusi(lambda: db.hapus_budget(bulan, kategori), f"Budget {kategori} {bulan} dihapus.")


# ------------------------------------------------------------------
# Halaman: Tabungan target
# ------------------------------------------------------------------
def halaman_tabungan():
    st.title("Tabungan target")
    tampil_flash()
    df = db.df_tabungan()
    if df.empty:
        st.info("Belum ada target tabungan. Buat yang pertama lewat tab Buat target.")
    for t in df.itertuples():
        st.progress(
            min(t.persen / 100, 1.0),
            text=f"{t.nama}: {rupiah(t.terkumpul)} dari {rupiah(t.target)} ({t.persen:.0f}%)",
        )
        if t.sisa > 0:
            st.caption(f"Tenggat {t.tenggat}. Perlu menabung sekitar {rupiah(t.per_bulan)} per bulan.")
        else:
            st.caption("Target tercapai.")

    tab_buat, tab_setor = st.tabs(["Buat target", "Setor"])
    with tab_buat:
        with st.form("form_buat_tabungan", clear_on_submit=True):
            nama = st.text_input("Nama target (mis. Laptop Baru)")
            target = st.number_input("Nominal target (Rp)", min_value=0, step=100000)
            tenggat = st.date_input("Tenggat", value=date.today() + timedelta(days=180))
            simpan = st.form_submit_button("Buat target", type="primary")
        if simpan:
            if not nama.strip() or target <= 0:
                st.error("Nama wajib diisi dan target harus lebih dari 0.")
            else:
                eksekusi(lambda: db.buat_tabungan(nama.strip(), int(target), tenggat),
                         f"Target '{nama.strip()}' dibuat.")
    with tab_setor:
        belum = df[df["sisa"] > 0] if not df.empty else df
        dompet = opsi_dompet()
        if belum.empty:
            st.info("Tidak ada target yang masih berjalan.")
        elif butuh_dompet():
            target_map = {int(r.id): f"{r.nama} (sisa {rupiah(r.sisa)})" for r in belum.itertuples()}
            with st.form("form_setor"):
                id_t = st.selectbox("Target", list(target_map), format_func=lambda i: target_map[i])
                id_d = st.selectbox("Ambil dari dompet", list(dompet), format_func=lambda i: dompet[i])
                jumlah = st.number_input("Jumlah setoran (Rp)", min_value=0, step=50000)
                tanggal = st.date_input("Tanggal", value=date.today())
                simpan = st.form_submit_button("Setor", type="primary")
            if simpan:
                if jumlah <= 0:
                    st.error("Jumlah harus lebih dari 0.")
                else:
                    eksekusi(lambda: db.setor_tabungan(id_t, id_d, int(jumlah), tanggal),
                             f"Setoran {rupiah(jumlah)} masuk.")
    st.caption("Target tidak bisa dihapus karena setorannya sudah tercatat sebagai pengeluaran di dompet.")


# ------------------------------------------------------------------
# Halaman: Hutang dan cicilan
# ------------------------------------------------------------------
def halaman_hutang():
    st.title("Hutang dan cicilan")
    tampil_flash()
    df = db.df_hutang()
    if df.empty:
        st.info("Tidak ada hutang tercatat.")
    for h in df.itertuples():
        st.progress(
            min(h.persen / 100, 1.0),
            text=f"{h.nama}: terbayar {rupiah(h.terbayar)} dari {rupiah(h.total)} ({h.persen:.0f}%, {h.status})",
        )
        if h.sisa > 0:
            st.caption(f"Sisa {rupiah(h.sisa)}. Cicilan {rupiah(h.cicilan)} per bulan, sekitar {h.sisa_bulan} bulan lagi.")

    tab_tambah, tab_bayar = st.tabs(["Catat hutang", "Bayar cicilan"])
    with tab_tambah:
        with st.form("form_hutang", clear_on_submit=True):
            nama = st.text_input("Nama hutang (mis. Cicilan HP)")
            total = st.number_input("Total yang harus dibayar (Rp)", min_value=0, step=100000)
            cicilan = st.number_input("Cicilan per bulan (Rp)", min_value=0, step=50000)
            simpan = st.form_submit_button("Catat hutang", type="primary")
        if simpan:
            if not nama.strip() or total <= 0 or cicilan <= 0:
                st.error("Nama, total, dan cicilan wajib diisi (lebih dari 0).")
            else:
                eksekusi(lambda: db.tambah_hutang(nama.strip(), int(total), int(cicilan)),
                         f"Hutang '{nama.strip()}' dicatat.")
    with tab_bayar:
        berjalan = df[df["sisa"] > 0] if not df.empty else df
        dompet = opsi_dompet()
        if berjalan.empty:
            st.info("Tidak ada hutang yang masih berjalan.")
        elif butuh_dompet():
            hutang_map = {int(r.id): f"{r.nama} (sisa {rupiah(r.sisa)})" for r in berjalan.itertuples()}
            id_h = st.selectbox("Hutang", list(hutang_map), format_func=lambda i: hutang_map[i])
            baris = berjalan.set_index("id").loc[id_h]
            with st.form(f"form_bayar_{id_h}"):
                id_d = st.selectbox("Bayar dari dompet", list(dompet), format_func=lambda i: dompet[i])
                jumlah = st.number_input(
                    "Jumlah (Rp)", min_value=0, step=10000,
                    value=int(min(baris["cicilan"], baris["sisa"])),
                )
                tanggal = st.date_input("Tanggal", value=date.today())
                simpan = st.form_submit_button("Bayar", type="primary")
            if simpan:
                if jumlah <= 0:
                    st.error("Jumlah harus lebih dari 0.")
                else:
                    eksekusi(lambda: db.bayar_cicilan(id_h, id_d, int(jumlah), tanggal),
                             f"Pembayaran {rupiah(jumlah)} tercatat.")
    st.caption("Hutang tidak bisa dihapus karena pembayarannya sudah tercatat sebagai pengeluaran di dompet.")


# ------------------------------------------------------------------
# Navigasi
# ------------------------------------------------------------------
HALAMAN = {
    "Dashboard": halaman_dashboard,
    "Transaksi": halaman_transaksi,
    "Dompet": halaman_dompet,
    "Budget": halaman_budget,
    "Tabungan": halaman_tabungan,
    "Hutang": halaman_hutang,
}

with st.sidebar:
    st.markdown(
        "<div class='brand'><span class='brand-tanda'><span>K</span></span>Keuangan pribadi</div>",
        unsafe_allow_html=True,
    )
    pilihan = st.radio("Menu", list(HALAMAN), label_visibility="collapsed")

HALAMAN[pilihan]()
