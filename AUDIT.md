# Peta bukti dan cara mengaudit

Untuk membuka data tanpa akses jaringan, ekstrak `data/atlas.sqlite.gz` dengan gzip atau 7-Zip lalu buka hasilnya dengan SQLite. Halaman `index.html` dapat digunakan langsung. Skrip build membuat salinan halaman di `dist/index.html`.

## Unit dan kunci

- Individu memakai `creature.rid`. Kelompok `cohort` memuat 25 RID pilihan pengguna. Pengelompokan ini bukan klaim bahwa setiap ayat menyebut peran secara literal.
- Ayat memakai alamat `passage.ref` yang unik. Tabel `scan` menyimpan sidik teks asli per alamat, termasuk harakat pada sumber Arab Uthmani. Tabel `edition_map` memetakan tiga rujukan Mazmur dari V2. Pemetaan ini hanya mencakup ayat yang digunakan pada V2.
- `name` menyimpan penamaan dari V2. `mapping` memisahkan ejaan dan padanan editorial. `evidence_only` mengeluarkan padanan tersebut. Label deskriptif individu tetap perlu dibaca bersama rujukannya.
- `arc` adalah rentang bacaan, `arc_ref` anggotanya, `arc_person` tokoh terkait. Topik dan tokoh dapat berbagi ayat. Untuk jumlah ayat gunakan COUNT(DISTINCT ref). Jangan menjumlahkan panjang rentang untuk menghitung peristiwa.
- `episode` mempertahankan contoh kejadian V2. `participant`, `intention` dan `impact` terhubung dengan eid. Rentang bacaan baru tidak otomatis membuat kejadian baru.
- `comparison` mengelompokkan bukti lintas sumber. `witness` mencatat alamat. Keterangan perbedaan, batas dan paralel adalah hasil pembacaan editorial yang dapat direvisi.
- `text_match` hanya mengelompokkan pengulangan redaksi Arab sederhana atau Inggris KJV setelah normalisasi huruf, pemisah dan tanda baca. Tidak ada deduplikasi lintas bahasa berdasarkan ejaan. Dua teks dengan redaksi sama tetap dua alamat.
- `simulation` mempertahankan delapan tema V2. Hanya subjek muncul pada `timeline`. Entri tema, perumpamaan dan tugas tidak menetapkan putusan akhir individu.

## Antrean pemeriksaan

Satu alamat memiliki satu status kerja. PARALLEL_REVIEW berarti ada catatan perbandingan, CONTEXT berarti terdapat sinyal nama, topik atau rentang, NO_SIGNAL berarti belum ada sinyal. Tidak satu pun merupakan keputusan teologis. `tag` adalah kandidat hasil pola kata, bukan label kebenaran. Dalam KJV, kata seperti “fire” sering menunjuk api biasa. Pencocokan Arab mengatasi beberapa homonim Hud, Saleh dan Yahya dengan pemeriksaan alamat. Penyebutan lintas kitab yang belum pasti tetap dapat salah positif maupun terlewat.

Contoh validasi manual yang masih diperlukan meliputi rujukan kata ganti, cakupan tiap pernyataan, tokoh senama, ragam manuskrip dan kesamaan peristiwa tanpa kata yang persis sama. Jangan mengimpor nama putra ke QS 37:102 dari Kejadian 22:2. QS 4:157 dan Yohanes 19:18 disimpan sebagai dua klaim terpisah.

## Kueri audit

```sql
SELECT book, COUNT(*) AS verses, SUM(topic_hit) AS candidates,
       SUM(compared) AS comparison_refs
FROM review GROUP BY book;

SELECT DISTINCT a.label, a.first_ref, a.last_ref
FROM arc a JOIN arc_person p USING (id)
WHERE p.rid = 'R000011' ORDER BY a.id;

SELECT c.subject, c.relation, GROUP_CONCAT(w.ref), c.note
FROM comparison c JOIN witness w USING (id)
GROUP BY c.id;

SELECT ref, url FROM check_queue JOIN passage USING (ref)
WHERE reason = 'NO_SIGNAL' LIMIT 30;
```

