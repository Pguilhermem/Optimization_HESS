from pathlib import Path
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVOS = {"UMAX": "UMAX_18-10-24.xlsx", "CR-3112": "CR-3112_28-09-24_AGGREGATED.xlsx"}


def tratar(df):
    t = pd.to_datetime(df.Time)
    if t.isna().any() or not t.is_monotonic_increasing or df.empty:
        raise ValueError("Relógio inválido")
    v = (df.fa00_altoutvolts*df.fa08_m2amps/1000).to_numpy()
    if not np.isfinite(v).all():
        raise ValueError("Potência inválida")
    s = pd.Series(v, index=t).resample("1s").mean()
    p = s.interpolate(limit=1, limit_area="inside")
    if p.isna().any():
        raise ValueError("Lacuna superior a um segundo")
    return p.to_numpy(), int(s.isna().sum())
