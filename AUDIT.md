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
