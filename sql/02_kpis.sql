-- name: gasto_mensal_regional
-- Gasto por regional e mês, com variação contra o mês anterior (MoM)
WITH base AS (
    SELECT id_regional, strftime(data_lancamento, '%Y-%m') AS ano_mes, SUM(valor) AS total
    FROM fato_despesas GROUP BY ALL
)
SELECT *,
       ROUND(100 * (total / LAG(total) OVER (PARTITION BY id_regional ORDER BY ano_mes) - 1), 1) AS var_mom_pct
FROM base
ORDER BY id_regional, ano_mes;

-- name: mix_categoria
-- Participação de cada categoria no gasto total e split Fixo x Variável
SELECT c.categoria, c.natureza,
       ROUND(SUM(f.valor), 2) AS total,
       ROUND(100 * SUM(f.valor) / SUM(SUM(f.valor)) OVER (), 1) AS participacao_pct
FROM fato_despesas f JOIN dim_categoria c USING (id_categoria)
GROUP BY ALL
ORDER BY total DESC;

-- name: pareto_fornecedores
-- Curva ABC: quais fornecedores concentram 80% do gasto
WITH t AS (
    SELECT d.fornecedor, SUM(f.valor) AS total
    FROM fato_despesas f JOIN dim_fornecedor d USING (id_fornecedor)
    GROUP BY ALL
)
SELECT fornecedor, ROUND(total, 2) AS total,
       ROUND(100 * SUM(total) OVER (ORDER BY total DESC) / SUM(total) OVER (), 1) AS acumulado_pct,
       CASE WHEN SUM(total) OVER (ORDER BY total DESC) / SUM(total) OVER () <= 0.8 THEN 'A'
            WHEN SUM(total) OVER (ORDER BY total DESC) / SUM(total) OVER () <= 0.95 THEN 'B'
            ELSE 'C' END AS classe_abc
FROM t
ORDER BY total DESC;

-- name: contas_vencidas
-- Pendências vencidas na data de corte, por regional
SELECT id_regional,
       COUNT(*) AS qtd_vencidas,
       ROUND(SUM(valor), 2) AS valor_vencido
FROM fato_despesas
WHERE status_pagamento = 'Pendente' AND data_vencimento < DATE '2026-12-31'
GROUP BY ALL
ORDER BY valor_vencido DESC;

-- name: outliers
-- Lançamentos fora do padrão da categoria (regra do IQR) para revisão gerencial
WITH stats AS (
    SELECT id_categoria,
           quantile_cont(valor, 0.25) AS q1,
           quantile_cont(valor, 0.75) AS q3
    FROM fato_despesas GROUP BY ALL
)
SELECT f.numero_nf, f.id_regional, c.categoria, f.data_lancamento, f.valor,
       ROUND(s.q3 + 3 * (s.q3 - s.q1), 2) AS limite_superior
FROM fato_despesas f
JOIN stats s USING (id_categoria)
JOIN dim_categoria c USING (id_categoria)
WHERE f.valor > s.q3 + 3 * (s.q3 - s.q1)
ORDER BY f.valor DESC;
