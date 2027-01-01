# Base viva de linha branca · Brasil

![Base atualizada](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fdgobohnke%2Fbase-viva-linha-branca%2Fdados%2Fjson%2Fselo.json)

> **Valores fictícios.** Projeto de portfólio de FP&A e controladoria. Os números da empresa são gerados por simulação e não são oficiais. Dólar, juros, inflação, commodities e preço ao produtor são reais (Banco Central, FRED e IBGE). Marcas e clientes aparecem só como contexto.

Uma fabricante de linha branca com cerca de R$ 10 bi de receita líquida por ano, fechando o dia todos os dias: vendas, margem, P&L, caixa, balanço, estoque e crédito. Sem mão humana, às 9h47.

**[Abrir o painel executivo](https://dgobohnke.github.io/base-viva-linha-branca/painel/)**: o que é o negócio, como está a performance e como fechamos o ano.

## O que tem aqui

| | |
|---|---|
| **Vendas** | Produto, marca, canal, cliente e estado, da receita bruta à DCM, desde janeiro de 2024. De 600 mil a 900 mil peças por mês, com peças de reposição |
| **P&L e caixa** | Diário e mensal, real contra orçado, com projeção do ano e no padrão das demonstrações publicadas |
| **Custo puxado pelo mercado** | Dólar, commodities e preço do aço e das resinas no Brasil chegam ao custo direto com 60 a 90 dias de atraso |
| **10 agentes de finanças** | Da tesouraria à auditoria, com missão, indicadores e quem confere quem. CFO, VP de Controladoria e FP&A, Executivo de Commercial Finance e Head de Marketing avaliam o que é publicado |
| **Painel executivo** | Mapa do Brasil, matriz de cartões, fitas do caixa, pontes de margem e de resultado e três decisões, refeito todo dia ([definição e guia visual](painel/README.md)) |
| **Rituais** | Flash diário, performance semanal, fechamento mensal, cada um com ata, decisão, dono e prazo |
| **26 validações** | Se uma regra que bloqueia falhar, a base do dia não é publicada |

## Por onde começar

* **Ver os relatórios:** [central de relatórios](https://github.com/dgobohnke/base-viva-linha-branca/blob/dados/relatorios/README.md)
* **Ligar um dashboard:** [conectar/README.md](conectar/README.md)
* **Entender as tabelas:** [dicionário de dados](https://github.com/dgobohnke/base-viva-linha-branca/blob/dados/DICIONARIO.md)
* **Conhecer a mesa:** [estrutura de finanças](governanca/estrutura.md) e [livro de atas](governanca/atas/livro-de-atas.md)

```python
import pandas as pd
BASE = "https://github.com/dgobohnke/base-viva-linha-branca/releases/download/base-diaria/"
df = pd.read_parquet(BASE + "fato_resumo_diario.parquet")
real = df[df.cenario == "Real"]
real.groupby("categoria")[["receita_liquida", "dcm"]].sum()
```

## Como a simulação foi amarrada na realidade

| Tema | Âncora pública |
|---|---|
| Receita de cada trimestre | Demonstrações da controladora Whirlpool S.A. na CVM, só a parte de mercado interno |
| Sazonalidade | Pesquisa Mensal de Comércio do IBGE para eletrodomésticos, mais as datas do varejo |
| Receita por estado | Massa de renda e varejo por estado (IBGE) |
| Produtos e preços | Lojas das marcas, dezembro de 2026 |
| Quais produtos vendem mais | Ordem de mais vendidos em 6 lojas com catálogo aberto e sinais do Mercado Livre ([ranking](config/ranking_publico.csv)), janeiro de 2027 |
| Peças de reposição | Volume inspirado nas 300 mil peças por mês que iam para as assistências técnicas em 2014 (Transporta Brasil) |
| Câmbio e inflação do orçamento | Boletim Focus no fim do ano anterior (Banco Central) |
| Crédito | Recuperação judicial do Grupo Casas Bahia em agosto de 2026, com saldo e provisão proporcionais aos publicados |
| Custo de materiais | Dólar e commodities, mais o preço ao produtor de aço e resinas (IPP do IBGE) |
| Impostos | Troca de PIS e Cofins por CBS e IBS em janeiro de 2027 (cálculo simplificado) |

As faixas de margem e a divisão do custo são benchmarks de mercado. Participação por cliente, mix e prazos são premissas, todas editáveis em [config/premissas.toml](config/premissas.toml) e nos arquivos ao lado.

## Rodar no seu computador

```
pip install -r requirements.txt
python atualizar.py
```

Para testar uma ideia, inclua uma linha em `config/eventos.csv` (cliente que quebra, greve, reajuste de preço) e rode de novo: a base inteira reage.

---

Diego Carrasco Böhnke · [LinkedIn](https://linkedin.com/in/diegobohnke)
