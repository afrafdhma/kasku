# kasku

Pencatat keuangan pribadi di terminal menggunakan Python dan SQLite (tanpa dependensi eksternal).

## Fitur
- Tambah transaksi `masuk` dan `keluar` lengkap dengan kategori, nominal, tanggal, dan catatan.
- Penyimpanan persisten di **SQLite**.
- **Rekap bulanan** per kategori lengkap dengan total masuk, total keluar, dan saldo.
- Daftar transaksi dengan filter bulan (`YYYY-MM`).

## Cara Instal
Pastikan Python 3.9+ sudah terpasang.

```bash
cd 04-kasku
```

## Contoh Pakai
```bash
python kasku.py tambah masuk gaji 5000000 -t 2026-12-01
python kasku.py tambah keluar makan 35000 -c "nasi goreng"
python kasku.py daftar -b 2026-12
python kasku.py rekap -b 2026-12
```

Menjalankan unit test:
```bash
python -m unittest -v
```
