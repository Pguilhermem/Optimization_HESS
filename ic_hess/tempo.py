"""Compara a mesma divisão MIN sob diferentes tetos de descarga."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .modelo import bancos, causal, offline
from .rodar import resumo
from .dados import RAIZ, ARQUIVOS, tratar


def executar(config, dados, saida):
    cfg = json.loads(config.read_text())
    linhas = []
    for perfil, arquivo in ARQUIVOS.items():
        bruto, _ = tratar(pd.read_excel(dados/arquivo, sheet_name="Log"))
        limite = cfg["barramento_kw"]
        p = np.clip(bruto, -limite, limite)
        for f in cfg["fracao_lto"]:
            for escala in cfg["escalas_conversao"]:
                bs = bancos(cfg, f, escala)
                ref = resumo(p,bs,offline(p,bs))["tracao_kwh"]
                for teto in (1., .75, .50, .35, .25, .15):
                    r = causal(p,bs,"MIN",cfg["fc_hz"],teto)
                    a = resumo(p,bs,r)
                    if teto == 1:
                        base = a["tracao_kwh"]
                    if a["tracao_kwh"] > ref+1e-6:
                        raise ArithmeticError("Referência inconsistente")
                    linhas.append(dict(perfil=perfil, f_lto=f, escala=escala, teto=teto,
                                       teto_kw=teto*sum(b.lim for b in bs), opt_kwh=ref,
                                       ganho_kwh=a["tracao_kwh"]-base,
                                       gap_pct=100*(1-a["tracao_kwh"]/ref) if ref else np.nan,
                                       **a))
    df = pd.DataFrame(linhas)
    saida.parent.mkdir(parents=True,exist_ok=True)
    df.to_csv(saida,index=False,mode="x")
    print(df.groupby(["perfil","escala","teto"]).ganho_kwh.mean().round(3))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--config",type=Path,default=Path(__file__).with_name("config.json"))
    cli.add_argument("--dados",type=Path,default=RAIZ/"data")
    cli.add_argument("--saida",type=Path,default=RAIZ/"resultados_ic/tempo.csv")
    executar(**vars(cli.parse_args()))
