# Amel QC System — Sistem Inspeksi Kualitas Produk Makanan Beku

Sistem deteksi cacat produk beku berbasis AI (Image Processing + KNN) untuk Amel Frozen Food dengan Autentikasi Pengguna & Manajemen Data Inspeksi.

**Oleh:** Fajril Kemal Fathan — 221011401254 | Teknik Informatika, Universitas Pamulang

---

## 🏗️ Struktur Proyek

```
amel-qc-system/
├── backend/          ← Python FastAPI + KNN Engine + Auth
│   ├── main.py
│   ├── core/         ← Config, Database (MySQL & SQLite Fallback), Security
│   ├── models/       ← Pydantic Schemas (Inspection, Dataset, User, Delete)
│   ├── routers/      ← API Endpoints (Auth, Inspect, Dataset, Reports)
│   ├── services/     ← Image Processor + KNN Classifier
│   └── storage/      ← Folder gambar (dataset + inspeksi)
│       ├── dataset/
│       │   ├── normal/
│       │   └── defect/
│       └── inspections/
│
└── frontend/         ← Next.js Web App
    └── app/
        ├── login/        ← Halaman Login & Autentikasi
        ├── dashboard/    ← Statistik & grafik hasil inspeksi
        ├── inspect/      ← Upload/Kamera + Analisis KNN (Auto-fill Operator)
        ├── dataset/      ← Manajemen gambar latih (Upload + Hapus Satuan & Terpilih)
        ├── reports/      ← Riwayat inspeksi, Export CSV, & Fitur Hapus (Satuan, Terpilih, Kosongkan)
        └── users/        ← [MENU BARU] Manajemen Pengguna & Hak Akses (Admin / Operator)
```

---

## 🚀 Cara Menjalankan

### 1. Menggunakan File Batch (Otomatis)
Cukup jalankan file `run.bat` di folder utama:
```bat
run.bat
```
Script akan otomatis membuka jendela terminal Backend dan Frontend.

### 2. Manual Terminal

**Terminal 1 — Backend:**
```bash
cd amel-qc-system/backend
.venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
API docs tersedia di: http://localhost:8000/docs

**Terminal 2 — Frontend:**
```bash
cd amel-qc-system/frontend
npm run dev
```
Website tersedia di: http://localhost:3000

---

## 🔐 Akun Default untuk Login / Logout

Sistem telah dilengkapi dengan data akun bawaan untuk kemudahan pengujian dan demonstrasi:

| Username | Password | Nama Lengkap | Role | Keterangan |
| :--- | :--- | :--- | :--- | :--- |
| `admin` | `admin123` | Administrator QC | `admin` | Akun utama administrator |
| `operator` | `operator123` | Operator QC | `operator` | Akun operator inspeksi |
| `fajril` | `fajril123` | Fajril Kemal | `admin` | Akun QC Lead |

> Pada halaman login (`/login`), terdapat tombol **Akses Cepat Demo** untuk mengisi username dan password secara otomatis hanya dengan satu kali klik.

---

## 🗑️ Fitur Delete (Penghapusan Data)

1. **Hapus Riwayat Inspeksi (Halaman Laporan):**
   - **Hapus Satuan:** Klik ikon tempat sampah di baris data mana pun untuk menghapus satu catatan inspeksi beserta file gambarnya.
   - **Hapus Terpilih (Bulk Delete):** Centang kotak pada beberapa baris data, lalu klik tombol *"Hapus Terpilih"* pada bilah aksi.
   - **Kosongkan Riwayat:** Tombol *"Kosongkan Riwayat"* di kanan atas untuk menghapus seluruh riwayat data inspeksi sekaligus dengan konfirmasi dialog aman.

2. **Hapus Gambar Dataset (Halaman Dataset):**
   - **Hapus Satuan:** Hover ke gambar dan klik ikon tempat sampah merah dengan modal konfirmasi.
   - **Hapus Terpilih (Bulk Delete):** Centang beberapa gambar dataset dan klik *"Hapus Terpilih"*.

3. **Hapus Akun Pengguna (Halaman Kelola Pengguna):**
   - Hapus akun operator atau admin tambahan dengan modal konfirmasi (akun admin utama dan akun yang sedang aktif dilindungi dari penghapusan tidak sengaja).

---

## 👥 Menu Tambahan: Kelola Pengguna (`/users`)

- Melihat daftar semua pengguna yang terdaftar beserta hak aksesnya (Administrator / Operator QC).
- Menambahkan akun baru (Nama Lengkap, Username, Password, dan Role).
- Menghapus akun pengguna yang sudah tidak aktif.

---

## ⚙️ Teknologi

| Komponen | Teknologi |
| :--- | :--- |
| **AI Backend** | Python, FastAPI, OpenCV, Scikit-Learn |
| **Keamanan** | PBKDF2 HMAC SHA-256 Passwords, HMAC Signed Tokens |
| **Database** | MySQL / phpMyAdmin dengan auto-fallback SQLite (`amel_qc.db`) |
| **Frontend** | Next.js 16, React 19, TypeScript, Tailwind CSS |
| **Visualisasi** | Recharts |
| **Algoritma AI** | K-Nearest Neighbor (KNN, k=5) |
