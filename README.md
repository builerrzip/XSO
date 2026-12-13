# APK Builder

Aplikasi satu file HTML untuk membuat APK dari HTML, proyek Android native, proyek Flutter, atau link web. Build berjalan di GitHub Actions milik owner, hasilnya diambil lewat menu APK di aplikasi.

## Isi proyek

| File | Fungsi |
| --- | --- |
| `apk-builder.html` | Aplikasi utama: login, build, toko, panel owner, asisten AI |
| `build.yml` | Workflow GitHub Actions yang membuat APK |
| `logo-icon-512.png` | Logo, bisa dipakai sebagai ikon launcher Flutter |

## Cara kerja

1. Pengguna memilih jenis build di aplikasi dan mengunggah file.
2. Aplikasi mengunggah file ke repo build lewat GitHub API, lalu memicu `build.yml`.
3. Workflow membuat APK, menandatanganinya, dan mengunggahnya ke GitHub Release dengan tag `job-<id>`.
4. Aplikasi memeriksa status tiap 8 detik. Kalau run gagal, build pindah otomatis ke repo cadangan berikutnya.
5. Setelah selesai, APK diunduh dari menu **APK**.

## Pemasangan

### 1. Siapkan repo build

Buat repo di GitHub (centang README supaya ada branch `main`). Gunakan repo **public** supaya tautan unduh langsung bisa dibuka.

Di Settings, Actions, General, Workflow permissions, pilih **Read and write permissions**.

### 2. Buat token

Di GitHub, Settings, Developer settings, Personal access tokens, Tokens (classic). Centang scope `repo` dan `workflow`.

### 3. Pasang workflow

Pilih salah satu cara.

**Otomatis:** masuk sebagai owner, buka halaman **Owner**, isi token dan nama repo (`username/nama-repo`), lalu tekan **Pasang**.

**Manual:** buat file `.github/workflows/build.yml` di repo, lalu tempel isi `build.yml`.

Struktur akhir di repo:

```
repo-build/
└── .github/
    └── workflows/
        └── build.yml
```

Folder `jobs/` dan Releases dibuat otomatis, tidak perlu dibuat manual.

### 4. Tambah repo cadangan

Di halaman Owner, tekan **Tambah cadangan** untuk menambah repo satu per satu, sampai 100. Tiap repo punya kartu sendiri, token khusus (opsional), dan tombol **Pasang**. Urutan dicoba dari atas ke bawah.

## Jenis build

| Mode | Input | Catatan |
| --- | --- | --- |
| HTML / Native | `.html`, atau `.zip` berisi `index.html`, atau `.zip` proyek Android dengan `gradlew` | Proyek dengan `gradlew` dibuild dengan Gradle, selain itu dibungkus Cordova |
| Flutter | `.zip` berisi `pubspec.yaml` | Release atau debug |
| Web2APK | Alamat web `https://...` | Aplikasi membuka web tersebut |

HTML dan Web2APK mendukung nama aplikasi, package name, ikon PNG, dan daftar izin Android lengkap (termasuk izin admin seperti `BIND_DEVICE_ADMIN`).

APK ditandatangani dengan keystore sementara yang dibuat di workflow. APK dari dua build berbeda tidak bisa saling menimpa saat dipasang, jadi hapus versi lama sebelum memasang yang baru.

## Paket dan batas

| Paket | ZIP maksimal | Kredit per bulan | Build gratis per hari | Watermark |
| --- | --- | --- | --- | --- |
| Free | 2 GB | 100 | 3 | Ya |
| Premium | 10 GB | 350 | 30 | Tidak |
| VIP | 60 GB | 900 | 150 | Tidak |
| Owner | Tanpa batas | Tanpa batas | Tanpa batas | Tidak |

- Slot build bersamaan: 10 per akun (bisa diubah owner).
- Mode bayar diatur owner: **kredit per build** (default 10 kredit) atau **gratis dengan batas harian**.
- Watermark "BUILD WITH HTML TO APK" berlaku untuk HTML dan Web2APK paket Free. Untuk Web2APK berupa layar pembuka 2,5 detik.
- Pembelian paket dan kredit lewat WhatsApp. Nomor diatur di halaman Owner.
- Hanya ada satu akun owner: `noel`.

## Mengambil APK

Buka menu **APK**, lalu tekan **Unduh APK**.

- Di browser, APK diunduh langsung. Kalau diblokir, tautan langsung dibuka otomatis.
- Di aplikasi Flutter, aplikasi memanggil `ApkBridge.postMessage` dengan data `{url, api, tok, folder, name}` agar sisi Flutter menyimpannya ke `Download/Apk Builder/`.

## Dibungkus jadi aplikasi Flutter (Termux)

1. Buat proyek Flutter dan taruh `apk-builder.html` di `assets/` (daftarkan di `pubspec.yaml`).
2. Tampilkan dengan WebView (misalnya `webview_flutter` atau `flutter_inappwebview`).
3. Buat channel JavaScript bernama `ApkBridge`. Saat menerima pesan, unduh file ke `/storage/emulated/0/Download/Apk Builder/`.
4. Ikon launcher: gunakan `logo-icon-512.png`.
5. Dorong ke GitHub dengan `git push` dari Termux, lalu build APK Flutter-nya.

## Pemecahan masalah

| Masalah | Penyebab dan solusi |
| --- | --- |
| Gagal memicu workflow | Token tanpa scope `workflow`, atau `build.yml` belum terpasang di repo |
| Release gagal dibuat | Workflow permissions belum **Read and write** |
| `Failed to fetch` saat unduh | Normal untuk repo private. Aplikasi otomatis membuka tautan langsung. Gunakan repo public |
| Build selalu pindah ke cadangan | Buka tab Actions di repo utama dan lihat log langkah **Build** |
| File terlalu besar | Upload lewat API GitHub dibatasi sekitar 100 MB per file |
| Flutter: pubspec tidak ditemukan | `pubspec.yaml` harus ada di dalam ZIP |

## Keamanan

- Aplikasi ini tidak punya server. Akun, kredit, token GitHub, dan API key disimpan di penyimpanan lokal perangkat yang dipakai. Akun di satu HP tidak muncul di HP lain.
- Siapa pun yang memegang APK dan membongkarnya bisa membaca API key Gemini yang tertanam. Ganti key secara berkala dan batasi penggunaannya di Google AI Studio.
- Gunakan token GitHub dengan masa berlaku, dan jangan bagikan file backup data aplikasi.
- Jangan menaruh password owner atau token di repo public.

## Lisensi

Pilih lisensi sesuai kebutuhan.
