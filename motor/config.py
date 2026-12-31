"""Leitura das premissas e dos cadastros."""
import datetime as dt
import tomllib
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config"
DADOS = RAIZ / "dados"


def _pares(texto, padrao=1.0):
    """Lê 'SP:34;RJ:10' como dicionário."""
    if not isinstance(texto, str) or not texto.strip():
        return {}
    saida = {}
    for parte in texto.split(";"):
        chave, valor = parte.rsplit(":", 1)
        saida[chave.strip()] = float(valor)
    return saida


class Cadastro:
    """Reúne premissas, produtos, clientes, estados e eventos."""

    def __init__(self):
        with open(CONFIG / "premissas.toml", "rb") as f:
            self.p = tomllib.load(f)
        self.categorias = self.p["categoria"]
        self.nomes_cat = [c["nome"] for c in self.categorias]

        prod = pd.read_csv(CONFIG / "produtos.csv")
        prod["cat_idx"] = prod["categoria"].map({n: i for i, n in enumerate(self.nomes_cat)})
        prod["fabrica"] = prod["categoria"].map({c["nome"]: c["fabrica"] for c in self.categorias})
        prod.insert(0, "produto_id", range(1, len(prod) + 1))
        prod["peso_categoria"] = prod["peso"] / prod.groupby("categoria")["peso"].transform("sum")
        self.produtos = prod

        cli = pd.read_csv(CONFIG / "clientes.csv")
        cli.insert(0, "cliente_id", range(1, len(cli) + 1))
        self.clientes = cli
        self.cli_ufs = [_pares(x) if x != "BR" else None for x in cli["ufs"]]
        self.cli_afin = [_pares(x) for x in cli["afinidade_categoria"]]

        self.ufs = pd.read_csv(CONFIG / "ufs.csv", keep_default_na=False)
        ev = pd.read_csv(CONFIG / "eventos.csv")
        ev["inicio"] = pd.to_datetime(ev["inicio"])
        ev["fim"] = pd.to_datetime(ev["fim"])
        self.eventos = ev

    def por_ano(self, tabela, ano, padrao=None):
        """Busca o valor de um ano; se não houver, usa o último ano conhecido."""
        chave = str(ano)
        if chave in tabela:
            return tabela[chave]
        anos = sorted(int(a) for a in tabela if a.isdigit())
        if padrao is not None:
            return padrao
        return tabela[str(anos[0] if ano < anos[0] else anos[-1])]


def como_data(x):
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x))
