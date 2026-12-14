-- 01_estrutura.sql
-- Banco do centro de distribuição (CD) da Café Lumen, uma rede fictícia de cafeterias.
--
-- O fluxo é simples:
--   fornecedor -> (pedido de compra) -> CD -> (pedido da loja) -> loja
-- O CD compra dos fornecedores, guarda o estoque e abastece 4 lojas toda segunda-feira.
-- Com isso dá para medir os dois lados da cadeia: se o fornecedor entrega no prazo
-- e completo (OTIF) e se o CD consegue atender o que as lojas pedem (nível de serviço).

DROP DATABASE IF EXISTS supply_cafe;
CREATE DATABASE supply_cafe CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE supply_cafe;

CREATE TABLE fornecedor (
    id_fornecedor     INT          NOT NULL,
    nome              VARCHAR(60)  NOT NULL,
    cidade            VARCHAR(40)  NOT NULL,
    prazo_combinado   INT          NOT NULL,  -- dias entre o pedido e a entrega, pelo contrato
    meta_otif         DECIMAL(3,2) NOT NULL,  -- OTIF mínimo combinado com o fornecedor (0,90 = 90%)
    PRIMARY KEY (id_fornecedor)
);

CREATE TABLE produto (
    id_produto      INT           NOT NULL,
    sku             VARCHAR(20)   NOT NULL,
    nome            VARCHAR(80)   NOT NULL,
    categoria       VARCHAR(30)   NOT NULL,
    id_fornecedor   INT           NOT NULL,
    custo_unitario  DECIMAL(8,2)  NOT NULL,
    PRIMARY KEY (id_produto),
    UNIQUE KEY uk_produto_sku (sku),
    CONSTRAINT fk_produto_fornecedor FOREIGN KEY (id_fornecedor) REFERENCES fornecedor (id_fornecedor)
);

CREATE TABLE loja (
    id_loja  INT          NOT NULL,
    nome     VARCHAR(60)  NOT NULL,
    cidade   VARCHAR(40)  NOT NULL,
    PRIMARY KEY (id_loja)
);

-- Pedido de compra do CD para o fornecedor. Uma linha por produto pedido.
-- data_recebimento e qtd_recebida ficam vazias enquanto o pedido não chegou.
CREATE TABLE pedido_compra (
    id_pedido         INT   NOT NULL,
    numero            VARCHAR(15) NOT NULL,
    id_produto        INT   NOT NULL,
    data_pedido       DATE  NOT NULL,
    data_prevista     DATE  NOT NULL,
    data_recebimento  DATE  NULL,
    qtd_pedida        INT   NOT NULL,
    qtd_recebida      INT   NULL,
    PRIMARY KEY (id_pedido),
    CONSTRAINT fk_compra_produto FOREIGN KEY (id_produto) REFERENCES produto (id_produto),
    CHECK (qtd_pedida > 0)
);

-- Pedido semanal de cada loja para o CD.
-- qtd_atendida é o que o CD conseguiu mandar. Se for menor que a solicitada, faltou estoque.
CREATE TABLE pedido_loja (
    id_pedido_loja   INT   NOT NULL,
    data_pedido      DATE  NOT NULL,
    id_loja          INT   NOT NULL,
    id_produto       INT   NOT NULL,
    qtd_solicitada   INT   NOT NULL,
    qtd_atendida     INT   NOT NULL,
    PRIMARY KEY (id_pedido_loja),
    CONSTRAINT fk_pedloja_loja    FOREIGN KEY (id_loja)    REFERENCES loja (id_loja),
    CONSTRAINT fk_pedloja_produto FOREIGN KEY (id_produto) REFERENCES produto (id_produto),
    CHECK (qtd_atendida BETWEEN 0 AND qtd_solicitada)
);

-- Saldo do CD no fim de cada dia, por produto. Serve para medir ruptura e cobertura.
CREATE TABLE estoque_diario (
    data         DATE  NOT NULL,
    id_produto   INT   NOT NULL,
    saldo_final  INT   NOT NULL,
    PRIMARY KEY (data, id_produto),
    CONSTRAINT fk_estoque_produto FOREIGN KEY (id_produto) REFERENCES produto (id_produto),
    CHECK (saldo_final >= 0)
);

-- Saldo de cada loja no fim de cada dia, por produto. Com ele dá para ver a cobertura
-- de cada loja, e não só a do CD.
CREATE TABLE estoque_loja (
    data         DATE  NOT NULL,
    id_loja      INT   NOT NULL,
    id_produto   INT   NOT NULL,
    saldo_final  INT   NOT NULL,
    PRIMARY KEY (data, id_loja, id_produto),
    CONSTRAINT fk_estloja_loja    FOREIGN KEY (id_loja)    REFERENCES loja (id_loja),
    CONSTRAINT fk_estloja_produto FOREIGN KEY (id_produto) REFERENCES produto (id_produto),
    CHECK (saldo_final >= 0)
);