## Reproduksi

`seed.sql` adalah fragmen internal V2 yang dibaca oleh build.py. Gunakan dump lengkap di dist setelah build. Data versi 3 dibekukan dengan trigger setelah pemeriksaan. Untuk revisi, perbarui berkas input lalu bangun ulang. Catat perubahan hasil di verify.py dan README. Input teks mengikuti checksum di sources.csv. Bila sumber berubah, hentikan dan periksa dahulu edisinya. Aplikasi tidak mengirim kueri pencarian ke layanan lain.

## Audit Qorpus

View chapter_verse menghubungkan setiap ref ke satu unit. View qorpus menghitung unit utuh dan memeriksa urutan 1 hingga N. View arc_context dan comparison_context menyimpan pasangan unik unit dan kelompok. Rentang yang melintasi batas pasal tetap memiliki semua pasal melalui arc_context. Verifikasi lokal memeriksa sidik teks setiap ayat terhadap scan. Verifikasi struktur dan kelengkapan tidak menggantikan pembacaan makna.

## Versi 4 · Audit makna lintas empat kelompok

Semua alamat dipertahankan. Acuan isi hanya Al-Qur’an, lima kitab Musa, Mazmur dan empat Injil kanonik dalam edisi yang dijelaskan di README. Tidak ada korpus tambahan, hadis, tafsir, kamus luar atau model terlatih yang disisipkan sebagai bukti. Pemetaan istilah dan catatan dalam bahasa Indonesia adalah hasil penyuntingan. Kode, skor dan tag merupakan alat navigasi.

### Cara kerja

1. Verifikasi edisi sumber dan struktur 540 unit. Teks per unit disusun dari ayat pertama sampai akhir sesuai urutan. Untuk perbandingan bahasa yang sama dipakai Pickthall dan KJV. Pembaca lokal tetap menyimpan Arab Uthmani, terjemahan Indonesia dan KJV. Sidik masukan per unit berada di semantic_unit.input_sha256.
2. Setiap unit memiliki satu fokus editorial di anchors.txt. Periksa sumber melalui tautan unit utuh. Ada 53 jenis batas baca di lenses.txt. Satu jenis dapat diberlakukan pada beberapa fokus. View focus_review mengarahkan tiap unit ke ayat pembanding dari kelompok berbeda. Pembanding ini dipilih untuk memperlihatkan batas makna dan bukan bukti identitas.
3. Bobot kata memakai frekuensi logaritmik dikali log((1+540)/(1+jumlah dokumen yang memuat kata)). Vektor dinormalisasi. Analisis semantik laten memakai 96 komponen utama dari matriks Gram seluruh unit. Istilah diproses sebagai huruf Inggris, sehingga nama lintas bahasa, kata ganti, negasi dan arah hubungan bisa hilang. Tidak ada ambang yang dapat menetapkan kebenaran. Masukan dalam bahasa Inggris membuat hasil sensitif terhadap pilihan terjemahan.
4. Hanya satu urutan pasangan disimpan. Kunci bernomor a lebih kecil dari b. Dua unit dalam kelompok yang sama tidak masuk matriks. Skor kosinus disimpan sebagai bilangan bulat yang dikali 10.000 dan ditampilkan kembali sebagai desimal. Tidak ada penggabungan ayat berdasarkan skor. Nilai skor bisa sedikit berbeda menurut pustaka numerik.
5. Tiap unit memiliki satu pilihan untuk setiap kelompok lain. Urutan prioritas ialah bukti khusus yang menghubungkan unit, topik fokus sama, kemudian jumlah dua kosinus. Kode unit memecahkan skor seri. Rekomendasi A ke B dan B ke A dapat muncul pada dua halaman. Tabel semantic_pair tetap menyimpan satu pasangan. Setiap pilihan menyebut fokus pembanding yang bisa berlainan dari ayat dalam bukti khusus.
6. Tabel comparison dan witness memuat 46 catatan awal. semantic_boundary menambahkan 52 pembatasan yang disusun berdasarkan ayat, termasuk penelaahan kandidat dengan skor tertinggi. View semantic_evidence mengembangkan catatan ke pasangan alamat lintas kelompok. Hasilnya 130 pasangan unik dari 98 catatan. Hitung kelompok dengan COUNT(DISTINCT group_id). Catatan yang membahas satu peristiwa dari beberapa sisi tidak boleh dijumlahkan sebagai jumlah peristiwa.
7. Pasangan yang hanya bertema sama atau memiliki kemiripan otomatis tetap terbuka. Tidak ada status lulus universal. Cakupan perhitungan 100 persen hanya berlaku untuk pembentukan pasangan lintas kelompok dan satu fokus tiap unit. Kesetaraan setiap proposisi dan setiap peristiwa tidak diperiksa secara individual.

