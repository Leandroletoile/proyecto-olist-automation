-- Grano: cada fila es UN VENDEDOR (seller_id unico)
-- Las ventas salen de order_items (precio + flete), porque un pago no se puede
-- repartir entre varios vendedores del mismo pedido
WITH items_vendedor AS (
    SELECT seller_id, order_id,
           COUNT(*)           AS n_articulos,
           SUM(price)         AS ventas,
           SUM(freight_value) AS flete
    FROM order_items
    GROUP BY seller_id, order_id          -- grano intermedio: vendedor x pedido
),
resenas AS (
    SELECT order_id, AVG(review_score) AS nota
    FROM order_reviews
    GROUP BY order_id
)
SELECT s.seller_id,
       s.seller_city  AS ciudad,
       s.seller_state AS estado,
       COUNT(iv.order_id)          AS n_pedidos,
       SUM(iv.n_articulos)         AS n_articulos,
       ROUND(SUM(iv.ventas), 2)    AS ventas,
       ROUND(SUM(iv.flete), 2)     AS flete,
       ROUND(AVG(r.nota), 2)       AS nota_media,
       ROUND(100 * AVG(CASE
           WHEN o.order_delivered_customer_date IS NULL THEN NULL
           WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1
           ELSE 0 END), 2)         AS pct_retraso
FROM sellers s
LEFT JOIN items_vendedor iv ON iv.seller_id = s.seller_id
LEFT JOIN resenas r         ON r.order_id = iv.order_id
LEFT JOIN orders o          ON o.order_id = iv.order_id
GROUP BY s.seller_id, s.seller_city, s.seller_state;