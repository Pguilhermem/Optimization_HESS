import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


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


def main() -> None:
    from src.main import modelos_bateria

    plt.rcdefaults()
    os.makedirs("data", exist_ok=True)
    os.makedirs("Figuras", exist_ok=True)

    fig, ax = plt.subplots(figsize=(20, 7))

    for modelo in modelos_bateria.values():
        tensao_minima = modelo["tensao_minima_V"]
        tensao_nominal = modelo["tensao_nominal_V"]
        tensao_maxima = modelo["tensao_maxima_V"]
        if not tensao_minima < tensao_nominal < tensao_maxima:
            raise ValueError(
                f"As tensões da bateria {modelo['nome']} devem obedecer "
                "V_min < V_nom < V_max."
            )

        lut = gerar_LUT_sintetica(
            V_max=tensao_maxima,
            V_nom=tensao_nominal,
            V_min=tensao_minima,
        )
        caminho_lut = os.path.join("data", f"LUT_{modelo['nome']}.csv")
        lut.to_csv(caminho_lut, sep=";", index=False)
        ax.plot(lut["SoC"], lut["Tensao"], linewidth=2, label=modelo["nome"])

    ax.grid()
    ax.set_xlim([100, 0])
    ax.set_xlabel(r"Estado de Carga [%]")
    ax.set_ylabel("Tensão da célula [V]")
    ax.set_title("Curvas características das baterias")
    ax.legend(
        title="Bateria",
        loc="upper left",
        bbox_to_anchor=(1.02, 1),
    )
    fig.tight_layout(rect=(0, 0, 0.78, 1))
    fig.savefig(
        os.path.join("Figuras", "curva_soc_baterias.pdf"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.show()


if __name__ == "__main__":
    main()