# Painel de Supply Chain (Power BI + MySQL)

Painel em Power BI que acompanha um centro de distribuição (CD) de uma rede fictícia de cafeterias, a Café Lumen. O CD compra de 5 fornecedores e abastece 4 lojas toda segunda-feira. O período vai de janeiro a novembro de 2026.

![Visão geral do painel](prints/visao-geral.png)

**Resultado principal:** o OTIF geral ficou em 58,4%, e 3 dos 5 fornecedores não bateram a meta. O pior deles, o Café Vale Verde, responde por 76% das unidades que faltaram nas lojas.

## Objetivo

Trabalho com estoque e queria um projeto que mostrasse os dois lados da operação: o fornecedor entregando para o CD e o CD atendendo as lojas. A pergunta que o painel responde é simples: quando falta produto na loja, de onde vem o problema?

Os indicadores são:

- **OTIF** (On Time In Full): percentual de pedidos de compra que chegaram no prazo e completos, comparado com a meta combinada com cada fornecedor.
- **Lead time**: quantos dias o fornecedor levou para entregar, comparado com o prazo combinado.
- **Nível de serviço**: de tudo o que as lojas pediram, quanto o CD conseguiu mandar.
- **Valor do estoque**: saldo do CD no fim de cada mês, multiplicado pelo custo.
- **Cobertura**: quantos dias o saldo do último dia aguenta, usando a média do que as lojas pediram nas 8 semanas anteriores. Calculo para o CD e para cada loja.

Todos os dados são fictícios. Eles são gerados por um script com semente fixa, então sempre saem iguais.

## Tecnologias

- Power BI Desktop (Power Query, DAX e modelo estrela)
- MySQL 8.4 (estrutura do banco e consultas para conferir os números)
- Python (só para gerar os dados fictícios)

## Modelo do banco

```mermaid
erDiagram
    fornecedor ||--o{ produto : fornece
    produto ||--o{ pedido_compra : "é comprado em"
    produto ||--o{ pedido_loja : "é pedido em"
    loja ||--o{ pedido_loja : faz
    produto ||--o{ estoque_diario : "tem saldo em"
    produto ||--o{ estoque_loja : "tem saldo em"
    loja ||--o{ estoque_loja : guarda

    fornecedor {
        int id_fornecedor PK
        varchar nome
        varchar cidade
        int prazo_combinado
        decimal meta_otif
    }
    produto {
        int id_produto PK
        varchar sku
        varchar nome
        varchar categoria
        int id_fornecedor FK
        decimal custo_unitario
    }
    loja {
        int id_loja PK
        varchar nome
        varchar cidade
    }
    pedido_compra {
        int id_pedido PK
        varchar numero
        int id_produto FK
        date data_pedido
        date data_prevista
        date data_recebimento
        int qtd_pedida
        int qtd_recebida
    }
    pedido_loja {
        int id_pedido_loja PK
        date data_pedido
        int id_loja FK
        int id_produto FK
        int qtd_solicitada
        int qtd_atendida
    }
    estoque_diario {
        date data PK
        int id_produto PK
        int saldo_final
    }
    estoque_loja {
        date data PK
        int id_loja PK
        int id_produto PK
        int saldo_final
    }
```

No Power BI o modelo é o mesmo, com uma tabela `Calendario` a mais, criada em DAX. Ela liga as quatro tabelas de fato pela data. As tabelas de fato (`pedido_compra`, `pedido_loja`, `estoque_diario` e `estoque_loja`) ficam no meio e as dimensões em volta, no formato de modelo estrela.

## Estrutura

```
painel-supply-chain/
├── painel-supply-chain.pbip          abre o painel no Power BI Desktop
├── painel-supply-chain.SemanticModel modelo: tabelas, relacionamentos e medidas DAX (em texto)
├── painel-supply-chain.Report        páginas e visuais do relatório
├── dados/                            CSVs que o Power BI importa
├── sql/
│   ├── 01_estrutura.sql              criação do banco no MySQL
│   ├── 02_dados.sql                  mesmos dados dos CSVs
│   └── 03_indicadores.sql            consultas usadas para conferir o painel
├── scripts/gerar_dados.py            gera os dados fictícios
├── docs/resultados-indicadores.txt   saída das consultas do 03
└── prints/
```

Salvei o painel no formato de projeto do Power BI (`.pbip`) em vez de `.pbix`. Assim o modelo e as medidas ficam em arquivos de texto, e dá para ver no GitHub o que mudou em cada commit.

## Como executar

**Power BI**

1. Clone o repositório.
2. Abra `painel-supply-chain.pbip` no Power BI Desktop.
3. Se a pasta for diferente de `C:\portfolio\painel-supply-chain`, mude o parâmetro `PastaDados`: Página Inicial > Transformar dados > Editar parâmetros. Ele precisa apontar para a pasta `dados`, com a barra no final.
4. Clique em **Atualizar**.

Os dados vêm dos CSVs por padrão. Deixei também um parâmetro `Origem` (CSV ou MySQL) e um `ServidorMySQL`: com `Origem = MySQL` as mesmas consultas leem as tabelas do banco `supply_cafe`. Para isso o Power BI precisa do MySQL Connector/NET instalado, senão ele mostra um erro dizendo que não achou o provedor `MySql.Data`.

