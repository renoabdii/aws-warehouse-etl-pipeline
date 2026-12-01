# AWS Serverless Warehouse & Inventory ETL Pipeline

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/AWS_Lambda-FF9900?style=for-the-badge&logo=awslambda&logoColor=white" alt="AWS Lambda">
  <img src="https://img.shields.io/badge/Amazon_S3-569A31?style=for-the-badge&logo=amazons3&logoColor=white" alt="Amazon S3">
  <img src="https://img.shields.io/badge/Amazon_Athena-232F3E?style=for-the-badge&logo=amazonaws&logoColor=white" alt="Amazon Athena">
  <img src="https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white" alt="GitHub Actions">
</p>

> **Pipeline ETL gudang berbasis cloud** yang mengambil data inventaris dari API, membersihkan dan memperkaya data, menyimpannya dalam pola *Medallion Architecture*, serta menghasilkan insight stok melalui Amazon Athena.

---

## Gambaran Proyek

Proyek ini merupakan implementasi end-to-end data engineering yang sepenuhnya serverless. Setiap eksekusi akan:

1. Mengambil hingga 100 data produk dari DummyJSON API.
2. Menyimpan respons mentah sebagai audit trail pada lapisan **Bronze**.
3. Membersihkan data, menghitung nilai aset, dan mengklasifikasikan status stok.
4. Menyimpan hasil pada lapisan **Silver** yang dipartisi berdasarkan tanggal.
5. Membuat data dapat dianalisis melalui tabel eksternal Amazon Athena.

## Arsitektur

```mermaid
flowchart LR
    API[DummyJSON Inventory API] -->|Ekstraksi JSON| LAMBDA[AWS Lambda\nPython]
    EB[Amazon EventBridge] -.->|Pemicu terjadwal| LAMBDA
    GH[GitHub Actions] -->|CI/CD penerapan| LAMBDA

    LAMBDA -->|Data mentah untuk audit| S3B[(Amazon S3\nBronze Layer)]
    LAMBDA -->|Data bersih terpartisi tanggal| S3S[(Amazon S3\nSilver Layer)]

    S3S -->|SQL analytics| ATHENA[Amazon Athena]

    style API fill:#F5F5F5,stroke:#999,stroke-width:2px
    style LAMBDA fill:#FF9900,stroke:#CC7A00,color:#000
    style S3B fill:#569A31,stroke:#397027,color:#fff
    style S3S fill:#569A31,stroke:#397027,color:#fff
    style ATHENA fill:#232F3E,stroke:#111827,color:#fff
    style EB fill:#FF4F8B,stroke:#C42B62,color:#fff
    style GH fill:#2088FF,stroke:#0969DA,color:#fff
```

## Fitur Utama

- **Lapisan Bronze** — menyimpan respons API asli untuk kebutuhan audit dan pemulihan data.
- **Lapisan Silver** — menyimpan data JSON Lines yang telah dibersihkan dan diperkaya.
- **Perhitungan nilai aset** — menghitung nilai aset dari harga satuan dikalikan jumlah stok.
- **Deteksi status stok** — mengklasifikasikan produk sebagai `CRITICAL`, `LOW`, atau `SAFE`.
- **Partisi harian** — menyimpan data pada `silver-processed/dt=YYYY-MM-DD/` untuk efisiensi kueri.
- **Penerapan otomatis** — GitHub Actions menerapkan kode Lambda setiap ada perubahan pada branch `main`.
- **Analisis serverless** — Amazon Athena membaca data langsung dari Amazon S3.

## Alur Data

```text
DummyJSON API
      │
      ▼
AWS Lambda / Python
      │
      ├── bronze-raw/year=YYYY/month=MM/warehouse_snapshot.json
      │
      └── silver-processed/dt=YYYY-MM-DD/inventory.json
                         │
                         ▼
                 Amazon Athena
                         │
                         ▼
              Insight Inventaris Gudang
```

## Struktur Repositori

```text
aws-warehouse-etl-pipeline/
├── .github/
│   └── workflows/
│       └── main.yml               # Alur penerapan ke AWS Lambda
├── src/
│   └── lambda_function.py         # Fungsi ekstraksi, transformasi, dan muatan
├── sql/
│   └── athena_queries.sql         # DDL dan kueri analisis Athena
├── docs/
│   └── README.md                  # Panduan bukti hasil proyek
└── README.md
```

## Teknologi yang Digunakan

