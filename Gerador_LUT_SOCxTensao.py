import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def gerar_LUT_sintetica(V_max, V_nom, V_min,
                        k1=90, k2=70,
                        a1=0.005, a2=0.98,
                        inclinacao_nom=0.08,
                        n=101):

    descarga = np.linspace(0, 1, n)

    S1 = 1 / (1 + np.exp(k1 * (descarga - a1)))
    S2 = 1 / (1 + np.exp(k2 * (descarga - a2)))

    tensao = (
        V_min
        + (V_nom - V_min - inclinacao_nom) * S2
        + inclinacao_nom * (1 - descarga)
        + (V_max - V_nom) * S1
    )

    tensao = V_min + (tensao - tensao.min()) * \
             (V_max - V_min) / (tensao.max() - tensao.min())

    # Mantido exatamente como na versão anterior: 100% -> 0%
    SoC = (1 - descarga) * 100

    df = pd.DataFrame({
        'SoC': SoC,
        'Tensao': tensao
    })

    return df


# Exemplo
LUT = gerar_LUT_sintetica(
    V_max=3.65,
    V_nom=3.2,
    V_min=2.5
)

LUT.to_csv('LUT_sintetica.csv', sep=';', index=False)

# --- Apenas o estilo visual do plot modificado ---
fig_width_cm = 16 / 2.54
fig_height_cm = 10 / 2.54

plt.figure(figsize=(fig_width_cm, fig_height_cm / 1.5))
plt.plot(LUT['SoC'], LUT['Tensao'], color='tab:blue', linewidth=2, label="Tensão da bateria")
plt.grid()
plt.xlim([100, 0])  # Mantém 100% à esquerda (V_max) e 0% à direita (V_min)
# plt.ylim([2.5, 4.2])
plt.xlabel(r"Estado de Carga [%]")
plt.ylabel("Tensão da célula [V]")
plt.title("Curva característica da bateria")
plt.tight_layout()

os.makedirs("Figuras", exist_ok=True)
plt.savefig(os.path.join("Figuras", "curva_soc_bateria.pdf"), dpi=300, bbox_inches='tight')
plt.show()