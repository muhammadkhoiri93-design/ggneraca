# Panduan Neraca / Laporan Posisi Keuangan Sesuai SAK

## Fitur Baru Neraca Keuangan

Sistem neraca keuangan (laporan posisi keuangan) telah diperbarui untuk memenuhi standar **Standar Akuntansi Keuangan (SAK)** yang berlaku di Indonesia.

### Format Laporan Sesuai SAK

Neraca kini mengikuti format standar dengan struktur:

```
ASET
├── ASET LANCAR
│   ├── Kas
│   ├── Saldo Bank
│   ├── Piutang Usaha
│   └── Persediaan Bahan Baku
└── ASET TETAP
    ├── Peralatan Percetakan
    └── Inventaris Toko

KEWAJIBAN
├── Utang Usaha
├── Utang Bank
└── Beban Dibayar Dimuka

MODAL
├── Modal Awal
├── Laba Ditahan
└── Laba Berjalan
```

### Fitur Periodik (Bulanan, Triwulan, Tahunan)

Laporan neraca kini dapat ditampilkan dalam berbagai periode:

1. **Bulanan** - Menampilkan posisi keuangan kumulatif hingga bulan tertentu
2. **Triwulan** - Menampilkan posisi keuangan kumulatif per triwulan
3. **Tahunan** - Menampilkan posisi keuangan kumulatif seluruh data

### Kategori Transaksi yang Mempengaruhi Neraca

#### Aset Lancar
- **Kas** - Dihitung otomatis from saldo transaksi (pemasukan - pengeluaran)
- **Persediaan Bahan Baku** - Dari kategori pengeluaran: kertas, tinta

#### Modal
- **Laba Berjalan** - Dihitung otomatis from:
  - Pendapatan (semua pemasukan)
  - Dikurangi HPP (kertas, tinta)
  - Dikurangi Beban Usaha (listrik, internet, gaji, maintenance, sewa, transport, konsumsi, lainnya)

### Analisis Rasio Keuangan

Sistem menyediakan analisis rasio keuangan:

1. **Rasio Lancar (Current Ratio)** - Aset Lancar / Kewajiban
   - Baik: ≥ 1.5x
   - Peringatan: 1.0x - 1.5x
   - Bahaya: < 1.0x

2. **Rasio Utang (Debt Ratio)** - Total Kewajiban / Total Aset
   - Baik: ≤ 0.5x
   - Peringatan: 0.5x - 0.7x
   - Bahaya: > 0.7x

3. **Rasio Modal (Equity Ratio)** - Total Modal / Total Aset
   - Baik: ≥ 0.5x
   - Peringatan: 0.3x - 0.5x
   - Bahaya: < 0.3x

4. **Rasio Utang terhadap Modal (Debt to Equity)** - Total Kewajiban / Total Modal
   - Baik: ≤ 1.0x
   - Peringatan: 1.0x - 1.5x
   - Bahaya: > 1.5x

5. **Komposisi Aset** - Persentase Aset Tetap dan Aset Lancar terhadap Total Aset

### Persamaan Dasar Akuntansi

Neraca selalu menampilkan persamaan dasar:
```
ASET = KEWAJIBAN + MODAL
```

Sistem akan menampilkan status:
- ✅ **NERACA SEIMBANG** - Jika persamaan dasar terpenuhi
- ⚠️ **NERACA TIDAK SEIMBANG** - Jika ada selisih

### Cara Menggunakan

1. Login ke sistem
2. Klik menu "Neraca" di dashboard
3. Pilih periode yang diinginkan (Bulanan/Triwulan/Tahunan)
4. Pilih tahun (dan bulan jika periode Bulanan)
5. Neraca akan ditampilkan sesuai format SAK
6. Gunakan tombol "Cetak" untuk mencetak laporan
7. Gunakan tombol "Export CSV" untuk mengunduh data

### Standar SAK yang Diterapkan

Laporan ini disusun berdasarkan:
- PSAK 1: Penyajian Laporan Keuangan
- PSAK 16: Aset Tetap
- PSAK 23: Pendapatan
- Prinsip akuntansi berterima umum di Indonesia

### Catatan Penting

- Neraca dihitung secara kumulatif dari awal hingga periode yang dipilih
- Kas dihitung otomatis from saldo transaksi
- Persediaan bahan baku dihitung from pembelian kertas & tinta
- Laba berjalan dihitung otomatis from pendapatan dikurangi HPP dan beban
- Pastikan semua transaksi dicatat dengan kategori yang tepat
- Laporan hanya akan menampilkan data untuk periode yang dipilih