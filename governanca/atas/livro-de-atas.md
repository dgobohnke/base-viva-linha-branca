# Livro de atas da montagem

Reuniões para decidir, testar e corrigir a base, conduzidas pelo Claude nos papéis dos agentes, a partir de 31/12/2026. Os números são os que a base mostrou em cada etapa. A auditoria da R13 foi feita por três agentes separados, que não participaram da montagem.

> Valores da empresa são fictícios.


## R01 · O que é faturamento e o que a base precisa entregar

31/12/2026 · CFO Brasil, Controladoria, FP&A, Fiscal, Auditoria e Controles

**Pauta.** Dizer o que significa faturamento de R$ 10 bi, o que é DCM e quais demonstrações precisam nascer todo dia.

**O que os números mostraram.** A controladora Whirlpool S.A. publicou receita líquida de R$ 10,46 bi em 2024 e R$ 10,42 bi em 2025, e 96% dos clientes a receber são do Brasil. Com impostos e verbas, o mesmo volume soma R$ 14,5 bi de receita bruta.


**Debate.**

* Fiscal: Se R$ 10 bi for a nota com imposto, a líquida cai para perto de R$ 7,6 bi e não bate com nada publicado.
* FP&A: Como receita líquida, a régua pública cai em cima dos R$ 10 bi.
* Auditoria e Controles: Aceito, desde que a bruta também esteja na base para quem quiser ver a nota cheia.


**Decisões.**

* Faturamento é receita líquida, só Brasil, perto de R$ 10 bi por ano. Receita bruta, verbas e impostos ficam em colunas próprias. (dono: Controladoria)
* Margem bruta é receita líquida menos materiais e manufatura. DCM desconta também logística e garantia. (dono: Controladoria)
* Todo relatório leva o aviso de valores fictícios. (dono: Auditoria e Controles)


## R02 · Fontes públicas

31/12/2026 · Dados e BI, FP&A, Finanças de Suprimentos, Auditoria e Controles

**Pauta.** Escolher de onde vem cada âncora real e quais fontes a rotina diária pode usar sem risco de parar.

**O que os números mostraram.** Entraram: demonstrações trimestrais da CVM (187 números de 2024 a 2026), IBGE (comércio, renda e varejo por estado, preço ao produtor), Banco Central (dólar, Selic, IPCA e Focus), FRED (petróleo, minério, cobre e alumínio) e 258 anúncios das lojas das marcas. O site de documentos da CVM recusou o acesso automático e não foi contornado: ficaram os dados abertos.


**Debate.**

* Auditoria e Controles: E se uma fonte cair?
* Dados e BI: O custo usa o mercado de 60 a 90 dias atrás. Uma fonte pode ficar semanas fora do ar sem mexer em número publicado.


**Decisões.**

* A rotina diária lê só Banco Central, FRED e IBGE. Se uma falhar, repete o último valor e registra o aviso no log. (dono: Dados e BI)
* Os números da CVM ficam lado a lado com os simulados em fato_demonstracoes_trimestrais. (dono: Controladoria)


## R03 · O que acompanhar e o que deixar de fora

31/12/2026 · CFO Brasil, FP&A, Tesouraria e Crédito, Finanças de Suprimentos, Custos Industriais e Logística, Finanças Comerciais, Dados e BI

**Pauta.** Cortar a lista de desejos antes de construir.

**O que os números mostraram.** Regra usada: entra o que muda uma decisão de receita, margem ou caixa, tem dono e nasce todo dia sem mão humana. Nove temas passaram e sete ficaram de fora.


**Debate.**

* Finanças Comerciais: Eu queria o preço do concorrente todo dia.
* Dados e BI: Depende de coletar site de terceiro sem autorização. Fica fora até existir fonte.
* Custos Industriais e Logística: Venda loja a loja multiplicaria a base por cem e não muda nenhuma decisão da fábrica.


**Decisões.**

* Vale a lista de governanca/rituais.md, com frequência e dono de cada tema. (dono: CFO Brasil)
* Exportação, purificadores, adegas e bebidas ficam de fora. (dono: Finanças Comerciais)


## R04 · Produtos e categorias

31/12/2026 · Finanças Comerciais, Custos Industriais e Logística, Dados e BI

**Pauta.** Encontrar os principais produtos e encaixar cada um nas seis categorias.

