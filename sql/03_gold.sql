-- =============================================================
-- CAMADA GOLD
-- Tabelas prontas para análise, Excel e dashboard.
-- Cada tabela responde a uma pergunta de negócio.
-- =============================================================

CREATE SCHEMA IF NOT EXISTS gold;

-- P1. Como as vendas evoluíram mês a mês?
CREATE OR REPLACE TABLE gold.vendas_mensais AS
SELECT
    STRFTIME(data_compra, '%Y-%m')                         AS mes,
    COUNT(*)                                               AS pedidos,
    COUNT(DISTINCT cliente_id)                             AS clientes,
    ROUND(SUM(valor_total), 2)                             AS receita,
    ROUND(SUM(valor_total) / COUNT(*), 2)                  AS ticket_medio,
    ROUND(100.0 * (SUM(valor_total) / LAG(SUM(valor_total)) OVER (ORDER BY STRFTIME(data_compra, '%Y-%m')) - 1), 1)
                                                           AS crescimento_pct
FROM silver.pedidos
GROUP BY 1
ORDER BY 1;

-- Base diária, usada na projeção de fechamento do mês
CREATE OR REPLACE TABLE gold.vendas_diarias AS
SELECT
    data_compra                                            AS data,
    STRFTIME(data_compra, '%Y-%m')                         AS mes,
    ISODOW(data_compra)                                    AS dia_semana,   -- 1 = segunda ... 7 = domingo
    ISODOW(data_compra) <= 5                               AS dia_util,     -- feriados não considerados
    COUNT(*)                                               AS pedidos,
    ROUND(SUM(valor_total), 2)                             AS receita
FROM silver.pedidos
GROUP BY data_compra
ORDER BY data_compra;

-- P2. Quais categorias concentram a receita? (curva de Pareto)
CREATE OR REPLACE TABLE gold.categorias AS
WITH base AS (
    SELECT categoria, COUNT(*) AS itens, ROUND(SUM(preco), 2) AS receita
    FROM silver.itens i
    JOIN silver.pedidos p USING (pedido_id)
    GROUP BY categoria
)
SELECT
    ROW_NUMBER() OVER (ORDER BY receita DESC)              AS ranking,
    categoria,
    itens,
    receita,
    ROUND(100.0 * receita / SUM(receita) OVER (), 1)       AS pct_receita,
    ROUND(100.0 * SUM(receita) OVER (ORDER BY receita DESC ROWS UNBOUNDED PRECEDING)
          / SUM(receita) OVER (), 1)                       AS pct_acumulado
FROM base
ORDER BY ranking;

-- P3. Atraso na entrega derruba a nota do cliente?
CREATE OR REPLACE TABLE gold.entrega_nota AS
WITH faixas AS (
    SELECT
        CASE
            WHEN dias_atraso <= -7 THEN '1. Uma semana ou mais adiantado'
            WHEN dias_atraso <=  0 THEN '2. No prazo'
            WHEN dias_atraso <=  3 THEN '3. 1 a 3 dias de atraso'
            WHEN dias_atraso <=  7 THEN '4. 4 a 7 dias de atraso'
            ELSE                        '5. Mais de 7 dias de atraso'
        END AS faixa_entrega,
        nota
    FROM silver.pedidos
    WHERE status = 'delivered' AND dias_atraso IS NOT NULL AND nota IS NOT NULL
)
SELECT
    faixa_entrega,
    COUNT(*)                                               AS pedidos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)     AS pct_pedidos,
    ROUND(AVG(nota), 2)                                    AS nota_media,
    ROUND(100.0 * AVG(CASE WHEN nota <= 2 THEN 1 ELSE 0 END), 1) AS pct_notas_ruins
FROM faixas
GROUP BY faixa_entrega
ORDER BY faixa_entrega;

-- P4. Onde estão os clientes e quanto o frete pesa em cada estado?
CREATE OR REPLACE TABLE gold.estados AS
SELECT
    uf,
    COUNT(*)                                               AS pedidos,
    ROUND(SUM(valor_total), 2)                             AS receita,
    ROUND(SUM(valor_total) / COUNT(*), 2)                  AS ticket_medio,
    ROUND(100.0 * SUM(valor_frete) / SUM(valor_produtos), 1) AS frete_pct_produto,
    ROUND(AVG(dias_entrega), 1)                            AS dias_entrega_medio,
    ROUND(100.0 * AVG(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END), 1) AS pct_atrasados,
    ROUND(AVG(nota), 2)                                    AS nota_media
FROM silver.pedidos
GROUP BY uf
ORDER BY receita DESC;

-- P5. Como os clientes pagam?
CREATE OR REPLACE TABLE gold.pagamentos AS
SELECT
    COALESCE(tipo_pagamento, 'nao_informado')              AS tipo_pagamento,
    COUNT(*)                                               AS pedidos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)     AS pct_pedidos,
    ROUND(SUM(valor_total) / COUNT(*), 2)                  AS ticket_medio,
    ROUND(AVG(parcelas), 1)                                AS parcelas_media
FROM silver.pedidos
GROUP BY 1
ORDER BY pedidos DESC;

-- P6. Dá para prever o fechamento do mês no meio dele?
-- Para cada dia de cada mês, duas projeções do total do mês:
--   por dias corridos: realizado / dias decorridos * dias do mês
--   por dias úteis:    realizado / dias úteis decorridos * dias úteis do mês
CREATE OR REPLACE TABLE gold.projecao AS
WITH dias AS (
    SELECT
        d.*,
        DAY(data)                                                       AS dia,
        DAY(LAST_DAY(data))                                             AS dias_mes,
        SUM(receita) OVER (PARTITION BY mes ORDER BY data)              AS realizado,
        SUM(CASE WHEN dia_util THEN 1 ELSE 0 END) OVER (PARTITION BY mes ORDER BY data) AS uteis_decorridos,
        SUM(receita) OVER (PARTITION BY mes)                            AS real_fechado
    FROM gold.vendas_diarias d
),
uteis AS (
    -- dias úteis do mês inteiro, contando no calendário (não só nos dias com venda)
    SELECT STRFTIME(dt, '%Y-%m') AS mes, COUNT(*) AS uteis_mes
    FROM (SELECT UNNEST(GENERATE_SERIES(DATE '2017-01-01', DATE '2018-08-31', INTERVAL 1 DAY))::DATE AS dt)
    WHERE ISODOW(dt) <= 5
    GROUP BY 1
)
SELECT
    d.mes, d.data, d.dia, d.dias_mes,
    ROUND(d.realizado, 2)                                               AS realizado,
    ROUND(d.realizado / d.dia * d.dias_mes, 2)                          AS proj_dias_corridos,
    ROUND(d.realizado / NULLIF(d.uteis_decorridos, 0) * u.uteis_mes, 2) AS proj_dias_uteis,
    ROUND(d.real_fechado, 2)                                            AS real_fechado,
    ROUND(100.0 * (d.realizado / d.dia * d.dias_mes / d.real_fechado - 1), 1) AS erro_corridos_pct,
    ROUND(100.0 * (d.realizado / NULLIF(d.uteis_decorridos, 0) * u.uteis_mes / d.real_fechado - 1), 1) AS erro_uteis_pct
FROM dias d
JOIN uteis u USING (mes)
ORDER BY d.data;
