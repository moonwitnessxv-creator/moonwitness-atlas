# Moonwitness Atlas

Indeks perbandingan empat kelompok teks untuk mempelajari 25 tokoh Anbiya, makhluk dan akhirat. RID menjadi kunci individu. Satu ayat dapat memiliki banyak tag, satu rentang dapat memuat banyak tokoh, dan kesamaan tema tidak menyatukan dua kejadian.

## Mulai

Unduh ZIP repositori dan ekstrak. Buka `index.html` di peramban. Filter bekerja secara lokal. Tautan bacaan ayat membutuhkan internet.

Untuk membuat ulang SQLite, CSV dan halaman lokal, jalankan dari akar repo dengan Python 3.10 atau lebih baru.

```sh
python build.py
python verify.py
```

Hasil ada di `dist/`. Proses pertama mengambil teks dari URL di `sources.csv`, memeriksa SHA-256 dan menyimpan bahan sementara di `.cache/`. Gunakan hanya bahan yang berhak Anda akses. Teks lengkap tidak didistribusikan di repo.

## Cakupan versi 3

| Kelompok | Ayat dipindai | Kandidat tema | Ayat dalam perbandingan |
|---|---:|---:|---:|
| Al-Qur’an | 6.236 | 3.790 | 48 |
| Taurat · Kejadian sampai Ulangan | 5.852 | 3.390 | 36 |
| Zabur · Mazmur | 2.461 | 1.063 | 9 |
| Injil · Matius sampai Yohanes | 3.779 | 2.134 | 19 |
| Total | 18.328 | 10.377 | 112 |

Teks Arab menjadi acuan Al-Qur’an. Terjemahan Indonesia dan Pickthall digunakan untuk pencarian. Penomoran sepuluh kitab lain mengikuti KJV. Bentuk teks yang tersedia dipakai sebagai korpus perbandingan tanpa menganggap kesamaan dengan naskah wahyu asli. Tidak ada sumber doktrinal di luar empat kelompok ini. Ringkasan, urutan pembelajaran dan hubungan lintas bahasa adalah catatan penyunting.

## Membaca hasil

- 241 rentang bacaan menghubungkan 25 tokoh dengan konteks. Sebagian rentang mencakup beberapa bab, termasuk hukum dan silsilah. Keanggotaan rentang tidak berarti tokoh hadir di setiap ayat.
- 46 catatan lintas kitab menghubungkan 112 ayat unik. Label PARALLEL, LIMIT, DIFFERENCE dan THEME membedakan kesejajaran, batas bukti, perbedaan dan tema bersama.
- 147 kelompok redaksi berulang mempertahankan 497 alamat ayat. Kesamaan hasil normalisasi tidak membuktikan identitas peristiwa.
- Status NAME menandai kecocokan bentuk nama. CHECK menunjukkan ambiguitas. Keduanya tetap memerlukan pembacaan konteks.
- 3.115 ayat tanpa sinyal tetap tersedia. Kosakata tidak menangkap semua kata ganti, metafora atau variasi ejaan. Semua 18.328 alamat sudah dipindai, tetapi telaah semantik semua ayat belum selesai.

Lihat [metode audit](AUDIT.md) untuk definisi, batas validasi dan contoh kueri.