**O que os números mostraram.** Dos 258 anúncios saíram 86 modelos: 43 Brastemp e 43 Consul. São 25 de refrigeração, 22 de cocção, 17 de lavanderia, 10 micro-ondas, 7 de air treatment e 5 lava-louças. Cada um com preço do site, DCM alvo, cubagem e peso.


**Debate.**

* Finanças Comerciais: Lava-louças só existe em Brastemp e ar-condicionado só em Consul. O cadastro precisa respeitar isso.
* Custos Industriais e Logística: Lava-louças, micro-ondas e air treatment saem de Manaus: imposto, frete e margem são outros.


**Decisões.**

* 86 produtos em 6 categorias, com a fábrica de origem em cada um. (dono: Finanças Comerciais)
* DCM alvo é por produto: entrada de linha perto do piso da faixa, premium perto do teto. (dono: Finanças Comerciais)


## R05 · Clientes, canais e estados

31/12/2026 · Finanças Comerciais, Tesouraria e Crédito, FP&A

**Pauta.** Definir a carteira de clientes e repartir a venda por estado.

**O que os números mostraram.** São 27 clientes em 6 canais e 27 estados. Na receita de 2026, Magazine Luiza pesa 15,5%, Compra Certa 10,9%, Casas Bahia 9,4% e Mercado Livre 8,7%. São Paulo fica com 27,9%, Minas com 10,3% e Rio com 8,0%.


**Debate.**

* Tesouraria e Crédito: Via Varejo hoje é o Grupo Casas Bahia. Tratar como dois clientes independentes esconderia a concentração de risco.
* Finanças Comerciais: Então Casas Bahia e Ponto entram como duas bandeiras do mesmo grupo.
* FP&A: Não existe receita da empresa por estado publicada. A saída é a média entre massa de renda e receita do varejo, do IBGE.


**Decisões.**

* Cada rede vende só nos estados onde atua, e a soma bate com a parte de cada estado na demanda. (dono: Finanças Comerciais)
* Limite e prazo são por cliente; a concentração é medida por grupo econômico. (dono: Tesouraria e Crédito)


## R06 · Sazonalidade

31/12/2026 · FP&A, Finanças Comerciais, Custos Industriais e Logística

**Pauta.** Pôr no calendário Black Friday, Dia das Mães, férias e verão, e separar o pico da indústria do pico da loja.

**O que os números mostraram.** Na receita de 2025, novembro fica 24% acima da média e outubro 17%, porque o varejo compra antes da Black Friday. Lava-louças e micro-ondas sobem cerca de 20% em abril, na compra para o Dia das Mães; na loja, a venda das três semanas antes da data fica 48% e 38% acima da média. Lavanderia sobe 9% em junho e julho. Ar-condicionado vai de 0,47 da média em maio a 1,62 em novembro.


**Debate.**

* Finanças Comerciais: A fábrica vende de 1 a 6 semanas antes de o consumidor comprar. O pico da indústria não é o da loja.
* Custos Industriais e Logística: E em dezembro tem férias coletivas: a produção para no dia 21 e volta em 5 de janeiro.


**Decisões.**

* O consumidor segue o IBGE e as datas do varejo; a rede antecipa a compra de 7 a 42 dias; a venda direta fatura no dia. (dono: FP&A)
* Venda ao consumidor e estoque no canal ganham tabela própria, por semana. (dono: Finanças Comerciais)


## R07 · Dólar, commodities e custo direto

31/12/2026 · Finanças de Suprimentos, Custos Industriais e Logística, FP&A, Auditoria e Controles

**Pauta.** Provar com dado público a correlação entre dólar, commodities e custo, e decidir o atraso.

**O que os números mostraram.** Comparação do preço ao produtor do IBGE com o mercado, de dezembro de 2018 a outubro de 2026: dólar, minério e IPCA explicam 80% do preço do aço com 3 meses de atraso; dólar e petróleo explicam 72% do preço das resinas com 1 mês. Na base, 10% a mais no dólar pesam perto de R$ 346 mi por ano em materiais.


**Debate.**

* Finanças de Suprimentos: O material que sai do estoque hoje foi comprado há dois ou três meses. O custo precisa carregar esse atraso.
* Auditoria e Controles: Correlação medida em uma categoria só não prova nada. Quero o teste nas seis.
* Finanças de Suprimentos: Feito nas seis: a menor correlação é 0,88, em refrigeração.


