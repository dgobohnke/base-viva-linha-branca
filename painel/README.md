# Painel executivo: definição e guia

**No ar:** https://dgobohnke.github.io/base-viva-linha-branca/painel/ · refeito todo dia · valores fictícios

Este é o painel de referência do projeto. Quem abre, mesmo sem conhecer a empresa, precisa sair em três minutos com três respostas.

## As três perguntas

| Pergunta | A frase que responde | O que prova a frase |
|---|---|---|
| **1. O que é o negócio** | Quanto vende, o que sobra e de onde vem | Prateleira de categorias com foto do líder de vendas e o que sobra de cada R$ 100; Brastemp e Consul, com logo, receita e margem; para onde vai cada R$ 100; mapa do Brasil com faturamento (círculo) e margem bruta ou DCM (cor); clientes com ícone, orçado e saldo a receber |
| **2. Como está a performance** | Quanto a margem ficou longe do orçado e por quê | Receita e DCM mês a mês contra o orçado; ponte da DCM; dólar, resinas, aço, cobre e alumínio; matriz de cartões por categoria, tipo e produto contra canal ou cliente |
| **3. Como fechamos o ano** | Resultado, causa e o que decidir | O ano em dez linhas; ponte do EBIT; o que ainda está fora do resultado; fitas do caixa, do canal até o uso; do EBIT ao caixa; dívida ao lado do risco sacado; saldo de caixa dia a dia; três decisões |

O período escolhido muda os capítulos 1 e 2. O capítulo 3 é sempre o último ano fechado.

## Regras que não mudam

1. **A frase vem antes do gráfico** e é escrita pela base todo dia. Nenhum texto com número é digitado na página.
2. **Número grande tem unidade, período e comparação.** Sigla é explicada no toque.
3. **Um nome, um valor.** O que se chama "operação" ou "bancos e acionistas" vale o mesmo na frase, na ponte e nas fitas.
4. **Margem bruta nunca aparece sozinha onde engana.** O Norte tem a maior margem bruta e a menor DCM: por isso as duas andam juntas no mapa, na matriz e nos clientes.
5. **Decisão tem conta, dono e prazo**, com o valor de um lado e do outro quando há seguro ou condição.
6. **Se as partes não somam o todo, não publica.** `conferir()` testa receita, margem bruta e DCM por categoria, marca, canal, cliente, estado e matriz, as pontes e as fitas. Se falhar, a página fica com o último dia bom e a rotina avisa.
7. **O aviso de valores fictícios fica sempre à vista**, inclusive na gaveta de detalhe.

## Identidade visual

A ideia é uma prateleira de loja em que a etiqueta mostra o resultado, não o preço.

| Papel | Cor |
|---|---|
| Texto e fundo escuro | `#17365d` |
| Texto de apoio | `#566a85` |
| Destaque e realizado | `#1554ca` |
| Orçado | só contorno, `#8793a3` |
| Bom, sempre com ▲ | `#13693f` |
| Ruim, sempre com ▼ | `#a8123a`, carmim para não se confundir com o laranja da Brastemp |
| Brastemp e Consul | `#df4e11` e `#85cb24`, tiradas dos logos e aprovadas no teste de daltonismo |

* **Letras:** Barlow Condensed 600 nos números e títulos, Lato no texto. Nada abaixo de 12 px.
* **Marcas:** a barra na base de cada cartão diz quanto é de cada uma, com o percentual na ponta e o logo embaixo. O verde da Consul tem pouco contraste com o branco: nunca vai sem número e logo ao lado.
* **Logo da Whirlpool:** no topo e no bloco de marcas, sempre colado em "simulação não oficial" ou "valores fictícios". Nunca sozinho, na barra de navegação ou junto de um número, para a página não parecer um resultado oficial.
* **Fotos:** de frente, fundo branco, apoiadas na base, recortadas por CSS. Categoria mostra o produto que mais vendeu no período.
* **Ícones:** 24 px em moldura de 40. Arte menor que 48 px não entra: vira sigla.
* **Cor com um significado só.** Alta de dólar não é boa nem ruim, então é escrita ("subiu", "caiu"); só o efeito no resultado ganha cor.
* **Celular primeiro:** sem rolagem lateral em 390 px. A matriz e as fitas rolam dentro da própria caixa.

## Quem aprovou

Três rodadas em 01/01/2027. Na primeira, 14 avaliadores (10 agentes de finanças e 4 executivos) fizeram doze pedidos de ajuste. Publicado depois do consenso dos executivos:

| Quem avaliou | Veredito | Estrutura | Clareza | Decisão |
|---|---|---|---|---|
| CFO | Aprovado | 9 | 9 | 8 |
| VP de Controladoria e FP&A | Aprovado | 9 | 9 | 9 |
| Executivo de Commercial Finance | Aprovado | 9 | 9 | 8,5 |
| Head de Marketing e Comunicação Interna | Identidade visual aprovada, nota 9 | | | |

A Auditoria conferiu no fim as correções pedidas pelas áreas contra a base. O que mudou em cada rodada está no [livro de atas](../governanca/atas/livro-de-atas.md), reuniões R18 a R20. Os logos e as cores das marcas entraram depois, a pedido do Diego, com nova aprovação do Marketing (nota 8,5, reunião R21). Os avaliadores são agentes de IA com papel definido em `config/agentes.toml`.

## Como funciona

`motor/painel_executivo.py` lê as tabelas do dia, faz as contas e grava `json/painel_executivo.json` (valores em R$ mil). A rotina copia o arquivo para `painel/dados.json` no ramo `dados`, o GitHub Pages publica e a última etapa confere se a página pública está com o dia certo.

| Arquivo | O que faz |
|---|---|
| `index.html`, `estilo.css`, `painel.js` | A página, sem biblioteca externa |
| `kit/` | Matriz de cartões e gráfico de fitas, componentes do Diego, sem alteração |
| `marcas/` | Logos da Brastemp, da Consul e da Whirlpool, com fundo transparente |
| `mapa.json` | Malha dos estados do IBGE, já projetada |
| `inicio.html` | A página inicial do endereço público |
| `../config/imagens.csv` | Logo e cor de cada marca, endereço da foto e recorte de cada produto, domínio de cada cliente |

Para usar com outra empresa, gere um `dados.json` com a mesma estrutura: a página se adapta às categorias, canais, clientes e estados que encontrar.

## Créditos

Fotos e ícones pertencem às empresas e são carregados do endereço original: fotos das lojas oficiais das marcas, ícones dos sites dos clientes por um serviço do Google. Os logos da Brastemp, da Consul e da Whirlpool ficam em `marcas/` e servem só para identificar as marcas. Não há vínculo com a Whirlpool, a Brastemp, a Consul nem com os clientes citados.
