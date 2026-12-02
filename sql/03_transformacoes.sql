-- 03_transformacoes
-- Nome:
SELECT
    pedido_id,
    CONCAT_WS(' - ', produto_id, NULLIF(TRIM(descricao_produto), '')) AS produto
FROM pedido_compra;

-- 2) Datas no formato DD/MM/YYYY
SELECT
    pedido_id,
    TO_CHAR(data_pedido, 'DD/MM/YYYY') AS data_pedido,
    TO_CHAR(data_entrega, 'DD/MM/YYYY') AS data_entrega
FROM pedido_compra;

-- 3) Produtos requisitados mais de 10 vezes no periodo
WITH req AS (
    SELECT
        pc.*,
        COUNT(*) OVER (PARTITION BY pc.produto_id) AS vezes
    FROM pedido_compra pc
    WHERE pc.data_pedido BETWEEN '2025-01-01' AND '2025-12-31'
)
SELECT
    CONCAT_WS(' - ', produto_id, NULLIF(TRIM(descricao_produto), '')) AS "Produto",
    qtde_pedida AS "Qtde Requisitada",
    TO_CHAR(data_pedido, 'DD/MM/YYYY') AS "Data Solicitação"
FROM req
WHERE vezes > 10
ORDER BY produto_id, data_pedido;

-- 4) Trigger para gerar idfornecedor
CREATE SEQUENCE IF NOT EXISTS seq_idfornecedor;

SELECT setval(
    'seq_idfornecedor',
    GREATEST(
        COALESCE((SELECT MAX(idfornecedor) FROM fornecedor), 0),
        COALESCE((SELECT MAX(idfornecedor) FROM produtos_filial), 0)
    ) + 1,
    false
);

CREATE OR REPLACE FUNCTION fn_gera_idfornecedor()
RETURNS trigger AS $$
BEGIN
    IF NEW.idfornecedor IS NULL THEN
        NEW.idfornecedor := nextval('seq_idfornecedor');
    END IF;

    INSERT INTO fornecedor (idfornecedor, razao_social)
    VALUES (NEW.idfornecedor, 'Fornecedor ' || NEW.idfornecedor)
    ON CONFLICT (idfornecedor) DO NOTHING;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_gera_idfornecedor ON produtos_filial;

CREATE TRIGGER trg_gera_idfornecedor
BEFORE INSERT ON produtos_filial
FOR EACH ROW
EXECUTE FUNCTION fn_gera_idfornecedor();

ALTER TABLE produtos_filial
    ADD CONSTRAINT fk_produtos_fornecedor
    FOREIGN KEY (idfornecedor) REFERENCES fornecedor (idfornecedor);
