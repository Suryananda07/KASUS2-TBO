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

## Evaluasi

Set aktif berisi 25 kalimat positif (10 minimum, 10 perluasan, 5 variasi) dan 25 negatif (10 N1, 10 N2, 3 N3, 2 N4)
