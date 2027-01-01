"""O que é cada tabela e cada coluna. Vira o catálogo e o dicionário publicados com a base."""

TABELAS = {
    "dim_calendario": ("Cadastro", "Um dia por linha: feriado, dia útil, semana, evento do varejo. Ligue as datas de todos os fatos aqui."),
    "dim_produto": ("Cadastro", "86 produtos de Brastemp e Consul com categoria, fábrica, cubagem, peso e preço de referência do site (dez/2026)."),
    "dim_cliente": ("Cadastro", "27 clientes com grupo econômico, canal, prazo e limite de partida (o limite de cada dia está no contas a receber)."),
    "dim_canal": ("Cadastro", "Os 6 canais de venda."),
    "dim_categoria": ("Cadastro", "As 6 categorias com fábrica, faixa de DCM, frete por m3 e cobertura alvo. Um filtro só para todas as tabelas por categoria."),
    "dim_marca": ("Cadastro", "Brastemp e Consul."),
    "dim_insumo": ("Cadastro", "Os 6 insumos, com a commodity que segue, a elasticidade ao dólar e o peso do preço ao produtor do IBGE."),
    "dim_uf": ("Cadastro", "27 estados com região e parte da demanda (renda e varejo do IBGE)."),
    "dim_conta": ("Cadastro", "Plano de contas do P&L com o código equivalente das demonstrações da CVM."),
    "dim_agente": ("Cadastro", "Os 10 agentes de finanças, os 4 executivos que avaliam e a quem cada um reporta."),
    "dim_evento": ("Cadastro", "Fatos que mexem na história: recuperação judicial, enchente, reajuste de preço."),
    "fato_vendas": ("Diário", "O detalhe de tudo: dia, produto, cliente e estado, da receita bruta à DCM."),
    "fato_resumo_diario": ("Diário", "Comece por aqui. Real e Orçado por dia, categoria, marca e canal."),
    "fato_resumo_90_dias": ("Diário", "Versão leve do resumo diário, para planilhas: últimos 90 dias."),
    "fato_resultado_diario": ("Diário", "P&L completo por dia, Real e Orçado, no formato conta e valor."),
    "fato_caixa_diario": ("Diário", "Entradas e saídas de caixa por linha (método direto)."),
    "fato_saldo_caixa_diario": ("Diário", "Caixa, dívida bruta e dívida líquida no fim de cada dia."),
    "fato_contas_receber_diario": ("Diário", "Carteira por cliente: a vencer, vencido, em recuperação judicial, provisão, baixa, limite e uso do limite."),
    "fato_fornecedores_diario": ("Diário", "Contas a pagar por tipo: risco sacado, materiais nacionais, importados e serviços, com compras, pagamentos, saldo e prazo."),
    "fato_estoque_diario": ("Diário", "Produção, venda, estoque e cobertura por produto."),
    "fato_mercado_diario": ("Diário", "Dólar, Selic, petróleo, cobre, alumínio, minério, IPCA e preço ao produtor de aço e resinas. Dados reais (Banco Central, FRED e IBGE)."),
    "fato_custo_indice_diario": ("Diário", "Índices de custo e preço por categoria e insumo. Base 100 em 30/12/2026."),
    "fato_kpi_diario": ("Diário", "20 indicadores por dia com meta, farol e agente dono."),
    "fato_sellout_semanal": ("Semanal", "Venda da fábrica ao varejo, venda do varejo ao consumidor (estimada) e estoque no canal."),
    "fato_resumo_mensal": ("Mensal", "Versão leve: Real e Orçado por mês, categoria, marca e canal. O mês aberto compara os mesmos dias."),
    "fato_produto_mensal": ("Mensal", "Receita, margem bruta e DCM por mês, produto e canal: responde rápido a pergunta de margem por produto."),
    "fato_projecao_mensal": ("Mensal", "Projeção do ano refeita a cada fechamento: meses fechados pelo real, meses seguintes pelo orçado corrigido."),
    "fato_uf_mensal": ("Mensal", "Receita e margem por mês, estado, categoria e marca: pronta para mapa."),
    "fato_resultado_mensal": ("Mensal", "P&L por mês, Real e Orçado."),
    "fato_fluxo_caixa_mensal": ("Mensal", "Fluxo de caixa pelo método indireto, na ordem das demonstrações publicadas."),
    "fato_balanco_mensal": ("Mensal", "Balanço no fim de cada mês. O mês aberto traz a posição do último dia."),
    "fato_sga_mensal": ("Mensal", "Despesas administrativas por pacote e área, Real e Orçado."),
    "fato_materiais_mensal": ("Mensal", "Custo de materiais por categoria e insumo, com efeito de câmbio, commodity, inflação e volume."),
    "fato_ponte_mensal": ("Mensal", "Ponte da DCM orçada à realizada por categoria: pronta para gráfico de cascata."),
    "fato_impostos_mensal": ("Mensal", "Impostos sobre vendas por tributo. Em 2027 entram CBS e IBS."),
    "fato_orcamento_produto_mensal": ("Mensal", "Orçamento por produto."),
    "fato_orcamento_cliente_mensal": ("Mensal", "Orçamento por cliente."),
    "fato_orcamento_uf_mensal": ("Mensal", "Orçamento de receita por estado."),
    "fato_demonstracoes_trimestrais": ("Trimestral", "Demonstrações no padrão CVM: simulado ao lado do publicado pela controladora."),
    "log_execucoes": ("Governança", "Cada rodada da rotina: quando, até que dia, quantas linhas, se o passado ficou intacto."),
    "log_validacoes": ("Governança", "Resultado das 26 regras em cada rodada."),
    "log_reunioes": ("Governança", "Atas: tema, constatação, decisão, dono e prazo."),
}

