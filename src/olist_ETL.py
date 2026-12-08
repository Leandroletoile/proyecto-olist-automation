"""
ETL Olist: Extrae de MySQL (queries/*.sql), Valida el grano,
Transforma y exporta los CSV a output/.
"""
from decimal import Decimal

import pandas as pd
from sqlalchemy import create_engine, text

from src import config

CONNECT_ARGS = {"use_pure": True}

# nombre del dataset -> (archivo SQL, clave que define el grano)
DATASETS = {
    "entregas_retrasos": ("entregas_retrasos.sql", "order_id"),
    "clientes_actividad": ("clientes_actividad.sql", "customer_unique_id"),
    "vendedores": ("vendedores.sql", "seller_id"),
    "catalogo_productos": ("catalogo_productos.sql", "categoria"),
}


class ErrorValidacion(Exception):
    """Se lanza cuando un dataset no respeta su grano o sus totales no cuadran."""


# ---------------------------------------------------------------- EXTRACCION
def conectar():
    engine = create_engine(config.get_db_url(), connect_args=CONNECT_ARGS)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))  # falla aqui si la conexion no es valida
    return engine


def _decimales_a_float(df):
    """MySQL devuelve AVG/SUM de enteros como Decimal: los pasamos a float."""
    for c in df.columns:
        if df[c].dtype == object and df[c].map(lambda v: isinstance(v, Decimal)).any():
            df[c] = df[c].astype(float)
    return df


def extraer(engine, archivo_sql):
    sql = (config.QUERIES_DIR / archivo_sql).read_text(encoding="utf-8")
    df = pd.read_sql(text(sql), engine)
    return _decimales_a_float(df)


def totales_referencia(engine):
    """Totales calculados directamente sobre las tablas originales."""
    consultas = {
        "pedidos": "SELECT COUNT(*) FROM orders",
        "clientes": "SELECT COUNT(DISTINCT customer_unique_id) FROM customers",
        "vendedores": "SELECT COUNT(*) FROM sellers",
        "facturacion_pagos": "SELECT SUM(payment_value) FROM order_payments",
        "ventas_items": "SELECT SUM(price) FROM order_items",
    }
    with engine.connect() as conn:
        return {k: float(conn.execute(text(q)).scalar()) for k, q in consultas.items()}


# ---------------------------------------------------------------- VALIDACION
def _cuadra(valor, referencia, nombre):
    tolerancia = max(1.0, abs(referencia) * 1e-5)  # margen por redondeos
    if abs(valor - referencia) > tolerancia:
        raise ErrorValidacion(
            f"{nombre}: {valor:,.2f} no cuadra con la referencia {referencia:,.2f}"
        )


def validar(nombre, df, clave, ref):
    # 1. La clave del grano no puede tener nulos ni duplicados
    if df[clave].isna().any():
        raise ErrorValidacion(f"{nombre}: hay valores nulos en la clave '{clave}'")
    duplicados = df[clave].duplicated().sum()
    if duplicados:
        raise ErrorValidacion(
            f"{nombre}: {duplicados} duplicados en '{clave}' -> el grano esta roto"
        )

    # 2. Numero de filas y totales iguales a los de las tablas originales
    if nombre == "entregas_retrasos":
        if len(df) != ref["pedidos"]:
            raise ErrorValidacion(f"{nombre}: {len(df)} filas, se esperaban {ref['pedidos']:.0f}")
        _cuadra(df["total_pagado"].sum(), ref["facturacion_pagos"], f"{nombre} facturacion")
    elif nombre == "clientes_actividad":
        if len(df) != ref["clientes"]:
            raise ErrorValidacion(f"{nombre}: {len(df)} filas, se esperaban {ref['clientes']:.0f}")
        _cuadra(df["gasto_total"].sum(), ref["facturacion_pagos"], f"{nombre} gasto")
    elif nombre == "vendedores":
        if len(df) != ref["vendedores"]:
            raise ErrorValidacion(f"{nombre}: {len(df)} filas, se esperaban {ref['vendedores']:.0f}")
        _cuadra(df["ventas"].sum(), ref["ventas_items"], f"{nombre} ventas")
    elif nombre == "catalogo_productos":
        _cuadra(df["ventas"].sum(), ref["ventas_items"], f"{nombre} ventas")


# ------------------------------------------------------------ TRANSFORMACION
def transformar(nombre, df):
    if nombre == "entregas_retrasos":
        df["fecha_compra"] = pd.to_datetime(df["fecha_compra"])
        df["anio_mes"] = df["fecha_compra"].dt.strftime("%Y-%m")
    elif nombre == "clientes_actividad":
        df["ticket_medio"] = (df["gasto_total"] / df["n_pedidos"]).round(2)
    numericas = df.select_dtypes("number").columns
    df[numericas] = df[numericas].round(2)
    return df

# ------------------------------------------------------------------ EXPORTAR
def exportar(nombre, df):
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    ruta = config.OUTPUT_DIR / f"{nombre}.csv"
    df.to_csv(ruta, index=False, encoding="utf-8")
    return ruta


# ---------------------------------------------------------------- ORQUESTAR
def ejecutar_etl():
    print("Conectando a MySQL...")
    engine = conectar()
    ref = totales_referencia(engine)
    print(f"  Referencia: {ref['pedidos']:,.0f} pedidos | "
          f"facturacion {ref['facturacion_pagos']:,.2f} BRL")

    for nombre, (archivo_sql, clave) in DATASETS.items():
        df = extraer(engine, archivo_sql)
        validar(nombre, df, clave, ref)
        df = transformar(nombre, df)
        ruta = exportar(nombre, df)
        print(f"  ✔ {nombre:<20} {len(df):>8,} filas | grano '{clave}' OK -> {ruta.name}")

    engine.dispose()