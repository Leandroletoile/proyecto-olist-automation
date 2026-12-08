"""
Dashboard Olist (Streamlit). Lee los CSV generados por el ETL en output/.
Uso:  streamlit run dashboard/app.py
"""
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

st.set_page_config(page_title="Dashboard Olist", page_icon="📊", layout="wide")


def fmt(x, dec=0):
    """Formato espanol: 1.234.567,89"""
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------ DATOS
@st.cache_data
def cargar_datos():
    pedidos = pd.read_csv(OUTPUT_DIR / "entregas_retrasos.csv", parse_dates=["fecha_compra"])
    clientes = pd.read_csv(OUTPUT_DIR / "clientes_actividad.csv")
    vendedores = pd.read_csv(OUTPUT_DIR / "vendedores.csv")
    categorias = pd.read_csv(OUTPUT_DIR / "catalogo_productos.csv")
    return pedidos, clientes, vendedores, categorias


try:
    pedidos, clientes, vendedores, categorias = cargar_datos()
except FileNotFoundError:
    st.error("No se encuentran los CSV en output/. Ejecuta primero:  python main.py")
    st.stop()

# ---------------------------------------------------------------- SIDEBAR
st.sidebar.header("Filtros")
anios = sorted(pedidos["anio"].unique())
sel_anios = st.sidebar.multiselect("Año", anios, default=anios)
estados = sorted(pedidos["estado"].unique())
sel_estados = st.sidebar.multiselect(
    "Estado del cliente", estados, help="Vacío = todos los estados"
)

st.sidebar.divider()
if st.sidebar.button("🔄 Volver a ejecutar el ETL"):
    with st.spinner("Ejecutando ETL (aprox. 1 minuto)..."):
        r = subprocess.run(
            [sys.executable, "main.py"], cwd=BASE_DIR, capture_output=True,
            encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
    if r.returncode == 0:
        st.cache_data.clear()
        st.rerun()
    else:
        st.sidebar.error("El ETL falló:\n\n" + (r.stdout + r.stderr)[-1500:])

# Aplicar filtros al dataset de pedidos (grano: un pedido)
f = pedidos[pedidos["anio"].isin(sel_anios)]
if sel_estados:
    f = f[f["estado"].isin(sel_estados)]
if f.empty:
    st.warning("No hay pedidos con esos filtros.")
    st.stop()

# ------------------------------------------------------------------- KPIs
st.title("📊 Dashboard Olist: marketplace brasileño (2016-2018)")

facturacion = f["total_pagado"].sum()
n_pedidos = f["order_id"].nunique()
ticket_medio = facturacion / n_pedidos
pct_retraso = f["con_retraso"].mean() * 100   # solo pedidos entregados (NaN se ignora)
nota_media = f["nota_media"].mean()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Facturación total", f"R$ {fmt(facturacion)}")
k2.metric("Nº de pedidos", fmt(n_pedidos))
k3.metric("Ticket medio", f"R$ {fmt(ticket_medio, 2)}")
k4.metric("% entregas con retraso", f"{fmt(pct_retraso, 1)} %")
k5.metric("Nota media reseñas", f"{fmt(nota_media, 2)} / 5")

st.divider()

# ------------------------------------------------- 1. TIEMPO y 2. GEOGRAFIA
c1, c2 = st.columns(2)

mensual = (
    f.groupby("anio_mes")
    .agg(facturacion=("total_pagado", "sum"), pedidos=("order_id", "count"))
    .reset_index()
)
fig_tiempo = px.line(
    mensual, x="anio_mes", y="facturacion", markers=True,
    title="Facturación mensual", labels={"anio_mes": "Mes", "facturacion": "R$"},
    hover_data=["pedidos"],
)
c1.plotly_chart(fig_tiempo, width="stretch")

por_estado = (
    f.groupby("estado")
    .agg(facturacion=("total_pagado", "sum"), pct_retraso=("con_retraso", "mean"))
    .reset_index()
    .sort_values("facturacion", ascending=False)
)
por_estado["pct_retraso"] = (por_estado["pct_retraso"] * 100).round(1)
fig_geo = px.bar(
    por_estado, x="estado", y="facturacion", color="pct_retraso",
    color_continuous_scale="Reds", title="Facturación por estado (color = % retraso)",
    labels={"estado": "Estado", "facturacion": "R$", "pct_retraso": "% retraso"},
)
c2.plotly_chart(fig_geo, width="stretch")

# ---------------------------------------- 3. CLIENTES y 4. CATEGORIAS
c3, c4 = st.columns(2)

cli = clientes if not sel_estados else clientes[clientes["estado"].isin(sel_estados)]
etiquetas = ["1 pedido", "2 pedidos", "3 o más"]
cli_tipo = (
    pd.cut(cli["n_pedidos"], bins=[0, 1, 2, float("inf")], labels=etiquetas)
    .value_counts()
    .reindex(etiquetas)
    .reset_index()
)
cli_tipo.columns = ["tipo", "clientes"]
fig_cli = px.bar(
    cli_tipo, x="tipo", y="clientes", text="clientes", log_y=True,
    title=f"Clientes según nº de pedidos ({fmt(cli['es_recurrente'].mean() * 100, 1)} % repiten)",
    labels={"tipo": "", "clientes": "Clientes (escala log)"},
)
c3.plotly_chart(fig_cli, width="stretch")
c3.caption("Filtrado por estado. Histórico completo de cada cliente (sin filtro de año).")

top_cat = categorias.nlargest(10, "ventas").sort_values("ventas")
fig_cat = px.bar(
    top_cat, x="ventas", y="categoria", orientation="h", color="nota_media",
    color_continuous_scale="RdYlGn", range_color=[3.5, 4.5],
    title="Top 10 categorías por ventas (color = nota media)",
    labels={"ventas": "R$", "categoria": "", "nota_media": "Nota"},
)
c4.plotly_chart(fig_cat, width="stretch")
c4.caption("Periodo completo 2016-2018.")

# ------------------------------------------------------------ 5. VENDEDORES
st.subheader("🏪 Vendedores")
top_vend = vendedores.nlargest(10, "ventas").copy()
top_vend["vendedor"] = top_vend["seller_id"].str[:8] + " (" + top_vend["ciudad"] + ")"
fig_vend = px.bar(
    top_vend.sort_values("ventas"), x="ventas", y="vendedor", orientation="h",
    color="pct_retraso", color_continuous_scale="Reds",
    title="Top 10 vendedores por ventas (color = % retraso)",
    labels={"ventas": "R$", "vendedor": "", "pct_retraso": "% retraso"},
)
st.plotly_chart(fig_vend, width="stretch")

# -------------------------------------------- EXTRA: tabla ordenable + descarga
with st.expander("📋 Tabla de vendedores (ordenable y descargable)"):
    tabla = vendedores.sort_values("ventas", ascending=False)
    st.dataframe(tabla, width="stretch", hide_index=True)
    st.download_button(
        "⬇️ Descargar CSV", tabla.to_csv(index=False).encode("utf-8"),
        file_name="vendedores_olist.csv", mime="text/csv",
    )