**Decisões.**

* O custo usa a média de mercado de 60 a 90 dias atrás. Aço e resinas são metade fórmula de contrato, metade preço ao produtor do IBGE. (dono: Finanças de Suprimentos)
* O índice de custo em formação mostra o que o mercado de hoje vai levar ao P&L em 60 a 90 dias. (dono: Finanças de Suprimentos)


## R08 · Calibragem de margem e custo

31/12/2026 · Controladoria, Custos Industriais e Logística, Finanças Comerciais, Auditoria e Controles

**Pauta.** Encaixar a DCM nas faixas pedidas e a divisão do custo total em 70, 7, 5 e 15.

**O que os números mostraram.** Os quatro pesos somam 97%. Na primeira rodada, logística deu 4,7% e manufatura 6,9%. Depois do ajuste, os últimos 12 meses ficam em materiais 70,1%, manufatura 7,1%, logística 5,0%, garantia 3,0% e despesas 14,8%. DCM mensal desde 2024: refrigeração de 22,8% a 26,7%, lavanderia de 10,2% a 13,7%, cocção de 5,4% a 8,7%, lava-louças de 4,6% a 8,5%, micro-ondas de 3,0% a 6,4% e air treatment de 1,1% a 5,7%.


**Debate.**

* Custos Industriais e Logística: Os 3% que faltam são garantia e assistência técnica. É custo direto e nunca some em linha branca.
* Controladoria: Com despesas em 15% do custo, o EBIT normal fica entre 2% e 3% da receita, abaixo do publicado. Precisa estar escrito.


**Decisões.**

* Garantia e assistência técnica entram como os 3% que faltavam. (dono: Custos Industriais e Logística)
* Categoria fora da faixa de DCM no mês vira alerta no log (regra V09). Só erro de conta ou de integridade bloqueia a publicação. (dono: Auditoria e Controles)
* O relatório explica por que o EBIT simulado é menor que o publicado. (dono: Controladoria)


## R09 · Caixa, crédito e balanço

31/12/2026 · Tesouraria e Crédito, Controladoria, Auditoria e Controles

**Pauta.** Fazer P&L, caixa e balanço contarem a mesma história, com tamanho parecido com o publicado.

**O que os números mostraram.** A primeira versão tinha R$ 2,64 bi a receber em dezembro de 2023, contra R$ 1,75 bi publicados, e a dívida não se mexia. Depois dos ajustes, o terceiro trimestre de 2026 fecha com estoques de R$ 1,29 bi (publicado 1,24), fornecedores de R$ 3,68 bi (publicado 3,63) e patrimônio de R$ 1,81 bi (publicado 1,95).


**Debate.**

* Tesouraria e Crédito: O risco sacado passa de R$ 2,3 bi. Quem olhar só a dívida bancária acha que a empresa quase não deve.
* Controladoria: Então fornecedor vira tabela diária e o risco sacado vira indicador.


**Decisões.**

* Caixa mínimo de R$ 950 mi, alvo de R$ 1,1 bi e teto de R$ 1,35 bi: abaixo do mínimo capta no mesmo dia, acima do teto amortiza. (dono: Tesouraria e Crédito)
* P&L, caixa e balanço nascem dos mesmos lançamentos e o balanço fecha todos os dias. (dono: Controladoria)


## R10 · Orçamento e projeção

31/12/2026 · FP&A, CFO Brasil, Finanças de Suprimentos

**Pauta.** Dar ao orçado as premissas que existiam na época e refazer a projeção do ano a cada fechamento.

**O que os números mostraram.** Câmbio do orçado, pelo Focus do fim do ano anterior: 5,00 em 2024, 6,00 em 2025, 5,50 em 2026 e 5,55 em 2027. O orçado de 2026 pede R$ 10,4 bi; até 30 de dezembro o ano soma R$ 9,80 bi, depois da recuperação judicial da Casas Bahia.


**Debate.**

* CFO Brasil: Meta que joga o crescimento todo no último trimestre não é meta.
* FP&A: A curva passou a usar 70% do ano anterior. O crescimento pedido em 2026 fica entre 2,0% e 4,9% por trimestre.


