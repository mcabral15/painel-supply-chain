-- 03_indicadores.sql
-- Indicadores do CD em SQL. Os mesmos números aparecem no painel do Power BI,
-- então este script também serve para conferir se as medidas DAX estão certas.

USE supply_cafe;

-- 1. OTIF por fornecedor (On Time In Full = no prazo e completo)
-- No prazo: recebeu até a data prevista. Completo: recebeu tudo o que pediu.
-- Pedidos ainda em aberto ficam de fora, porque ainda não dá para avaliar.
SELECT f.nome AS fornecedor,
       COUNT(*) AS pedidos,
       ROUND(100 * AVG(pc.data_recebimento <= pc.data_prevista), 1) AS pct_no_prazo,
       ROUND(100 * AVG(pc.qtd_recebida >= pc.qtd_pedida), 1) AS pct_completo,
       ROUND(100 * AVG(pc.data_recebimento <= pc.data_prevista
                       AND pc.qtd_recebida >= pc.qtd_pedida), 1) AS pct_otif,
       f.prazo_combinado,
       ROUND(AVG(DATEDIFF(pc.data_recebimento, pc.data_pedido)), 1) AS lead_time_medio,
       ROUND(AVG(GREATEST(DATEDIFF(pc.data_recebimento, pc.data_prevista), 0)), 1) AS atraso_medio_dias
FROM pedido_compra pc
JOIN produto p    ON p.id_produto = pc.id_produto
JOIN fornecedor f ON f.id_fornecedor = p.id_fornecedor
WHERE pc.data_recebimento IS NOT NULL
GROUP BY f.id_fornecedor, f.nome, f.prazo_combinado
ORDER BY pct_otif;

-- 2. Nível de serviço do CD para as lojas (fill rate)
-- Quanto do que as lojas pediram o CD conseguiu mandar.
SELECT l.nome AS loja,
       SUM(pl.qtd_solicitada) AS solicitado,
       SUM(pl.qtd_atendida) AS atendido,
       ROUND(100 * SUM(pl.qtd_atendida) / SUM(pl.qtd_solicitada), 1) AS pct_atendido
FROM pedido_loja pl
JOIN loja l ON l.id_loja = pl.id_loja
GROUP BY l.id_loja, l.nome
ORDER BY l.id_loja;

-- 3. Nível de serviço por mês (para ver a tendência)
SELECT DATE_FORMAT(data_pedido, '%Y-%m') AS mes,
       ROUND(100 * SUM(qtd_atendida) / SUM(qtd_solicitada), 1) AS pct_atendido,
       SUM(qtd_solicitada - qtd_atendida) AS unidades_nao_atendidas
FROM pedido_loja
GROUP BY mes
ORDER BY mes;

-- 4. O que faltou para as lojas, por fornecedor
-- Liga os dois lados: o fornecedor que atrasa é o que mais deixa a loja sem produto.
SELECT f.nome AS fornecedor,
       SUM(pl.qtd_solicitada - pl.qtd_atendida) AS unidades_nao_atendidas,
       ROUND(100 * SUM(pl.qtd_solicitada - pl.qtd_atendida)
             / SUM(SUM(pl.qtd_solicitada - pl.qtd_atendida)) OVER (), 1) AS pct_do_total,
       ROUND(100 * SUM(pl.qtd_atendida) / SUM(pl.qtd_solicitada), 1) AS pct_atendido
FROM pedido_loja pl
JOIN produto p    ON p.id_produto = pl.id_produto
JOIN fornecedor f ON f.id_fornecedor = p.id_fornecedor
GROUP BY f.id_fornecedor, f.nome
ORDER BY unidades_nao_atendidas DESC;

-- 5. Cobertura atual: quantos dias o saldo de 30/11 aguenta,
-- usando a média diária atendida nas últimas 8 semanas.
WITH demanda AS (
    SELECT id_produto, SUM(qtd_solicitada) / 56 AS media_diaria
    FROM pedido_loja
    WHERE data_pedido > DATE_SUB('2026-11-30', INTERVAL 56 DAY)
    GROUP BY id_produto
)
SELECT p.sku, p.nome, e.saldo_final AS saldo_30_11,
       ROUND(d.media_diaria, 1) AS media_diaria,
       ROUND(e.saldo_final / NULLIF(d.media_diaria, 0), 0) AS cobertura_dias
