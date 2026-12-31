# Como ligar um dashboard na base

> Valores fictícios, gerados por simulação para portfólio. Leve este aviso para a tela do dashboard.

A base se refaz todo dia às 9h47 (o GitHub pode atrasar alguns minutos). Os endereços não mudam. Agende seu dashboard para depois das 10h30.

```
CSV e JSON:        https://raw.githubusercontent.com/dgobohnke/base-viva-linha-branca/dados/
Parquet e SQLite:  https://github.com/dgobohnke/base-viva-linha-branca/releases/download/base-diaria/
```

## Escolha pela ferramenta

| Ferramenta | Use | Como |
|---|---|---|
| Power BI | Parquet | Cole [power-bi.pq](power-bi.pq) em uma consulta em branco e as medidas de [medidas.dax](medidas.dax) |
| Excel | `csv/` | Dados > Da Web, com o endereço do CSV |
| Google Sheets e Looker Studio | `csv/` leves | Fórmula `IMPORTDATA` ou o script [planilhas.gs](planilhas.gs); o Looker Studio lê a planilha |
| Página HTML ou dashboard no Claude | `json/painel.json` | Comece por [exemplo.html](exemplo.html) |
| Python | Parquet | `pd.read_parquet(".../base-diaria/fato_resumo_diario.parquet")` |
| SQL no computador | SQLite | Baixe `base_viva.sqlite.zip`; já vem com as visões `visao_vendas` e `visao_resultado_mensal` |
| Outro banco de dados | `novo_dia/` | Carregue só as linhas novas a cada dia |

## Comece por estas tabelas

| Pergunta do dashboard | Tabela |
|---|---|
| Faturamento, margem bruta e DCM por dia, categoria, marca e canal | `fato_resumo_diario` (ou `fato_resumo_mensal`, mais leve) |
| Margem bruta por produto | `fato_produto_mensal` |
| Produto, cliente e estado em detalhe, por dia | `fato_vendas` (um CSV por ano) |
| Mapa do Brasil | `fato_uf_mensal` com `dim_uf` |
| P&L contra orçado | `fato_resultado_mensal` com `dim_conta` |
| Projeção do ano a cada fechamento | `fato_projecao_mensal` |
| Cascata de margem | `fato_ponte_mensal` |
| Caixa e dívida | `fato_saldo_caixa_diario` e `fato_caixa_diario` |
| Crédito, vencidos e recuperação judicial | `fato_contas_receber_diario` |
| Fornecedores e risco sacado | `fato_fornecedores_diario` |
| Cartões e faróis | `fato_kpi_diario` |
| Dólar e commodities contra custo | `fato_mercado_diario` e `fato_custo_indice_diario` |

## Ligações entre tabelas

| De | Para | Chave |
|---|---|---|
| todas as `fato_` diárias | `dim_calendario` | `data` |
| todas as `fato_` mensais | `dim_calendario` | `data_mes` com `data` |
| `dim_produto` e toda tabela com categoria | `dim_categoria` | `categoria` |
| `dim_produto` e toda tabela com marca | `dim_marca` | `marca` |
| `fato_vendas`, `fato_produto_mensal`, `fato_estoque_diario`, `fato_orcamento_produto_mensal` | `dim_produto` | `produto_id` |
| `fato_vendas`, `fato_contas_receber_diario`, `fato_orcamento_cliente_mensal` | `dim_cliente` | `cliente_id` |
| `fato_vendas`, `fato_uf_mensal` | `dim_uf` | `uf` |
| `fato_resultado_diario`, `fato_resultado_mensal` | `dim_conta` | `conta_id` |
| `fato_resumo_diario`, `dim_cliente` | `dim_canal` | `canal` |

Três cuidados: no P&L, custo e despesa já vêm negativos e os subtotais têm linha própria (some só as contas do tipo lançamento); filtre `cenario` antes de somar; e margem em % se calcula dividindo somas, nunca tirando média.
