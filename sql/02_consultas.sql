-- 02_consultas
-- Nome:
SELECT
    v.produto_id,
    SUM(v.qtde_vendida) AS qtde_total,
    SUM(v.qtde_vendida * v.valor_unitario) AS valor_total
FROM venda v
WHERE v.data_emissao >= '2025-02-01'
  AND v.data_emissao < '2025-03-01'
GROUP BY v.produto_id
ORDER BY valor_total DESC;

-- Produtos requisitados e nao recebidos
-- (a entrada se liga ao pedido pela ordem_compra)
SELECT
    pc.pedido_id,
    pc.ordem_compra,
    pc.item,
    pc.produto_id,
    pc.descricao_produto,
    pc.qtde_pedida
FROM pedido_compra pc
WHERE NOT EXISTS (
    SELECT 1
    FROM entradas_mercadoria em
    WHERE em.ordem_compra = pc.ordem_compra
      AND em.produto_id = pc.produto_id
)
ORDER BY pc.data_pedido;
