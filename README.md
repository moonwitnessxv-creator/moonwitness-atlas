# Moonwitness Atlas

Indeks perbandingan empat kelompok teks untuk mempelajari 25 tokoh Anbiya, makhluk dan akhirat. RID menjadi kunci individu. Satu ayat dapat memiliki banyak tag, satu rentang dapat memuat banyak tokoh, dan kesamaan tema tidak menyatukan dua kejadian.

## Versi 5 · Telaah 426 jalur

**Pembacaan utuh oleh AI masih berjalan.** [Progres per unit](data/reading_progress.csv) mencatat 148 dari 380 unit dan 72 dari 422 pasangan dengan kedua sisi selesai dibaca utuh. Lihat [catatan konteks tiap pasangan](data/context_checks.csv). Keputusan lain bersifat sementara.

Buka tab **426 jalur** dan pilih **Status baca AI** untuk memisahkan telaah utuh dari keputusan sementara. Cari nomor seperti R256, topik seperti manna, atau nama tokoh. Kedua alamat membuka unit bacaan utuh dengan ayat fokus ditandai. Pada tab **Audit makna**, jalur terkait memakai catatan yang sama.

- [422 keputusan per pasangan](data/decisions.csv)
- [426 rute asli versi 4](data/routes_v4.csv)
- [Database SQLite](data/atlas.sqlite.gz)

Empat jalur balik memakai keputusan yang sama. Jumlah pasangan unik terdiri dari 33 paralel tekstual, 180 tema bersama, 130 batas bukti dan 79 konteks berbeda. Semua keputusan adalah catatan analitis AI mengenai rujukan yang disebutkan. Tidak ada penyamaan RID otomatis atau validasi oleh penelaah manusia. Seluruh 380 unit diproses lengkap secara komputasional. Pemeriksaan editorial menyoroti konteks dan ayat terpilih. Ini tidak menyatakan bahwa setiap klaim lain dalam 13.351 ayat sudah diperiksa atau bahwa konsistensi doktrin sudah terbukti.

## Versi 4 · Audit makna

Buka **Audit makna** untuk memilih satu dari 540 surah atau pasal. Klik alamat untuk membaca unit lengkap. Setiap unit punya satu pernyataan fokus dengan alamat ayat, satu acuan dari kelompok lain dan batas penarikan kesimpulan. Catatan ini memilih satu pokok bahasan. Satu pasal bisa memuat banyak pokok lain.

- [540 fokus dan batas pembacaan](data/focus_review.csv)
- [130 pasangan alamat dengan catatan khusus](data/semantic_evidence.csv)
- [Database siap pakai](data/atlas.sqlite.gz)
- [Metode, pemeriksaan dan batas interpretasi](AUDIT.md)

Pemindaian membandingkan 106.607 pasangan lintas kelompok unik. Sebanyak 98 catatan khusus mencakup 125 unit dan 198 ayat unik. Ada 1.620 jalur yang menyarankan satu pembanding dari tiap kelompok lain. Sebanyak 179 jalur sudah memiliki catatan pasangan, 1.015 hanya memiliki topik fokus yang sama, dan 426 awalnya mengandalkan kemiripan otomatis dan kini memiliki telaah tersendiri di versi 5. Jangan menggunakan saran tersebut sebagai putusan kesetaraan. Pengulangan tema tetap dapat terjadi secara sah.

## Mulai

Unduh ZIP repositori dan ekstrak. Buka `index.html` di peramban. Filter bekerja secara lokal. Tautan bacaan ayat membutuhkan internet.

Untuk membuat ulang SQLite, CSV dan halaman lokal, jalankan dari akar repo dengan Python 3.10 atau lebih baru.

```sh
python -m pip install -r requirements.txt
python build.py
python verify.py
```

Hasil ada di `dist/`. Proses pertama mengambil teks dari URL di `sources.csv`, memeriksa SHA-256 dan menyimpan bahan sementara di `.cache/`. Gunakan hanya bahan yang berhak Anda akses. Teks lengkap tidak didistribusikan di repo.

## Cakupan indeks awal versi 3 yang dipertahankan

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

## Qorpus • baca satu unit lengkap

Klik alamat ayat untuk membaca surah atau pasal dari ayat pertama sampai terakhir. Tombol **Awal** dan **Rujukan** berpindah antara pembuka dan ayat yang ditandai. Pada perbandingan, semua rujukan dalam satu pasal yang sama ditandai bersama. Pilih unit lain dari daftar atau gunakan panah untuk melanjutkan bacaan.

Indeks memuat 540 unit yang mencakup 18.328 ayat. Al-Qur’an tampil dalam bahasa Arab dengan terjemahan Indonesia. Kitab lainnya memakai KJV berbahasa Inggris.

Versi publik mengambil berkas sumber secara utuh saat pertama diperlukan dan memeriksa checksum. Bila jaringan, izin lintas situs atau perubahan sumber menghalangi pemuatan, gunakan **Sumber utuh** untuk membuka satu surah atau pasal di situs sumber. Tidak ada pengiriman nomor ayat dalam permintaan pengambilan korpus.

Setelah menjalankan build, buka **dist/reader.html** untuk membaca secara luring. Database **dist/reader.sqlite** menyimpan teks lokal per alamat dengan view full_context. Jangan unggah kedua salinan lokal ini ke repo publik.

```sql
SELECT verse,body,translation_id
FROM full_context
WHERE unit = (SELECT unit FROM chapter_verse WHERE ref='QS 12:4')
ORDER BY verse;
```

Ayat tetap menjadi alamat bukti. Unit lengkap menjadi konteks bacaan. Pengelompokan konteks tidak berarti setiap ayat dalam satu surah mendukung klaim yang sama.
