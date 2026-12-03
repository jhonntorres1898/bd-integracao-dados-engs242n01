import pandas as pd
import pymysql
from datetime import datetime, date, time, timedelta

# ── Configurações ──────────────────────────────────────────
ARQUIVO = "dados/base_teste.xlsx"  # trocar pelo caminho do dataset
DB = {
    "host": "localhost",       # host do MySQL
    "port": 3306,              # porta padrão do MySQL
    "database": "nome_do_banco",  # nome do banco (schema) criado no MySQL
    "user": "root",            # usuário
    "password": "1234",        # senha
    "charset": "utf8mb4"
}

# ── Funções auxiliares ─────────────────────────────────────
def nulo(v):
    return v is None or pd.isna(v)

def texto(v, padrao=None):
    """Texto limpo; trata vazio/NaN e remove o '.0' de IDs lidos como float."""
    if nulo(v):
        return padrao
    s = str(v).strip()
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return s if s else padrao

def numero(v, padrao=0.0):
    return padrao if nulo(v) else float(v)

def inteiro(v, padrao=None):
    return padrao if nulo(v) else int(v)

def excel_para_data(v):
    """Aceita data já convertida pelo pandas, texto ou número serial do Excel."""
    if nulo(v):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)):
        return (datetime(1899, 12, 30) + timedelta(days=int(v))).date()
    try:
        return pd.to_datetime(str(v), dayfirst=True).date()
    except Exception:
        return None

def horario(v):
    """Devolve 'HH:MM:SS' a partir de time, datetime, fração do dia ou texto."""
    if nulo(v):
        return "00:00:00"
    if isinstance(v, datetime):
        return v.time().strftime("%H:%M:%S")
    if isinstance(v, time):
        return v.strftime("%H:%M:%S")
    if isinstance(v, (int, float)) and 0 <= v < 1:
        seg = round(v * 86400)
        return f"{seg // 3600:02d}:{(seg % 3600) // 60:02d}:{seg % 60:02d}"
    return str(v).strip()

def ler_aba(aba):
    df = pd.read_excel(ARQUIVO, sheet_name=aba)
    df.columns = df.columns.str.strip()
    return df

def importar(conn, cur, df, tabela, sql, montar_params):
    """Insere linha a linha. No MySQL (InnoDB), um comando que falha desfaz
    só ele mesmo, então as linhas anteriores continuam válidas."""
    inseridos = ignorados = erros = 0
    for idx, row in df.iterrows():
        linha_excel = idx + 2  # +1 do cabeçalho, +1 porque o índice começa em 0
        try:
            cur.execute(sql, montar_params(row))
            if cur.rowcount >= 1:
                inseridos += 1
            else:
                ignorados += 1  # chave já existia (ON DUPLICATE KEY sem alteração)
        except Exception as e:
            erros += 1
            print(f"  Erro {tabela} (linha {linha_excel} do Excel): {e}")
    conn.commit()
    print(f"  {tabela}: {inseridos} inseridos, {ignorados} já existentes, {erros} com erro\n")

# ── Conecta no banco ───────────────────────────────────────
print("Conectando no MySQL...")
conn = pymysql.connect(**DB)
cur = conn.cursor()
print("Conectado!\n")

try:
    # 1. FORNECEDOR
    print("Importando fornecedor...")
    importar(conn, cur, ler_aba("fornecedor"), "fornecedor", """
        INSERT INTO fornecedor (idfornecedor, razao_social)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE idfornecedor = idfornecedor
    """, lambda r: (
        texto(r["idfornecedor"]),
        texto(r["razao_social"])
    ))

    # 2. PRODUTOS_FILIAL
    print("Importando produtos_filial...")
    importar(conn, cur, ler_aba("produtos_filial"), "produtos_filial", """
        INSERT INTO produtos_filial
            (filial_id, produto_id, descricao, estoque,
             preco_unitario, preco_compra, preco_venda, idfornecedor)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE filial_id = filial_id
    """, lambda r: (
        inteiro(r["filial_id"]),
        texto(r["idproduto"]),
        texto(r["descricao"]),
        numero(r["estoque"]),
        numero(r["preco_unitario"]),
        numero(r["preco_compra"]),
        numero(r["preco_venda"]),
        texto(r["idfornecedor"])
    ))

    # 3. PEDIDO_COMPRA
    print("Importando pedido_compra...")
    df = ler_aba("pedido_compra")
    df = df.iloc[:, :12]
    df.columns = ["pedido_id", "data_pedido", "item", "produto_id", "descricao_produto",
                  "ordem_compra", "qtde_pedida", "filial_id", "data_entrega",
                  "qtde_entregue", "preco_compra", "fornecedor_id"]

    def params_pedido(r):
        pedida, entregue = r["qtde_pedida"], r["qtde_entregue"]
        pendente = float(pedida) - float(entregue) if not nulo(pedida) and not nulo(entregue) else 0
        return (
            numero(r["pedido_id"], None),
            excel_para_data(r["data_pedido"]),
            numero(r["item"], None),
            texto(r["produto_id"]),
            texto(r["descricao_produto"]),
            numero(r["ordem_compra"]),
            numero(pedida, None),
            inteiro(r["filial_id"]),
            excel_para_data(r["data_entrega"]),
            numero(entregue),
            pendente,
            numero(r["preco_compra"]),
            texto(r["fornecedor_id"])
        )

    importar(conn, cur, df, "pedido_compra", """
        INSERT INTO pedido_compra
            (pedido_id, data_pedido, item, produto_id, descricao_produto,
             ordem_compra, qtde_pedida, filial_id, data_entrega,
             qtde_entregue, qtde_pendente, preco_compra, fornecedor_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE pedido_id = pedido_id
    """, params_pedido)

    # 4. ENTRADAS_MERCADORIA
    print("Importando entradas_mercadoria...")
    importar(conn, cur, ler_aba("entradas_mercadoria"), "entradas_mercadoria", """
        INSERT INTO entradas_mercadoria
            (data_entrada, nro_nfe, item, produto_id, descricao_produto,
             ordem_compra, qtde_recebida, filial_id, custo_unitario)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE nro_nfe = nro_nfe
    """, lambda r: (
        excel_para_data(r["data_entrada"]),
        texto(r["nro_nfe"]),
        numero(r["item"], None),
        texto(r["produto_id"]),
        texto(r["descricao_produto"]),
        numero(r["ordem_compra"]),
        numero(r["qtde_recebida"], None),
        inteiro(r["filial_id"]),
        numero(r["custo_unitario"])
    ))

    # 5. VENDA
    print("Importando venda...")
    importar(conn, cur, ler_aba("venda"), "venda", """
        INSERT INTO venda
            (venda_id, data_emissao, horariomov, produto_id,
             qtde_vendida, valor_unitario, filial_id, item, unidade_medida)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE venda_id = venda_id
    """, lambda r: (
        inteiro(r["venda_id"]),
        excel_para_data(r["data_emissao"]),
        horario(r["horariomov"]),
        texto(r["produto_id"]),
        numero(r["qtde_vendida"], None),
        numero(r["valor_unitario"]),
        inteiro(r["filial_id"], 1),
        inteiro(r["item"], 0),
        texto(r["unidade_medida"])
    ))

    print("=" * 40)
    print("Importação concluída! Confira os erros acima, se houver.")
    print("=" * 40)

except Exception as e:
    conn.rollback()
    print(f"Falha geral: {e}")
    raise
finally:
    cur.close()
    conn.close()
