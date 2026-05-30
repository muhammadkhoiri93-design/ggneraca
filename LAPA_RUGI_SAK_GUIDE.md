# Panduan Laporan Laba Rugi Sesuai SAK

## Fitur Baru Laporan Laba Rugi

Sistem laporan laba rugi telah diperbarui untuk memenuhi standar **Standar Akuntansi Keuangan (SAK)** yang berlaku di Indonesia.

### Format Laporan Sesuai SAK

Laporan laba rugi kini mengikuti format standar:

```
PENDAPATAN USAHA
├── Pendapatan Fotocopy
├── Pendapatan Print
├── Pendapatan Jilid
├── Pendapatan Laminating
├── Pendapatan Desain Grafis
├── Pendapatan Cetak Banner
├── Pendapatan Cetak Stiker
├── Pendapatan Foto
└── Pendapatan Lainnya

HARGA POKOK PENJUALAN (HPP)
├── Pembelian Kertas
└── Pembelian Tinta/Toner

= LABA KOTOR

BEBAN USAHA
├── Beban Utilitas
│   ├── Listrik
│   └── Internet
├── Beban Gaji Karyawan
│   └── Gaji
├── Beban Perawatan & Pemeliharaan
│   └── Maintenance
├── Beban Sewa
│   └── Sewa
├── Beban Transportasi
│   └── Transport
├── Beban Konsumsi
│   └── Konsumsi
└── Beban Lainnya
    └── Lainnya

= LABA BERSIH USAHA
```

### Fitur Periodik (Bulanan, Triwulan, Tahunan)

Laporan laba rugi kini dapat ditampilkan dalam berbagai periode:

1. **Harian** - Menampilkan data per bulan untuk tahun tertentu
2. **Bulanan** - Menampilkan ringkasan per bulan dalam satu tahun
3. **Triwulan** - Menampilkan ringkasan per triwulan (3 bulan) dalam satu tahun
4. **Tahunan** - Menampilkan ringkasan seluruh data per tahun

### Kategori Transaksi

#### Pendapatan (Pemasukan)
- fotocopy → Pendapatan Fotocopy
- print → Pendapatan Print
- jilid → Pendapatan Jilid
- laminating → Pendapatan Laminating
- desain → Pendapatan Desain Grafis
- banner → Pendapatan Cetak Banner
- stiker → Pendapatan Cetak Stiker
- foto → Pendapatan Foto
- penjualan_lain → Pendapatan Lainnya

#### HPP (Harga Pokok Penjualan)
- kertas → Pembelian Kertas
- tinta → Pembelian Tinta/Toner

#### Beban Usaha (Pengeluaran)
- listrik → Beban Utilitas
- internet → Beban Utilitas
- gaji → Beban Gaji Karyawan
- maintenance → Beban Perawatan & Pemeliharaan
- sewa → Beban Sewa
- transport → Beban Transportasi
- konsumsi → Beban Konsumsi
- lainnya → Beban Lainnya

### Analisis Margin & Rasio Keuangan

Sistem juga menyediakan analisis rasio keuangan:

1. **Margin Laba Kotor** - Persentase laba kotor terhadap pendapatan
2. **Margin Laba Bersih** - Persentase laba bersih terhadap pendapatan
3. **Rasio HPP terhadap Pendapatan** - Efisiensi biaya produksi
4. **Rasio Beban terhadap Pendapatan** - Efisiensi beban operasional
5. **Efisiensi Operasional** - Overall operational efficiency
6. **Rasio Laba Kotor terhadap HPP** - Markup percentage

### Cara Menggunakan

1. Login ke sistem
2. Klik menu "Laporan Laba Rugi" di dashboard
3. Pilih periode yang diinginkan (Harian/Bulanan/Triwulan/Tahunan)
4. Pilih tahun (dan bulan jika periode Harian)
5. Laporan akan ditampilkan sesuai format SAK
6. Gunakan tombol "Cetak" untuk mencetak laporan
7. Gunakan tombol "Export CSV" untuk mengunduh data

### Standar SAK yang Diterapkan

Laporan ini disusun berdasarkan:
- PSAK 1: Penyajian Laporan Keuangan
- Prinsip akuntansi berterima umum di Indonesia
- Format multiple-step income statement untuk usaha jasa/cetak

### Catatan Penting

- Pastikan semua transaksi dicatat dengan kategori yang tepat
- Kategori menentukan klasifikasi dalam laporan (Pendapatan/HPP/Beban)
- Laporan hanya akan menampilkan data untuk periode yang dipilih
- Jika tidak ada data transaksi, laporan akan menampilkan pesan "Belum ada data"