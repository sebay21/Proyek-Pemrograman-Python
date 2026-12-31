# Aplikasi Keuangan Pribadi

Aplikasi untuk mencatat pemasukan dan pengeluaran, mengelola beberapa dompet, mengatur budget bulanan, menabung untuk target tertentu, mencatat hutang dan cicilan, lalu melihat laporannya. Ditulis dengan Python, SQLite, dan Pandas. Aplikasi bisa dijalankan di terminal atau di browser (Streamlit), dan keduanya memakai database yang sama.

|||
|-|-|
|Nama|Mohammad Sebtian Ghibthah|
|NIM|202543500176|
|Mata kuliah|Pemrograman Python|
|Dosen|Achmad Fauzi|

## Tampilan

**Dashboard**

!\[Dashboard](screenshots/dashboard.png)

**Halaman Transaksi**

!\[Transaksi](screenshots/transaksi.png)

**Halaman Budget**

!\[Budget](screenshots/budget.png)

Data pada gambar adalah data contoh dari menu "Isi data contoh".

## Fitur

* **Transaksi:** catat pemasukan dan pengeluaran per kategori, lihat riwayat, ubah, dan hapus.
* **Dompet:** buat beberapa dompet (tunai, bank, e-wallet), ganti nama, transfer antar dompet, dan nonaktifkan dompet yang tidak dipakai.
* **Budget:** batas pengeluaran per kategori per bulan, dengan peringatan saat pemakaian mendekati batas.
* **Tabungan target:** tujuan menabung dengan tenggat, progres, dan perkiraan jumlah yang harus disetor tiap bulan.
* **Hutang dan cicilan:** catat hutang, bayar cicilan dari dompet, dan lihat sisa serta perkiraan bulan pelunasan.
* **Laporan:** ringkasan bulanan, tren pemasukan lawan pengeluaran, ekspor CSV, dan cadangan data JSON (versi terminal).
* **Dashboard:** ringkasan saldo, budget, tabungan, hutang, dan kalender aktivitas harian (versi browser).

## Isi folder

```
.
├── app\_keuangan.py       logika program, database, dan versi terminal
├── dashboard.py          versi browser (Streamlit): dashboard dan CRUD
├── .streamlit/
│   └── config.toml       warna tema untuk versi browser
├── screenshots/          gambar untuk README
├── README.md
└── keuangan.db           dibuat otomatis saat program pertama kali dijalankan
```

`dashboard.py` tidak punya logika database sendiri. Semua aturan data (cek saldo, budget, kategori) ada di class `DatabaseKeuangan` di `app\_keuangan.py`, sehingga versi terminal dan browser sama.

## Persyaratan dan instalasi

Versi yang dipakai saat pengujian: Python 3.12, pandas 3.0, Streamlit 1.69.

Versi terminal hanya butuh pandas. Versi browser butuh Streamlit juga.

```
pip install streamlit pandas
```

Kalau di Windows perintah `pip` atau `streamlit` tidak dikenali, install ini dulu:

```
python -m pip install streamlit pandas
```

## Cara menjalankan

Buka terminal di folder proyek, lalu pilih salah satu.

**Versi browser**

```
streamlit run dashboard.py
```

atau, kalau perintah `streamlit` tidak dikenali:

```
python -m streamlit run dashboard.py
```

Browser akan terbuka di `http://localhost:8501`. Kalau tidak terbuka sendiri, buka manual aja lewat browser.

**Versi terminal**

```
python app\_keuangan.py
```

Jalankan selalu dari folder proyek. File `keuangan.db` dibuat di folder tempat perintah dijalankan, jadi data yang dicatat lewat terminal akan muncul juga di browser, selama keduanya dijalankan dari folder yang sama.

## Tutorial pemakaian

### Alur pertama kali (browser)

Kalau ingin langsung melihat tampilan berisi data, buka halaman Dashboard saat database masih kosong lalu klik **Isi data contoh**. Untuk mulai dari nol, ikuti langkah berikut.