COLUNAS = {
    "data": "Dia do lançamento", "ano": "Ano", "trimestre": "Trimestre, como 2026T3", "mes": "Mês de 1 a 12", "nome_mes": "Nome do mês", "ano_mes": "Mês no formato AAAA-MM",
    "semana_iso": "Semana ISO, como 2026-S52", "dia": "Dia do mês", "dia_semana": "0 é segunda e 6 é domingo", "nome_dia": "Nome do dia", "fim_de_semana": "1 se sábado ou domingo",
    "dia_util": "1 se dia útil no Brasil", "dia_util_do_mes": "Ordem do dia útil no mês", "dias_uteis_no_mes": "Total de dias úteis do mês", "dias_uteis_restantes": "Dias úteis que faltam no mês",
    "feriado": "Nome do feriado nacional", "evento_varejo": "Data comercial, como Black Friday", "realizado": "1 se o dia já tem dado real",
    "produto_id": "Chave do produto", "sku": "Modelo", "descricao": "Descrição", "marca": "Brastemp ou Consul", "categoria": "Uma das 6 categorias", "subcategoria": "Família do produto",
    "fabrica": "Fábrica de origem", "preco_consumidor_ref": "Preço no site da marca em dez/2026, R$", "dcm_alvo": "DCM de referência do produto", "cliente_id": "Chave do cliente", "cliente": "Nome do cliente",
    "grupo_economico": "Grupo a que pertence", "canal": "Canal de venda", "prazo_dias": "Prazo médio de recebimento, dias", "incentivo_medio": "Verba e desconto médios sobre a tabela",
    "limite_credito_mi": "Limite de crédito, R$ milhões", "ordem": "Ordem de exibição", "uf": "Sigla do estado", "estado": "Nome do estado", "regiao": "Região", "parte_demanda_pct": "Parte da demanda nacional, %",
    "conta_id": "Chave da conta", "conta": "Nome da conta", "grupo": "Grupo da conta", "tipo": "Tipo", "codigo_cvm": "Código da conta na CVM",
    "agente_id": "Agente dono", "agente": "Nome do agente", "nivel": "Nível no organograma", "reporta_a": "Agente a quem reporta", "valida": "Agente que confere o trabalho", "missao": "Missão", "cadencia": "Frequência dos rituais",
    "evento_id": "Chave do evento", "inicio": "Início", "fim": "Fim", "escopo": "O que o evento afeta", "chave": "Cliente, categoria ou estado afetado", "multiplicador_receita": "Fator sobre a venda",
    "ajuste_dcm_pp": "Ajuste de DCM em pontos percentuais", "afeta_total": "1 se muda o total e 0 se só redistribui", "fonte": "De onde veio",
    "cenario": "Real ou Orçado", "quantidade": "Unidades", "receita_bruta": "Preço de tabela com impostos, R$", "incentivos": "Verbas, descontos e devoluções, R$", "impostos": "Impostos sobre vendas, R$",
    "receita_liquida": "Receita líquida (faturamento), R$", "custo_materiais": "Materiais diretos, R$", "custo_manufatura": "Manufatura, R$", "margem_bruta": "Receita líquida menos materiais e manufatura, R$",
    "custo_logistica": "Frete e armazenagem, R$", "custo_garantia": "Garantia e assistência, R$", "dcm": "Margem de contribuição direta: margem bruta menos logística e garantia, R$",
    "valor": "Valor em R$ (custo e saída são negativos no P&L e no caixa)", "mes_fechado": "1 se o mês terminou", "linha_id": "Ordem da linha de caixa", "linha": "Linha do fluxo de caixa",
    "caixa_inicial": "Caixa no começo do dia, R$", "caixa_final": "Caixa no fim do dia, R$", "divida_bruta": "Empréstimos, R$", "divida_liquida": "Empréstimos menos caixa, R$",
    "data_mes": "Primeiro dia do mês: ligue no calendário", "data_trimestre": "Primeiro dia do trimestre: ligue no calendário", "cubagem_m3": "Volume embalado, m3 (estimado)", "peso_kg": "Peso, kg (estimado)",
    "dcm_minima": "Piso da faixa de DCM", "dcm_maxima": "Teto da faixa de DCM", "frete_m3": "Frete de referência, R$ por m3", "cobertura_alvo_dias": "Cobertura de estoque desejada, dias",
    "commodity": "Commodity da fórmula de contrato", "elasticidade_commodity": "Quanto o insumo sobe para cada 1% da commodity", "elasticidade_dolar": "Quanto o insumo sobe para cada 1% do dólar", "elasticidade_ipca": "Quanto o insumo sobe para cada 1% do IPCA",
    "preco_ao_produtor": "Série do IBGE usada junto com a fórmula", "peso_preco_ao_produtor": "Peso da série do IBGE no índice", "ipp_siderurgia": "Preço ao produtor do aço no Brasil (IBGE), índice", "ipp_resinas": "Preço ao produtor de resinas no Brasil (IBGE), índice",
    "saldo_a_receber": "Saldo em aberto do cliente, R$ (a vencer, vencido e em recuperação judicial)", "vencido": "Parte vencida, fora da recuperação judicial, R$", "a_vencer": "Parte a vencer, R$",
    "em_recuperacao_judicial": "Parte congelada no processo, R$", "provisao_perda": "Provisão para perda do cliente, R$", "seguro_recebido_no_dia": "Seguro de crédito recebido, R$", "baixado_no_dia": "Baixado como perda, R$",
    "tipo_fornecedor": "Tipo de conta a pagar", "compras_no_dia": "Compras do dia, com imposto da nota, R$", "pago_no_dia": "Pago no dia, R$", "saldo_a_pagar": "Saldo em aberto, R$",
    "versao": "Último mês fechado quando a projeção foi feita", "situacao": "Realizado ou Projetado", "faturado_no_dia": "Notas emitidas no dia, R$", "recebido_no_dia": "Recebido no dia, R$",
    "limite_credito": "Limite do dia, R$", "uso_do_limite": "Saldo fora da recuperação judicial dividido pelo limite", "producao_un": "Unidades produzidas", "venda_un": "Unidades vendidas", "estoque_final_un": "Estoque no fim do dia, unidades",
    "valor_estoque": "Estoque ao custo, R$", "cobertura_dias": "Estoque dividido pela venda média de 28 dias", "dolar": "Dólar de venda (PTAX)", "selic_aa": "Meta Selic, % ao ano",
    "petroleo_brent_usd": "Petróleo Brent, US$ por barril", "cobre_usd_t": "Cobre, US$ por tonelada", "aluminio_usd_t": "Alumínio, US$ por tonelada", "minerio_ferro_usd_t": "Minério de ferro, US$ por tonelada",
    "ipca_indice": "Índice de preços IPCA", "provisorio": "1 se alguma fonte ainda pode revisar o dia", "indice_materiais": "Custo de materiais que já está no P&L", "indice_custo_direto": "Custo direto total",
    "indice_preco": "Preço líquido", "indice_materiais_orcado": "Custo de materiais previsto no orçamento", "indice_materiais_em_formacao": "Mercado dos últimos 30 dias: chega ao custo em 60 a 90 dias",
    "insumo_aco": "Índice do aço", "insumo_resinas": "Índice das resinas", "insumo_cobre": "Índice do cobre", "insumo_aluminio": "Índice do alumínio", "insumo_eletronica": "Índice de eletrônica e compressores", "insumo_outros": "Índice de embalagem, vidro e outros",
    "kpi_id": "Chave do indicador", "indicador": "Nome do indicador", "unidade": "%, R$, dias ou itens (percentual em fração)", "meta": "Referência do dia", "farol": "verde, amarelo, vermelho ou informativo",
    "semana_inicio": "Primeiro dia da semana", "venda_ao_varejo_un": "Unidades da fábrica ao varejo", "venda_ao_consumidor_un": "Unidades do varejo ao consumidor", "estoque_no_canal_un": "Unidades paradas no varejo",
    "semanas_de_estoque": "Estoque no canal em semanas de venda", "semana_completa": "1 se a semana tem 7 dias", "data_posicao": "Data do saldo", "saldo": "Saldo, R$", "pacote": "Pacote de despesa", "area": "Área responsável",
    "insumo": "Insumo", "valor_orcado": "Valor no orçamento, R$", "efeito_volume_mix": "Diferença por volume e mix, R$", "efeito_cambio": "Diferença por câmbio, R$", "efeito_commodity": "Diferença por preço da commodity, R$",
    "efeito_inflacao": "Diferença por inflação, R$", "efeito": "Passo da ponte", "tributo": "Tributo", "parte_da_nota_faturada": "Tributo sobre a nota faturada", "simulado_mi": "Valor simulado, R$ milhões",
    "publicado_controladora_mi": "Valor real publicado pela controladora Whirlpool S.A., R$ milhões", "rodada": "Data e hora da rodada", "data_base": "Último dia carregado", "linhas_de_venda": "Linhas em fato_vendas",
    "dias_novos": "Dias que entraram na rodada", "passado": "intacto ou revisado", "avisos": "Alertas de fonte ou regra", "assinatura": "Impressão digital das vendas até a data base", "segundos": "Duração",
    "regra_id": "Chave da regra", "regra": "Regra", "resultado": "O que foi encontrado", "criterio": "Limite aceito", "status": "aprovado, atenção ou reprovado", "gravidade": "bloqueia ou avisa",
    "ata_id": "Chave da ata", "data_reuniao": "Data da reunião", "item": "Ordem do item", "tema": "Tema", "constatacao": "O que os números mostraram", "decisao": "O que foi decidido", "responsavel_id": "Agente responsável", "prazo": "Prazo", "origem": "rotina ou montagem",
}

