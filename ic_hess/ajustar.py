"""Ajuste opcional de perdas agregadas. Uma curva por banco, regime simétrico."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import nnls
from .modelo import bancos


def ajustar(dados, cfg):
    rel = {}
    for cel in cfg["celulas"]:
        grupo = dados[dados.banco == cel["nome"]]
        x = grupo.p_pu.to_numpy(float)
        y = grupo.perda_pu.to_numpy(float)
        if (len(set(x)) < 4 or not np.isfinite([x,y]).all() or min(x)<0 or max(x)>1
                or min(y)<0 or min(x)>.1 or max(x)<.95 or np.any(y[x==0]>1e-8)):
            raise ValueError("Exija 4 cargas distintas, cobertura de baixa e plena carga e perda nula em zero")
        A = np.column_stack([x, x*x])
        coef, _ = nnls(A,y)
        cel["b"], cel["c"] = map(float, coef)
        rel[cel["nome"]] = dict(erro_max_pu=float(abs(A@coef-y).max()),
                                rmse_pu=float(np.sqrt(np.mean((A@coef-y)**2))))
    for f in cfg["fracao_lto"]:
        for s in cfg["escalas_conversao"]:
            bancos(cfg,f,s)
    return rel


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", type=Path)
    cli.add_argument("saida", type=Path)
    cli.add_argument("--base", type=Path, default=Path(__file__).with_name("config.json"))
    a = cli.parse_args()
    cfg = json.loads(a.base.read_text())
    cfg["ajuste"] = ajustar(pd.read_csv(a.csv),cfg)
    with a.saida.open("x", encoding="utf8") as arq:
        json.dump(cfg,arq,indent=2)
    print(cfg["ajuste"])
