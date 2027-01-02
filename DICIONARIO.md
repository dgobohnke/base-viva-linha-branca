# Dicionário de dados

> VALORES FICTÍCIOS, gerados por simulação para portfólio. Não são números oficiais de nenhuma empresa.

Data base: 2027-01-01. São 42 tabelas. As marcadas com ★ são o melhor ponto de partida.


## Diário


### ★ fato_vendas

O detalhe de tudo: dia, produto, cliente e estado, da receita bruta à DCM. (797.705 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| produto_id | inteiro | Chave do produto |
| cliente_id | inteiro | Chave do cliente |
| uf | texto | Sigla do estado |
| quantidade | inteiro | Unidades |
| receita_bruta | inteiro | Preço de tabela com impostos, R$ |
| incentivos | inteiro | Verbas, descontos e devoluções, R$ |
| impostos | inteiro | Impostos sobre vendas, R$ |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| custo_materiais | inteiro | Materiais diretos, R$ |
| custo_manufatura | inteiro | Manufatura, R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| custo_logistica | inteiro | Frete e armazenagem, R$ |
| custo_garantia | inteiro | Garantia e assistência, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### ★ fato_resumo_diario

Comece por aqui. Real e Orçado por dia, categoria, marca e canal. (127.074 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| cenario | texto | Real ou Orçado |
| categoria | texto | Uma das 6 categorias |
| marca | texto | Brastemp ou Consul |
| canal | texto | Canal de venda |
| quantidade | inteiro | Unidades |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| custo_materiais | inteiro | Materiais diretos, R$ |
| custo_manufatura | inteiro | Manufatura, R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| custo_logistica | inteiro | Frete e armazenagem, R$ |
| custo_garantia | inteiro | Garantia e assistência, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### fato_resumo_90_dias

Versão leve do resumo diário, para planilhas: últimos 90 dias. (8.700 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| cenario | texto | Real ou Orçado |
| categoria | texto | Uma das 6 categorias |
| marca | texto | Brastemp ou Consul |
| canal | texto | Canal de venda |
| quantidade | inteiro | Unidades |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| custo_materiais | inteiro | Materiais diretos, R$ |
| custo_manufatura | inteiro | Manufatura, R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| custo_logistica | inteiro | Frete e armazenagem, R$ |
| custo_garantia | inteiro | Garantia e assistência, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### fato_resultado_diario

P&L completo por dia, Real e Orçado, no formato conta e valor. (81.856 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| cenario | texto | Real ou Orçado |
| conta_id | inteiro | Chave da conta |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |


### fato_caixa_diario

Entradas e saídas de caixa por linha (método direto). (5.904 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| linha_id | inteiro | Ordem da linha de caixa |
| linha | texto | Linha do fluxo de caixa |
| grupo | texto | Grupo da conta |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |


### ★ fato_saldo_caixa_diario

Caixa, dívida bruta e dívida líquida no fim de cada dia. (1.097 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| caixa_inicial | decimal | Caixa no começo do dia, R$ |
| caixa_final | decimal | Caixa no fim do dia, R$ |
| divida_bruta | decimal | Empréstimos, R$ |
| divida_liquida | decimal | Empréstimos menos caixa, R$ |


### fato_fornecedores_diario

Contas a pagar por tipo: risco sacado, materiais nacionais, importados e serviços, com compras, pagamentos, saldo e prazo. (4.388 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| tipo_fornecedor | texto | Tipo de conta a pagar |
| compras_no_dia | decimal | Compras do dia, com imposto da nota, R$ |
| pago_no_dia | decimal | Pago no dia, R$ |
| saldo_a_pagar | decimal | Saldo em aberto, R$ |
| prazo_dias | inteiro | Prazo médio de recebimento, dias |


### fato_contas_receber_diario

Carteira por cliente: a vencer, vencido, em recuperação judicial, provisão, baixa, limite e uso do limite. (30.716 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| cliente_id | inteiro | Chave do cliente |
| saldo_a_receber | decimal | Saldo em aberto do cliente, R$ (a vencer, vencido e em recuperação judicial) |
| a_vencer | decimal | Parte a vencer, R$ |
| vencido | decimal | Parte vencida, fora da recuperação judicial, R$ |
| em_recuperacao_judicial | decimal | Parte congelada no processo, R$ |
| provisao_perda | decimal | Provisão para perda do cliente, R$ |
| faturado_no_dia | decimal | Notas emitidas no dia, R$ |
| recebido_no_dia | decimal | Recebido no dia, R$ |
| seguro_recebido_no_dia | decimal | Seguro de crédito recebido, R$ |
| baixado_no_dia | decimal | Baixado como perda, R$ |
| limite_credito | decimal | Limite do dia, R$ |
| uso_do_limite | decimal | Saldo fora da recuperação judicial dividido pelo limite |


### fato_estoque_diario

Produção, venda, estoque e cobertura por produto. (109.700 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| produto_id | inteiro | Chave do produto |
| producao_un | inteiro | Unidades produzidas |
| venda_un | inteiro | Unidades vendidas |
| estoque_final_un | inteiro | Estoque no fim do dia, unidades |
| valor_estoque | inteiro | Estoque ao custo, R$ |
| cobertura_dias | decimal | Estoque dividido pela venda média de 28 dias |


### fato_mercado_diario

Dólar, Selic, petróleo, cobre, alumínio, minério, IPCA e preço ao produtor de aço e resinas. Dados reais (Banco Central, FRED e IBGE). (1.097 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| dolar | decimal | Dólar de venda (PTAX) |
| selic_aa | decimal | Meta Selic, % ao ano |
| petroleo_brent_usd | decimal | Petróleo Brent, US$ por barril |
| cobre_usd_t | decimal | Cobre, US$ por tonelada |
| aluminio_usd_t | decimal | Alumínio, US$ por tonelada |
| minerio_ferro_usd_t | decimal | Minério de ferro, US$ por tonelada |
| ipp_siderurgia | decimal | Preço ao produtor do aço no Brasil (IBGE), índice |
| ipp_resinas | decimal | Preço ao produtor de resinas no Brasil (IBGE), índice |
| ipca_indice | decimal | Índice de preços IPCA |
| provisorio | inteiro | 1 se alguma fonte ainda pode revisar o dia |


### fato_custo_indice_diario

Índices de custo e preço por categoria e insumo. Base 100 em 30/12/2026. (7.679 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| categoria | texto | Uma das 6 categorias |
| indice_materiais | decimal | Custo de materiais que já está no P&L |
| indice_custo_direto | decimal | Custo direto total |
| indice_preco | decimal | Preço líquido |
| indice_materiais_orcado | decimal | Custo de materiais previsto no orçamento |
| indice_materiais_em_formacao | decimal | Mercado dos últimos 30 dias: chega ao custo em 60 a 90 dias |
| insumo_aco | decimal | Índice do aço |
| insumo_resinas | decimal | Índice das resinas |
| insumo_cobre | decimal | Índice do cobre |
| insumo_aluminio | decimal | Índice do alumínio |
| insumo_eletronica | decimal | Índice de eletrônica e compressores |
| insumo_outros | decimal | Índice de embalagem, vidro e outros |


### ★ fato_kpi_diario

20 indicadores por dia com meta, farol e agente dono. (21.758 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| kpi_id | texto | Chave do indicador |
| indicador | texto | Nome do indicador |
| agente_id | texto | Agente dono |
| unidade | texto | %, R$, dias ou itens (percentual em fração) |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |
| meta | decimal | Referência do dia |
| farol | texto | verde, amarelo, vermelho ou informativo |


## Semanal


### fato_sellout_semanal

Venda da fábrica ao varejo, venda do varejo ao consumidor (estimada) e estoque no canal. (5.024 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| semana_iso | texto | Semana ISO, como 2026-S52 |
| semana_inicio | data | Primeiro dia da semana |
| categoria | texto | Uma das 6 categorias |
| marca | texto | Brastemp ou Consul |
| canal | texto | Canal de venda |
| venda_ao_varejo_un | inteiro | Unidades da fábrica ao varejo |
| venda_ao_consumidor_un | inteiro | Unidades do varejo ao consumidor |
| estoque_no_canal_un | inteiro | Unidades paradas no varejo |
| semanas_de_estoque | decimal | Estoque no canal em semanas de venda |
| semana_completa | inteiro | 1 se a semana tem 7 dias |


## Mensal


### ★ fato_resumo_mensal

Versão leve: Real e Orçado por mês, categoria, marca e canal. O mês aberto compara os mesmos dias. (4.896 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| cenario | texto | Real ou Orçado |
| categoria | texto | Uma das 6 categorias |
| marca | texto | Brastemp ou Consul |
| canal | texto | Canal de venda |
| quantidade | inteiro | Unidades |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| custo_materiais | inteiro | Materiais diretos, R$ |
| custo_manufatura | inteiro | Manufatura, R$ |
| custo_logistica | inteiro | Frete e armazenagem, R$ |
| custo_garantia | inteiro | Garantia e assistência, R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### ★ fato_uf_mensal

Receita e margem por mês, estado, categoria e marca: pronta para mapa. (11.790 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| uf | texto | Sigla do estado |
| categoria | texto | Uma das 6 categorias |
| marca | texto | Brastemp ou Consul |
| quantidade | inteiro | Unidades |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### ★ fato_produto_mensal

Receita, margem bruta e DCM por mês, produto e canal: responde rápido a pergunta de margem por produto. (18.155 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| produto_id | inteiro | Chave do produto |
| canal | texto | Canal de venda |
| quantidade | inteiro | Unidades |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### fato_orcamento_produto_mensal

Orçamento por produto. (4.800 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| produto_id | inteiro | Chave do produto |
| quantidade | inteiro | Unidades |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| custo_materiais | inteiro | Materiais diretos, R$ |
| custo_manufatura | inteiro | Manufatura, R$ |
| custo_logistica | inteiro | Frete e armazenagem, R$ |
| custo_garantia | inteiro | Garantia e assistência, R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### fato_orcamento_cliente_mensal

Orçamento por cliente. (1.344 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| cliente_id | inteiro | Chave do cliente |
| quantidade | inteiro | Unidades |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| custo_materiais | inteiro | Materiais diretos, R$ |
| custo_manufatura | inteiro | Manufatura, R$ |
| custo_logistica | inteiro | Frete e armazenagem, R$ |
| custo_garantia | inteiro | Garantia e assistência, R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


### fato_orcamento_uf_mensal

Orçamento de receita por estado. (1.296 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| uf | texto | Sigla do estado |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |


### ★ fato_resultado_mensal

P&L por mês, Real e Orçado. (2.720 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| cenario | texto | Real ou Orçado |
| conta_id | inteiro | Chave da conta |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |
| mes_fechado | inteiro | 1 se o mês terminou |


### fato_sga_mensal

Despesas administrativas por pacote e área, Real e Orçado. (3.145 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| cenario | texto | Real ou Orçado |
| pacote | texto | Pacote de despesa |
| area | texto | Área responsável |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |


### fato_impostos_mensal

Impostos sobre vendas por tributo. Em 2027 entram CBS e IBS. (111 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| tributo | texto | Tributo |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |
| parte_da_nota_faturada | decimal | Tributo sobre a nota faturada |


### fato_balanco_mensal

Balanço no fim de cada mês. O mês aberto traz a posição do último dia. (722 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| data_posicao | data | Data do saldo |
| grupo | texto | Grupo da conta |
| ordem | inteiro | Ordem de exibição |
| conta | texto | Nome da conta |
| saldo | decimal | Saldo, R$ |


### fato_fluxo_caixa_mensal

Fluxo de caixa pelo método indireto, na ordem das demonstrações publicadas. (518 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| codigo_cvm | texto | Código da conta na CVM |
| ordem | inteiro | Ordem de exibição |
| linha | texto | Linha do fluxo de caixa |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |


### fato_ponte_mensal

Ponte da DCM orçada à realizada por categoria: pronta para gráfico de cascata. (2.331 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| categoria | texto | Uma das 6 categorias |
| ordem | inteiro | Ordem de exibição |
| efeito | texto | Passo da ponte |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |
| mes_fechado | inteiro | 1 se o mês terminou |


### fato_materiais_mensal

Custo de materiais por categoria e insumo, com efeito de câmbio, commodity, inflação e volume. (1.554 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| ano_mes | texto | Mês no formato AAAA-MM |
| categoria | texto | Uma das 6 categorias |
| insumo | texto | Insumo |
| valor | decimal | Valor em R$ (custo e saída são negativos no P&L e no caixa) |
| valor_orcado | decimal | Valor no orçamento, R$ |
| efeito_volume_mix | decimal | Diferença por volume e mix, R$ |
| efeito_cambio | decimal | Diferença por câmbio, R$ |
| efeito_commodity | decimal | Diferença por preço da commodity, R$ |
| efeito_inflacao | decimal | Diferença por inflação, R$ |


### fato_projecao_mensal

Projeção do ano refeita a cada fechamento: meses fechados pelo real, meses seguintes pelo orçado corrigido. (3.024 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_mes | data | Primeiro dia do mês: ligue no calendário |
| versao | texto | Último mês fechado quando a projeção foi feita |
| ano_mes | texto | Mês no formato AAAA-MM |
| categoria | texto | Uma das 6 categorias |
| situacao | texto | Realizado ou Projetado |
| receita_liquida | inteiro | Receita líquida (faturamento), R$ |
| margem_bruta | inteiro | Receita líquida menos materiais e manufatura, R$ |
| dcm | inteiro | Margem de contribuição direta: margem bruta menos logística e garantia, R$ |


## Trimestral


### fato_demonstracoes_trimestrais

Demonstrações no padrão CVM: simulado ao lado do publicado pela controladora. (221 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data_trimestre | data | Primeiro dia do trimestre: ligue no calendário |
| trimestre | texto | Trimestre, como 2026T3 |
| codigo_cvm | texto | Código da conta na CVM |
| conta | texto | Nome da conta |
| simulado_mi | decimal | Valor simulado, R$ milhões |
| publicado_controladora_mi | decimal | Valor real publicado pela controladora Whirlpool S.A., R$ milhões |


## Cadastro


### ★ dim_calendario

Um dia por linha: feriado, dia útil, semana, evento do varejo. Ligue as datas de todos os fatos aqui. (1.827 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| data | data | Dia do lançamento |
| ano | inteiro | Ano |
| trimestre | texto | Trimestre, como 2026T3 |
| mes | inteiro | Mês de 1 a 12 |
| nome_mes | texto | Nome do mês |
| ano_mes | texto | Mês no formato AAAA-MM |
| semana_iso | texto | Semana ISO, como 2026-S52 |
| dia | inteiro | Dia do mês |
| dia_semana | inteiro | 0 é segunda e 6 é domingo |
| nome_dia | texto | Nome do dia |
| fim_de_semana | inteiro | 1 se sábado ou domingo |
| dia_util | inteiro | 1 se dia útil no Brasil |
| dia_util_do_mes | inteiro | Ordem do dia útil no mês |
| dias_uteis_no_mes | inteiro | Total de dias úteis do mês |
| dias_uteis_restantes | inteiro | Dias úteis que faltam no mês |
| feriado | texto | Nome do feriado nacional |
| evento_varejo | texto | Data comercial, como Black Friday |
| realizado | inteiro | 1 se o dia já tem dado real |


### dim_produto

86 produtos de Brastemp e Consul com categoria, fábrica, cubagem, peso e preço de referência do site (dez/2026). (100 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| produto_id | inteiro | Chave do produto |
| sku | texto | Modelo |
| descricao | texto | Descrição |
| marca | texto | Brastemp ou Consul |
| categoria | texto | Uma das 6 categorias |
| subcategoria | texto | Família do produto |
| fabrica | texto | Fábrica de origem |
| preco_consumidor_ref | decimal | Preço no site da marca em dez/2026, R$ |
| dcm_alvo | decimal | DCM de referência do produto |
| cubagem_m3 | decimal | Volume embalado, m3 (estimado) |
| peso_kg | decimal | Peso, kg (estimado) |


### dim_categoria

As 6 categorias com fábrica, faixa de DCM, frete por m3 e cobertura alvo. Um filtro só para todas as tabelas por categoria. (7 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| categoria | texto | Uma das 6 categorias |
| ordem | inteiro | Ordem de exibição |
| fabrica | texto | Fábrica de origem |
| dcm_minima | decimal | Piso da faixa de DCM |
| dcm_maxima | decimal | Teto da faixa de DCM |
| frete_m3 | decimal | Frete de referência, R$ por m3 |
| cobertura_alvo_dias | inteiro | Cobertura de estoque desejada, dias |


### dim_marca

Brastemp e Consul. (2 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| marca | texto | Brastemp ou Consul |
| ordem | inteiro | Ordem de exibição |


### dim_insumo

Os 6 insumos, com a commodity que segue, a elasticidade ao dólar e o peso do preço ao produtor do IBGE. (6 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| insumo | texto | Insumo |
| commodity | texto | Commodity da fórmula de contrato |
| elasticidade_commodity | decimal | Quanto o insumo sobe para cada 1% da commodity |
| elasticidade_dolar | decimal | Quanto o insumo sobe para cada 1% do dólar |
| elasticidade_ipca | decimal | Quanto o insumo sobe para cada 1% do IPCA |
| preco_ao_produtor | texto | Série do IBGE usada junto com a fórmula |
| peso_preco_ao_produtor | decimal | Peso da série do IBGE no índice |


### dim_cliente

27 clientes com grupo econômico, canal, prazo e limite de partida (o limite de cada dia está no contas a receber). (28 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| cliente_id | inteiro | Chave do cliente |
| cliente | texto | Nome do cliente |
| grupo_economico | texto | Grupo a que pertence |
| canal | texto | Canal de venda |
| prazo_dias | inteiro | Prazo médio de recebimento, dias |
| incentivo_medio | decimal | Verba e desconto médios sobre a tabela |
| limite_credito_mi | inteiro | Limite de crédito, R$ milhões |


### dim_canal

Os 6 canais de venda. (6 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| canal | texto | Canal de venda |
| descricao | texto | Descrição |
| ordem | inteiro | Ordem de exibição |


### dim_uf

27 estados com região e parte da demanda (renda e varejo do IBGE). (27 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| uf | texto | Sigla do estado |
| estado | texto | Nome do estado |
| regiao | texto | Região |
| parte_demanda_pct | decimal | Parte da demanda nacional, % |


### dim_conta

Plano de contas do P&L com o código equivalente das demonstrações da CVM. (32 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| conta_id | inteiro | Chave da conta |
| conta | texto | Nome da conta |
| grupo | texto | Grupo da conta |
| tipo | texto | Tipo |
| ordem | inteiro | Ordem de exibição |
| codigo_cvm | texto | Código da conta na CVM |


### dim_agente

Os 10 agentes de finanças, os 4 executivos que avaliam e a quem cada um reporta. (14 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| agente_id | texto | Agente dono |
| agente | texto | Nome do agente |
| nivel | inteiro | Nível no organograma |
| reporta_a | texto | Agente a quem reporta |
| valida | texto | Agente que confere o trabalho |
| missao | texto | Missão |
| cadencia | texto | Frequência dos rituais |


### dim_evento

Fatos que mexem na história: recuperação judicial, enchente, reajuste de preço. (16 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| evento_id | texto | Chave do evento |
| inicio | data | Início |
| fim | data | Fim |
| escopo | texto | O que o evento afeta |
| chave | texto | Cliente, categoria ou estado afetado |
| multiplicador_receita | decimal | Fator sobre a venda |
| ajuste_dcm_pp | decimal | Ajuste de DCM em pontos percentuais |
| afeta_total | inteiro | 1 se muda o total e 0 se só redistribui |
| tipo | texto | Tipo |
| descricao | texto | Descrição |
| fonte | texto | De onde veio |


## Governança


### log_execucoes

Cada rodada da rotina: quando, até que dia, quantas linhas, se o passado ficou intacto. (17 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| rodada | texto | Data e hora da rodada |
| data_base | texto | Último dia carregado |
| dias_novos | inteiro | Dias que entraram na rodada |
| linhas_de_venda | inteiro | Linhas em fato_vendas |
| passado | texto | intacto ou revisado |
| avisos | texto | Alertas de fonte ou regra |
| assinatura | texto | Impressão digital das vendas até a data base |
| segundos | decimal | Duração |


### log_validacoes

Resultado das 26 regras em cada rodada. (432 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| rodada | texto | Data e hora da rodada |
| data_base | texto | Último dia carregado |
| regra_id | texto | Chave da regra |
| agente_id | texto | Agente dono |
| regra | texto | Regra |
| resultado | texto | O que foi encontrado |
| criterio | texto | Limite aceito |
| status | texto | aprovado, atenção ou reprovado |


### log_reunioes

Atas: tema, constatação, decisão, dono e prazo. (516 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| ata_id | texto | Chave da ata |
| data_reuniao | texto | Data da reunião |
| tipo | texto | Tipo |
| item | inteiro | Ordem do item |
| tema | texto | Tema |
| constatacao | texto | O que os números mostraram |
| decisao | texto | O que foi decidido |
| responsavel_id | texto | Agente responsável |
| prazo | texto | Prazo |
| origem | texto | rotina ou montagem |
