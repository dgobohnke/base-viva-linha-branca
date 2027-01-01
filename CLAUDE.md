# Base viva de linha branca

Base de dados simulada de uma fabricante de linha branca no Brasil, atualizada todo dia. Projeto de portfólio do Diego Carrasco Böhnke.

## Regras

* Português do Brasil. Nunca usar travessão nem hífen como separador (use vírgula, dois pontos, parênteses ou "·").
* Todo relatório, dashboard ou post que sair daqui leva o aviso de **valores fictícios**.
* O passado não muda: depois de mexer em `motor/` ou `config/`, rode `python testes/teste_passado_imutavel.py`. Mudança de premissa que altera a história é permitida, mas precisa ser dita no commit.
* Nada de senha, chave ou token no repositório.

## Como funciona

* `config/`: premissas e cadastros. É aqui que se muda a história (receita, faixas de DCM, eventos, clientes, produtos, orçamento).
* `motor/`: gera vendas, custos, P&L, caixa, balanço, estoque, relatórios e atas. Cada sorteio depende só da semente e da data, então refazer dá sempre o mesmo número.
* `atualizar.py`: a rotina do dia. `python atualizar.py --ate AAAA-MM-DD` fecha até uma data.
* `.github/workflows/atualizacao-diaria.yml`: roda às 9h47 de São Paulo. CSV, JSON e relatórios vão para o ramo `dados`; Parquet e SQLite, para a release `base-diaria`. O ramo `main` só tem código.
* `painel/`: o painel executivo público (https://dgobohnke.github.io/base-viva-linha-branca/painel/). `motor/painel_executivo.py` calcula tudo e grava `dados/json/painel_executivo.json`; a página só desenha. A definição, o guia visual e as regras de aprovação estão em `painel/README.md`.
* `.claude/agents/`: os 10 agentes de finanças e os 4 executivos que avaliam o painel. `.claude/commands/`: as reuniões.
* Os arquivos em `.claude/agents/`, `governanca/estrutura.md` e o livro de atas são gerados: edite `config/agentes.toml`, `governanca/rituais.md` ou `governanca/reunioes_montagem.toml` e rode `python -m motor.documentos`.

## Tarefas comuns

* Incluir um evento (cliente quebrou, greve, reajuste): nova linha em `config/eventos.csv`. Use `afeta_total` 1 para mudar o total e 0 para só redistribuir a venda.
* Saiu balanço novo na CVM: incluir o trimestre em `[receita.ancora]` e em `config/publicado_cvm.csv`.
* Mudar o painel: edite `motor/painel_executivo.py` (números e frases) ou `painel/` (desenho), rode `python -m motor.painel_executivo` e abra `painel/` num servidor local com `dados/json/painel_executivo.json` copiado para `painel/dados.json`. Ao mexer em CSS ou JS, aumente o `?v=N` no `index.html`. Se as partes não somarem o todo, o arquivo não é gravado.
* Entrou produto, cliente ou marca: incluir a foto, o domínio ou o logo com a cor em `config/imagens.csv`. Sem isso, a página mostra o código, a sigla ou o nome.
* Virou o ano: conferir `[orcamento.AAAA]`, `[sga]` e `[caixa] capex` no `premissas.toml`. Sem isso, valem as regras padrão.
