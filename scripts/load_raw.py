import csv
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

# Menentukan lokasi folder utama project secara otomatis
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
ENV_PATH = BASE_DIR / ".env"

# Membaca DATABASE_URL dari file .env di folder utama
load_dotenv(ENV_PATH)
DATABASE_URL = os.getenv("DATABASE_URL")

# Daftar pemetaan: nama tabel di schema raw -> nama file CSV
TABLES_TO_LOAD = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
}


def get_csv_headers(csv_path):
    """Membaca baris pertama CSV untuk mendapatkan daftar nama kolom."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        return [col.strip() for col in next(reader)]


def ensure_raw_table(cursor, table_name, headers):
    """Membuat tabel di schema raw dengan tipe TEXT jika belum ada."""
    columns_sql = ",\n    ".join(f'"{col}" TEXT' for col in headers)
    create_sql = f"""
    CREATE TABLE IF NOT EXISTS raw.{table_name} (
        {columns_sql}
    );
    """
    cursor.execute(create_sql)


def load_csv_to_postgres(cursor, table_name, csv_path):
    """Mengosongkan tabel lama, memuat ulang CSV via COPY, lalu mengembalikan jumlah baris."""
    if not csv_path.exists():
        raise FileNotFoundError(f"File CSV tidak ditemukan: {csv_path}")

    headers = get_csv_headers(csv_path)
    ensure_raw_table(cursor, table_name, headers)

    # Kosongkan isi tabel terlebih dahulu agar aman dijalankan ulang tanpa duplikat
    cursor.execute(f"TRUNCATE TABLE raw.{table_name};")

    # Memuat data langsung dari file CSV menggunakan COPY untuk efisiensi
    columns_list = ", ".join(f'"{col}"' for col in headers)
    copy_sql = f"""
    COPY raw.{table_name} ({columns_list})
    FROM STDIN WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');
    """
    with csv_path.open("r", encoding="utf-8-sig") as f:
        cursor.copy_expert(copy_sql, f)

    # Hitung total baris untuk validasi
    cursor.execute(f"SELECT COUNT(*) FROM raw.{table_name};")
    return cursor.fetchone()[0]


def main():
    if not DATABASE_URL:
        raise ValueError(
            "DATABASE_URL belum diatur. Pastikan file .env ada di folder utama project."
        )

    print("Menghubungkan ke Neon DB...")
    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor() as cursor:
            cursor.execute("CREATE SCHEMA IF NOT EXISTS raw;")

            print("Memulai proses loading data mentah ke schema 'raw':\n")
            for table_name, filename in TABLES_TO_LOAD.items():
                csv_path = RAW_DIR / filename
                print(f"- Memuat {filename} -> raw.{table_name} ...", end=" ", flush=True)
                row_count = load_csv_to_postgres(cursor, table_name, csv_path)
                print(f"Selesai ({row_count:,} baris)")

        # Commit semua perubahan hanya jika seluruh tabel berhasil dimuat
        conn.commit()

    print("\nSemua tabel wajib berhasil dimuat ke schema 'raw'.")


if __name__ == "__main__":
    main()