**Decisões.**

* Orçado por produto, cliente e estado, com campanhas e férias coletivas já previstas. (dono: FP&A)
* Em cada fechamento, os meses que faltam são projetados pelo orçado corrigido com o desvio dos últimos 3 meses. (dono: FP&A)


## R11 · Impostos e a virada da CBS

31/12/2026 · Fiscal, Controladoria, Dados e BI

**Pauta.** Passar da receita bruta para a líquida e preparar a troca de tributos de amanhã.

**O que os números mostraram.** No primeiro semestre de 2025, as verbas foram 9,0% e os impostos 23,8% da nota, segundo o ITR; a base fica em 23,7%. Em 1º de janeiro de 2027 saem PIS e Cofins e entram CBS de 10,4% e IBS de 0,1%, com IPI zerado fora da Zona Franca.


**Debate.**

* Dados e BI: A troca acontece no segundo dia de operação da rotina. Não dá para depender de alguém lembrar.
* Fiscal: O regime é escolhido pela data da nota. E a regra V14 reprova o dia se os dois se misturarem.


**Decisões.**

* Imposto por linha de venda, com ICMS por estado e tratamento próprio para Manaus. (dono: Fiscal)
* O cálculo é simplificado e o relatório avisa que não serve para fins fiscais. (dono: Fiscal)


## R12 · Teste do futuro

31/12/2026 · Auditoria e Controles, Dados e BI, FP&A

**Pauta.** Garantir que o dia novo entra sem quebrar a rotina e sem mudar o passado.

**O que os números mostraram.** A base foi levada até julho de 2027 com mercado inventado e refeita como se fosse vista em 8 datas diferentes: o passado saiu idêntico em todas. Um evento cadastrado para 13 de fevereiro não mexeu em nada antes dele.


**Debate.**

* Dados e BI: A primeira tentativa quebrou em 1º de janeiro: o mês começa em feriado. Corrigido.
* Auditoria e Controles: Também achei R$ 38 de diferença no caixa de 5 de janeiro: a compra de material olhava um custo ainda não divulgado.
* Dados e BI: Agora o plano usa só o custo do dia. A diferença zerou.
* Auditoria e Controles: E a faixa de DCM reprovava o dia 1º, que só tem venda digital. Travaria a rotina na primeira semana. Regra de faixa passou a avisar, sem bloquear.


**Decisões.**

* Número publicado não muda. A rotina compara a impressão digital das vendas em toda rodada. (dono: Dados e BI)
* Mudar premissa é permitido, mas o log marca o passado como revisado. (dono: Auditoria e Controles)


## R13 · Auditoria independente

31/12/2026 · Auditoria e Controles, CFO Brasil, Controladoria, FP&A, Tesouraria e Crédito, Finanças de Suprimentos, Custos Industriais e Logística, Finanças Comerciais

**Pauta.** Receber o parecer de três auditores que não participaram da montagem.

**O que os números mostraram.** Balanço, P&L e caixa fecharam na conta deles. A lógica de negócio, não: foram 24 apontamentos, 8 por auditor, vários repetidos. Todos os erros foram corrigidos antes de ligar a rotina.


**Debate.**

* Tesouraria e Crédito: A Casas Bahia comprava a prazo em plena recuperação judicial e o farol de vencidos melhorava no dia do calote. Agora o saldo congelado fica na carteira, com provisão, a venda nova começa com pagamento antecipado e o indicador salta de 3,1% para 28,8%.
* Finanças Comerciais: A Black Friday subia a margem. Agora existe desconto, e a DCM da venda direta cai de 6,6 a 7,2 pontos na semana.
* Custos Industriais e Logística: O frete seguia o preço: um cooktop pagava o dobro de um fogão. Agora segue a cubagem: R$ 4 contra R$ 24.
* Finanças de Suprimentos: A matéria-prima batia recorde com a fábrica parada. A compra passou a seguir o plano de produção, e o estoque cai de R$ 796 mi em novembro para R$ 691 mi em dezembro.
* Controladoria: Folha e depreciação da fábrica caíam pela metade em dezembro. Viraram custo fixo, e a ociosidade aparece no resultado.


**Decisões.**

