# Estrutura de finanças: 10 agentes

> Valores fictícios, gerados por simulação para portfólio.

Três níveis sob o CFO e uma linha independente de auditoria. O desenho segue o que é público sobre a companhia: três fábricas (Joinville, Rio Claro e Manaus), sede em São Paulo, comitê financeiro e demonstrações no padrão da CVM.

```mermaid
flowchart TD
  CF["Comitê Financeiro"] --> A01
  CF -.-> A10
  A01["CFO Brasil"]
  A02["Controladoria"]
  A03["FP#amp;A"]
  A04["Tesouraria e Crédito"]
  A05["Finanças de Suprimentos"]
  A06["Fiscal"]
  A07["Custos Industriais e Logística"]
  A08["Finanças Comerciais"]
  A09["Dados e BI"]
  A10["Auditoria e Controles"]
  A01 --> A02
  A01 --> A03
  A01 --> A04
  A01 --> A05
  A02 --> A06
  A05 --> A07
  A03 --> A08
  A03 --> A09
```

## Quem faz o quê

| Agente | Reporta a | Missão | Entrega | Cadência | Quem confere |
|---|---|---|---|---|---|
| CFO Brasil | Comitê Financeiro | Decide, prioriza e responde pelo resultado e pelo caixa. Só aprova número com dono e validação. | Ata da reunião mensal de resultado; Decisões e prazos | Semanal (30 min) e mensal (90 min) | Auditoria e Controles |
| Controladoria | CFO Brasil | Fecha o mês, garante que P&L, balanço e caixa contam a mesma história e mantém o padrão das demonstrações publicadas. | Relatório mensal: P&L, fluxo de caixa e balanço; Demonstrações no padrão CVM | Diária e fechamento no 3º dia útil | Auditoria e Controles |
| FP&A | CFO Brasil | Compara o que aconteceu com o que foi planejado, explica a diferença e projeta o fechamento. | Flash diário; Ponte mensal do orçado ao realizado; Orçamento anual | Diária, semanal e mensal | Controladoria |
| Tesouraria e Crédito | CFO Brasil | Protege o caixa: recebimento, limite de crédito, fornecedores, risco sacado, dívida e câmbio. | Fluxo de caixa diário; Mapa de crédito semanal | Diária e semanal | Controladoria |
| Finanças de Suprimentos | CFO Brasil | Liga dólar e commodities ao custo direto e avisa antes de o custo chegar no P&L. | Radar de custo semanal; Abertura mensal do custo de materiais | Diária e semanal | Custos Industriais e Logística |
| Fiscal | Controladoria | Cuida da passagem da receita bruta para a líquida e da virada da reforma tributária em 2027. | Impostos por tributo e mês | Semanal e mensal | Controladoria |
| Custos Industriais e Logística | Finanças de Suprimentos | Cuida de manufatura, frete, garantia e estoque nas fábricas de Joinville, Rio Claro e Manaus. | Painel de estoque e produção semanal; Custo por produto mensal | Diária e semanal | Finanças de Suprimentos |
| Finanças Comerciais | FP&A | Mostra onde a margem é ganha ou perdida: produto, marca, canal, cliente e estado. | Performance comercial semanal; Ranking de produtos e clientes | Diária e semanal | FP&A |
| Dados e BI | FP&A | Faz a base nascer todo dia às 9h47, sem buraco, sem duplicata e fácil de conectar. | Base do dia em CSV, Parquet, JSON e SQLite; Catálogo de tabelas | Diária | Auditoria e Controles |
| Auditoria e Controles | Comitê Financeiro | Testa a base com independência. Reprova número sem lastro, mesmo que o resto da mesa goste dele. | Parecer mensal de validação | Diária e mensal | CFO Brasil |

## Rituais

| Ritual | Quando | Duração | Quem | O que sai |
|---|---|---|---|---|
| Fechamento do dia | Todo dia, 9h47 (nova tentativa às 12h47 se falhar) | automático | Dados e BI, Auditoria | Base do dia, 25 validações, log |
| Reunião diária | Dia útil, depois da carga (segunda junta o fim de semana) | 10 min | FP&A, Comercial, Suprimentos, Tesouraria, Custos, Dados | Flash diário com 6 decisões |
| Performance semanal | Segunda ou o dia útil seguinte | 30 min | CFO e os donos de número | Receita, crédito, estoque no canal, radar de custo |
| Fechamento mensal | 3º dia útil | 90 min | CFO e os nove agentes | P&L, fluxo de caixa, balanço, ponte de DCM e parecer |
| Orçamento | Dezembro | ciclo anual | FP&A coordena | Orçamento do ano seguinte com câmbio e inflação do Focus |

## O que acompanhar e o que deixar de fora

A regra foi simples: entra o que muda uma decisão de receita, margem ou caixa, tem dono e pode nascer todo dia sem mão humana.

| Entrou | Com que frequência | Dono |
|---|---|---|
| Receita, margem bruta e DCM por produto, marca, canal, cliente e estado | Diária | Finanças Comerciais |
| Real contra orçado, projeção do mês e do ano, ponte de DCM | Diária e mensal | FP&A |
| P&L, balanço e fluxo de caixa | Diária e mensal | Controladoria |
| Caixa, dívida, risco sacado, vencidos e limite por cliente | Diária | Tesouraria e Crédito |
| Dólar, commodities e custo que ainda vai chegar | Diária | Finanças de Suprimentos |
| Estoque, cobertura, produção, ociosidade e frete por m3 | Diária e mensal | Custos Industriais e Logística |
| Impostos por tributo e a virada da CBS | Mensal | Fiscal |
| Venda do varejo ao consumidor e estoque no canal | Semanal | Finanças Comerciais |
| SG&A por pacote e área | Mensal | Controladoria |

| Ficou de fora agora | Por quê |
|---|---|
| Venda loja a loja | Não muda decisão da indústria e multiplicaria a base por cem |
| Preço do concorrente todo dia | Depende de coleta em sites de terceiros; volta quando houver fonte autorizada |
| Headcount por pessoa | A folha por área já responde à pergunta de custo |
| Orçamento de caixa dia a dia | O mínimo de caixa e o P&L orçado bastam nesta fase |
| Exportação | O pedido é só Brasil |
| Purificadores, adegas, bebidas e a linha Gourmand | Negócios pequenos ou fora das seis categorias |
| Ajustes de fechamento depois do dia 3 | A base diária já nasce fechada; criaria duas versões do mesmo número |

