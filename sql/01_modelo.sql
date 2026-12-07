-- Modelo dimensional (estrela) a partir da tabela stg_despesas
CREATE OR REPLACE TABLE dim_regional AS
SELECT DISTINCT regional AS id_regional,
       CASE regional WHEN 'SP' THEN 'São Paulo'
                     WHEN 'MG' THEN 'Minas Gerais'
                     WHEN 'CO' THEN 'Centro-Oeste' END AS nome_regional
FROM stg_despesas;

CREATE OR REPLACE TABLE dim_categoria AS
SELECT ROW_NUMBER() OVER (ORDER BY categoria) AS id_categoria,
       categoria,
       ANY_VALUE(natureza) AS natureza
FROM stg_despesas
GROUP BY categoria;

CREATE OR REPLACE TABLE dim_fornecedor AS
SELECT ROW_NUMBER() OVER (ORDER BY fornecedor) AS id_fornecedor, fornecedor
FROM (SELECT DISTINCT fornecedor FROM stg_despesas);

CREATE OR REPLACE TABLE dim_calendario AS
SELECT d::DATE AS data,
       YEAR(d) AS ano, MONTH(d) AS mes,
       strftime(d, '%Y-%m') AS ano_mes,
       QUARTER(d) AS trimestre
FROM range(DATE '2026-01-01', DATE '2027-03-01', INTERVAL 1 DAY) t(d);

CREATE OR REPLACE TABLE fato_despesas AS
SELECT s.numero_nf,
       s.regional AS id_regional,
       c.id_categoria,
       f.id_fornecedor,
       s.data_lancamento::DATE AS data_lancamento,
       s.data_vencimento::DATE AS data_vencimento,
       s.valor,
       s.status_pagamento
FROM stg_despesas s
JOIN dim_categoria c USING (categoria)
JOIN dim_fornecedor f USING (fornecedor);
