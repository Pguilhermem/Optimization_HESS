"""Fronteira entre o pico de carga por célula LFP e a energia útil do conjunto."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .modelo import bancos, offline
from .rodar import resumo
from .dados import RAIZ, ARQUIVOS, tratar


def fronteira(p, bs, fracoes):
    linhas = []
    for fracao in fracoes:
        r = offline(p, bs, fracao)
        a = resumo(p, bs, r)
        if fracao == 1:
            ref = a["tracao_kwh"]
        linha = dict(teto_lfp=fracao, servico_pct=100*a["tracao_kwh"]/ref if ref else np.nan,
                     **a)
        for i, b in enumerate(bs):
            q = np.maximum(-r["x"][:, i], 0)
            linha[f"pico_carga{i+1}_a"] = q.max()*b.amp_kw
            linha[f"carga{i+1}_kwh"] = q.sum()/3600
        linhas.append(linha)
    return linhas


def executar(config, dados, saida):
    cfg = json.loads(config.read_text())
    linhas = []
    for perfil, arquivo in ARQUIVOS.items():
        bruto, _ = tratar(pd.read_excel(dados/arquivo, sheet_name="Log"))
        p = np.clip(bruto,-cfg["barramento_kw"],cfg["barramento_kw"])
        for f in cfg["fracao_lto"]:
            for escala in cfg["escalas_conversao"]:
                bs = bancos(cfg,f,escala)
                for r in fronteira(p,bs,[1.,.95,.9,.8,.7,.5,.25,0.]):
                    linhas.append(dict(perfil=perfil,f_lto=f,escala=escala,**r))
    df = pd.DataFrame(linhas)
    saida.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(saida,index=False,mode="x")
    print(df.query("f_lto == .5 and escala == 1")[["perfil","teto_lfp","servico_pct","carga2_kwh"]])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--config",type=Path,default=Path(__file__).with_name("config.json"))
    cli.add_argument("--dados",type=Path,default=RAIZ/"data")
    cli.add_argument("--saida",type=Path,default=RAIZ/"resultados_ic/corrente.csv")
    executar(**vars(cli.parse_args()))
