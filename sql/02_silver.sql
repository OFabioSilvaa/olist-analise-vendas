-- =============================================================
-- CAMADA SILVER
-- Dados limpos, com tipos certos e uma linha por entidade.
-- Regras de negócio aplicadas aqui:
--   1. Período analisado: jan/2017 a ago/2018 (os meses das pontas
--      têm poucos pedidos e distorcem as médias).
--   2. Pedidos cancelados ou indisponíveis ficam fora da receita.
--   3. Avaliação: quando um pedido tem mais de uma, vale a mais recente.
--   4. Pagamento: um pedido pode ter vários; somamos o valor e o
--      "tipo principal" é o de maior valor.
-- =============================================================

CREATE SCHEMA IF NOT EXISTS silver;

-- Itens: um produto vendido por linha, com a categoria em português legível
CREATE OR REPLACE TABLE silver.itens AS
SELECT
    i.order_id                                   AS pedido_id,
    i.order_item_id                              AS item_seq,
    i.product_id                                 AS produto_id,
    i.seller_id                                  AS vendedor_id,
    ROUND(i.price, 2)                            AS preco,
    ROUND(i.freight_value, 2)                    AS frete,
    COALESCE(
        UPPER(LEFT(REPLACE(p.product_category_name, '_', ' '), 1))
        || SUBSTR(REPLACE(p.product_category_name, '_', ' '), 2),
        'Sem categoria')                         AS categoria
FROM bronze.order_items i
LEFT JOIN bronze.products p ON p.product_id = i.product_id;

-- Pagamentos consolidados por pedido
CREATE OR REPLACE TABLE silver.pagamentos AS
WITH ranqueado AS (
    SELECT
        order_id,
        payment_type,
        payment_installments,
        payment_value,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY payment_value DESC) AS rn
    FROM bronze.order_payments
)
SELECT
    order_id                                     AS pedido_id,
    ROUND(SUM(payment_value), 2)                 AS valor_pago,
    MAX(CASE WHEN rn = 1 THEN payment_type END)  AS tipo_pagamento,
    MAX(CASE WHEN rn = 1 THEN payment_installments END) AS parcelas
FROM ranqueado
GROUP BY order_id;

-- Avaliação mais recente por pedido
CREATE OR REPLACE TABLE silver.avaliacoes AS
SELECT
    order_id      AS pedido_id,
    review_score  AS nota
FROM bronze.order_reviews
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_answer_timestamp DESC) = 1;

-- Pedidos: uma linha por pedido, já com valores, cliente, entrega e nota
CREATE OR REPLACE TABLE silver.pedidos AS
WITH itens_pedido AS (
    SELECT
        pedido_id,
        COUNT(*)              AS qtd_itens,
        ROUND(SUM(preco), 2)  AS valor_produtos,
        ROUND(SUM(frete), 2)  AS valor_frete
    FROM silver.itens
    GROUP BY pedido_id
)
SELECT
    o.order_id                                          AS pedido_id,
    c.customer_unique_id                                AS cliente_id,
    c.customer_state                                    AS uf,
    o.order_status                                      AS status,
    CAST(o.order_purchase_timestamp AS DATE)            AS data_compra,
    CAST(o.order_delivered_customer_date AS DATE)       AS data_entrega,
    CAST(o.order_estimated_delivery_date AS DATE)       AS data_prevista,
    ip.qtd_itens,
    ip.valor_produtos,
    ip.valor_frete,
    ROUND(ip.valor_produtos + ip.valor_frete, 2)        AS valor_total,
    pg.tipo_pagamento,
    pg.parcelas,
    av.nota,
    -- dias entre a compra e a entrega
    DATE_DIFF('day', CAST(o.order_purchase_timestamp AS DATE),
                     CAST(o.order_delivered_customer_date AS DATE)) AS dias_entrega,
    -- positivo = chegou depois do prometido
    DATE_DIFF('day', CAST(o.order_estimated_delivery_date AS DATE),
                     CAST(o.order_delivered_customer_date AS DATE)) AS dias_atraso
FROM bronze.orders o
JOIN bronze.customers c     ON c.customer_id = o.customer_id
JOIN itens_pedido ip        ON ip.pedido_id  = o.order_id
LEFT JOIN silver.pagamentos pg ON pg.pedido_id = o.order_id
LEFT JOIN silver.avaliacoes av ON av.pedido_id = o.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
  AND o.order_purchase_timestamp >= DATE '2017-01-01'
  AND o.order_purchase_timestamp <  DATE '2018-09-01';