### Matriks dan reproduksi

Berkas dist/pair_report.csv dihasilkan saat build. View pair_report di SQLite berisi data yang sama. Gunakan data/focus_review.csv dan data/semantic_evidence.csv untuk audit langsung tanpa instalasi. Setelah mengubah masukan, bangun kembali index.html dan salin snapshot publik dari dist. Jangan memasukkan berkas reader atau cache ke dalam repositori.

```sql
SELECT x.book, y.book, count(*) AS n
FROM pair_report p
JOIN unit_coverage x ON p.unit_a=x.unit
JOIN unit_coverage y ON p.unit_b=y.unit
GROUP BY 1,2;

SELECT f.*,c.candidate,c.same_topic,c.evidenced
FROM focus_review f JOIN cross_review c USING(unit)
WHERE f.unit='QS 12';

SELECT * FROM semantic_evidence
WHERE left_ref='GEN 22:2' OR right_ref='GEN 22:2';

SELECT * FROM cross_review
WHERE same_topic=0 AND evidenced=0;
```

## Versi 5 · Jalur yang semula hanya berbasis skor

Data awal dibekukan dalam data/routes_v4.csv. Build memeriksa himpunan itu terhadap cross_review. Skor dihitung ulang setelah pemisahan catatan penerjemah dan tidak diubah menjadi label bukti. View reviewed_route mengambil keputusan terpisah untuk 426 arah. Tabel route_decision hanya menyimpan satu baris untuk setiap pasangan tanpa arah. Rujukan disimpan dalam urutan unit kanonis. Kolom source_ref dan target_ref di reviewed_route mengikuti arah pengguna.

Keempat pasangan balik adalah QS 69 dengan Keluaran 24, QS 99 dengan Imamat 15, Lukas 21 dengan Mazmur 74, serta Yohanes 6 dengan Mazmur 106. Keduanya dapat dibuka tanpa menghitung ulang satu keputusan sebagai dua kesaksian. Hubungan tidak transitif. Matius 5:38 yang sejajar dengan Keluaran 21:24 dan Ulangan 19:21 tidak menetapkan bahwa semua isi ketiga pasal identik.

| Kode | Pasangan | Jalur | Lingkup |
|---|---:|---:|---|
| PARALLEL | 33 | 33 | Rincian, rumusan atau rujukan yang berdekatan |
| THEME | 180 | 181 | Pokok sejenis dengan penerapan atau konteks berbeda |
| LIMIT | 130 | 131 | Bukti tidak cukup untuk memindahkan identitas atau atribut |
| DISTINCT | 79 | 81 | Rujukan terpilih membahas objek atau tindakan berbeda |

