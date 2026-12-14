import os
import matplotlib.pyplot as plt
import numpy as np

from Uma_bateria import Ns_aux, Ns_b
from main import modelos_bateria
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

fc_mHz = 25

if __name__ == "__main__":
    os.makedirs(diretorio_figuras, exist_ok=True)
    modelo_b = modelos_bateria[0]
    modelo_aux = modelos_bateria[1]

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
    axes[0, 0].set_title("Bateria principal - LFP40Ah")
    axes[0, 0].set_ylabel("Potência [kW]")
    axes[0, 0].grid()
    axes[0, 0].legend(loc="upper right")

    axes[0, 1].plot(time, np.asarray(sim._p_aux) / 1000, color=colors["power"], label="Potência")
    axes[0, 1].set_title("Bateria secundária - LFP60Ah")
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

    fig.suptitle(f"LFP40Ah + LFP60Ah, filtro fc = {fc_mHz / 1000:g} Hz")
    fig.tight_layout()
    fig.savefig(
        os.path.join(diretorio_figuras, "Teste_filtro_LFP40_LFP60.png"),
        dpi=300,
        bbox_inches="tight",
    )

    fig_terminal, ax_terminal = plt.subplots(figsize=(14, 5))
    ax_terminal.plot(
        time,
        np.asarray(sim._p_batt_terminal) / 1000,
        label="Bateria principal - LFP40Ah",
    )
    ax_terminal.plot(
        time,
        np.asarray(sim._p_aux_terminal) / 1000,
        label="Bateria secundária - LFP60Ah",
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
            "Teste_filtro_potencia_terminal_LFP40_LFP60.png",
        ),
        dpi=300,
        bbox_inches="tight",
    )

    plt.show()
    