# Olist E-Commerce End-to-End Data Pipeline (DBT + Neon PostgreSQL)

Pipeline data end-to-end menggunakan **DBT** dan **Neon DB (PostgreSQL)** untuk mengolah dataset [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (2016–2018) dari lapisan data mentah (`raw`) hingga dataset analitik.

## Struktur Folder

```text
Assigment_Day_25_DE#16/
├── notebooks/           # Jupyter Notebook untuk eksplorasi awal seluruh 9 dataset (EDA)
├── raw/                 # File CSV mentah Olist (diabaikan oleh Git)
├── scripts/
│   └── load_raw.py      # Skrip Python untuk memuat CSV ke schema raw via COPY
├── olist_dbt/           # Project DBT
│   ├── dbt_project.yml
│   └── models/
│       └── staging/     # sources.yml, schema.yml, dan 5 model stg_*
│       └── marts/       # schema.yml dan Star Schema (fct_order_items, dim_customers, dim_products, dim_date)
│   ├── tests/
│   │   └── assert_positive_item_value.sql  # Singular test validasi nilai transaksi
├── .env.example         # Template environment variable (tanpa kredensial asli)
├── requirements.txt     # Daftar dependency Python project
└── README.md
```

## Prasyarat

- Python 3.x
- Akun & project **Neon DB** (PostgreSQL) dengan schema `raw` sudah dibuat
- Seluruh dependency Python yang tercantum di `requirements.txt`

## Cara Menjalankan Project (Langkah 1–8)

### 1. Eksplorasi Data Mentah & Ruang Lingkup Tabel
Unduh dataset [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) dari Kaggle dan letakkan file CSV-nya di folder `raw/`.

Eksplorasi awal (jumlah baris, tipe data, missing value, duplikat, dan relasi tabel) dilakukan terhadap **seluruh 9 dataset CSV Olist** di folder `notebooks/`. Untuk tahap implementasi pipeline, **5 tabel inti** dipilih sesuai yang disarankan pada *Assignment Guidance*:
- `olist_orders_dataset.csv` (`raw.orders`)
- `olist_order_items_dataset.csv` (`raw.order_items`)
- `olist_customers_dataset.csv` (`raw.customers`)
- `olist_products_dataset.csv` (`raw.products`)
- `olist_order_payments_dataset.csv` (`raw.order_payments`)

*(Keempat dataset lainnya—`geolocation`, `order_reviews`, `sellers`, dan `product_category_name_translation`—hanya dieksplorasi pada tahap EDA dan dapat menjadi rencana pengembangan pipeline berikutnya.)*

### 2. Setup Environment & Koneksi Neon DB
1. Buat dan aktifkan virtual environment, lalu install seluruh paket dari `requirements.txt`:

```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

pip install -r requirements.txt
```

2. Buat schema `raw` melalui SQL Editor Neon DB:

```sql
CREATE SCHEMA IF NOT EXISTS raw;
```

3. Salin `.env.example` menjadi `.env`, lalu isi `DATABASE_URL` menggunakan endpoint **direct** Neon DB (tanpa `-pooler`).
4. Inisialisasi project DBT dari dalam folder utama `Assigment_Day_25_DE#16/`:

```bash
dbt init olist_dbt
```

Pilih adapter **`postgres`**, lalu masukkan detail koneksi Neon DB (`host` tanpa `https://` atau port, `port: 5432`, `user`, `password`, `dbname`, `schema: analytics`, dan `threads: 4`).

5. **Penjelasan & Pengaturan `profiles.yml`:**
   Secara default, DBT menyimpan konfigurasi koneksi di **luar** folder project:
   - Windows: `C:\Users\<NamaUser>\.dbt\profiles.yml`
   - macOS/Linux: `~/.dbt/profiles.yml`

   **Mengapa dipisah?** Agar kredensial sensitif (`host`, `user`, `password`) tidak ikut terunggah ke GitHub atau folder pengumpulan tugas, serta memudahkan anggota tim/mentor menjalankan project yang sama dengan kredensial masing-masing. File `olist_dbt/dbt_project.yml` otomatis terhubung ke file tersebut lewat baris `profile: 'olist_dbt'`.

   Karena menggunakan **Neon DB**, pastikan kamu menambahkan `sslmode: require` di dalam blok `outputs.dev` pada `profiles.yml`:

```yaml
olist_dbt:
  target: dev
  outputs:
    dev:
      type: postgres
      host: <host-direct-neon>.neon.tech
      user: <user-neon>
      password: <password>
      port: 5432
      dbname: neondb
      schema: analytics
      threads: 4
      sslmode: require
```

6. Uji koneksi DBT dari dalam folder `olist_dbt/`:

```bash
cd olist_dbt
dbt debug
```

Pastikan muncul output `All checks passed!`.

### 3. Muat Data Mentah ke Schema `raw`
Dari folder utama project (`Assigment_Day_25_DE#16/`), jalankan:

```bash
python scripts/load_raw.py
```

Skrip ini membuat tabel dengan kolom awal `TEXT`, mengosongkan tabel lama (`TRUNCATE`), lalu memuat 5 CSV inti dengan metode `COPY` agar cepat dan aman dijalankan ulang (*idempotent*) tanpa duplikasi data.

### 4. Jalankan Model Staging DBT
Pastikan seluruh file `sources.yml` dan 5 model `stg_*.sql` berada di `olist_dbt/models/staging/`, lalu jalankan:

```bash
cd olist_dbt
dbt run --select staging
```

### 5. Jalankan Model Mart DBT
```bash
dbt run --select marts
```

### 6. Jalankan Pengujian Kualitas Data (`dbt test`)
```bash
dbt test
```

### 7. Generate Dokumentasi & Lineage Graph
```bash
dbt docs generate
dbt docs serve
```
Buka ikon **Lineage Graph** di pojok kanan bawah halaman browser untuk melihat relasi `source` → `staging` → `marts` → `tests`. Tekan `Ctrl + C` di terminal untuk menghentikan server lokal.


### 8. Jalankan Pipeline End-to-End (`dbt build`) & Verifikasi Query
Jalankan seluruh model dan test dalam satu perintah:

```bash
dbt build
```

Setelah seluruh model dan test berstatus `PASS`, verifikasi data analitik melalui query SQL pada schema `analytics_marts` (misalnya total penjualan per bulan menggunakan `fct_order_items` + `dim_date`, dan Top 10 kategori produk menggunakan `fct_order_items` + `dim_products`).

## Strategi Testing

- **Generic test (`unique` & `not_null`):** Memastikan keunikan *primary key* pada seluruh tabel Star Schema (`order_item_key`, `customer_id`, `product_id`, `date_day`).
- **Generic test (`relationships`):** Memastikan integritas referensial dari `fct_order_items` ke `dim_customers`, `dim_products`, dan `dim_date`.
- **Generic test (`accepted_values`):** Memastikan nilai `order_status` hanya berasal dari status pesanan yang valid.
- **Singular test (`assert_positive_item_value.sql`):** Memastikan tidak ada anomali harga negatif, ongkir negatif, atau total nilai item `<= 0`.

## Keputusan Pembersihan Data (Layer Staging)

- **Materialization `view`:** Staging hanya melakukan pembersihan ringan (rename, casting, standarisasi), sehingga `view` lebih hemat ruang penyimpanan di Neon DB dan selalu membaca data terbaru dari `raw`.
- **Safe casting dari `TEXT`:** Menggunakan `NULLIF(TRIM(kolom), '')` sebelum casting ke `timestamp`, `integer`, atau `numeric(10, 2)` agar string kosong tidak memicu error di PostgreSQL.
- **Standarisasi teks:** Nilai kota, status pesanan, tipe pembayaran, dan kategori diseragamkan ke huruf kecil (`lower(trim(...))`), sedangkan kode provinsi (`customer_state`) diseragamkan ke huruf besar (`upper(trim(...))`).
- **Perbaikan typo & missing value:** Memperbaiki typo bawaan dataset (`product_name_lenght` → `product_name_length`, `product_description_lenght` → `product_description_length`) serta mengisi `product_category_name` kosong menjadi `'unknown'`.
- **Mempertahankan dua ID pelanggan:** `customer_id` (unik per pesanan) dan `customer_unique_id` (unik per individu) sama-sama dipertahankan agar analisis jumlah pesanan dan pelanggan unik tetap akurat.

## Desain Model Mart & Star Schema

- **Materialization `table`:** Disimpan fisik agar query analitik dan pelaporan lebih cepat.
- **`fct_order_items` (1 baris per `(order_id, order_item_id)`):** Tabel fakta pusat yang menghubungkan `dim_customers`, `dim_products`, dan `dim_date`, dengan metrik `price`, `freight_value`, dan `total_item_value`.
- **`dim_customers` (1 baris per `customer_id`):** Menyimpan atribut geografis pelanggan dan `customer_unique_id` untuk analisis pelanggan unik.
- **`dim_products` (1 baris per `product_id`):** Menyimpan atribut deskriptif serta dimensi/berat produk.
- **`dim_date` (1 baris per `date_day`):** Tabel dimensi tanggal kontinu yang diturunkan dari rentang `purchased_at` untuk mempermudah analisis tren waktu (harian, bulanan, kuartalan, dan *weekend*).
- **Catatan terkait `order_payments`:** Karena data pembayaran berada di level `order_id` (bukan per item), tabel tersebut tidak di-*join* ke `fct_order_items` untuk menghindari *double counting* nilai transaksi.

## Penerapan Best Practices DBT

- **Struktur folder modular:** Memisahkan lapisan transformasi menjadi `models/staging/` (pembersihan ringan dari `raw`) dan `models/marts/` (Star Schema siap analisis), serta `tests/` untuk pengujian kustom.
- **Konvensi penamaan konsisten:** Menggunakan prefix `stg_` untuk staging, `fct_` untuk *fact table*, dan `dim_` untuk *dimension table*.
- **Modularisasi & dependensi dinamis:** Menggunakan `source()` untuk membaca tabel `raw` dan `ref()` untuk seluruh dependensi antar model agar lineage graph akurat dan urutan eksekusi otomatis.
- **Pemilihan materialization yang tepat:** Staging menggunakan `view` (hemat ruang penyimpanan & selalu segar), sedangkan marts menggunakan `table` (performa query analitik lebih cepat).
- **Keamanan kredensial:** Password database tidak disimpan di folder project; `profiles.yml` berada di luar repository (`~/.dbt/`) dengan `sslmode: require` dan file `.env` masuk `.gitignore` (hanya `.env.example` yang disertakan).
- **Idempotency:** `scripts/load_raw.py` memakai `TRUNCATE` + `COPY` sehingga aman dijalankan ulang tanpa menduplikasi data.

## Lisensi Dataset

Dataset Brazilian E-Commerce Public Dataset by Olist berlisensi **CC BY-NC-SA 4.0** dan digunakan untuk keperluan pembelajaran (non-komersial).