COMECE_POR = ["fato_resumo_diario", "fato_resumo_mensal", "fato_produto_mensal", "fato_uf_mensal", "fato_resultado_mensal", "fato_saldo_caixa_diario", "fato_kpi_diario", "fato_vendas", "dim_calendario"]


def catalogo(tabelas, base):
    linhas = []
    for nome, df in tabelas.items():
        freq, desc = TABELAS[nome]
        linhas.append({"tabela": nome, "atualizacao": freq, "descricao": desc, "linhas": int(len(df)), "comece_por_aqui": nome in COMECE_POR,
                       "colunas": [{"coluna": c, "tipo": _tipo(df[c]), "descricao": COLUNAS.get(c, "")} for c in df.columns]})
    return {"empresa": base["empresa"], "aviso": base["aviso"], "data_base": base["data_base"], "gerado_em": base["gerado_em"], "tabelas": linhas}


def _tipo(s):
    t = str(s.dtype)
    return "data" if t.startswith("datetime") else "inteiro" if t.startswith("int") else "decimal" if t.startswith("float") else "texto"


def markdown(cat):
    o = [f"# Dicionário de dados\n\n> {cat['aviso']}\n\nData base: {cat['data_base']}. São {len(cat['tabelas'])} tabelas. As marcadas com ★ são o melhor ponto de partida.\n"]
    for g in ("Diário", "Semanal", "Mensal", "Trimestral", "Cadastro", "Governança"):
        o.append(f"\n## {g}\n")
        for t in cat["tabelas"]:
            if t["atualizacao"] != g:
                continue
            n = format(t["linhas"], ",").replace(",", ".")
            o.append(f"\n### {'★ ' if t['comece_por_aqui'] else ''}{t['tabela']}\n\n{t['descricao']} ({n} linhas)\n")
            o.append("| Coluna | Tipo | O que é |\n|---|---|---|\n" + "\n".join(f"| {c['coluna']} | {c['tipo']} | {c['descricao']} |" for c in t["colunas"]) + "\n")
    return "\n".join(o)