1. **Buat dompet.** Menu **Dompet**, tab **Tambah**. Isi nama (misalnya `Bank BCA`) dan saldo awal, lalu klik **Buat dompet**. Dompet harus ada sebelum transaksi bisa dicatat.
2. **Catat pemasukan.** Menu **Transaksi**, tab **Catat baru**. Pilih jenis Pemasukan, dompet, tanggal, isi kategori (misalnya `Uang Saku`) dan jumlah, lalu **Simpan transaksi**.
3. **Catat pengeluaran.** Caranya sama, dengan jenis Pengeluaran dan kategori seperti `Makan` atau `Transport`.
4. **Atur budget.** Menu **Budget**, pilih bulan, tab **Atur budget**. Isi kategori yang sama persis dengan kategori pengeluaran (misalnya `Makan`) dan batasnya. Bar budget terisi sendiri dari transaksi, tidak perlu diisi manual.
5. **Coba peringatan budget.** Catat pengeluaran `Makan` sampai pemakaian mencapai 80% dari batas. Setelah transaksi disimpan akan muncul peringatan, dan bar berubah warna.
6. **Buat target tabungan.** Menu **Tabungan**, tab **Buat target**. Isi nama, nominal, dan tenggat. Setoran dilakukan di tab **Setor**, dengan memilih dompet sumber uangnya.
7. **Catat hutang.** Menu **Hutang**, tab **Catat hutang**. Isi nama, total, dan cicilan per bulan. Pembayaran dilakukan di tab **Bayar cicilan**.
8. **Lihat Dashboard.** Semua yang tadi dicatat dirangkum di sini.

### Mengubah dan menghapus

* **Transaksi:** menu Transaksi, tab **Ubah atau hapus**. Yang bisa diubah hanya kategori, jumlah, dan catatan. Tanggal, jenis, dan dompet tidak bisa diubah; kalau salah, hapus lalu catat ulang. Penghapusan butuh centang konfirmasi.
* **Dompet:** menu Dompet. Tab **Ganti nama** mengubah nama, tab **Nonaktifkan** menyembunyikan dompet. Dompet hanya bisa dinonaktifkan kalau saldonya 0, jadi pindahkan sisa saldonya lewat tab **Transfer** lebih dulu.
* **Budget:** atur ulang kategori yang sama untuk mengubah batasnya, atau hapus lewat tab **Hapus**.
* **Tabungan dan hutang** tidak bisa dihapus, karena setoran dan cicilannya sudah tercatat sebagai pengeluaran di dompet.

### Membaca Dashboard

* Kartu utama menampilkan total saldo semua dompet dan progres budget bulan terpilih. Labelnya Aman, Hampir habis, atau Terlewati.
* Pilih bulan lain di sidebar. Saklar **Sembunyikan saldo** menyamarkan semua angka uang.
* Di bagian **Aktivitas bulan ini**, tampilan **Status** berupa kalender: hijau kalau pemasukan sama atau lebih besar dari pengeluaran, merah kalau pengeluaran lebih besar, abu-abu kalau tidak ada transaksi. Angka kecil di tiap tanggal adalah selisih harian (rb = ribu, jt = juta). Tampilan **Rupiah** berupa grafik batang per hari.

### Versi terminal

Pilih menu dengan mengetik nomornya lalu Enter. Angka `0` untuk kembali atau keluar. Tanggal yang dikosongkan berarti hari ini, dan angka boleh ditulis dengan titik pemisah (`50.000`). Setiap perintah diakhiri `\[OK]` atau `\[GAGAL]` beserta alasannya.

|Menu|Isi|
|-|-|
|1. Dashboard|Ringkasan saldo, pemasukan, pengeluaran, tabungan, hutang, dan kekayaan bersih|
|2. Transaksi|Catat pemasukan, catat pengeluaran, riwayat, ubah, hapus|
|3. Dompet|Daftar dan saldo, tambah, transfer, nonaktifkan|
|4. Budget|Atur budget kategori, pantau budget|
|5. Tabungan target|Buat target, setor, lihat progres|
|6. Hutang dan cicilan|Catat hutang, bayar cicilan, daftar hutang|
|7. Laporan|Laporan bulanan, tren, simpan rekap ke tabel, ekspor CSV dan JSON|
|8. Pengaturan|Isi data contoh, reset database|

Laporan bulanan, tren, rekap, dan ekspor hanya ada di versi terminal. Di versi browser, riwayat transaksi bisa diunduh sebagai CSV dari tab **Daftar** di halaman Transaksi.

Hasil ekspor (`transaksi.csv` dan `backup\_keuangan.json`) disimpan di folder proyek.

## Aturan yang dipakai aplikasi

