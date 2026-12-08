-- Grano: cada fila es UN PEDIDO (order_id unico)
-- Las tablas hijas se agregan por order_id ANTES del JOIN para no duplicar filas
WITH pagos AS (
    SELECT order_id,
           SUM(payment_value) AS total_pagado,
           MAX(payment_installments) AS cuotas
    FROM order_payments
    GROUP BY order_id
),
items AS (
    SELECT order_id,
           COUNT(*) AS n_articulos,
           SUM(price) AS importe_productos,
           SUM(freight_value) AS importe_flete
    FROM order_items
    GROUP BY order_id
),
resenas AS (
    SELECT order_id, AVG(review_score) AS nota_media
    FROM order_reviews
    GROUP BY order_id
)
SELECT o.order_id,
       c.customer_unique_id,
       c.customer_city  AS ciudad,
       c.customer_state AS estado,
       o.order_status   AS estado_pedido,
       o.order_purchase_timestamp AS fecha_compra,
       YEAR(o.order_purchase_timestamp)  AS anio,
       MONTH(o.order_purchase_timestamp) AS mes,
       p.total_pagado,
       p.cuotas,
       i.n_articulos,
       i.importe_productos,
       i.importe_flete,
       r.nota_media,
       DATEDIFF(o.order_delivered_customer_date, o.order_purchase_timestamp) AS dias_entrega,
       DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date) AS dias_vs_estimado,
       CASE
           WHEN o.order_delivered_customer_date IS NULL THEN NULL
           WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1
           ELSE 0
       END AS con_retraso
FROM orders o
JOIN customers c   ON c.customer_id = o.customer_id
LEFT JOIN pagos p   ON p.order_id = o.order_id
LEFT JOIN items i   ON i.order_id = o.order_id
LEFT JOIN resenas r ON r.order_id = o.order_id;