FROM estoque_diario e
JOIN produto p ON p.id_produto = e.id_produto
JOIN demanda d ON d.id_produto = e.id_produto
WHERE e.data = '2026-11-30'
ORDER BY cobertura_dias;

-- 6. Valor do estoque no fim de cada mês (saldo x custo)
SELECT e.data AS fechamento,
       ROUND(SUM(e.saldo_final * p.custo_unitario), 2) AS valor_estoque
FROM estoque_diario e
JOIN produto p ON p.id_produto = e.id_produto
WHERE e.data = LAST_DAY(e.data)
GROUP BY e.data
ORDER BY e.data;

-- 7. OTIF de cada fornecedor comparado com a meta combinada com ele
-- A diferença está em pontos percentuais. Negativa = ficou abaixo da meta.
SELECT f.nome AS fornecedor,
       ROUND(100 * AVG(pc.data_recebimento <= pc.data_prevista
                       AND pc.qtd_recebida >= pc.qtd_pedida), 1) AS pct_otif,
       ROUND(100 * f.meta_otif, 0) AS meta,
       ROUND(100 * AVG(pc.data_recebimento <= pc.data_prevista
                       AND pc.qtd_recebida >= pc.qtd_pedida) - 100 * f.meta_otif, 1) AS diferenca_pp,
       CASE WHEN AVG(pc.data_recebimento <= pc.data_prevista AND pc.qtd_recebida >= pc.qtd_pedida) >= f.meta_otif
            THEN 'Dentro da meta' ELSE 'Abaixo da meta' END AS situacao
FROM pedido_compra pc
JOIN produto p    ON p.id_produto = pc.id_produto
JOIN fornecedor f ON f.id_fornecedor = p.id_fornecedor
WHERE pc.data_recebimento IS NOT NULL
GROUP BY f.id_fornecedor, f.nome, f.meta_otif
ORDER BY diferenca_pp;

-- 8. Cobertura de cada loja em 30/11
-- Mesma conta da consulta 5, mas com o saldo da loja e a média que aquela loja pediu.
WITH demanda AS (
    SELECT id_loja, SUM(qtd_solicitada) / 56 AS media_diaria
    FROM pedido_loja
    WHERE data_pedido > DATE_SUB('2026-11-30', INTERVAL 56 DAY)
    GROUP BY id_loja
)
SELECT l.nome AS loja,
       SUM(e.saldo_final) AS saldo_30_11,
       ROUND(d.media_diaria, 1) AS media_diaria,
       ROUND(SUM(e.saldo_final) / d.media_diaria, 1) AS cobertura_dias,
       SUM(e.saldo_final = 0) AS produtos_zerados
FROM estoque_loja e
JOIN loja l    ON l.id_loja = e.id_loja
JOIN demanda d ON d.id_loja = e.id_loja
WHERE e.data = '2026-11-30'
GROUP BY l.id_loja, l.nome, d.media_diaria
ORDER BY cobertura_dias;

-- 9. Produtos com menor cobertura em cada loja em 30/11 (os 3 piores de cada uma)
WITH demanda AS (
    SELECT id_loja, id_produto, SUM(qtd_solicitada) / 56 AS media_diaria
    FROM pedido_loja
    WHERE data_pedido > DATE_SUB('2026-11-30', INTERVAL 56 DAY)
    GROUP BY id_loja, id_produto
),
cobertura AS (
    SELECT l.nome AS loja, p.sku, p.nome AS produto, e.saldo_final,
           ROUND(e.saldo_final / d.media_diaria, 1) AS cobertura_dias,
           ROW_NUMBER() OVER (PARTITION BY e.id_loja ORDER BY e.saldo_final / d.media_diaria, p.sku) AS posicao
    FROM estoque_loja e
    JOIN loja l    ON l.id_loja = e.id_loja
    JOIN produto p ON p.id_produto = e.id_produto
    JOIN demanda d ON d.id_loja = e.id_loja AND d.id_produto = e.id_produto
    WHERE e.data = '2026-11-30'
)
SELECT loja, sku, produto, saldo_final, cobertura_dias
FROM cobertura
WHERE posicao <= 3
ORDER BY loja, posicao;