Setiap keputusan berisi dua titik rujukan dan alasan tersendiri. Kategori berlaku pada klaim yang dibandingkan. DISTINCT tidak menyatakan bahwa kedua unit sama sekali tidak memiliki irisan tema. PARALLEL tidak membuktikan kesamaan seluruh tokoh atau rangkaian kejadian. Ejaan dan bahasa terjemahan dapat menimbulkan padanan semu. Bahan pembanding tetap empat kelompok teks yang sama tanpa sumber doktrinal tambahan.

Pemeriksaan ayat memakai teks Arab dan terjemahan pendamping untuk Al-Qur’an serta KJV untuk sepuluh kitab lain dalam indeks. Pengambilan seluruh unit dan pembandingan kata secara komputasional dipisahkan dari telaah editorial AI. Tidak ada sertifikasi atau telaah oleh manusia. Untuk mengambil kedua unit utuh dari database lokal gunakan kueri ini.

```sql
SELECT r.review_id, r.side, r.unit, r.verse, r.is_anchor, t.body, t.translation_id
FROM reviewed_context_verse r JOIN local_text t USING(ref)
WHERE r.review_id='R256' ORDER BY r.side,r.verse;

SELECT relation,COUNT(DISTINCT review_id) AS pairs,COUNT(*) AS directions
FROM reviewed_route GROUP BY relation;
```

### Cakupan baca utuh

[data/reading_progress.csv](data/reading_progress.csv) membedakan pembacaan berurutan AI atas seluruh terjemahan satu unit (1) dari unit yang masih menunggu tahap itu (0). Sebanyak 132 unit dengan 1.718 ayat selesai dibaca berurutan. Kedua sisi sudah terbaca utuh untuk 53 dari 422 pasangan. Keputusan lainnya masih sementara. Semua unit tetap diproses lengkap oleh program.

- QS 1 dan Mazmur 117 sama-sama memuat pujian. Permohonan petunjuk dalam QS 1 memberi arah tambahan.
- Mazmur 14 dan 53 memiliki banyak kemiripan redaksi. Uraian rasa takut pada Mazmur 14 ayat 5–6 dan Mazmur 53 ayat 5 tetap dibaca pada alamat masing-masing.
- QS 61 ayat 6 menyebut Ahmad. Nama tambahan dalam kurung pada terjemahan Indonesia tidak dihitung sebagai penyebutan kedua dalam teks Arab.
- Mazmur 132 ayat 11–12 membedakan janji kepada Daud dari syarat yang ditujukan kepada keturunannya.

Setelah verifikasi checksum edisi, pembaca daring dan luring mengecualikan enam akhiran catatan penerjemah pada Keluaran 17 ayat 16, Keluaran 32 ayat 11 dan 29, Mazmur 89 ayat 18, Mazmur 118 ayat 23 serta Mazmur 148 ayat 1. Tidak ada ayat yang dihapus. Daftar 426 arah dipertahankan sekalipun peringkat otomatis berubah.

### Bukti pembacaan per pasangan

[Catatan konteks](data/context_checks.csv) memakai kunci review_id yang sama dengan [keputusan](data/decisions.csv). Kolom verses_a dan verses_b menunjukkan rentang pendukung dalam unit ref_a dan ref_b sesuai urutan CSV, termasuk kedua ujung rentang. Seluruh unit tetap menjadi lingkup baca. Catatan adalah analisis AI dan tidak masuk teks ayat.

Jalankan `python verify.py` setelah build. Uji menolak catatan ganda, unit yang hilang, rentang di luar pasal, ayat fokus di luar rentang, serta catatan yang belum didukung dua status baca. Pemeriksaan ini menguji konsistensi data. Penilaian makna tetap perlu dilakukan dengan membaca teks.

Contoh R193 menghubungkan Kejadian 5 ayat 21–24 dengan Mazmur 49 ayat 6–15. Membaca sampai ayat 15 memperlihatkan perbedaan antara ketidakmampuan manusia menebus saudaranya dan harapan pemazmur kepada Allah. Keduanya tidak menetapkan bagaimana Henokh diambil.
