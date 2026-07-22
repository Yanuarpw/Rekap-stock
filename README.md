# Rekap Stok — Android App

Versi Kivy dari `rekap.py`, siap di-build jadi APK lewat GitHub Actions (gak butuh PC).

## Fitur di versi ini
- Input barcode manual + qty
- Lihat rekap (list + total)
- Export CSV & PNG
- Reset rekap (dengan backup otomatis)
- Database barang (lihat + cari)
- Log transaksi
- Backup manual + daftar backup

## Belum ada (roadmap)
- Scan barcode via kamera (butuh library kamera Android, misal `pyzbar` + `plyer.camera`, beda dari `termux-camera-photo`)
- Share langsung ke WhatsApp (butuh Android share-intent lewat `plyer` atau `pyjnius`, beda dari `termux-share`)
- Edit / hapus barang & koreksi qty rekap dari UI (logic-nya sudah ada di `core.py`, tinggal ditambah screen)

## Cara build APK dari HP (tanpa PC)

1. **Bikin repo di GitHub** (lewat app GitHub atau browser HP), upload semua file di folder ini
   (termasuk folder `.github/workflows/build.yml` — jangan sampai kelewat, itu file tersembunyi).
2. Setelah push ke branch `main`, buka tab **Actions** di repo GitHub → workflow "Build APK" jalan otomatis.
3. Tunggu ±10-20 menit sampai selesai (centang hijau).
4. Klik run yang selesai → scroll ke bawah ke bagian **Artifacts** → download `rekapstok-apk` (isinya file .apk).
5. Pindahkan .apk ke HP Android (kalau belum di HP), install seperti biasa
   (mungkin perlu izinkan "Install dari sumber tidak dikenal").

## Push dari Termux (opsional, kalau mau pakai git langsung dari HP)

```bash
pkg install git
cd rekapapp
git init
git remote add origin https://github.com/USERNAME/REPO.git
git add .
git commit -m "init kivy app"
git branch -M main
git push -u origin main
```

Butuh Personal Access Token GitHub buat autentikasi (bukan password akun).

## Data disimpan di mana?

Semua file (`barang.json`, `rekap.json`, dll) disimpan di folder data internal app
(`App.user_data_dir`), bukan di folder kerja seperti versi CLI — ini standar Android,
supaya app tetap bisa baca/tulis file tanpa masalah permission storage modern.
