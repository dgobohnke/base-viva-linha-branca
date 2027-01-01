# Dados da base viva

> VALORES FICTÍCIOS, gerados por simulação para portfólio. Não são números oficiais de nenhuma empresa. Dólar, juros, inflação, commodities e preço ao produtor são reais (Banco Central, FRED e IBGE).

Este ramo é refeito todo dia às 9h47 pela rotina do repositório. Não edite aqui: mude as premissas no ramo `main`.

| Pasta | O que tem |
|---|---|
| `csv/` | Uma tabela por arquivo. Vendas em um arquivo por ano |
| `painel/` | O [painel executivo](https://dgobohnke.github.io/base-viva-linha-branca/painel/) do dia, página e dados |
| `json/painel_executivo.json` | Os números do painel executivo, em R$ mil |
| `json/painel.json` | Resumo pronto para páginas HTML |
| `json/catalogo.json` | Lista de tabelas e colunas |
| `novo_dia/` | Só as linhas do último dia, para carga incremental |
| `relatorios/` | Relatórios diário, semanal e mensal com atas |
| `DICIONARIO.md` | O que é cada coluna |

Parquet (melhor para Power BI e Python) e o arquivo único em SQLite ficam na [release base-diaria](https://github.com/dgobohnke/base-viva-linha-branca/releases/tag/base-diaria).
