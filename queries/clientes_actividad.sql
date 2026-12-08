-- Grano: cada fila es UN CLIENTE REAL (customer_unique_id unico)
-- customer_id cambia en cada pedido; la persona real es customer_unique_id
WITH pagos AS (
    SELECT order_id, SUM(payment_value) AS total_pagado
    FROM order_payments
    GROUP BY order_id
),
pedidos_cliente AS (
    SELECT c.customer_unique_id,
           c.customer_city,
           c.customer_state,
           o.order_id,
           o.order_purchase_timestamp,
           p.total_pagado,
           ROW_NUMBER() OVER (PARTITION BY c.customer_unique_id
                              ORDER BY o.order_purchase_timestamp DESC) AS rn
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    LEFT JOIN pagos p ON p.order_id = o.order_id
)
SELECT customer_unique_id,
       MAX(CASE WHEN rn = 1 THEN customer_city END)  AS ciudad,   -- la de su ultimo pedido
       MAX(CASE WHEN rn = 1 THEN customer_state END) AS estado,
       COUNT(*)                         AS n_pedidos,
       COALESCE(SUM(total_pagado), 0)   AS gasto_total,
       MIN(order_purchase_timestamp)    AS primera_compra,
       MAX(order_purchase_timestamp)    AS ultima_compra,
       CASE WHEN COUNT(*) > 1 THEN 1 ELSE 0 END AS es_recurrente
FROM pedidos_cliente
GROUP BY customer_unique_id;