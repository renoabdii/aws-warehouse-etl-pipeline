import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta
import boto3

s3 = boto3.client('s3')
BUCKET_NAME = os.environ.get('BUCKET_NAME')

def classify_stock(stock_qty):
    if stock_qty < 10:
        return "CRITICAL"
    elif stock_qty <= 25:
        return "LOW"
    return "SAFE"

def lambda_handler(event, context):
    wib = timezone(timedelta(hours=7))
    now = datetime.now(wib)
    date_str = now.strftime('%Y-%m-%d')
    timestamp_str = now.strftime('%Y-%m-%d %H:%M:%S')

    # 1. EXTRACT: Ambil data 100 produk gudang dari DummyJSON API
    api_url = "https://dummyjson.com/products?limit=100"
    req = urllib.request.Request(api_url, headers={'User-Agent': 'AWS-Warehouse-ETL/1.0'})
    
    with urllib.request.urlopen(req, timeout=10) as response:
        raw_data = json.loads(response.read().decode('utf-8'))

    # Simpan ke BRONZE LAYER (Data mentah JSON)
    bronze_key = f"bronze-raw/year={now.year}/month={now.month:02d}/warehouse_snapshot_{date_str}_{now.strftime('%H%M')}.json"
    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=bronze_key,
        Body=json.dumps(raw_data, indent=2),
        ContentType='application/json'
    )

    # 2. TRANSFORM: Bersihkan data, hitung nilai aset & klasifikasi status stok
    products = raw_data.get('products', [])
    transformed_lines = []

    for item in products:
        price = float(item.get('price', 0))
        stock = int(item.get('stock', 0))
        total_asset_value = round(price * stock, 2)
        
        record = {
            "snapshot_date": date_str,
            "timestamp_wib": timestamp_str,
            "product_id": item.get('id'),
            "sku": item.get('sku', f"SKU-{item.get('id')}"),
            "product_name": item.get('title', '').strip(),
            "category": item.get('category', 'uncategorized').lower(),
            "brand": item.get('brand', 'Generic'),
            "unit_price_usd": price,
            "stock_quantity": stock,
            "total_asset_value_usd": total_asset_value,
            "stock_status": classify_stock(stock),
            "warehouse_rating": float(item.get('rating', 0))
        }
        transformed_lines.append(json.dumps(record))

    # 3. LOAD: Simpan ke SILVER LAYER terpartisi per tanggal
    silver_key = f"silver-processed/dt={date_str}/inventory_{now.strftime('%H%M')}.json"
    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=silver_key,
        Body="\n".join(transformed_lines),
        ContentType='application/json'
    )

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Warehouse ETL Pipeline berhasil dijalankan",
            "total_items_processed": len(transformed_lines),
            "silver_location": silver_key
        })
    }