Para usar o MySQL:

1. Crie o banco com os dois primeiros scripts da pasta `sql` (veja abaixo).
2. Instale o MySQL Connector/NET.
3. Em Transformar dados > Editar parâmetros, mude `Origem` para `MySQL` e, se precisar, o `ServidorMySQL`.
4. Clique em Atualizar e entre com o usuário do banco na aba "Banco de dados".

Testei os dois caminhos e o painel mostra os mesmos números lendo dos CSVs ou do MySQL.

**MySQL (opcional, para conferir os números)**

```sql
SOURCE sql/01_estrutura.sql;
SOURCE sql/02_dados.sql;
SOURCE sql/03_indicadores.sql;
```

Para gerar os dados de novo: `python scripts/gerar_dados.py`. O saldo das lojas é simulado depois do CD e com outra semente, então acrescentar essa parte não mudou nenhum número do CD.

## Exemplos de resultado

A visão geral está na imagem do começo. O painel tem mais duas páginas e uma dica de ferramenta.

**Fornecedores**

![Fornecedores](prints/fornecedores.png)

**Estoque e lojas**

![Estoque e lojas](prints/estoque-lojas.png)

**Meta de OTIF**: cada fornecedor tem uma meta no cadastro (`meta_otif`), menor para quem tem prazo longo, como as louças, ou entrega produto perecível, como os doces. A tabela da página Fornecedores mostra a meta e a diferença em pontos percentuais, com o pior primeiro, e o cartão conta quantos ficaram abaixo. No total, a meta é a média das metas pesada pelo número de pedidos de cada fornecedor.

**Cobertura por loja**: a tabela no canto da página Estoque e lojas usa o saldo de cada loja no último dia e a média do que aquela loja pediu. Também mostra quantos produtos estavam zerados na prateleira.

**Dica de ferramenta**: ao passar o mouse sobre um fornecedor no gráfico de OTIF aparece uma página pequena com o lead time, o atraso, o % no prazo e o % completo dele.

![Dica de ferramenta](prints/dica-fornecedor.png)

Conferi cada medida do painel com uma consulta no MySQL, e os números bateram:

| Indicador | Power BI | MySQL |
|---|---|---|
| OTIF geral | 58,4% | 58,4% |
| OTIF do Café Vale Verde | 40,4% | 40,4% |
| Lead time médio | 8,4 dias | 8,4 dias |
| Nível de serviço às lojas | 97,3% | 97,3% |
| Unidades não atendidas | 1.297 | 1.297 |
| Valor do estoque em 30/11 | R$ 17 mil | R$ 17.213,50 |
| Cobertura da CAP-003 em 30/11 | 11 dias | 11 dias |
| Cobertura da CAP-005 em 30/11 | 1 dia | 1 dia |
| Fornecedores abaixo da meta de OTIF | 3 | 3 |
| Diferença do Café Vale Verde para a meta | -29,6 p.p. | -29,6 p.p. |
| Cobertura da Lumen Paulista em 30/11 | 9,8 dias | 9,8 dias |
| Cobertura da Lumen Santo André em 30/11 | 12,7 dias | 12,7 dias |

O que os dados mostram: o Café Vale Verde tem o pior OTIF, atrasa em média 2,2 dias e responde por 76% das unidades que faltaram nas lojas. Março foi o pior mês de atendimento, com 94,1%. Uma ação possível seria aumentar o estoque de segurança dos produtos desse fornecedor ou renegociar o prazo com ele.

Com as metas, só a Torrefação Serra Alta (77,3% contra 75%) e a Doces da Vila (65,8% contra 65%) ficaram dentro, e as duas por pouco. Nas lojas, a Lumen Paulista é a que tem menos dias de estoque (9,8), por ser a que mais vende. A Lumen Santo André tem a maior cobertura no total, mas terminou novembro sem nenhuma Cápsula Descafeinado, que é justamente um produto do Café Vale Verde. A média por loja esconde esse tipo de ruptura, por isso deixei também a contagem de produtos zerados.

## O que aprendi

- Diferença entre medir o fornecedor (OTIF, lead time) e medir o CD (nível de serviço), e como um afeta o outro.
- Montar um modelo estrela e uma tabela calendário para filtrar várias tabelas de fato pelo mesmo mês.
- Quando usar coluna no Power Query (regra de cada linha, como "chegou no prazo") e quando usar medida DAX (conta que muda com o filtro).
- Que estoque é uma foto: o valor do estoque não pode ser somado entre os dias, então a medida pega só o último dia do período.
- Conferir os números do painel com SQL antes de confiar neles.
- Usar `DATESINPERIOD` para olhar uma janela de dias para trás a partir da última data do filtro, que foi o que precisei para a cobertura.
- Criar uma página do tipo dica de ferramenta e ligar ela a um visual.
- Fazer o mesmo modelo ler de dois lugares (CSV ou MySQL) com um parâmetro e uma função no Power Query.
- Comparar o indicador com uma meta diferente para cada fornecedor e calcular a meta do total pesada pelos pedidos, em vez de uma média simples.
- Contar itens que atendem a uma condição com `COUNTROWS ( FILTER ( ... ) )`, como os fornecedores abaixo da meta.
