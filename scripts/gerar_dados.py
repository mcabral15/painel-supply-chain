"""Gera os dados fictícios do CD da Café Lumen (jan. a nov. de 2026).

Simula dia a dia:
- toda segunda o CD atende os pedidos das 4 lojas com o que tem em estoque;
- depois confere cada produto e, se o saldo mais o que já está a caminho ficou
  abaixo do ponto de pedido, faz um pedido de compra ao fornecedor;
- cada fornecedor tem um jeito de entregar (um atrasa bastante, outro entrega incompleto).

Saída:
- sql/02_dados.sql  (INSERTs para o MySQL)
- dados/*.csv       (as mesmas tabelas, para importar no Power BI)

O estoque das lojas é simulado depois, com outra semente, para não mudar os dados do CD.

Rodar na pasta do projeto:  python scripts/gerar_dados.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(2026)  # semente fixa: sempre gera os mesmos dados
RAIZ = Path(__file__).resolve().parent.parent
INICIO, FIM = date(2026, 1, 1), date(2026, 11, 30)

# id, nome, cidade, prazo combinado (dias), meta de OTIF combinada
# A meta é menor para quem tem prazo longo (louças) ou entrega produto perecível (doces).
FORNECEDORES = [
    (1, "Torrefação Serra Alta", "Poços de Caldas", 7, 0.75),
    (2, "Café Vale Verde", "Franca", 10, 0.70),
    (3, "Embalagens Nova Era", "Guarulhos", 5, 0.70),
    (4, "Louças Bela Mesa", "Porto Ferreira", 15, 0.60),
    (5, "Doces da Vila", "São Paulo", 4, 0.65),
]

# id, sku, nome, categoria, fornecedor, custo, demanda semanal média por loja
PRODUTOS = [
    (1, "CAP-001", "Cápsula Origem Brasil", "Cápsula", 1, 18.50, 30),
    (2, "CAP-002", "Cápsula Origem Colômbia", "Cápsula", 1, 19.90, 22),
    (3, "CAP-003", "Cápsula Intenso 10", "Cápsula", 2, 17.80, 26),
    (4, "CAP-004", "Cápsula Intenso 12", "Cápsula", 2, 18.20, 14),
    (5, "CAP-005", "Cápsula Descafeinado", "Cápsula", 2, 19.40, 8),
    (6, "CAP-006", "Cápsula Baunilha", "Cápsula", 1, 20.10, 10),
    (7, "GRA-001", "Café em Grãos Tradicional 1kg", "Café em grãos", 1, 54.00, 9),
    (8, "GRA-002", "Café em Grãos Especial 500g", "Café em grãos", 2, 42.00, 7),
    (9, "GRA-003", "Café Moído Suave 500g", "Café em grãos", 2, 24.00, 12),
    (10, "EMB-001", "Copo Descartável 200ml (pct 50)", "Embalagem", 3, 9.80, 25),
    (11, "EMB-002", "Tampa para Copo 200ml (pct 50)", "Embalagem", 3, 7.40, 25),
    (12, "EMB-003", "Sacola Kraft (pct 25)", "Embalagem", 3, 12.50, 6),
    (13, "EMB-004", "Mexedor de Madeira (cx 500)", "Embalagem", 3, 15.00, 3),
    (14, "ACE-001", "Xícara de Espresso 80ml", "Acessório", 4, 14.00, 2),
    (15, "ACE-002", "Xícara de Cappuccino 200ml", "Acessório", 4, 19.00, 2),
    (16, "ACE-003", "Copo Térmico 300ml", "Acessório", 4, 35.00, 3),
    (17, "DOC-001", "Biscoito Amanteigado 100g", "Doce", 5, 4.20, 18),
    (18, "DOC-002", "Cookie de Chocolate 80g", "Doce", 5, 5.10, 16),
    (19, "DOC-003", "Chocolate 70% 25g", "Doce", 5, 3.60, 14),
    (20, "DOC-004", "Brownie 60g", "Doce", 5, 4.80, 11),
]

# id, nome, cidade, peso da loja na demanda
LOJAS = [
    (1, "Lumen Paulista", "São Paulo", 1.3),
    (2, "Lumen Moema", "São Paulo", 1.0),
    (3, "Lumen Santo André", "Santo André", 0.8),
    (4, "Lumen São Caetano", "São Caetano do Sul", 0.6),
]


def lead_time_real(fornecedor, prazo):
    """Quantos dias o fornecedor realmente levou. Cada um tem um comportamento."""
    if fornecedor == 1:  # confiável
        return prazo + random.choice([-1, 0, 0, 0, 1])
    if fornecedor == 2:  # atrasa com frequência
        return prazo + random.choices([0, 2, 5, 9], weights=[45, 25, 20, 10])[0]
    if fornecedor == 3:  # no prazo, mas às vezes incompleto
        return prazo + random.choice([0, 0, 0, 1])
    if fornecedor == 4:  # prazo longo e variável
        return prazo + random.randint(-2, 3)
    return prazo + random.choice([0, 0, 1])


def qtd_entregue(fornecedor, pedida):
    if fornecedor == 3 and random.random() < 0.3:
        return int(pedida * random.uniform(0.75, 0.95))
    if fornecedor == 2 and random.random() < 0.1:
        return int(pedida * random.uniform(0.85, 0.95))
    return pedida


def sazonalidade(dia):
    """Inverno vende um pouco mais de café; dezembro não entra no período."""
    return {6: 1.15, 7: 1.2, 8: 1.1}.get(dia.month, 1.0)


def simular():
    prazo = {f[0]: f[3] for f in FORNECEDORES}
    demanda_semana = {p[0]: p[6] * sum(l[3] for l in LOJAS) for p in PRODUTOS}

    # Política de compra (revisão semanal):
    # ponto de pedido = demanda da semana x (semanas de prazo + meia semana de segurança)
    # alvo            = ponto de pedido + 2 semanas de demanda
    ponto, alvo = {}, {}
    for p in PRODUTOS:
        semanas_prazo = prazo[p[4]] / 7
        ponto[p[0]] = round(demanda_semana[p[0]] * (semanas_prazo + 0.5))
        alvo[p[0]] = ponto[p[0]] + round(demanda_semana[p[0]] * 2)

    saldo = dict(alvo)
    a_caminho = []  # pedidos de compra ainda não recebidos
    compras, pedidos_loja, estoque = [], [], []
    num_pedido = 1000

    dia = INICIO
    while dia <= FIM:
        # 1. recebe o que chegou hoje
        for c in [c for c in a_caminho if c["data_recebimento"] == dia]:
            saldo[c["id_produto"]] += c["qtd_recebida"]
            a_caminho.remove(c)

        if dia.weekday() == 0:  # segunda-feira
            # 2. atende os pedidos das lojas
            for p in PRODUTOS:
                pid = p[0]
                pedidos = []
                for loja in LOJAS:
                    media = p[6] * loja[3] * sazonalidade(dia)
                    qtd = max(0, round(random.gauss(media, media * 0.25)))
                    if qtd:
                        pedidos.append([loja[0], qtd])
                total = sum(q for _, q in pedidos)
                # se faltar estoque, divide o que tem proporcionalmente
                fator = 1 if total <= saldo[pid] else saldo[pid] / total
                for id_loja, qtd in pedidos:
                    atendida = int(qtd * fator)
                    saldo[pid] -= atendida
                    pedidos_loja.append((dia, id_loja, pid, qtd, atendida))

            # 3. revisa o estoque e compra o que precisa
            for p in PRODUTOS:
                pid, forn = p[0], p[4]
                em_transito = sum(c["qtd_pedida"] for c in a_caminho if c["id_produto"] == pid)
                if saldo[pid] + em_transito < ponto[pid]:
                    qtd = alvo[pid] - saldo[pid] - em_transito
                    num_pedido += 1
                    c = {
                        "numero": f"PC-{num_pedido}",
                        "id_produto": pid,
                        "data_pedido": dia,
                        "data_prevista": dia + timedelta(days=prazo[forn]),
                        "data_recebimento": dia + timedelta(days=lead_time_real(forn, prazo[forn])),
                        "qtd_pedida": qtd,
                    }
                    c["qtd_recebida"] = qtd_entregue(forn, qtd)
                    compras.append(c)
                    a_caminho.append(c)

        # 4. guarda o saldo do fim do dia
        for p in PRODUTOS:
            estoque.append((dia, p[0], saldo[p[0]]))
        dia += timedelta(days=1)

    # pedidos que ainda não chegaram até o fim do período ficam em aberto
    for c in compras:
        if c["data_recebimento"] > FIM:
            c["data_recebimento"] = None
            c["qtd_recebida"] = None
    return compras, pedidos_loja, estoque


def simular_lojas(pedidos_loja):
    """Saldo de cada produto em cada loja no fim do dia.

    A loja pede na segunda o que espera vender na semana. A venda real da semana
    varia em torno do que foi pedido e só acontece se tem produto na prateleira.
    Quando o CD manda menos do que a loja pediu, o saldo da loja cai e a cobertura
    também. Usa outra semente para não alterar os dados do CD.
    """
    aleatorio = random.Random(77)
    chegada = {(d, l, p): (sol, at) for d, l, p, sol, at in pedidos_loja}
    # começa com uma semana de estoque, pela demanda média da loja
    saldo = {(l[0], p[0]): round(p[6] * l[3]) for l in LOJAS for p in PRODUTOS}
    venda_dia = {}
    resto = {}  # fração de unidade que sobra de um dia para o outro (produto que vende pouco)
    linhas = []
    dia = INICIO
    while dia <= FIM:
        for loja in LOJAS:
            for p in PRODUTOS:
                chave = (loja[0], p[0])
                if (dia, loja[0], p[0]) in chegada:
                    solicitado, atendido = chegada[(dia, loja[0], p[0])]
                    saldo[chave] += atendido
                    venda_dia[chave] = solicitado / 7  # o que a loja espera vender por dia
                media = venda_dia.get(chave, p[6] * loja[3] / 7)
                procura = resto.get(chave, 0) + max(0, aleatorio.gauss(media, media * 0.4))
                vendido = min(saldo[chave], int(procura))
                resto[chave] = procura - int(procura)
                saldo[chave] -= vendido
                linhas.append((dia, loja[0], p[0], saldo[chave]))
        dia += timedelta(days=1)
    return linhas


def sql_valor(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def bloco_insert(tabela, colunas, linhas, tamanho=500):
    partes = []
    for i in range(0, len(linhas), tamanho):
        valores = ",\n".join("(" + ", ".join(sql_valor(v) for v in l) + ")" for l in linhas[i:i + tamanho])
        partes.append(f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES\n{valores};\n")
    return "\n".join(partes)


def csv_valor(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.2f}".replace(".", ",")  # vírgula decimal, padrão brasileiro
    return v


def salvar_csv(nome, colunas, linhas):
    with open(RAIZ / "dados" / f"{nome}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(colunas)
        for l in linhas:
            w.writerow([csv_valor(v) for v in l])


def main():
    compras, pedidos_loja, estoque = simular()
    estoque_loja = simular_lojas(pedidos_loja)

    tabelas = [
        ("fornecedor", ["id_fornecedor", "nome", "cidade", "prazo_combinado", "meta_otif"], FORNECEDORES),
        ("produto", ["id_produto", "sku", "nome", "categoria", "id_fornecedor", "custo_unitario"],
         [p[:6] for p in PRODUTOS]),
        ("loja", ["id_loja", "nome", "cidade"], [l[:3] for l in LOJAS]),
        ("pedido_compra",
         ["id_pedido", "numero", "id_produto", "data_pedido", "data_prevista", "data_recebimento",
          "qtd_pedida", "qtd_recebida"],
         [(i, c["numero"], c["id_produto"], c["data_pedido"], c["data_prevista"], c["data_recebimento"],
           c["qtd_pedida"], c["qtd_recebida"]) for i, c in enumerate(compras, 1)]),
        ("pedido_loja", ["id_pedido_loja", "data_pedido", "id_loja", "id_produto", "qtd_solicitada", "qtd_atendida"],
         [(i, *p) for i, p in enumerate(pedidos_loja, 1)]),
        ("estoque_diario", ["data", "id_produto", "saldo_final"], estoque),
        ("estoque_loja", ["data", "id_loja", "id_produto", "saldo_final"], estoque_loja),
    ]

    texto = ["-- 02_dados.sql", "-- Dados fictícios criados pelo script scripts/gerar_dados.py (jan. a nov. de 2026).",
             "-- Não edite à mão: rode o script de novo se precisar mudar algo.", "", "USE supply_cafe;", ""]
    for nome, colunas, linhas in tabelas:
        texto.append(bloco_insert(nome, colunas, linhas))
        salvar_csv(nome, colunas, linhas)
    (RAIZ / "sql" / "02_dados.sql").write_text("\n".join(texto), encoding="utf-8")

    print(f"{len(compras)} pedidos de compra, {len(pedidos_loja)} pedidos de loja, {len(estoque)} saldos diários, "
          f"{len(estoque_loja)} saldos das lojas")


if __name__ == "__main__":
    main()
