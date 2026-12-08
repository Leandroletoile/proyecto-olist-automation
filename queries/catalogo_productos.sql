-- Grano: cada fila es UNA CATEGORIA (nombre en ingles)
-- Productos sin categoria o sin traduccion se conservan (no se pierden ventas)
WITH resenas AS (
    SELECT order_id, AVG(review_score) AS nota
    FROM order_reviews
    GROUP BY order_id
)
SELECT COALESCE(t.product_category_name_english,
                p.product_category_name,
                'sin_categoria')        AS categoria,
       COUNT(DISTINCT oi.product_id)    AS n_productos,
       COUNT(DISTINCT oi.order_id)      AS n_pedidos,
       COUNT(*)                         AS n_articulos,
       ROUND(SUM(oi.price), 2)          AS ventas,
       ROUND(AVG(oi.price), 2)          AS precio_medio,
       ROUND(SUM(oi.freight_value), 2)  AS flete,
       ROUND(AVG(r.nota), 2)            AS nota_media
FROM order_items oi
LEFT JOIN products p             ON p.product_id = oi.product_id
LEFT JOIN categoria_traduccion t ON t.product_category_name = p.product_category_name
LEFT JOIN resenas r              ON r.order_id = oi.order_id
GROUP BY categoria;