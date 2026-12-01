-- Tabel eksternal Amazon Athena untuk data inventaris lapisan Silver.
-- Ganti YOUR_BUCKET_NAME dengan nama bucket S3 yang berisi silver-processed/.

CREATE EXTERNAL TABLE IF NOT EXISTS inventory_silver (
    snapshot_date           string,
    timestamp_wib           string,
    product_id              int,
    sku                     string,
    product_name            string,
    category                string,
    brand                   string,
    unit_price_usd          double,
    stock_quantity          int,
    total_asset_value_usd   double,
    stock_status            string,
    warehouse_rating        double
)
PARTITIONED BY (dt string)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
    'ignore.malformed.json' = 'true'
)
LOCATION 's3://YOUR_BUCKET_NAME/silver-processed/'
TBLPROPERTIES ('has_encrypted_data'='false');

-- Memuat partisi dt=YYYY-MM-DD yang sudah tersedia.
MSCK REPAIR TABLE inventory_silver;

-- Analisis 1: Ringkasan nilai aset, jumlah produk, dan unit stok berdasarkan kategori.
SELECT
    dt,
    category,
    COUNT(*) AS product_count,
    SUM(stock_quantity) AS total_units_in_stock,
    ROUND(SUM(total_asset_value_usd), 2) AS total_asset_value_usd
FROM inventory_silver
GROUP BY dt, category
ORDER BY dt DESC, total_asset_value_usd DESC;

-- Analisis 2: Produk dengan status stok CRITICAL untuk tindak lanjut.
SELECT
    dt,
    sku,
    product_name,
    category,
    stock_quantity,
    unit_price_usd,
    total_asset_value_usd,
    stock_status
FROM inventory_silver
WHERE stock_status = 'CRITICAL'
ORDER BY dt DESC, stock_quantity ASC, total_asset_value_usd DESC;
