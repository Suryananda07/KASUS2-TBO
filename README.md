# Validator Kalimat Bahasa Bali Berpredikat NP

TBO | Kelompok 2 | Kasus 3 (NP). Validator memeriksa pola S–P dan S–P–Ket berdasarkan grammar dan leksikon kelompok.

## Menjalankan aplikasi

Gunakan Python 3.10+ dan Node.js 20.19+ atau 22.12+. Jalankan perintah dari root repository.

**Terminal backend**

```powershell
python -m backend.app.api
```

Backend menerima `POST /parse` di `http://127.0.0.1:8000`. Backend menggunakan pustaka standar Python.

**Terminal frontend**

```powershell
cd frontend
npm ci
npm run dev -- --strictPort
```

Buka `http://localhost:5173`. Untuk memakai alamat backend lain, salin `frontend/.env.example` ke `frontend/.env.local`, atur `VITE_API_URL`, lalu jalankan ulang Vite. Gunakan `--port` untuk mengubah port backend dan `--origin http://localhost:5174` untuk mengizinkan origin frontend tambahan.

Jalankan `npm run build` dari `frontend/` untuk membuat build. Jalankan `npm run preview -- --strictPort` untuk memeriksanya di port 4173 dengan backend yang sama.

## API

`POST /parse` menerima JSON seperti `{"sentence":"I Bapa pegawe kantor."}` dengan `Content-Type: application/json`. Status HTTP 200 berarti permintaan selesai diproses. Properti `accepted` menunjukkan keputusan validator.

Respons memuat `sentence`, `tokens`, dan `word_categories` dalam urutan yang sama. Hasil diterima juga memuat `pattern`, `segments` dengan nama fungsi dan rentang token mulai dari 1, `predicate_category`, serta `parse_tree` berupa teks. Hasil ditolak memuat `diagnostic` dan `parse_tree: null`. Permintaan kosong atau JSON tidak valid mendapat HTTP 400.

## Struktur

- `frontend/src/components/` memuat form dan hasil validasi React. `services/parser.js` menangani komunikasi API dan `styles/` memuat CSS responsif.
- `backend/app/` memuat API, CLI, serta modul CFG, CNF, CYK, pola, pohon, dan evaluasi.
- `backend/data/` memuat grammar, CNF acuan, leksikon, dan dataset CSV kelompok.
- `backend/tests/` memuat tes parser dan kontrak hasil API.
- `hasil/` menyimpan bukti pengumpulan. `prediksi.csv`, `ringkasan.json`, dan `waktu_cyk.csv` memuat hasil evaluasi. Dua tabel CYK, pohon SVG, audit pohon, hasil CNF, jejak konversi, dan diagram alur melengkapi dokumentasi.

## CLI dan evaluasi

```powershell
python -m backend.app.main
python -m backend.app.main parse "Puniki buku satua." --chart --svg pohon_demo.svg
python -m backend.app.main parse "Pande ring Tihingan." --chart
python -m backend.app.main evaluate --out hasil/ulang --repeats 80
python -m unittest discover -s backend/tests -v
```

Evaluasi ulang ditulis ke `hasil/ulang/`, yang diabaikan Git agar arsip pengumpulan tetap tersimpan. Untuk mengevaluasi dataset lain, tambahkan `--dataset data_lain.csv` dengan skema kolom yang sama. Evaluasi dataset kelompok bersifat *in-sample* karena contoh yang sama digunakan saat menyusun grammar.

Leksikon memberi label kelas kata setelah tokenisasi. CFG dikonversi ke CNF saat server mulai. CYK menerima kalimat jika simbol awal K muncul pada sel rentang penuh. Backpointer dipetakan kembali ke aturan CFG untuk membentuk pohon dan membaca rentang fungsi. Saat ada beberapa parse, parser memilih subjek terpendek, lalu memakai ID produksi untuk memutus seri.
