// Power BI: Página Inicial > Obter dados > Consulta em branco > Editor avançado.
// 1) Crie uma consulta chamada LerTabela com este código.
// 2) Para cada tabela, crie uma consulta em branco com: = LerTabela("fato_resumo_diario")
// O endereço fixo com RelativePath permite atualização agendada no serviço, sem gateway. Agende para depois das 10h30.
let
    LerTabela = (nome as text) as table =>
        let
            Arquivo = Web.Contents(
                "https://github.com",
                [RelativePath = "dgobohnke/base-viva-linha-branca/releases/download/base-diaria/" & nome & ".parquet"]
            ),
            Tabela = Parquet.Document(Binary.Buffer(Arquivo)),
            Datas = List.Intersect({Table.ColumnNames(Tabela), {"data", "data_mes", "data_trimestre", "data_posicao", "semana_inicio", "inicio", "fim"}}),
            Tipada = Table.TransformColumnTypes(Tabela, List.Transform(Datas, each {_, type date}))
        in
            Tipada
in
    LerTabela