* Corrigir tudo antes de ligar a rotina: depois disso o passado não muda mais. (dono: CFO Brasil)
* Cinco regras novas, V21 a V25, impedem que esses erros voltem. São 25 no total. (dono: Auditoria e Controles)
* A semana compara com a mesma semana ISO do ano anterior. (dono: FP&A)
* Imposto de renda sobre prejuízo vira ativo diferido, não passivo negativo. (dono: Controladoria)
* Todo fato ganhou data e existem cadastros de categoria, marca e insumo: um filtro serve para o dashboard inteiro. (dono: Dados e BI)


## R14 · Relatórios e rituais

31/12/2026 · CFO Brasil, FP&A, Finanças Comerciais, Auditoria e Controles

**Pauta.** Aprovar o formato dos relatórios diário, semanal e mensal e das atas.

**O que os números mostraram.** Foram gerados 78 relatórios: 30 diários, 13 semanais e 35 mensais. Na primeira versão, a ata de agosto de 2026 não citava a Casas Bahia. Agora ela mostra EBIT negativo de R$ 244,9 mi, dos quais R$ 241,4 mi são a provisão do grupo.


**Debate.**

* CFO Brasil: Relatório que não diz a causa não serve para reunião.
* Auditoria e Controles: Ata de reunião em domingo também não.


**Decisões.**

* A ata lê os fatos cadastrados, abre o desvio por cliente e sai com decisão, dono e prazo. (dono: FP&A)
* Diária só em dia útil, semanal na segunda e mensal no 3º dia útil. As atas de datas passadas dizem que foram geradas na carga inicial. (dono: Auditoria e Controles)


## R15 · Entrada em operação

31/12/2026 · Dados e BI, Auditoria e Controles, CFO Brasil

**Pauta.** Ligar a rotina diária.

**O que os números mostraram.** Ensaio da rotina com dois dias seguidos em ambiente limpo: 83 segundos na primeira carga e 68 no dia seguinte, com o passado intacto, 25 de 25 regras aprovadas e só 0,1 MB novo para enviar.


**Decisões.**

* A rotina roda às 9h47 no GitHub. CSV, JSON e relatórios vão para o ramo dados; Parquet e SQLite, para a release base-diaria. (dono: Dados e BI)
* Se uma regra que bloqueia falhar, o dia não é publicado, os dashboards continuam com o dia anterior e o GitHub abre um aviso. Há nova tentativa às 12h47. (dono: Auditoria e Controles)
* Próximo passo: os dashboards. (dono: CFO Brasil)


## R16 · Primeiras rodadas reais no GitHub

31/12/2026 · Dados e BI, Auditoria e Controles, CFO Brasil

**Pauta.** Ver a rotina funcionar fora do ambiente de montagem e corrigir o que só aparece na vida real.

**O que os números mostraram.** Nove rodadas em 31 de dezembro: oito publicaram e uma caiu. A base feita no GitHub saiu idêntica à da montagem, com a mesma impressão digital, e o passado ficou intacto em todas.


**Debate.**

* Dados e BI: A que caiu foi um erro do próprio GitHub ao trocar um arquivo. E o Banco Central responde erro quando o IPCA do mês ainda não saiu, o que virava alarme falso.
* Auditoria e Controles: Então falha de fonte e dado que ainda não existe precisam ser coisas diferentes no log.


**Decisões.**

* Publicar primeiro o que os dashboards leem, repetir cada envio até 5 vezes e trocar só o arquivo que mudou. (dono: Dados e BI)
* Período sem dado no Banco Central não conta como falha. Falha de verdade mostra o código da resposta. (dono: Dados e BI)
* Se a rotina cair, o GitHub abre um aviso, e a rodada seguinte que der certo fecha o aviso sozinha. (dono: Auditoria e Controles)


## R17 · Volume de peças e ranking público de produtos

01/01/2027 · Finanças Comerciais, Custos Industriais e Logística, Dados e BI, VP de Controladoria e FP&A

**Pauta.** O Diego pediu de 600 mil a 900 mil peças por mês, com reposição, e os principais produtos definidos por bases abertas.

**O que os números mostraram.** Antes: de 512 mil a 850 mil peças por mês, sem reposição. Depois: de 611 mil a 897 mil, com média de 178 mil peças de reposição. Receita de 2026 em R$ 9,80 bi, 26 de 26 regras aprovadas e passado intacto no teste.


**Debate.**

