/**
 * Google Sheets: Extensões > Apps Script > cole este código > rode criarAtualizacaoDiaria uma vez.
 * Cada tabela vira uma aba e se refaz sozinha todo dia perto das 10h. O Looker Studio lê a planilha.
 *
 * Para uma tabela só, sem script, use a fórmula em uma célula:
 * =IMPORTDATA("https://raw.githubusercontent.com/dgobohnke/base-viva-linha-branca/dados/csv/fato_resumo_mensal.csv")
 */
const BASE = "https://raw.githubusercontent.com/dgobohnke/base-viva-linha-branca/dados/csv/";
const TABELAS = ["fato_resumo_mensal", "fato_resumo_90_dias", "fato_produto_mensal", "fato_uf_mensal", "fato_resultado_mensal", "fato_ponte_mensal",
                 "fato_projecao_mensal", "fato_saldo_caixa_diario", "fato_mercado_diario", "dim_uf", "dim_conta", "dim_categoria", "dim_produto", "dim_cliente"];

function atualizar() {
  const planilha = SpreadsheetApp.getActive();
  TABELAS.forEach(function (nome) {
    const linhas = Utilities.parseCsv(UrlFetchApp.fetch(BASE + nome + ".csv").getContentText("UTF-8"));
    const valores = linhas.map(function (linha, i) {
      return i === 0 ? linha : linha.map(function (x) { return x !== "" && !isNaN(x) ? Number(x) : x; });
    });
    const aba = planilha.getSheetByName(nome) || planilha.insertSheet(nome);
    aba.clearContents();
    aba.getRange(1, 1, valores.length, valores[0].length).setValues(valores);
  });
}

function criarAtualizacaoDiaria() {
  ScriptApp.getProjectTriggers().forEach(function (g) { ScriptApp.deleteTrigger(g); });
  ScriptApp.newTrigger("atualizar").timeBased().everyDays(1).atHour(10).inTimezone("America/Sao_Paulo").create();
  atualizar();
}
