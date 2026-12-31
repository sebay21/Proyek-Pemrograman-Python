"""
Aplikasi Keuangan Pribadi
Proyek mata kuliah Pemrograman Python, Teknik Informatika.

Fitur : catat pemasukan/pengeluaran, kelola dompet, atur budget,
        tabungan target, hutang/cicilan, laporan keuangan.

Jalankan di terminal : python app_keuangan.py
Jalankan di Colab    : tempel semua kode ke satu sel, lalu jalankan.

Komentar "Pertemuan N" menunjuk ke materi kuliah yang dipakai di bagian itu.
"""
import csv
import json
import math
import os
import sqlite3
from datetime import date, datetime, timedelta

import pandas as pd

DB_FILE = "keuangan.db"
# Kategori yang dibuat otomatis oleh fitur lain. Tidak bisa diisi/diubah manual.
KATEGORI_SISTEM = {"Transfer", "Tabungan", "Cicilan"}
TABEL = ["dompet", "transaksi", "budget", "tabungan", "hutang"]

# Saldo dompet = saldo awal + pemasukan - pengeluaran (dihitung di SQL, tidak disimpan)
SQL_SALDO = """
    SELECT d.id, d.nama, d.saldo_awal,
           d.saldo_awal + COALESCE(SUM(CASE t.jenis
               WHEN 'Pemasukan'   THEN  t.jumlah
               WHEN 'Pengeluaran' THEN -t.jumlah END), 0) AS saldo
    FROM dompet d
    LEFT JOIN transaksi t ON t.id_dompet = d.id AND t.aktif = 1
    WHERE d.aktif = 1
    GROUP BY d.id, d.nama, d.saldo_awal
    ORDER BY d.id
"""


# ------------------------------------------------------------------
# Fungsi bantu (Pertemuan 4: def/return/math, Pertemuan 5: rekursif)
# ------------------------------------------------------------------
def rupiah(angka):
    teks = f"{abs(int(angka)):,}".replace(",", ".")
    return ("-Rp " if angka < 0 else "Rp ") + teks


def batang(persen, panjang=20):
    """Bar teks sederhana untuk progress, mis. ████████░░░░"""
    isi = round(min(max(persen, 0), 100) / 100 * panjang)
    return "█" * isi + "░" * (panjang - isi)


def bulan_ini():
    return date.today().strftime("%Y-%m")


def kebutuhan_per_bulan(sisa, tenggat):
    """Berapa yang harus ditabung per bulan agar target tercapai tepat waktu."""
    if sisa <= 0:
        return 0
    hari_lagi = (date.fromisoformat(tenggat) - date.today()).days
    bulan_lagi = max(1, math.ceil(hari_lagi / 30))
    return math.ceil(sisa / bulan_lagi)


def total_masuk_keluar(df):
    if df.empty:
        return 0, 0
    per_jenis = df.groupby("jenis")["jumlah"].sum()
    return int(per_jenis.get("Pemasukan", 0)), int(per_jenis.get("Pengeluaran", 0))


def minta_angka(pesan, minimum=0):
    """Input angka. Kalau salah, fungsi memanggil dirinya sendiri lagi."""
    try:
        nilai = int(input(pesan).replace(".", "").strip())
        if nilai < minimum:
            raise ValueError
        return nilai
    except ValueError:
        print(f"  Isi dengan angka bulat, minimal {minimum}.")
        return minta_angka(pesan, minimum)


def minta_angka_opsional(pesan):
    """Kosong = None (artinya: pakai nilai bawaan)."""
    teks = input(pesan).replace(".", "").strip()
    if teks == "":
        return None
    if not teks.isdigit() or int(teks) < 1:
        print("  Isi dengan angka bulat positif, atau kosongkan.")
        return minta_angka_opsional(pesan)
    return int(teks)


def minta_teks(pesan):
    while True:
        teks = input(pesan).strip()
        if teks:
            return teks
        print("  Tidak boleh kosong.")


def minta_tanggal(pesan, wajib=False):
    """Enter = hari ini. Format salah memicu ValueError (ditangkap menu)."""
    teks = input(pesan).strip()
    if teks == "":
        if wajib:
            raise ValueError("Tanggal wajib diisi.")
        return date.today()
    return datetime.strptime(teks, "%Y-%m-%d").date()


def minta_bulan(pesan, boleh_semua=False):
    teks = input(pesan).strip()
    if teks == "":
        return bulan_ini()
    if boleh_semua and teks.lower() == "semua":
        return None
    return datetime.strptime(teks, "%Y-%m").strftime("%Y-%m")


def tampil(df, kolom_rupiah=(), kosong="(belum ada data)"):
    if df.empty:
        print(kosong)
        return
    salinan = df.copy()
    if "catatan" in salinan:
        salinan["catatan"] = salinan["catatan"].fillna("")
    for kolom in kolom_rupiah:
        salinan[kolom] = salinan[kolom].map(rupiah)
    print(salinan.to_string(index=False))