* Finanças Comerciais: Seis lojas publicam o catálogo por ordem de mais vendidos. A BRM46 é a primeira na loja da marca e em geladeiras no Mercado Livre, e na base era a segunda.
* Custos Industriais e Logística: Só somar as peças de reposição passaria de 1 milhão no quarto trimestre de 2024. A receita por unidade estava baixa: o lojista ficava com perto de 30%, quando o usual é algo perto de 18%.
* VP de Controladoria e FP&A: A receita total continua presa aos trimestres publicados. Muda a história inteira da base, então precisa ficar escrito.


**Decisões.**

* Incluir a categoria Peças de reposição, com 14 itens, e a Rede autorizada como cliente. Margem de contribuição de 30% a 45% é premissa. (dono: Custos Industriais e Logística)
* Peso de cada produto: 60% ordem pública de mais vendidos, 40% premissa anterior. Em ar-condicionado, 20%, porque em janeiro o split esgota nas lojas. (dono: Finanças Comerciais)
* Receita líquida por unidade passa de 58,5% para 66% do preço de site. O frete por metro cúbico sobe junto para continuar em 5% do custo. (dono: Custos Industriais e Logística)
* Criar a regra V26: volume mensal entre 600 mil e 900 mil peças. (dono: Dados e BI)


## R18 · Como deve ser o painel executivo de referência

01/01/2027 · CFO, VP de Controladoria e FP&A, Executivo de Commercial Finance, Head de Marketing e Comunicação Interna

**Pauta.** Definir um painel que responda o que é o negócio, como está a performance e como fechamos o ano.

**O que os números mostraram.** Pedido do Diego: painel bonito e profissional, faturamento e margem bruta no mapa do Brasil, fluxo de caixa em fitas, categorias e produtos contra cliente e canal em matriz de cartões, fotos reais dos produtos e ícones das empresas.


**Debate.**

* CFO: Cada capítulo abre com uma frase que tem número. Mapa só com margem bruta engana: o Norte tem a maior margem bruta e a menor DCM.
* VP de Controladoria e FP&A: Dívida líquida zero não é dívida zero: o risco sacado precisa ficar ao lado. E diferença de EBIT vai em reais, nunca em percentual.
* Executivo de Commercial Finance: A matriz começa por canal. Orçado por cliente e categoria não existe na base, então ali a comparação é com o ano anterior.
* Head de Marketing e Comunicação Interna: A ideia visual é uma prateleira de loja em que a etiqueta mostra o resultado, não o preço.


**Decisões.**

* Três capítulos, um por pergunta, com placar no topo e três decisões no fim, cada uma com conta, dono e prazo. (dono: CFO)
* Guia visual com paleta testada para contraste e daltonismo, fotos das lojas oficiais e sigla quando o ícone não tem qualidade. (dono: Head de Marketing e Comunicação Interna)
* Aviso de valores fictícios sempre à vista. (dono: Head de Marketing e Comunicação Interna)


## R19 · Primeira avaliação do painel

01/01/2027 · CFO Brasil, Controladoria, FP&A, Tesouraria e Crédito, Finanças de Suprimentos, Fiscal, Custos Industriais e Logística, Finanças Comerciais, Dados e BI, Auditoria e Controles, CFO, VP de Controladoria e FP&A, Executivo de Commercial Finance, Head de Marketing e Comunicação Interna

**Pauta.** Cada área confere os números da sua parte e os executivos avaliam estrutura e identidade visual.

**O que os números mostraram.** Duas aprovações (FP&A e Auditoria) e doze pedidos de ajuste. Os totais batiam com a base; os problemas estavam na leitura e em contas das decisões.


**Debate.**

* Finanças de Suprimentos: O custo novo não começa em março. O mercado dos últimos 90 dias já definiu janeiro e fevereiro. E quem puxa é o dólar, não a resina.
* Tesouraria e Crédito: Repetindo 2025, o caixa fura o mínimo em 20 de março. Linha de reserva para 31 de março chega tarde.
* CFO Brasil: Em 2025 entrou um empréstimo no meio do caminho. Sem ele, a falta é de R$ 240 mi, não de R$ 192 mi.
* Finanças Comerciais: Ao escolher 2025, o saldo a receber continuava o de 2026.
* Head de Marketing e Comunicação Interna: Seta vermelha para cima e verde para baixo confunde. Alta de dólar se escreve, não se pinta.