* Saldo dompet = saldo awal + semua pemasukan - semua pengeluaran, dihitung ulang setiap kali ditampilkan.
* Pengeluaran, transfer, setoran tabungan, dan pembayaran cicilan ditolak kalau saldo dompet tidak cukup.
* Kategori `Transfer`, `Tabungan`, dan `Cicilan` dibuat otomatis oleh sistem. Kategori itu tidak bisa dipakai untuk transaksi manual maupun budget.
* Transfer dicatat sebagai dua baris (keluar dari dompet asal, masuk ke dompet tujuan) dan tidak dihitung di laporan pemasukan atau pengeluaran.
* Setoran tabungan dan pembayaran cicilan dihitung sebagai pengeluaran, karena uangnya keluar dari dompet.
* Status budget: Aman di bawah 80%, Hati-hati dari 80% sampai 100%, Lewat di atas 100%.
* Kekayaan bersih = total saldo dompet + tabungan terkumpul - sisa hutang.
* Setoran tabungan per bulan = sisa target dibagi jumlah bulan sampai tenggat (1 bulan dihitung 30 hari, hasil dibulatkan ke atas).
* Perkiraan sisa bulan hutang = sisa hutang dibagi cicilan, dibulatkan ke atas. Status berubah menjadi Lunas saat sisanya 0.
* Status bulan di laporan tren: Defisit kalau selisih 0 atau minus, Cukup kalau sisa uang sampai 20% dari pemasukan, Sehat kalau lebih dari 20%.
* Menghapus transaksi dan menonaktifkan dompet adalah soft delete: baris hanya ditandai tidak aktif dan tetap ada di database.

## Struktur database

|Tabel|Kolom|Keterangan|
|-|-|-|
|`dompet`|id, nama, saldo\_awal, aktif|`nama` unik|
|`transaksi`|id, tanggal, jenis, kategori, jumlah, id\_dompet, catatan, aktif|`jenis` hanya Pemasukan atau Pengeluaran, `jumlah` harus lebih dari 0, `id\_dompet` mengacu ke `dompet.id`|
|`budget`|id, bulan, kategori, batas|pasangan `bulan` dan `kategori` unik|
|`tabungan`|id, nama, target, terkumpul, tenggat||
|`hutang`|id, nama, total, cicilan, terbayar||
|`rekap\_bulanan`|bulan, Pemasukan, Pengeluaran, Selisih, rasio\_sisa, status|dibuat dari Laporan > Simpan rekap ke tabel|

## Konsep materi kuliah yang dipakai

|Konsep|Di mana|
|-|-|
|Fungsi, `return`, `math.ceil`|`rupiah`, `kebutuhan\_per\_bulan`, hitungan sisa cicilan|
|Fungsi rekursif|`minta\_angka` yang memanggil dirinya lagi saat input salah, dan `loop\_menu` untuk submenu|
|Exception handling|`try-except-else-finally` di tiap perintah menu terminal, dan `ValueError` pada aturan data|
|OOP|class `DatabaseKeuangan` dan `AplikasiKeuangan`|
|Dictionary, set, list comprehension|menu bertingkat, daftar kategori unik, dan kolom hitungan tabungan dan hutang|
|File CSV dan JSON|ekspor transaksi dan cadangan data|
|Pandas|`groupby`, `pivot\_table`, `pd.cut`, `read\_sql\_query`, `to\_sql`|
|SQLite|`CREATE TABLE`, relasi dan constraint, UPSERT, blok `with`, `sqlite3.Row`, soft delete|
|`os.remove`|reset database|

Streamlit tidak termasuk materi kuliah. Pustaka itu dipakai hanya untuk tampilan browser.

## Keterbatasan

* Aplikasi untuk satu pengguna dan tidak punya login. Data disimpan di satu file lokal.
* Jumlah uang disimpan sebagai bilangan bulat rupiah, tanpa sen.
* Versi browser belum punya halaman laporan dan ekspor JSON. Keduanya ada di versi terminal.
* Tanggal, jenis, dan dompet sebuah transaksi tidak bisa diubah setelah disimpan.

## Pemecahan masalah

|Masalah|Penyebab dan solusi|
|-|-|
|`streamlit` tidak dikenali|Pakai `python -m streamlit run dashboard.py`. Kalau masih gagal, jalankan ulang `python -m pip install streamlit pandas` dan perhatikan ada tidaknya error di akhir.|
|`ModuleNotFoundError: app\_keuangan`|`dashboard.py` dan `app\_keuangan.py` harus berada di folder yang sama, dan perintah dijalankan dari folder itu.|
|Port 8501 sudah terpakai|Jalankan `streamlit run dashboard.py --server.port 8502`.|
|Ingin mengulang dari data kosong|Terminal: menu Pengaturan > Reset database. Atau tutup aplikasi lalu hapus file `keuangan.db`.|
|Tampilan browser memakai font biasa|Font Plus Jakarta Sans dimuat dari internet. Tanpa koneksi, tampilan tetap berfungsi dengan font cadangan.|



