"""Dois bancos agregados. Potências no barramento em kW, estados em kW.s."""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


class Banco:
    def __init__(self, cel, litros, janela, m, escala):
        self.n = int(litros / cel["litros"])
        if self.n < 1 or not 0 < janela <= 1 or m < 1 or escala < 0:
            raise ValueError("Configuração de banco inválida")
        self.litros = self.n * cel["litros"]
        self.kwh = self.n * cel["v"] * cel["ah"] / 1000
        self.cap = 3600 * self.kwh * janela
        self.lim = self.kwh * cel["taxa"]
        self.q = np.linspace(0, self.lim, m + 1)
        # Aproximação da corrente por célula usando a tensão nominal.
        self.amp_kw = 1000 / (self.n * cel["v"])
        self.bat = cel["r_mohm"] * self.q**2 / (self.n * cel["v"]**2)
        self.conv = escala * (cel["b"]*self.q + cel["c"]*self.q**2/self.lim)
        self.perda = self.bat + self.conv
        self.carga = self.q - self.perda
        self.descarga = self.q + self.perda
        self.marg = np.diff(self.perda) / np.diff(self.q)
        if (not np.isfinite(self.marg).all() or self.marg.min() < 0
                or self.marg.max() >= 1 or np.any(np.diff(self.marg) < -1e-10)):
            raise ValueError("Perdas precisam ser convexas, com inclinação em [0,1)")


def bancos(cfg, fracao, escala):
    if not 0 < fracao < 1 or len(cfg["celulas"]) != 2:
        raise ValueError("Informe dois bancos ativos")
    return [Banco(c, cfg["volume_l"]*f, cfg["janela"], cfg["segmentos"], escala)
            for c, f in zip(cfg["celulas"], [1-fracao, fracao])]


def auditar(p, bs, x, e0):
    """Reproduz a solução nas curvas físicas e rejeita perdas artificiais do LP."""
    if x.shape != (len(p), 2) or not np.isfinite(x).all():
        raise ValueError("Despacho inválido")
    if np.any(abs(x).sum(axis=1) > abs(p)+1e-6) or np.any(x*np.sign(p[:, None]) < -1e-6):
        raise ValueError("Violação de demanda ou circulação entre bancos")
    q = abs(x)
    bat, conv = [np.column_stack([np.interp(q[:, i], b.q, getattr(b, tipo))
                                 for i, b in enumerate(bs)]) for tipo in ("bat", "conv")]
    cap = np.array([b.cap for b in bs])
    e = np.vstack([e0, e0 + np.cumsum(-x-bat-conv, axis=0)])
    if (not np.isfinite(e).all() or (q > np.array([b.lim for b in bs])+1e-6).any()
            or e.min() < -1e-4 or (e-cap).max() > 1e-4
            or abs(e[-1]-e[0]).max() > 1e-4):
        raise ValueError("Falha no replay físico, limites ou periodicidade")
    return dict(x=x, e=e, bat=bat, conv=conv)


