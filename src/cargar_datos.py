"""
Carga los CSV de Kaggle (carpeta kaggle/) en MySQL.
Se ejecuta una sola vez:  python -m src.cargar_datos
"""
import sys

import pandas as pd
from sqlalchemy import create_engine, text

from src import config

# use_pure: usa el conector MySQL en Python puro (evita bloqueos de Windows)
CONNECT_ARGS = {"use_pure": True}

TABLAS = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "olist_geolocation_dataset.csv": "geolocation",
    "product_category_name_translation.csv": "categoria_traduccion",
}


def crear_base_de_datos():
    """Crea la base de datos si no existe (conectando al servidor sin base)."""
    url_servidor = config.get_db_url().rsplit("/", 1)[0]
    engine = create_engine(url_servidor, connect_args=CONNECT_ARGS)
    with engine.begin() as conn:
        conn.execute(text(
            f"CREATE DATABASE IF NOT EXISTS {config.DB_NAME} CHARACTER SET utf8mb4"
        ))
    engine.dispose()


def main():
    faltan = [a for a in TABLAS if not (config.KAGGLE_DIR / a).exists()]
    if faltan:
        print("❌ Faltan estos CSV en la carpeta kaggle/:")
        for a in faltan:
            print("   -", a)
        sys.exit(1)

    try:
        crear_base_de_datos()
        engine = create_engine(config.get_db_url(), connect_args=CONNECT_ARGS)
    except Exception as e:
        print(f"❌ No se pudo conectar a MySQL. Revisa el .env\n   {e}")
        sys.exit(1)

    print(f"Cargando datos en la base '{config.DB_NAME}'...")
    for archivo, tabla in TABLAS.items():
        df = pd.read_csv(config.KAGGLE_DIR / archivo)
        for c in df.columns:
            if c.endswith(("_date", "_timestamp", "_at")):
                df[c] = pd.to_datetime(df[c])  # las fechas llegan como texto
        df.to_sql(tabla, engine, if_exists="replace", index=False, chunksize=10000)
        print(f"  ✔ {tabla:<22} {len(df):>10,} filas")

    with engine.connect() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar()
    if n == 99441:
        print(f"✅ Carga correcta: orders tiene {n:,} filas")
    else:
        print(f"⚠️ orders tiene {n:,} filas (se esperaban 99.441)")


if __name__ == "__main__":
    main()