| Komponen | Teknologi | Fungsi |
|---|---|---|
| Sumber data | DummyJSON Inventory API | Menyediakan data produk dan stok |
| Pemrosesan | AWS Lambda / Python | Ekstraksi, transformasi, dan muatan |
| Penyimpanan mentah | Amazon S3 Bronze | Menyimpan respons API asli |
| Penyimpanan terolah | Amazon S3 Silver | Menyimpan data bersih dan terpartisi |
| Analitik | Amazon Athena | Menjalankan kueri SQL serverless |
| Penjadwalan | Amazon EventBridge | Memicu Lambda secara berkala |
| CI/CD | GitHub Actions | Menerapkan kode Lambda secara otomatis |

## Contoh Transformasi

### Contoh Data Masukan

```json
{
  "id": 1,
  "title": "Essence Mascara Lash Princess",
  "category": "beauty",
  "price": 9.99,
  "stock": 5
}
```

### Contoh Data Keluaran

```json
{
  "snapshot_date": "2026-12-01",
  "sku": "SKU-1",
  "product_name": "Essence Mascara Lash Princess",
  "category": "beauty",
  "unit_price_usd": 9.99,
  "stock_quantity": 5,
  "total_asset_value_usd": 49.95,
  "stock_status": "CRITICAL"
}
```

### Aturan Klasifikasi Stok

| Kondisi Jumlah Stok | Status |
|---|---|
| Kurang dari 10 | `CRITICAL` |
| 10 hingga 25 | `LOW` |
| Lebih dari 25 | `SAFE` |

## Penyiapan Amazon Athena

1. Buka Amazon Athena dan pilih database atau *catalog* yang sesuai.
2. Buka `sql/athena_queries.sql`.
3. Ganti `YOUR_BUCKET_NAME` dengan nama bucket S3 yang digunakan.
4. Jalankan perintah `CREATE EXTERNAL TABLE`.
5. Jalankan `MSCK REPAIR TABLE inventory_silver` untuk memuat partisi.
6. Jalankan kueri ringkasan kategori atau daftar stok kritis.

Contoh kueri ringkasan aset:

```sql
SELECT
    dt,
    category,
    COUNT(*) AS product_count,
    SUM(stock_quantity) AS total_units_in_stock,
    ROUND(SUM(total_asset_value_usd), 2) AS total_asset_value_usd
FROM inventory_silver
GROUP BY dt, category
ORDER BY dt DESC, total_asset_value_usd DESC;
```

## Konfigurasi dan Keamanan

GitHub Actions menggunakan tiga rahasia:

| GitHub Secret | Kegunaan |
|---|---|
| `AWS_ACCESS_KEY_ID` | Identitas IAM untuk GitHub Actions |
| `AWS_SECRET_ACCESS_KEY` | Rahasia autentikasi IAM |
| `AWS_REGION` | Region AWS tempat Lambda berada |

Fungsi Lambda memerlukan variabel lingkungan:

| Variabel Lingkungan | Kegunaan |
|---|---|
| `BUCKET_NAME` | Nama bucket S3 untuk lapisan Bronze dan Silver |

Gunakan identitas IAM khusus dengan hak akses minimum yang diperlukan. Jika access key pernah ditampilkan dalam tangkapan layar atau terekspos, lakukan hal berikut:

- Buat access key baru.
- Perbarui GitHub Secrets.
- Nonaktifkan access key lama.
- Hapus access key lama setelah penerapan diverifikasi.
- Jangan menyimpan kredensial atau tangkapan layar sensitif dalam GitHub.

> **Catatan:** alur GitHub Actions memperbarui kode fungsi Lambda yang sudah ada. Proses ini tidak membuat fungsi Lambda, peran IAM, variabel lingkungan, atau jadwal EventBridge secara otomatis.

## Bukti Implementasi

Tambahkan tangkapan layar tanpa informasi sensitif ke folder `docs/`, lalu tambahkan gambar menggunakan format berikut:

### Hasil Kueri Amazon Athena

```markdown
![Hasil kueri Amazon Athena](docs/athena-query-results.png)
```

### Struktur Partisi Amazon S3

```markdown
![Partisi Silver Amazon S3](docs/s3-silver-partition.png)
```

### Keberhasilan Penerapan GitHub Actions

```markdown
![GitHub Actions berhasil](docs/github-actions-success.png)
```

## Pengembangan Selanjutnya

- Menambahkan pengujian unit untuk fungsi transformasi.
- Menyimpan log eksekusi dan metrik Lambda di Amazon CloudWatch.
- Menambahkan AWS Glue Crawler atau data catalog terkelola.
- Mengirim peringatan stok kritis melalui Amazon SNS.
- Menambahkan dashboard Amazon QuickSight.
- Mengimplementasikan penerapan berbasis AWS CDK atau Terraform.
- Menambahkan validasi skema data dan penanganan kegagalan API.

## Lisensi

Repositori ini dapat digunakan untuk keperluan pembelajaran, pengembangan portofolio, dan demonstrasi arsitektur data.