# ------------------------------------------------------------------
# Kelas database (Pertemuan 7: OOP, 11-15: SQLite + Pandas)
# ------------------------------------------------------------------
class DatabaseKeuangan:
    def __init__(self, nama_file=DB_FILE):
        self.nama_file = nama_file
        self._buka()

    def _buka(self):
        # check_same_thread=False: Streamlit menjalankan skrip di thread berbeda
        self.koneksi = sqlite3.connect(self.nama_file, check_same_thread=False)
        self.koneksi.row_factory = sqlite3.Row
        self.koneksi.execute("PRAGMA foreign_keys = ON")
        self._buat_tabel()

    def tutup(self):
        self.koneksi.close()

    def _buat_tabel(self):
        with self.koneksi:
            self.koneksi.execute(
                """CREATE TABLE IF NOT EXISTS dompet (
                       id         INTEGER PRIMARY KEY AUTOINCREMENT,
                       nama       VARCHAR(30) NOT NULL UNIQUE,
                       saldo_awal INTEGER NOT NULL DEFAULT 0,
                       aktif      INTEGER NOT NULL DEFAULT 1)"""
            )
            self.koneksi.execute(
                """CREATE TABLE IF NOT EXISTS transaksi (
                       id        INTEGER PRIMARY KEY AUTOINCREMENT,
                       tanggal   TEXT NOT NULL,
                       jenis     VARCHAR(12) NOT NULL
                                 CHECK (jenis IN ('Pemasukan', 'Pengeluaran')),
                       kategori  VARCHAR(30) NOT NULL,
                       jumlah    INTEGER NOT NULL CHECK (jumlah > 0),
                       id_dompet INTEGER NOT NULL,
                       catatan   VARCHAR(100),
                       aktif     INTEGER NOT NULL DEFAULT 1,
                       FOREIGN KEY (id_dompet) REFERENCES dompet(id))"""
            )
            self.koneksi.execute(
                """CREATE TABLE IF NOT EXISTS budget (
                       id       INTEGER PRIMARY KEY AUTOINCREMENT,
                       bulan    TEXT NOT NULL,
                       kategori VARCHAR(30) NOT NULL,
                       batas    INTEGER NOT NULL CHECK (batas > 0),
                       UNIQUE (bulan, kategori))"""
            )
            self.koneksi.execute(
                """CREATE TABLE IF NOT EXISTS tabungan (
                       id        INTEGER PRIMARY KEY AUTOINCREMENT,
                       nama      VARCHAR(40) NOT NULL,
                       target    INTEGER NOT NULL CHECK (target > 0),
                       terkumpul INTEGER NOT NULL DEFAULT 0,
                       tenggat   TEXT NOT NULL)"""
            )
            self.koneksi.execute(
                """CREATE TABLE IF NOT EXISTS hutang (
                       id       INTEGER PRIMARY KEY AUTOINCREMENT,
                       nama     VARCHAR(40) NOT NULL,
                       total    INTEGER NOT NULL CHECK (total > 0),
                       cicilan  INTEGER NOT NULL CHECK (cicilan > 0),
                       terbayar INTEGER NOT NULL DEFAULT 0)"""
            )

    def ke_dataframe(self, sql, params=()):
        return pd.read_sql_query(sql, self.koneksi, params=params or ())

    # ---- dompet --------------------------------------------------
    def tambah_dompet(self, nama, saldo_awal):
        with self.koneksi:
            hasil = self.koneksi.execute(
                "INSERT INTO dompet (nama, saldo_awal) VALUES (:nama, :saldo)",
                {"nama": nama, "saldo": saldo_awal},
            )
        return hasil.lastrowid

    def _dompet(self, id_dompet):
        for baris in self.koneksi.execute(SQL_SALDO):
            if baris["id"] == id_dompet:
                return baris
        raise ValueError("Dompet tidak ditemukan atau sudah nonaktif.")

    @staticmethod
    def _pastikan_saldo(dompet, jumlah):
        if dompet["saldo"] < jumlah:
            raise ValueError(
                f"Saldo {dompet['nama']} hanya {rupiah(dompet['saldo'])}, "
                f"tidak cukup untuk {rupiah(jumlah)}."
            )

    def nonaktifkan_dompet(self, id_dompet):
        """Soft delete (Pertemuan 14): dompet disembunyikan, riwayatnya tetap ada."""
        dompet = self._dompet(id_dompet)
        if dompet["saldo"] != 0:
            raise ValueError(
                f"Saldo {dompet['nama']} masih {rupiah(dompet['saldo'])}. "
                "Pindahkan dulu lewat transfer."
            )
        with self.koneksi:
            self.koneksi.execute("UPDATE dompet SET aktif = 0 WHERE id = ?", (id_dompet,))

    def ubah_dompet(self, id_dompet, nama_baru):
        self._dompet(id_dompet)  # pastikan dompet ada dan aktif
        with self.koneksi:
            self.koneksi.execute(
                "UPDATE dompet SET nama = :nama WHERE id = :id",
                {"nama": nama_baru, "id": id_dompet},
            )

    def transfer(self, dari, ke, jumlah, tanggal):
        if dari == ke:
            raise ValueError("Dompet asal dan tujuan tidak boleh sama.")
        asal, tujuan = self._dompet(dari), self._dompet(ke)
        self._pastikan_saldo(asal, jumlah)
        with self.koneksi:  # dua baris sekaligus: berhasil semua atau batal semua
            self._insert(tanggal, "Pengeluaran", "Transfer", jumlah, dari, f"ke {tujuan['nama']}")
            self._insert(tanggal, "Pemasukan", "Transfer", jumlah, ke, f"dari {asal['nama']}")

    # ---- transaksi -----------------------------------------------
    def _insert(self, tanggal, jenis, kategori, jumlah, id_dompet, catatan=""):
        hasil = self.koneksi.execute(
            """INSERT INTO transaksi (tanggal, jenis, kategori, jumlah, id_dompet, catatan)
               VALUES (:tanggal, :jenis, :kategori, :jumlah, :id_dompet, :catatan)""",
            {"tanggal": tanggal.isoformat(), "jenis": jenis, "kategori": kategori,
             "jumlah": jumlah, "id_dompet": id_dompet, "catatan": catatan},
        )
        return hasil.lastrowid

    def catat(self, jenis, tanggal, kategori, jumlah, id_dompet, catatan=""):
        """Catat transaksi. Mengembalikan teks peringatan budget (atau None)."""
        if kategori in KATEGORI_SISTEM:
            raise ValueError(f"Kategori '{kategori}' dipakai sistem. Pilih nama lain.")
        dompet = self._dompet(id_dompet)
        if jenis == "Pengeluaran":
            self._pastikan_saldo(dompet, jumlah)
        with self.koneksi:
            self._insert(tanggal, jenis, kategori, jumlah, id_dompet, catatan)
        if jenis == "Pengeluaran":
            return self.cek_budget(tanggal.strftime("%Y-%m"), kategori)
        return None

    def kategori_dipakai(self, jenis):
        baris = self.koneksi.execute(
            "SELECT kategori FROM transaksi WHERE jenis = ? AND aktif = 1", (jenis,)
        ).fetchall()
        return sorted({b["kategori"] for b in baris} - KATEGORI_SISTEM)  # set: tanpa duplikat

    def df_transaksi(self, bulan=None, termasuk_transfer=False):
        sql = """SELECT t.id, t.tanggal, substr(t.tanggal, 1, 7) AS bulan, t.jenis,
                        t.kategori, t.jumlah, d.nama AS dompet, t.catatan
                 FROM transaksi t JOIN dompet d ON d.id = t.id_dompet
                 WHERE t.aktif = 1"""
        params = {}
        if bulan:
            sql += " AND substr(t.tanggal, 1, 7) = :bulan"
            params["bulan"] = bulan
        if not termasuk_transfer:
            sql += " AND t.kategori != 'Transfer'"
        sql += " ORDER BY t.tanggal DESC, t.id DESC"
        return self.ke_dataframe(sql, params)

    def _transaksi_manual(self, id_transaksi):
        baris = self.koneksi.execute(
            "SELECT kategori, jumlah, catatan FROM transaksi WHERE id = ? AND aktif = 1",
            (id_transaksi,),
        ).fetchone()
        if baris is None:
            raise ValueError("ID transaksi tidak ditemukan.")
        if baris["kategori"] in KATEGORI_SISTEM:
            raise ValueError(
                f"Transaksi '{baris['kategori']}' dibuat otomatis oleh fitur lain "
                "dan tidak bisa diubah/dihapus dari sini."
            )
        return baris

    def ubah_transaksi(self, id_transaksi, kategori=None, jumlah=None, catatan=None):
        lama = self._transaksi_manual(id_transaksi)
        data = {
            "id": id_transaksi,
            "kategori": kategori or lama["kategori"],
            "jumlah": jumlah or lama["jumlah"],
            "catatan": lama["catatan"] if catatan is None else catatan,
        }
        if data["kategori"] in KATEGORI_SISTEM:
            raise ValueError(f"Kategori '{data['kategori']}' dipakai sistem.")
        with self.koneksi:
            self.koneksi.execute(
                "UPDATE transaksi SET kategori = :kategori, jumlah = :jumlah, "
                "catatan = :catatan WHERE id = :id",
                data,
            )

    def hapus_transaksi(self, id_transaksi):
        self._transaksi_manual(id_transaksi)
        with self.koneksi:
            self.koneksi.execute("UPDATE transaksi SET aktif = 0 WHERE id = ?", (id_transaksi,))

    # ---- budget --------------------------------------------------
    def atur_budget(self, bulan, kategori, batas):
        """UPSERT: budget baru ditambah, budget bulan+kategori yang sama diperbarui."""
        if kategori in KATEGORI_SISTEM:
            raise ValueError(f"Kategori '{kategori}' dipakai sistem. Pilih nama lain.")
        sql = """INSERT INTO budget (bulan, kategori, batas)
                 VALUES (:bulan, :kategori, :batas)
                 ON CONFLICT(bulan, kategori) DO UPDATE SET batas = excluded.batas"""
        with self.koneksi:
            self.koneksi.execute(sql, {"bulan": bulan, "kategori": kategori, "batas": batas})

    def df_budget(self, bulan):
        df = self.ke_dataframe(
            """SELECT b.kategori, b.batas, COALESCE(SUM(t.jumlah), 0) AS terpakai
               FROM budget b
               LEFT JOIN transaksi t ON t.kategori = b.kategori
                    AND t.jenis = 'Pengeluaran' AND t.aktif = 1
                    AND substr(t.tanggal, 1, 7) = b.bulan
               WHERE b.bulan = :bulan
               GROUP BY b.kategori, b.batas
               ORDER BY b.kategori""",
            {"bulan": bulan},
        )
        if not df.empty:
            df["persen"] = df["terpakai"] / df["batas"] * 100
            df["status"] = pd.cut(
                df["persen"],
                bins=[-1, 79.999, 100, float("inf")],
                labels=["Aman", "Hati-hati", "Lewat"],
            ).astype(str)
        return df

    def hapus_budget(self, bulan, kategori):
        with self.koneksi:
            hasil = self.koneksi.execute(
                "DELETE FROM budget WHERE bulan = ? AND kategori = ?", (bulan, kategori)
            )
        if hasil.rowcount == 0:
            raise ValueError("Budget tidak ditemukan.")

    def cek_budget(self, bulan, kategori):
        df = self.df_budget(bulan)
        if df.empty:
            return None
        cocok = df[df["kategori"] == kategori]
        if cocok.empty:
            return None
        b = cocok.iloc[0]
        if b["terpakai"] > b["batas"]:
            return f"Budget {kategori} {bulan} terlewati {rupiah(b['terpakai'] - b['batas'])}."
        if b["persen"] >= 80:
            return (f"Budget {kategori} sudah terpakai {b['persen']:.0f}% "
                    f"({rupiah(b['terpakai'])} dari {rupiah(b['batas'])}).")
        return None

    # ---- tabungan target -----------------------------------------
    def buat_tabungan(self, nama, target, tenggat):
        if tenggat <= date.today():
            raise ValueError("Tenggat harus setelah hari ini.")
        with self.koneksi:
            hasil = self.koneksi.execute(
                "INSERT INTO tabungan (nama, target, tenggat) VALUES (:nama, :target, :tenggat)",
                {"nama": nama, "target": target, "tenggat": tenggat.isoformat()},
            )
        return hasil.lastrowid

    def setor_tabungan(self, id_tabungan, id_dompet, jumlah, tanggal):
        t = self.koneksi.execute(
            "SELECT nama, target, terkumpul FROM tabungan WHERE id = ?", (id_tabungan,)
        ).fetchone()
        if t is None:
            raise ValueError("ID tabungan tidak ditemukan.")
        sisa = t["target"] - t["terkumpul"]
        if sisa == 0:
            raise ValueError("Target ini sudah tercapai.")
        if jumlah > sisa:
            raise ValueError(f"Sisa target tinggal {rupiah(sisa)}.")
        self._pastikan_saldo(self._dompet(id_dompet), jumlah)
        with self.koneksi:  # uang keluar dari dompet + tabungan bertambah, satu transaksi
            self._insert(tanggal, "Pengeluaran", "Tabungan", jumlah, id_dompet, t["nama"])
            self.koneksi.execute(
                "UPDATE tabungan SET terkumpul = terkumpul + :j WHERE id = :id",
                {"j": jumlah, "id": id_tabungan},
            )
        return sisa - jumlah

    def df_tabungan(self):
        df = self.ke_dataframe(
            "SELECT id, nama, target, terkumpul, tenggat FROM tabungan ORDER BY id"
        )
        if not df.empty:
            df["sisa"] = df["target"] - df["terkumpul"]
            df["persen"] = df["terkumpul"] / df["target"] * 100
            df["per_bulan"] = [kebutuhan_per_bulan(s, t) for s, t in zip(df["sisa"], df["tenggat"])]
        return df

    # ---- hutang / cicilan ----------------------------------------
    def tambah_hutang(self, nama, total, cicilan):
        with self.koneksi:
            hasil = self.koneksi.execute(
                "INSERT INTO hutang (nama, total, cicilan) VALUES (:nama, :total, :cicilan)",
                {"nama": nama, "total": total, "cicilan": cicilan},
            )
        return hasil.lastrowid

    def bayar_cicilan(self, id_hutang, id_dompet, jumlah, tanggal):
        h = self.koneksi.execute(
            "SELECT nama, total, terbayar FROM hutang WHERE id = ?", (id_hutang,)
        ).fetchone()
        if h is None:
            raise ValueError("ID hutang tidak ditemukan.")
        sisa = h["total"] - h["terbayar"]
        if sisa == 0:
            raise ValueError("Hutang ini sudah lunas.")
        if jumlah > sisa:
            raise ValueError(f"Sisa hutang hanya {rupiah(sisa)}.")
        self._pastikan_saldo(self._dompet(id_dompet), jumlah)
        with self.koneksi:
            self._insert(tanggal, "Pengeluaran", "Cicilan", jumlah, id_dompet, h["nama"])
            self.koneksi.execute(
                "UPDATE hutang SET terbayar = terbayar + :j WHERE id = :id",
                {"j": jumlah, "id": id_hutang},
            )
        return sisa - jumlah

    def df_hutang(self):
        df = self.ke_dataframe(
            "SELECT id, nama, total, cicilan, terbayar FROM hutang ORDER BY id"
        )
        if not df.empty:
            df["sisa"] = df["total"] - df["terbayar"]
            df["persen"] = df["terbayar"] / df["total"] * 100
            df["sisa_bulan"] = [math.ceil(s / c) for s, c in zip(df["sisa"], df["cicilan"])]
            df["status"] = ["Lunas" if s == 0 else "Berjalan" for s in df["sisa"]]
        return df

    # ---- laporan -------------------------------------------------
    def ringkasan_bulanan(self):
        """Pemasukan, pengeluaran, selisih, dan status per bulan (Pandas)."""
        df = self.df_transaksi()
        if df.empty:
            raise ValueError("Belum ada transaksi.")
        p = df.pivot_table(index="bulan", columns="jenis", values="jumlah",
                           aggfunc="sum", fill_value=0)
        p = p.reindex(columns=["Pemasukan", "Pengeluaran"], fill_value=0).rename_axis(None, axis=1)
        p["Selisih"] = p["Pemasukan"] - p["Pengeluaran"]
        rasio = (p["Selisih"] / p["Pemasukan"].where(p["Pemasukan"] > 0)).fillna(0).round(2)
        p["rasio_sisa"] = rasio
        p["status"] = pd.cut(
            rasio, bins=[-float("inf"), 0, 0.2, float("inf")],
            labels=["Defisit", "Cukup", "Sehat"],
        ).astype(str)
        return p.reset_index()

    def simpan_rekap(self):
        """Tulis hasil analisis Pandas kembali ke database (to_sql, Pertemuan 14)."""
        df = self.ringkasan_bulanan()
        df.to_sql("rekap_bulanan", self.koneksi, if_exists="replace", index=False)
        return df

    def ekspor_csv(self, nama_file="transaksi.csv"):
        df = self.df_transaksi(termasuk_transfer=True)
        if df.empty:
            raise ValueError("Belum ada transaksi untuk diekspor.")
        with open(nama_file, "w", newline="", encoding="utf-8") as f:  # Pertemuan 9
            penulis = csv.writer(f)
            penulis.writerow(df.columns)
            penulis.writerows(df.values.tolist())
        return nama_file

    def backup_json(self, nama_file="backup_keuangan.json"):
        data = {t: [dict(b) for b in self.koneksi.execute(f"SELECT * FROM {t}")] for t in TABEL}
        with open(nama_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return nama_file

    def reset(self):
        """SQLite tidak punya DROP DATABASE: tutup koneksi, lalu hapus filenya."""
        self.koneksi.close()
        if os.path.exists(self.nama_file):
            os.remove(self.nama_file)
        self._buka()


# ------------------------------------------------------------------
# Kelas aplikasi: menu dan interaksi pengguna
# ------------------------------------------------------------------
class AplikasiKeuangan:
    def __init__(self):
        self.db = DatabaseKeuangan()
        # Menu bertingkat: dictionary yang isinya fungsi atau dictionary lagi (Pertemuan 3)
        self.menu = {
            "1": ("Dashboard", self.menu_dashboard),
            "2": ("Transaksi", {
                "1": ("Catat pemasukan", lambda: self.menu_catat("Pemasukan")),
                "2": ("Catat pengeluaran", lambda: self.menu_catat("Pengeluaran")),
                "3": ("Riwayat transaksi", self.menu_riwayat),
                "4": ("Ubah transaksi", self.menu_ubah),
                "5": ("Hapus transaksi", self.menu_hapus),
            }),
            "3": ("Dompet", {
                "1": ("Daftar dompet dan saldo", self.menu_daftar_dompet),
                "2": ("Tambah dompet", self.menu_tambah_dompet),
                "3": ("Transfer antar dompet", self.menu_transfer),
                "4": ("Nonaktifkan dompet", self.menu_nonaktif_dompet),
            }),
            "4": ("Budget", {
                "1": ("Atur budget kategori", self.menu_atur_budget),
                "2": ("Pantau budget", self.menu_pantau_budget),
            }),
            "5": ("Tabungan target", {
                "1": ("Buat target baru", self.menu_buat_tabungan),
                "2": ("Setor tabungan", self.menu_setor),
                "3": ("Lihat progres", self.cetak_tabungan),
            }),
            "6": ("Hutang dan cicilan", {
                "1": ("Catat hutang baru", self.menu_tambah_hutang),
                "2": ("Bayar cicilan", self.menu_bayar),
                "3": ("Daftar hutang", self.cetak_hutang),
            }),
            "7": ("Laporan", {
                "1": ("Laporan bulanan", self.menu_laporan_bulanan),
                "2": ("Tren pemasukan vs pengeluaran", self.menu_tren),
                "3": ("Simpan rekap ke tabel (to_sql)", self.menu_rekap),
                "4": ("Ekspor CSV dan backup JSON", self.menu_ekspor),
            }),
            "8": ("Pengaturan", {
                "1": ("Isi data contoh (untuk demo)", self.menu_demo),
                "2": ("Reset database", self.menu_reset),
            }),
        }

    # ---- pemilih bersama -----------------------------------------
    def pilih_dompet(self, pesan="ID dompet: "):
        if self.db.ke_dataframe(SQL_SALDO).empty:
            raise ValueError("Belum ada dompet. Tambahkan dulu lewat menu Dompet.")
        self.menu_daftar_dompet(tanpa_total=True)
        return minta_angka("\n" + pesan, minimum=1)

    # ---- dashboard -----------------------------------------------
    def menu_dashboard(self):
        bulan = bulan_ini()
        saldo = self.db.ke_dataframe(SQL_SALDO)
        total_saldo = int(saldo["saldo"].sum()) if not saldo.empty else 0
        masuk, keluar = total_masuk_keluar(self.db.df_transaksi(bulan))
        tab, hut = self.db.df_tabungan(), self.db.df_hutang()
        total_tab = int(tab["terkumpul"].sum()) if not tab.empty else 0
        total_hutang = int(hut["sisa"].sum()) if not hut.empty else 0

        print(f"DASHBOARD  ({bulan})")
        print(f"  Total saldo dompet : {rupiah(total_saldo)}")
        print(f"  Pemasukan bulan ini: {rupiah(masuk)}")
        print(f"  Pengeluaran        : {rupiah(keluar)}")
        print(f"  Tabungan terkumpul : {rupiah(total_tab)}")
        print(f"  Sisa hutang        : {rupiah(total_hutang)}")
        print(f"  Kekayaan bersih    : {rupiah(total_saldo + total_tab - total_hutang)}")
        budget = self.db.df_budget(bulan)
        if not budget.empty:
            for b in budget[budget["status"] != "Aman"].itertuples():
                print(f"  ! Budget {b.kategori}: {b.status} ({b.persen:.0f}%)")

    # ---- transaksi -----------------------------------------------
    def menu_catat(self, jenis):
        ada = self.db.kategori_dipakai(jenis)
        if ada:
            print("Kategori yang pernah dipakai:", ", ".join(ada))
        id_dompet = self.pilih_dompet()
        tanggal = minta_tanggal("Tanggal (YYYY-MM-DD, Enter = hari ini): ")
        kategori = minta_teks("Kategori: ").title()
        jumlah = minta_angka("Jumlah (Rp): ", minimum=1)
        catatan = input("Catatan (boleh kosong): ").strip()
        peringatan = self.db.catat(jenis, tanggal, kategori, jumlah, id_dompet, catatan)
        print(f"  {jenis} {rupiah(jumlah)} tercatat.")
        if peringatan:
            print("  PERINGATAN:", peringatan)

    def menu_riwayat(self):
        bulan = minta_bulan("Bulan (YYYY-MM, Enter = bulan ini, 'semua' = semua): ", boleh_semua=True)
        df = self.db.df_transaksi(bulan, termasuk_transfer=True)
        tampil(df.drop(columns=["bulan"]), ["jumlah"], kosong="Tidak ada transaksi.")

    def menu_ubah(self):
        self.menu_riwayat()
        id_transaksi = minta_angka("\nID transaksi yang diubah: ", minimum=1)
        print("Kosongkan isian untuk mempertahankan nilai lama.")
        kategori = input("Kategori baru: ").strip().title() or None
        jumlah = minta_angka_opsional("Jumlah baru: ")
        catatan = input("Catatan baru: ").strip() or None
        self.db.ubah_transaksi(id_transaksi, kategori, jumlah, catatan)
        print("  Transaksi diperbarui.")

    def menu_hapus(self):
        self.menu_riwayat()
        id_transaksi = minta_angka("\nID transaksi yang dihapus: ", minimum=1)
        if input("Yakin hapus? (y/n): ").strip().lower() != "y":
            print("  Dibatalkan.")
            return
        self.db.hapus_transaksi(id_transaksi)
        print("  Transaksi dihapus (disembunyikan, saldo dihitung ulang).")

    # ---- dompet --------------------------------------------------
    def menu_daftar_dompet(self, tanpa_total=False):
        df = self.db.ke_dataframe(SQL_SALDO)
        tampil(df, ["saldo_awal", "saldo"], kosong="Belum ada dompet. Tambahkan lewat menu Dompet.")
        if not df.empty and not tanpa_total:
            print(f"\nTotal saldo: {rupiah(df['saldo'].sum())}")

    def menu_tambah_dompet(self):
        nama = minta_teks("Nama dompet (mis. Tunai, Bank BCA, GoPay): ")
        saldo = minta_angka("Saldo awal (Rp): ")
        self.db.tambah_dompet(nama, saldo)
        print(f"  Dompet '{nama}' dibuat.")

    def menu_transfer(self):
        self.menu_daftar_dompet(tanpa_total=True)
        dari = minta_angka("\nID dompet asal: ", minimum=1)
        ke = minta_angka("ID dompet tujuan: ", minimum=1)
        jumlah = minta_angka("Jumlah (Rp): ", minimum=1)
        tanggal = minta_tanggal("Tanggal (YYYY-MM-DD, Enter = hari ini): ")
        self.db.transfer(dari, ke, jumlah, tanggal)
        print(f"  Transfer {rupiah(jumlah)} berhasil.")

    def menu_nonaktif_dompet(self):
        id_dompet = self.pilih_dompet("ID dompet yang dinonaktifkan: ")
        self.db.nonaktifkan_dompet(id_dompet)
        print("  Dompet disembunyikan, riwayatnya tetap tersimpan.")

    # ---- budget --------------------------------------------------
    def menu_atur_budget(self):
        bulan = minta_bulan("Bulan (YYYY-MM, Enter = bulan ini): ")
        ada = self.db.kategori_dipakai("Pengeluaran")
        if ada:
            print("Kategori pengeluaran yang pernah dipakai:", ", ".join(ada))
        kategori = minta_teks("Kategori: ").title()
        batas = minta_angka("Batas pengeluaran (Rp): ", minimum=1)
        self.db.atur_budget(bulan, kategori, batas)
        print(f"  Budget {kategori} {bulan} = {rupiah(batas)}.")

    def menu_pantau_budget(self, bulan=None):
        bulan = bulan or minta_bulan("Bulan (YYYY-MM, Enter = bulan ini): ")
        df = self.db.df_budget(bulan)
        if df.empty:
            print(f"Belum ada budget untuk {bulan}.")
            return
        print(f"BUDGET {bulan}")
        for b in df.itertuples():
            print(f"  {b.kategori:<12}{rupiah(b.terpakai):>13} /{rupiah(b.batas):>13} "
                  f"{b.persen:>4.0f}% {batang(b.persen)} {b.status}")

    # ---- tabungan ------------------------------------------------
    def menu_buat_tabungan(self):
        nama = minta_teks("Nama target (mis. Laptop Baru): ")
        target = minta_angka("Nominal target (Rp): ", minimum=1)
        tenggat = minta_tanggal("Tenggat (YYYY-MM-DD): ", wajib=True)
        self.db.buat_tabungan(nama, target, tenggat)
        print("  Target tabungan dibuat.")

    def cetak_tabungan(self):
        df = self.db.df_tabungan()
        if df.empty:
            print("Belum ada target tabungan.")
            return
        for t in df.itertuples():
            print(f"[{t.id}] {t.nama}  (tenggat {t.tenggat})")
            print(f"     {batang(t.persen)} {t.persen:.0f}%  "
                  f"{rupiah(t.terkumpul)} dari {rupiah(t.target)}")
            if t.sisa > 0:
                print(f"     Perlu menabung sekitar {rupiah(t.per_bulan)} per bulan.")
            else:
                print("     Target tercapai.")

    def menu_setor(self):
        if self.db.df_tabungan().empty:
            raise ValueError("Belum ada target tabungan. Buat dulu lewat 'Buat target baru'.")
        self.cetak_tabungan()
        id_tabungan = minta_angka("\nID target yang disetor: ", minimum=1)
        id_dompet = self.pilih_dompet("Ambil dari dompet (ID): ")
        jumlah = minta_angka("Jumlah setoran (Rp): ", minimum=1)
        tanggal = minta_tanggal("Tanggal (YYYY-MM-DD, Enter = hari ini): ")
        sisa = self.db.setor_tabungan(id_tabungan, id_dompet, jumlah, tanggal)
        print(f"  Setoran {rupiah(jumlah)} masuk. Sisa target {rupiah(sisa)}.")

    # ---- hutang --------------------------------------------------
    def menu_tambah_hutang(self):
        nama = minta_teks("Nama hutang/cicilan (mis. Cicilan HP): ")
        total = minta_angka("Total yang harus dibayar (Rp): ", minimum=1)
        cicilan = minta_angka("Cicilan per bulan (Rp): ", minimum=1)
        self.db.tambah_hutang(nama, total, cicilan)
        print("  Hutang dicatat.")

    def cetak_hutang(self):
        df = self.db.df_hutang()
        if df.empty:
            print("Tidak ada hutang tercatat.")
            return
        for h in df.itertuples():
            print(f"[{h.id}] {h.nama}  ({h.status})")
            print(f"     {batang(h.persen)} {h.persen:.0f}%  terbayar "
                  f"{rupiah(h.terbayar)} dari {rupiah(h.total)}")
            if h.sisa > 0:
                print(f"     Sisa {rupiah(h.sisa)}, cicilan {rupiah(h.cicilan)}/bulan, "
                      f"sekitar {h.sisa_bulan} bulan lagi.")

    def menu_bayar(self):
        if self.db.df_hutang().empty:
            raise ValueError("Tidak ada hutang tercatat.")
        self.cetak_hutang()
        id_hutang = minta_angka("\nID hutang yang dibayar: ", minimum=1)
        id_dompet = self.pilih_dompet("Bayar dari dompet (ID): ")
        baris = self.db.koneksi.execute(
            "SELECT cicilan, total - terbayar AS sisa FROM hutang WHERE id = ?", (id_hutang,)
        ).fetchone()
        if baris is None:
            raise ValueError("ID hutang tidak ditemukan.")
        bawaan = min(baris["cicilan"], baris["sisa"])
        jumlah = minta_angka_opsional(f"Jumlah (Enter = {rupiah(bawaan)}): ") or bawaan
        tanggal = minta_tanggal("Tanggal (YYYY-MM-DD, Enter = hari ini): ")
        sisa = self.db.bayar_cicilan(id_hutang, id_dompet, jumlah, tanggal)
        print("  Lunas." if sisa == 0 else f"  Terbayar. Sisa hutang {rupiah(sisa)}.")

    # ---- laporan -------------------------------------------------
    def menu_laporan_bulanan(self):
        bulan = minta_bulan("Bulan (YYYY-MM, Enter = bulan ini): ")
        df = self.db.df_transaksi(bulan)
        print(f"\nLAPORAN KEUANGAN {bulan}")
        print("=" * 52)
        if df.empty:
            print("Belum ada transaksi di bulan ini.")
            return
        masuk, keluar = total_masuk_keluar(df)
        print(f"Pemasukan   : {rupiah(masuk)}")
        print(f"Pengeluaran : {rupiah(keluar)}")
        print(f"Selisih     : {rupiah(masuk - keluar)}")
        if masuk:
            print(f"Sisa dari pemasukan: {(masuk - keluar) / masuk * 100:.0f}%")

        pengeluaran = df[df["jenis"] == "Pengeluaran"]
        if not pengeluaran.empty:
            print("\nPengeluaran per kategori:")
            per_kategori = pengeluaran.groupby("kategori")["jumlah"].sum().sort_values(ascending=False)
            for kategori, jumlah in per_kategori.items():
                persen = jumlah / keluar * 100
                print(f"  {kategori:<12}{rupiah(jumlah):>14} {persen:>4.0f}% {batang(persen, 16)}")
            print("\nPengeluaran per dompet:")
            for dompet, jumlah in pengeluaran.groupby("dompet")["jumlah"].sum().items():
                print(f"  {dompet:<12}{rupiah(jumlah):>14}")

        pemasukan = df[df["jenis"] == "Pemasukan"]
        if not pemasukan.empty:
            print("\nSumber pemasukan:")
            for kategori, jumlah in pemasukan.groupby("kategori")["jumlah"].sum().items():
                print(f"  {kategori:<12}{rupiah(jumlah):>14}")

        print()
        self.menu_pantau_budget(bulan)

    def menu_tren(self):
        df = self.db.ringkasan_bulanan()
        print("TREN BULANAN (transfer antar dompet tidak dihitung)\n")
        tertinggi = max(df["Pemasukan"].max(), df["Pengeluaran"].max())
        for r in df.itertuples():
            print(f"{r.bulan}  [{r.status}]  selisih {rupiah(r.Selisih)}")
            print(f"   masuk  {batang(r.Pemasukan / tertinggi * 100, 24)} {rupiah(r.Pemasukan)}")
            print(f"   keluar {batang(r.Pengeluaran / tertinggi * 100, 24)} {rupiah(r.Pengeluaran)}")

    def menu_rekap(self):
        df = self.db.simpan_rekap()
        tampil(df, ["Pemasukan", "Pengeluaran", "Selisih"])
        print("  Disimpan sebagai tabel 'rekap_bulanan' di database.")

    def menu_ekspor(self):
        print("  File dibuat:", self.db.ekspor_csv(), "dan", self.db.backup_json())

    # ---- pengaturan ----------------------------------------------
    def menu_demo(self):
        db = self.db
        if db.ke_dataframe("SELECT 1 FROM dompet LIMIT 1").shape[0]:
            raise ValueError("Database sudah berisi data. Reset dulu (Pengaturan > Reset).")

        def tgl(selisih_bulan, hari):
            awal = date.today().replace(day=1)
            for _ in range(selisih_bulan):
                awal = (awal - timedelta(days=1)).replace(day=1)
            if selisih_bulan == 0:
                hari = min(hari, date.today().day)
            return awal.replace(day=hari)

        tunai = db.tambah_dompet("Tunai", 100_000)
        bca = db.tambah_dompet("Bank BCA", 2_000_000)
        gopay = db.tambah_dompet("GoPay", 50_000)
        lalu, kini = 1, 0

        # bulan lalu
        db.catat("Pemasukan", tgl(lalu, 1), "Uang Saku", 3_000_000, bca)
        db.catat("Pemasukan", tgl(lalu, 15), "Freelance", 750_000, bca, "Desain poster")
        db.catat("Pengeluaran", tgl(lalu, 2), "Kos", 1_000_000, bca)
        db.catat("Pengeluaran", tgl(lalu, 5), "Makan", 60_000, tunai, "Warung")
        db.catat("Pengeluaran", tgl(lalu, 10), "Makan", 520_000, bca)
        db.transfer(bca, gopay, 200_000, tgl(lalu, 12))
        db.catat("Pengeluaran", tgl(lalu, 18), "Transport", 150_000, gopay)
        db.catat("Pengeluaran", tgl(lalu, 20), "Hiburan", 120_000, bca)

        # hutang
        hp = db.tambah_hutang("Cicilan HP", 3_600_000, 300_000)
        db.tambah_hutang("Pinjam ke Rina", 500_000, 250_000)
        db.bayar_cicilan(hp, bca, 300_000, tgl(lalu, 25))

        # bulan ini
        bulan = bulan_ini()
        for kategori, batas in (("Makan", 700_000), ("Transport", 250_000), ("Hiburan", 200_000)):
            db.atur_budget(bulan, kategori, batas)
        db.catat("Pemasukan", tgl(kini, 1), "Uang Saku", 3_000_000, bca)
        db.catat("Pengeluaran", tgl(kini, 2), "Kos", 1_000_000, bca)
        db.catat("Pengeluaran", tgl(kini, 5), "Makan", 480_000, bca)
        db.catat("Pengeluaran", tgl(kini, 6), "Transport", 90_000, gopay)
        db.catat("Pengeluaran", tgl(kini, 8), "Hiburan", 170_000, bca)
        db.bayar_cicilan(hp, bca, 300_000, tgl(kini, 25))
        laptop = db.buat_tabungan("Laptop Baru", 8_000_000, date.today() + timedelta(days=240))
        db.setor_tabungan(laptop, bca, 1_000_000, tgl(kini, 3))
        print("  Data contoh dimuat: 3 dompet, 2 bulan transaksi, budget, 1 tabungan, 2 hutang.")
        print("  Coba catat pengeluaran Hiburan 50.000 untuk melihat peringatan budget.")

    def menu_reset(self):
        if input("Ketik YA untuk menghapus seluruh data: ").strip() != "YA":
            print("  Dibatalkan.")
            return
        self.db.reset()
        print("  File database dihapus dan dibuat ulang dalam keadaan kosong.")

    # ---- loop menu -----------------------------------------------
    @staticmethod
    def proses(aksi):
        """Pola try-except-else-finally (Pertemuan 6) di sekitar tiap perintah."""
        try:
            aksi()
        except ValueError as galat:
            print(f"  [GAGAL] {galat}")
        except sqlite3.IntegrityError as galat:
            print(f"  [GAGAL] Data melanggar aturan tabel: {galat}")
        else:
            print("  [OK] Selesai tanpa galat.")
        finally:
            print("-" * 52)

    def loop_menu(self, judul, daftar, keluar="Kembali"):
        """Menu yang memanggil dirinya sendiri untuk submenu (rekursif, Pertemuan 5)."""
        while True:
            print(f"\n== {judul.upper()} ==")
            for nomor, (label, _) in daftar.items():
                print(f"  {nomor}. {label}")
            print(f"  0. {keluar}")
            pilihan = input("Pilih: ").strip()
            if pilihan == "0":
                return
            if pilihan not in daftar:
                print("  Menu tidak tersedia.")
                continue
            label, isi = daftar[pilihan]
            if isinstance(isi, dict):
                self.loop_menu(label, isi)
            else:
                print()
                self.proses(isi)

    def jalankan(self):
        print("=" * 52)
        print("  APLIKASI KEUANGAN PRIBADI")
        print("=" * 52)
        self.loop_menu("Menu utama", self.menu, keluar="Keluar")
        self.db.tutup()
        print("Koneksi database ditutup. Sampai jumpa.")


def main():
    AplikasiKeuangan().jalankan()


if __name__ == "__main__":
    main()