**Decisões.**

* Um nome, um valor: operação, bancos e recuperação judicial valem o mesmo na frase, na ponte e nas fitas. (dono: VP de Controladoria e FP&A)
* DCM em todo cartão da matriz, com contorno onde se vende sem ganhar. (dono: Executivo de Commercial Finance)
* A base do dia sai mesmo se o painel falhar, e a rotina confere a página pública no fim. (dono: Dados e BI)
* Quando a história da base muda, todos os relatórios são refeitos. Os de dezembro ainda tinham números antigos. (dono: Auditoria e Controles)


## R20 · Consenso sobre o painel

01/01/2027 · Auditoria e Controles, CFO, VP de Controladoria e FP&A, Executivo de Commercial Finance, Head de Marketing e Comunicação Interna

**Pauta.** Segunda e terceira rodadas de avaliação, até todos aprovarem.

**O que os números mostraram.** Na segunda rodada, os quatro executivos ainda pediram ajuste. Na terceira, todos aprovaram: CFO (9, 9 e 8), VP de Controladoria e FP&A (9, 9 e 9), Executivo de Commercial Finance (9, 9 e 8,5) em estrutura, clareza e decisão, e Head de Marketing com nota 9 para a identidade visual.


**Debate.**

* Executivo de Commercial Finance: A seta ficava embaixo da DCM e parecia falar dela. Em cinco das oito setas verdes, a DCM estava abaixo do orçado.
* CFO: 240 menos 220 dá 20, e a tela dizia 64. Falta dizer que os 64 são de antes do seguro.
* VP de Controladoria e FP&A: O orçamento de 2027 já prevê R$ 215 mi dos R$ 252 mi de custo novo. Sem isso, a decisão parece maior do que é.
* Head de Marketing e Comunicação Interna: Nome e ícone reais com recuperação judicial pedem fonte e data na tela.
* Auditoria e Controles: No Norte é o frete que pesa. A garantia pesa até menos que no resto do país.


**Decisões.**

* Publicar. O desvio fica colado no valor que ele compara, e a DCM abaixo de 2% é escrita como baixa. (dono: Executivo de Commercial Finance)
* O painel só é gravado se categoria, marca, canal, cliente, estado, matriz, pontes, fitas e quadro do ano somarem o todo. (dono: Auditoria e Controles)
* Fato público sobre empresa real leva fonte e data. O resto é dito como simulado. (dono: Head de Marketing e Comunicação Interna)


## R21 · Logos e cores das marcas

01/01/2027 · Head de Marketing e Comunicação Interna

**Pauta.** Pedido do Diego: usar o logo e a cor de cada marca e deixar claro o que são as barrinhas na base dos cartões.

**O que os números mostraram.** Cores tiradas dos logos enviados: Brastemp #df4e11 e Consul #85cb24. O vermelho de ruim se confundia com o laranja e virou carmim. Números do bloco de marcas conferidos contra a base. Identidade visual aprovada de novo, nota 8,5, com dois acertos feitos antes de publicar.


**Debate.**

* Head de Marketing e Comunicação Interna: A barra agora se explica sozinha: percentual, cor e logo no próprio cartão.
* Head de Marketing e Comunicação Interna: O logo da Brastemp no cartão mal se lê. Precisa ter a largura do da Consul.
* Head de Marketing e Comunicação Interna: Na frase da Whirlpool, dizer só fictícios não basta. A receita é ancorada em balanços públicos, e isso precisa estar escrito.


**Decisões.**

* Cada cartão tem um pé branco com a parte de cada marca. Produto, que é de uma marca só, leva o logo ao lado do nome. (dono: Head de Marketing e Comunicação Interna)
* O logo da Whirlpool não vai no topo, para a página não parecer um resultado oficial. Fica só na frase que diz que os valores não são da companhia. (dono: Head de Marketing e Comunicação Interna)
* Revisto no mesmo dia, a pedido do Diego: o logo da Whirlpool também abre a página, colado em simulação não oficial. Nunca aparece sozinho. (dono: Head de Marketing e Comunicação Interna)
* Bloco novo no capítulo 1: com que marcas vendemos. (dono: Head de Marketing e Comunicação Interna)
