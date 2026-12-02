-- 04_validacao
-- Nome:
-- Resumo do mes
SELECT
    COUNT(*) AS linhas,
    COUNT(DISTINCT venda_id) AS vendas,
    COUNT(DISTINCT produto_id) AS produtos,
    SUM(qtde_vendida) AS qtde_total,
    SUM(qtde_vendida * valor_unitario) AS valor_total
FROM venda
WHERE data_emissao >= '2025-02-01' AND data_emissao < '2025-03-01';

-- Totais por dia
SELECT
    TO_CHAR(data_emissao, 'DD/MM/YYYY') AS dia,
    SUM(qtde_vendida) AS qtde,
    SUM(qtde_vendida * valor_unitario) AS valor
FROM venda
WHERE data_emissao >= '2025-02-01' AND data_emissao < '2025-03-01'
GROUP BY data_emissao
ORDER BY data_emissao;

-- Totais por filial
SELECT
    filial_id,
    SUM(qtde_vendida) AS qtde,
    SUM(qtde_vendida * valor_unitario) AS valor
FROM venda
WHERE data_emissao >= '2025-02-01' AND data_emissao < '2025-03-01'
GROUP BY filial_id
ORDER BY filial_id;

-- Vendas fora do periodo
SELECT COUNT(*) AS fora_do_periodo
FROM venda
WHERE data_emissao < '2025-02-01' OR data_emissao >= '2025-03-01';

-- Registros duplicados
SELECT filial_id, venda_id, data_emissao, produto_id, item, horariomov, COUNT(*)
FROM venda
GROUP BY filial_id, venda_id, data_emissao, produto_id, item, horariomov
HAVING COUNT(*) > 1;

-- Nulos, zerados ou negativos
SELECT
    COUNT(*) FILTER (WHERE qtde_vendida IS NULL) AS qtde_nula,
    COUNT(*) FILTER (WHERE qtde_vendida <= 0) AS qtde_invalida,
    COUNT(*) FILTER (WHERE valor_unitario <= 0) AS valor_invalido
FROM venda
WHERE data_emissao >= '2025-02-01' AND data_emissao < '2025-03-01';

-- Produtos vendidos sem cadastro
SELECT DISTINCT v.produto_id
FROM venda v
LEFT JOIN produtos_filial pf ON pf.produto_id = v.produto_id
WHERE pf.produto_id IS NULL;

-- Pendente diferente de pedida - entregue
SELECT pedido_id, produto_id, qtde_pedida, qtde_entregue, qtde_pendente
FROM pedido_compra
WHERE ABS(qtde_pendente - (qtde_pedida - qtde_entregue)) > 0.0001;

-- Entregue no pedido x recebido nas entradas
SELECT
    pc.ordem_compra,
    pc.produto_id,
    pc.qtde_entregue,
    COALESCE(SUM(em.qtde_recebida), 0) AS qtde_recebida
FROM pedido_compra pc
LEFT JOIN entradas_mercadoria em
       ON em.ordem_compra = pc.ordem_compra
      AND em.produto_id = pc.produto_id
GROUP BY pc.ordem_compra, pc.produto_id, pc.qtde_entregue
HAVING pc.qtde_entregue <> COALESCE(SUM(em.qtde_recebida), 0);

-- Entradas sem pedido
SELECT em.*
FROM entradas_mercadoria em
LEFT JOIN pedido_compra pc
       ON pc.ordem_compra = em.ordem_compra
      AND pc.produto_id = em.produto_id
WHERE pc.ordem_compra IS NULL;

-- Produtos sem fornecedor valido
SELECT pf.filial_id, pf.produto_id, pf.idfornecedor
FROM produtos_filial pf
LEFT JOIN fornecedor f ON f.idfornecedor = pf.idfornecedor
WHERE f.idfornecedor IS NULL;

-- Amostra de 20 vendas para o cliente conferir
SELECT venda_id, TO_CHAR(data_emissao, 'DD/MM/YYYY') AS data,
       produto_id, qtde_vendida, valor_unitario, filial_id
FROM venda
WHERE data_emissao >= '2025-02-01' AND data_emissao < '2025-03-01'
ORDER BY RANDOM()
LIMIT 20;

-- Top 10 produtos do mes
SELECT produto_id,
       SUM(qtde_vendida) AS qtde,
       SUM(qtde_vendida * valor_unitario) AS valor
FROM venda
WHERE data_emissao >= '2025-02-01' AND data_emissao < '2025-03-01'
GROUP BY produto_id
ORDER BY valor DESC
LIMIT 10;