def causal(p, bs, regra, fc, teto_descarga=1.):
    """Usa apenas o estado atual e a demanda presente. Passo fixo de um segundo."""
    if regra not in ("LPF", "PROP", "MIN", "MIN_BAT") or not 0 < fc < .5:
        raise ValueError("Regra ou frequência inválida")
    if not 0 < teto_descarga <= 1:
        raise ValueError("Fração de descarga fora de (0,1]")
    cap = np.array([b.cap for b in bs])
    lim = np.array([b.lim for b in bs])
    teto = teto_descarga*lim.sum()
    razao = lim[0]/lim.sum()
    alfa = 1-np.exp(-2*np.pi*fc)
    # Inicialização do filtro na solução periódica por aquecimento.
    y = 0.
    for pk in p:
        y += alfa*(pk-y)
    y /= -np.expm1(-2*np.pi*fc*len(p))
    ref = []
    for pk in p:
        y += alfa*(pk-y)
        ref.append(max(0., y*np.sign(pk)))
    # Ordem crescente dos custos marginais das duas curvas convexas.
    ordem = sorted((s, i, b.q[j], b.q[j+1]-b.q[j])
                   for i, b in enumerate(bs)
                   for j, s in enumerate(np.diff(b.bat)/np.diff(b.q)
                                         if regra == "MIN_BAT" else b.marg))
    e = cap/2
    x = np.zeros((len(p), 2))
    max_ciclos = max(200, 200000 // len(p))
    for _ in range(max_ciclos):
        inicio = e.copy()
        for k, pk in enumerate(p):
            if pk == 0:
                continue
            car = pk < 0
            curvas = [b.carga if car else b.descarga for b in bs]
            maxq = [np.interp(b.cap-e[i] if car else e[i], curvas[i], b.q)
                    for i, b in enumerate(bs)]
            total = min(abs(pk) if car else min(pk, teto), sum(maxq))
            if regra in ("MIN", "MIN_BAT"):
                falta, q = total, [0., 0.]
                for _, i, base, largura in ordem:
                    parte = min(falta, largura, max(0., maxq[i]-base))
                    q[i] += parte
                    falta -= parte
                    if falta <= 1e-10:
                        break
            else:
                alvo = ref[k] if regra == "LPF" else total*razao
                q0 = min(total, maxq[0], max(alvo, total-maxq[1]))
                q = [q0, total-q0]
            for i, b in enumerate(bs):
                x[k, i] = -q[i] if car else q[i]
                e[i] += (1 if car else -1)*np.interp(q[i], b.q, curvas[i])
        if abs(e-inicio).max() <= 1e-6:
            return auditar(p, bs, x, inicio)
    raise RuntimeError(f"Regime periódico não atingido em {max_ciclos} ciclos")


def offline(p, bs, teto_lfp=1.):
    """Maximiza entrega à tração. Relaxação LP certificada por replay obrigatório."""
    t = len(p)
    m = len(bs[0].marg)
    n = t*2*m
    idx = np.arange(n).reshape(t, 2, m)
    estado = n + np.arange(2*t).reshape(t, 2)
    linhas = np.arange(2*t).reshape(t, 2)
    marg = np.array([b.marg for b in bs])
    coef = np.sign(p)[:, None, None]+marg[None, :, :]
    rows = np.r_[np.repeat(linhas.ravel(), m), linhas.ravel(), linhas.ravel()]
    cols = np.r_[idx.ravel(), estado.ravel(), np.roll(estado, -1, axis=0).ravel()]
    vals = np.r_[coef.ravel(), -np.ones(2*t), np.ones(2*t)]
    A = coo_matrix((vals, (rows, cols)), shape=(2*t, n+2*t)).tocsr()
    B = coo_matrix((np.ones(n), (np.repeat(np.arange(t), 2*m), np.arange(n))),
                   shape=(t, n+2*t)).tocsr()
    ub = np.r_[np.tile([np.diff(b.q) for b in bs], (t, 1)).ravel(),
               np.tile([b.cap for b in bs], t)]
    if not 0 <= teto_lfp <= 1:
        raise ValueError("Teto de carga LFP fora de [0,1]")
    # Truncar os segmentos superiores preserva a curva de perdas original.
    b = bs[0]
    ub[idx[p < 0, 0, :]] = np.clip(teto_lfp*b.lim-b.q[:-1], 0, np.diff(b.q))
    custo = np.r_[np.repeat(-(p > 0).astype(float), 2*m), np.zeros(2*t)]
    rhs = np.zeros(2*t)
    sol = linprog(custo, A_ub=B, b_ub=abs(p), A_eq=A, b_eq=rhs,
                  bounds=np.column_stack([np.zeros_like(ub), ub]), method="highs")
    if not sol.success:
        raise RuntimeError(sol.message)
    x = sol.x[:n].reshape(t, 2, m).sum(axis=2)*np.sign(p[:, None])
    return auditar(p, bs, x, sol.x[estado[0]])
