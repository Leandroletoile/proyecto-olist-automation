# 📊 Olist: Automatización MySQL → Python → Dashboard

Pipeline automatizado que extrae datos del marketplace brasileño **Olist** desde MySQL, valida su grano, genera 4 datasets en CSV y los visualiza en un dashboard interactivo de **Streamlit**.

**Un comando genera los datos y otro abre el dashboard.** No hay pasos manuales: si cambian los datos, se vuelve a ejecutar y todo se actualiza.

```
MySQL  →  ETL en Python (extraer · validar · transformar)  →  output/*.csv  →  Dashboard Streamlit
```

> El enunciado original del proyecto está en [BRIEFING.md](BRIEFING.md).

## 👥 Equipo

- Nombre Apellido: carga de datos y ETL
- Nombre Apellido: consultas SQL
- Nombre Apellido: dashboard
- Nombre Apellido: documentación

---

## 🧭 Grano y KPIs

### Grano de cada dataset

| Dataset (CSV) | Cada fila es… | Clave del grano | Filas |
|---|---|---|---|
| `entregas_retrasos.csv` | un **pedido** | `order_id` | 99.441 |
| `clientes_actividad.csv` | un **cliente real** | `customer_unique_id` | 96.096 |
| `vendedores.csv` | un **vendedor** | `seller_id` | 3.095 |
| `catalogo_productos.csv` | una **categoría** de producto | `categoria` | 74 |

**Por qué `customer_unique_id` y no `customer_id`:** en Olist se genera un `customer_id` nuevo por cada pedido, así que la persona real es `customer_unique_id`. Usar `customer_id` haría que ningún cliente pareciera recurrente.

### La trampa del grano y cómo la evitamos

Un pedido puede tener varios artículos, varios pagos y varias reseñas. Si se hace `JOIN` de `orders` con `order_items`, `order_payments` y `order_reviews` sin agregar antes, cada pedido se repite y la facturación se infla (alrededor de un 26 %).

**Solución:** en cada consulta, las tablas hijas se agregan por `order_id` en un `WITH` (CTE) **antes** de unirlas, de modo que el `JOIN` siempre es 1 a 1.

```sql
WITH pagos AS (
    SELECT order_id, SUM(payment_value) AS total_pagado
    FROM order_payments GROUP BY order_id        -- 1 fila por pedido
)
SELECT ... FROM orders o LEFT JOIN pagos p ON p.order_id = o.order_id
```

### KPIs del dashboard

| KPI | Cálculo | Dataset |
|---|---|---|
| Facturación total | `SUM(total_pagado)` (pagos reales) | entregas_retrasos |
| Nº de pedidos | pedidos únicos | entregas_retrasos |
| Ticket medio | facturación / nº de pedidos | entregas_retrasos |
| % entregas con retraso | entregados después de la fecha estimada / entregados | entregas_retrasos |
| Nota media de reseñas | media de `review_score` | entregas_retrasos |

Facturación total del periodo: **R$ 16.008.872,12**.

---

## ⚙️ Proceso de automatización

`python main.py` ejecuta `src/olist_ETL.py`, que para cada dataset:

1. **Extrae**: lanza su consulta de `queries/*.sql` contra MySQL.
2. **Valida el grano** automáticamente en cada ejecución:
   - la clave del grano no tiene **nulos ni duplicados**;
   - el **número de filas** coincide con el de la tabla original (pedidos, clientes únicos, vendedores);
   - los **totales cuadran** con las tablas originales: la facturación con `SUM(payment_value)` de `order_payments`, y las ventas con `SUM(price)` de `order_items`.
3. **Transforma**: añade columnas derivadas (`anio_mes`, `ticket_medio`) y redondea.
4. **Exporta**: guarda el CSV en `output/`.

Si cualquier validación falla, el ETL **se detiene con un mensaje claro y no genera datos incorrectos**. Así, un error de grano no se repite en silencio en cada ejecución.

```
✔ entregas_retrasos      99,441 filas | grano 'order_id' OK
✔ clientes_actividad     96,096 filas | grano 'customer_unique_id' OK
✔ vendedores              3,095 filas | grano 'seller_id' OK
✔ catalogo_productos         74 filas | grano 'categoria' OK
✅ ETL completado
```

---

## 🧰 Tecnologías

Python 3.13 · MySQL 8 · pandas · SQLAlchemy 2.0 · mysql-connector-python · python-dotenv · Streamlit · Plotly · Git/GitHub

## 🏗️ Estructura

```
├── main.py                    ⭐ Ejecuta el ETL (genera los CSV)
├── src/
│   ├── __init__.py
│   ├── config.py              Configuración desde .env
│   ├── cargar_datos.py        Carga inicial de los CSV de Kaggle en MySQL
│   └── olist_ETL.py           Extracción, validación, transformación y exportación
├── queries/                   Una consulta SQL por dataset
│   ├── entregas_retrasos.sql
│   ├── clientes_actividad.sql
│   ├── vendedores.sql
│   └── catalogo_productos.sql
├── output/                    CSV generados (no se suben a Git)
├── dashboard/
│   ├── app.py                 Dashboard Streamlit
│   └── README.md              Guía del dashboard
├── requirements.txt
├── .env.example               Plantilla de credenciales
└── BRIEFING.md                Enunciado del proyecto
```

---

## 🚀 Instalación y uso

### 1. Clonar e instalar

```powershell
git clone https://github.com/Leandroletoile/proyecto-olist-automation.git
cd proyecto-olist-automation
python -m venv venv
.\venv\Scripts\Activate.ps1        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurar la conexión

```powershell
Copy-Item .env.example .env        # Mac/Linux: cp .env.example .env
```

Edita `.env` con tu usuario y contraseña de MySQL. **El `.env` nunca se sube a Git.**

### 3. Cargar los datos en MySQL (una sola vez)

1. Descarga el dataset [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) desde Kaggle.
2. Descomprime los 9 CSV en la carpeta `kaggle/`.
3. Ejecuta:

```powershell
python -m src.cargar_datos
```

Crea la base `olist` si no existe y carga las 9 tablas. Debe terminar con `orders tiene 99,441 filas`.

### 4. Ejecutar el ETL y el dashboard

```powershell
python main.py                                 # genera los CSV en output/
python -m streamlit run dashboard/app.py       # abre el dashboard en http://localhost:8501
```

### ⚠️ Nota para Windows 11 (Smart App Control)

Si Windows muestra *"Una directiva de Control de aplicaciones bloqueó este archivo"*:
- El proyecto ya usa **SQLAlchemy 2.0 en modo Python puro** (`src/__init__.py`) y el