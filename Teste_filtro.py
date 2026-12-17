import os
import matplotlib.pyplot as plt
import numpy as np

from Uma_bateria import Ns_aux, Ns_b
from main import modelos_bateria, volume_maximo as volume_maximo_m3
from simulation import Simulation

SoC_aux_ref = 50
BH = 0.5
arquivo = "UMAX_18-10-24.xlsx"
arquivo2 = "CR-3112_28-09-24_AGGREGATED.xlsx"
arquivo1 = "AGREGADOR ANALYSIS.xlsx"
diretorio_figuras = "Figuras/" + arquivo.split(".")[0]
data = "data/" + arquivo
sheet = "Log"

Nm_b = 21
Np_b = 4
Nm_aux = 11
Np_aux = 2

fc_mHz = 2

# Fração-alvo do volume total para a bateria principal; usada para desempatar.
d = 0.7


def listar_configuracoes_banco(modelo, Ns, limite_volume_m3):
    volume_por_fator = Ns * modelo["volume_m3"]
    max_produto = int(np.floor((limite_volume_m3 + 1e-12) / volume_por_fator))
    configuracoes = []

    for Np_candidato in range(1, max_produto + 1):
        for Nm_candidato in range(1, max_produto // Np_candidato + 1):
            configuracoes.append({
                "Nm": Nm_candidato,
                "Np": Np_candidato,
                "volume_m3": Np_candidato * Nm_candidato * volume_por_fator,
            })

    return configuracoes


def buscar_configuracao_conjunta(
    modelo_b,
    modelo_aux,
    limite_volume_m3,
    fracao_principal,
    Nm_b_preferido,
    Np_b_preferido,
    Nm_aux_preferido,
    Np_aux_preferido,
):
    if not 0 <= fracao_principal <= 1:
        raise ValueError("A fração de volume da bateria principal deve estar entre 0 e 1.")

    configuracoes_b = listar_configuracoes_banco(modelo_b, Ns_b, limite_volume_m3)
    configuracoes_aux = listar_configuracoes_banco(modelo_aux, Ns_aux, limite_volume_m3)
    melhor_volume_total_m3 = 0.0
    melhores_configuracoes = []

    for config_b in configuracoes_b:
        for config_aux in configuracoes_aux:
            volume_total_m3 = config_b["volume_m3"] + config_aux["volume_m3"]
            if volume_total_m3 > limite_volume_m3 + 1e-12:
                continue

            configuracao = {
                "principal": config_b,
                "auxiliar": config_aux,
                "volume_total_m3": volume_total_m3,
            }
            if volume_total_m3 > melhor_volume_total_m3 + 1e-12:
                melhor_volume_total_m3 = volume_total_m3
                melhores_configuracoes = [configuracao]
            elif abs(volume_total_m3 - melhor_volume_total_m3) <= 1e-12:
                melhores_configuracoes.append(configuracao)

    if not melhores_configuracoes:
        raise ValueError("Não há configuração inteira positiva dentro do limite de volume.")

    selecionada = min(
        melhores_configuracoes,
        key=lambda item: (
            abs(
                item["principal"]["volume_m3"]
                - fracao_principal * limite_volume_m3
            ),
            abs(item["principal"]["Np"] - Np_b_preferido),
            abs(item["principal"]["Nm"] - Nm_b_preferido),
            abs(item["auxiliar"]["Np"] - Np_aux_preferido),
            abs(item["auxiliar"]["Nm"] - Nm_aux_preferido),
        ),
    )
    return selecionada, len(melhores_configuracoes)

if __name__ == "__main__":
    os.makedirs(diretorio_figuras, exist_ok=True)
    modelo_b = modelos_bateria[0]
    modelo_aux = modelos_bateria[1]

    configuracao, numero_equivalentes = buscar_configuracao_conjunta(
        modelo_b,
        modelo_aux,
        volume_maximo_m3,
        d,
        Nm_b,
        Np_b,
        Nm_aux,
        Np_aux,
    )
    Nm_b = configuracao["principal"]["Nm"]
    Np_b = configuracao["principal"]["Np"]
    Nm_aux = configuracao["auxiliar"]["Nm"]
    Np_aux = configuracao["auxiliar"]["Np"]
    volume_principal_L = configuracao["principal"]["volume_m3"] * 1000
    volume_auxiliar_L = configuracao["auxiliar"]["volume_m3"] * 1000
    volume_total_L = configuracao["volume_total_m3"] * 1000
    volume_maximo_L = volume_maximo_m3 * 1000

    print(f"Volume máximo: {volume_maximo_L:.2f} L")
    print(
        f"Principal ({modelo_b['nome']}): Nm={Nm_b}, Np={Np_b}, "
        f"volume={volume_principal_L:.2f} L"
    )
    print(
        f"Auxiliar ({modelo_aux['nome']}): Nm={Nm_aux}, Np={Np_aux}, "
        f"volume={volume_auxiliar_L:.2f} L"
    )
    print(
        f"Volume total={volume_total_L:.2f} L "
        f"({volume_total_L / volume_maximo_L:.2%} do máximo); "
        f"livre={max(0.0, volume_maximo_L - volume_total_L):.2f} L"
    )
    print(f"Configurações empatadas no maior volume: {numero_equivalentes}")

    sim = Simulation()
    sim.configHist_BattAux(SoC_aux_ref, BH)
    sim.setParam_Batt(
        C=modelo_b["capacidade_Ah"],
        Rcell=modelo_b["R_cell"],
        Ns=Ns_b,
        Np=Np_b,
        Nm=Nm_b,
        Vnom=modelo_b["tensao_nominal_V"],
        SoC=50,
        C_rate_carga=modelo_b["c_rate_carga"],
        C_rate_descarga=modelo_b["c_rate_descarga"],
        LUT_path=modelo_b["LUT"],
    )
    sim.set_Param_Batt_Aux(
        C=modelo_aux["capacidade_Ah"],
        Rcell=modelo_aux["R_cell"],
        Ns=Ns_aux,
        Np=Np_aux,
        Nm=Nm_aux,
        Vnom=modelo_aux["tensao_nominal_V"],
        SoC=50,
        C_rate_carga=modelo_aux["c_rate_carga"],
        C_rate_descarga=modelo_aux["c_rate_descarga"],
        LUT_path=modelo_aux["LUT"],
    )
    sim.simulate(data, sheet, fc_mHz / 1000)

    time = np.arange(len(sim._SoC)) * sim._dt
    fig, axes = plt.subplots(3, 2, figsize=(18, 11), sharex=True)
    colors = {
        "power": "tab:green",
        "current": "tab:orange",
        "soc": "tab:purple",
    }

    axes[0, 0].plot(time, np.asarray(sim._p_batt) / 1000, color=colors["power"], label="Potência")
    axes[0, 0].set_title(f"Bateria principal - {modelo_b['nome']}")
    axes[0, 0].set_ylabel("Potência [kW]")
    axes[0, 0].grid()
    axes[0, 0].legend(loc="upper right")

    axes[0, 1].plot(time, np.asarray(sim._p_aux) / 1000, color=colors["power"], label="Potência")
    axes[0, 1].set_title(f"Bateria auxiliar - {modelo_aux['nome']}")
    axes[0, 1].set_ylabel("Potência [kW]")
    axes[0, 1].grid()
    axes[0, 1].legend(loc="upper right")

    axes[1, 0].plot(time, sim._i_bat, color=colors["current"], label="Corrente")
    axes[1, 0].set_ylabel("Corrente [A]")
    axes[1, 0].grid()
    axes[1, 0].legend(loc="upper right")

    axes[1, 1].plot(time, sim._i_aux, color=colors["current"], label="Corrente")
    axes[1, 1].set_ylabel("Corrente [A]")
    axes[1, 1].grid()
    axes[1, 1].legend(loc="upper right")

    axes[2, 0].plot(time, sim._SoC, color=colors["soc"], label="SoC")
    axes[2, 0].set_ylabel("SoC [%]")
    axes[2, 0].set_xlabel("Tempo [s]")
    axes[2, 0].grid()
    axes[2, 0].legend(loc="upper right")

    axes[2, 1].plot(time, sim._SoC_aux, color=colors["soc"], label="SoC")
    axes[2, 1].set_ylabel("SoC [%]")
    axes[2, 1].set_xlabel("Tempo [s]")
    axes[2, 1].grid()
    axes[2, 1].legend(loc="upper right")

    fig.suptitle(
        f"{modelo_b['nome']} (Nm={Nm_b}, Np={Np_b}) + "
        f"{modelo_aux['nome']} (Nm={Nm_aux}, Np={Np_aux}), "
        f"filtro fc = {fc_mHz / 1000:g} Hz"
    )
    fig.tight_layout()
    fig.savefig(
        os.path.join(
            diretorio_figuras,
            f"Teste_filtro_{modelo_b['nome']}_{modelo_aux['nome']}.png",
        ),
        dpi=300,
        bbox_inches="tight",
    )

    fig_terminal, ax_terminal = plt.subplots(figsize=(14, 5))
    ax_terminal.plot(
        time,
        np.asarray(sim._p_batt_terminal) / 1000,
        label=f"Bateria principal - {modelo_b['nome']}",
    )
    ax_terminal.plot(
        time,
        np.asarray(sim._p_aux_terminal) / 1000,
        linestyle="--",
        label=f"Bateria auxiliar - {modelo_aux['nome']}",
    )
    ax_terminal.axhline(0, color="black", linewidth=0.8)
    ax_terminal.set_title("Potência elétrica nos terminais")
    ax_terminal.set_xlabel("Tempo [s]")
    ax_terminal.set_ylabel("Potência terminal [kW]")
    ax_terminal.grid()
    ax_terminal.legend(loc="upper right")
    fig_terminal.tight_layout()
    fig_terminal.savefig(
        os.path.join(
            diretorio_figuras,
            f"Teste_filtro_potencia_terminal_{modelo_b['nome']}_{modelo_aux['nome']}.png",
        ),
        dpi=300,
        bbox_inches="tight",
    )

    plt.show()
    