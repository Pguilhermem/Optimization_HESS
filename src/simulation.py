import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
if __package__:
    from .batt import Batt
else:
    from batt import Batt
from time import sleep
import tabulate
from scipy import signal

class Simulation():
    def __init__(self):
        """Método para calcular o fluxo de potência do caminhão."""
        self.fig_width_cm = 24/2.4
        self.fig_height_cm = 18/2.4

        self._dt = 1                # Periodo de amostragem do sinal (s)
        
        # Dados da bateria
        self._SoC = []
        self._p_batt = []
        self._p_batt_terminal = []
        self._v_banco_bat = []
        self._i_bat = []
        self._p_bat_reject = []

        # Dados da bateria auxiliar
        self._v_banco_aux = []
        self._p_aux = []
        self._p_aux_terminal = []
        self._i_aux = []
        self._SoC_aux = []
        self._p_aux_reject = []
        
        self._p_reject = []
        self._p_reject_charge = []
        self._p_reject_discharge = []

        self._batt_aux = Batt()
        self._batt = Batt()
        # Modo atual da histerese da bateria auxiliar em relação à bateria principal
        # "idle"      : sem troca de potência apenas pela histerese
        # "charge_aux" : bateria absov
        # "discharge_uc" : bateria descarrega
        self._aux_hyst_mode = "idle"
        # Contador: segundos em idle com SoC > upper e sem demanda (após N s permite descarga)
        self._idle_upper_nodemand_s = 0
        # True se entramos em discharge_uc sem demanda; não interromper até lower_limit
        self._discharge_started_by_timer = False
        self._batt_aux_diff = []

        
        
    def configHist_BattAux(self, SoC_aux_ref : float, BH : float) -> None:
        
        self._SoC_aux_ref = SoC_aux_ref
        self._BH = BH
        # 2) Controle de histerese entre as baterias
        self.upper_limit = self._SoC_aux_ref + self._BH
        self.lower_limit = self._SoC_aux_ref - self._BH
        self._hysteresis_flag = 0
        self._aux_hyst_mode_vector = []

    def setParam_Batt(self, C: float, Rcell: float, Ns: int, Np: int, Nm: int, Vnom: float, SoC: float, C_rate_carga: int, C_rate_descarga:int, LUT_path: str) -> None:
        """
        Configura parâmetros da bateria
        :param float C: Taxa de descarga da bateria (Ah)
        :param float Rcell: Resistência interna da célula (Ohms)
        :param int Ns: Número de baterias em série
        :param int Np: Número de baterias em paralelo
        :param int Nm: Número de módulos
        :param float Vnom: Tensão nominal por célula (V)
        :param float SoC: Estado de carga inicial da bateria (%)
        :param int T_m: Multiplicador da capacidade do banco
        :raises ValueError: Se os parâmetros forem inválidos
        """
        self._batt_params = {
            'C': C,
            'Rcell': Rcell,
            'Ns': Ns,
            'Np': Np,
            'Nm': Nm,
            'Vnom': Vnom,
            'SoC': SoC,
            'C_carga': C_rate_carga,
            'C_descarga': C_rate_descarga,
        }
        self._batt.setParams(C, Rcell, Ns, Np, Nm, Vnom, SoC, C_rate_carga, C_rate_descarga)
        self._batt.set_LUT(LUT_path)

    def set_Param_Batt_Aux (self, C: float, Rcell: float, Ns: int, Np: int, Nm: int, Vnom: float, SoC: float, C_rate_carga: int, C_rate_descarga:int, LUT_path: str) -> None:
        self._batt_params_aux = {
                    'C': C,
                    'Rcell': Rcell,
                    'Ns': Ns,
                    'Np': Np,
                    'Nm': Nm,
                    'Vnom': Vnom,
                    'SoC': SoC,
                    'C_carga': C_rate_carga,
                    'C_descarga': C_rate_descarga
                }
        self._batt_aux.setParams(C, Rcell, Ns, Np, Nm, Vnom, SoC, C_rate_carga, C_rate_descarga)
        self._batt_aux.set_LUT(LUT_path)
        
    def plot_power_distribution(self, data, powers):
        """Plota distribuição de potência"""
        fig, axs = plt.subplots(figsize=(self.fig_width_cm, self.fig_height_cm), nrows=3, ncols=1, sharex=True)
        
        axs[0].step(data["Time"], data["Traction Power"], where="post", linewidth=2, color="tab:blue", label="Tração")
        axs[0].grid()
        axs[0].legend(loc="upper right")
        axs[0].set_ylabel("Potência [kW]")

        axs[1].step(data["Time"], data["Braking Power"], where="post", linewidth=2, color="tab:orange", label="Frenagem")
        axs[1].grid()
        axs[1].legend(loc="upper right")
        axs[1].set_ylabel("Potência [kW]")

        axs[2].step(data["Time"], powers, where="post", linewidth=2, color="tab:green", label="Total")
        axs[2].grid()
        axs[2].set_ylabel("Potência [kW]")
        axs[2].legend(loc="upper right")
        axs[2].set_xlim(0, data["Time"].iloc[-1])
        
        plt.tight_layout()
        plt.show(block=False)

    def plot_LUT(self, LUT_path: str):
        """Plota LUT da bateria"""
        df = pd.read_csv(LUT_path, sep=";")
        plt.figure(figsize=(self.fig_width_cm, self.fig_height_cm/2))
        plt.plot(df["SoC"], df["Tensao"],color='tab:blue', linewidth=2, label="LUT Bateria")  
        plt.grid()
        plt.legend(loc="upper left")
        plt.ylabel("Tensão [V]")
        plt.xlabel("SoC [%]")
        plt.title("Curva SoC x Tensão da bateria")
        plt.xlim(0, 100)
        plt.show(block = False)

    def plot_results(self):
        """Plota resultados da simulação"""
        fig, axs = plt.subplots(3, 2, figsize=(self.fig_width_cm*2, self.fig_height_cm), sharex=True)
        time = np.arange(len(self._SoC))
        # Bateria (coluna esquerda)
        axs[0,0].step(time, self._SoC, linewidth=2, color="tab:blue", label="SoC Bateria")
        axs[0,0].grid()
        axs[0,0].legend(loc="upper right")
        axs[0,0].set_ylabel("SoC [%]")

        axs[1,0].step(time, self._v_banco_bat, linewidth=2, color="tab:orange", label="Tensão Bateria")
        axs[1,0].grid()
        axs[1,0].legend(loc="upper right")
        axs[1,0].set_ylabel("Tensão [V]")

        axs[2,0].step(time, self._i_bat, linewidth=2, color="tab:green", label="Corrente Bateria")
        axs[2,0].grid()
        axs[2,0].legend(loc="upper right")
        axs[2,0].set_ylabel("Corrente [A]")
        axs[2,0].set_xlabel("Tempo [s]")
        
        # Bateria Auxiliar (coluna direita)
        axs[0,1].step(time, self._SoC_aux, linewidth=2, color="tab:blue", label="SoC UC")
        axs[0,1].grid()
        axs[0,1].legend(loc="upper right")
        axs[0,1].set_ylabel("SoC [%]")

        axs[1,1].step(time, self._v_banco_aux, linewidth=2, color="tab:orange", label="Tensão UC")
        axs[1,1].grid()
        axs[1,1].legend(loc="upper right")
        axs[1,1].set_ylabel("Tensão [V]")

        axs[2,1].step(time, self._i_aux, linewidth=2, color="tab:green", label="Corrente UC")
        axs[2,1].grid()
        axs[2,1].legend(loc="upper right")
        axs[2,1].set_ylabel("Corrente [A]")
        axs[2,1].set_xlabel("Tempo [s]")
        
        plt.tight_layout()
        plt.show()

    def simulate(self, data: str, sheet: str, fc:float) -> None:
            """Executa simulação
            :param str data: Caminho para arquivo de dados
            :param str sheet: Nome da planilha
            :param float threshold: Limiar de potência para distribuição (kW)p
            """
    
            data = pd.read_excel(data, sheet_name=sheet)
            data["Time"] = range(0, len(data))
            if sheet == "Dados":            powers = data['Traction Power'] - data["Braking Power"]
            if sheet == "Log":
                try:
                    powers = (data['fa00_altoutvolts'] * data['fa08_m2amps']) / 1000
                except:
                    powers = (data['ai_11_altoutvolts'] * data['ai_04_m2amps']) / 1000
            
            self._idle_upper_nodemand_s = 0
            self._discharge_started_by_timer = False
            tempo = data["Time"].to_numpy()
            power_bat, power_bat_aux = self.supervisory_control(powers, tempo, fc)
            # Simulação
            for i, power in enumerate(powers):
                requested_power = power_bat[i] + power_bat_aux[i]
    
                # Atualiza bateria
                i_bat, p_bat_reject_1 = self._batt.setCurrent(power_bat[i])
                SoC, v_banco_bat, p_bat_reject_2, i_bat, p_batt_actual, p_batt_terminal = self._batt.updateEnergy(i_bat, self._dt)
                p_bat_reject = p_bat_reject_1 + p_bat_reject_2
                
                # Atualiza bateria auxiliar apenas se houver ramos instalados.
                if self._batt_aux._Np == 0:
                    (
                        SoC_aux,
                        v_banco_aux,
                        p_aux_reject,
                        i_aux,
                        p_aux_actual,
                        p_aux_terminal,
                    ) = self._batt_aux.updateEnergy(0.0, self._dt)
                else:
                    power_aux_requested = requested_power - p_batt_terminal
                    i_aux, p_aux_reject_1 = self._batt_aux.setCurrent(power_aux_requested)
                    SoC_aux, v_banco_aux, p_aux_reject_2, i_aux, p_aux_actual, p_aux_terminal = self._batt_aux.updateEnergy(i_aux, self._dt)
                    p_aux_reject = p_aux_reject_1 + p_aux_reject_2
    
                # Fluxo entre os elementos armazenadores de potência
                """
                if self._uc_params["Np"] == 0:
                    p_bat_reject = p_bat_reject + p_uc_reject
                    p_uc_reject = 0
    
                if self._batt_params["Np"] == 0:
                    p_uc_reject = p_uc_reject + p_bat_reject
                    p_bat_reject = 0
                """
    
                p_reject = (
                    requested_power - p_batt_terminal - p_aux_terminal
                ) / 1000
                if requested_power < 0:
                    p_reject_charge = max(-p_reject, 0.0)
                    p_reject_discharge = 0.0
                elif requested_power > 0:
                    p_reject_charge = 0.0
                    p_reject_discharge = max(p_reject, 0.0)
                else:
                    p_reject_charge = 0.0
                    p_reject_discharge = 0.0
    
                if self._hysteresis_flag == 1 and self._batt_aux._Np != 0:
                    if self._aux_hyst_mode == "idle":
                        if SoC_aux >= self.upper_limit:
                            self._aux_hyst_mode = "discharge_aux"
                        elif SoC_aux <= self.lower_limit:
                            self._aux_hyst_mode = "charge_aux"
    
                
                # Armazena resultados (p_batt_actual e p_uc_actual em W para balanço exato com o barramento)
                self._SoC.append(SoC)
                self._p_batt.append(p_batt_actual)  # Potência efetivamente trocada no passo (W)
                self._p_batt_terminal.append(p_batt_terminal)
                self._v_banco_bat.append(v_banco_bat)
                self._i_bat.append(i_bat)
                self._p_bat_reject.append(p_bat_reject)
    
                self._SoC_aux.append(SoC_aux)
                self._p_aux.append(p_aux_actual)  # Potência efetivamente trocada no passo (W)
                self._p_aux_terminal.append(p_aux_terminal)
                self._i_aux.append(i_aux)
                self._v_banco_aux.append(v_banco_aux)
                self._p_aux_reject.append(p_aux_reject)
    
                self._p_reject.append(p_reject)
                self._p_reject_charge.append(p_reject_charge)
                self._p_reject_discharge.append(p_reject_discharge)
    
            # Plota resultados
            # print(self._SoC_UC)                                     # APAGAR DEPOIS
            # self.plot_results(data["Time"])
        

    def supervisory_control(self, power: np.ndarray, tempo: np.ndarray, fc: float) -> tuple[np.ndarray, np.ndarray]:
        """
        Estratégia de controle para distribuição de potência
        :param float power: Potência atual (kW)
        :param float threshold: Limiar de potência para distribuição (kW)
        :param step_index: Índice do passo (opcional; usado para descarga no final do perfil)
        :param total_steps: Total de passos (opcional)
        """
        # Estratégia: Bateria Auxiliar absorve potências de pico e a bateria gerencia o SoC do UC
        power = np.asarray(power, dtype=float) * 1000
        tempo = np.asarray(tempo, dtype=float)
        if fc <= 0:
            raise ValueError("A frequência de corte deve ser positiva.")
        if len(power) != len(tempo):
            raise ValueError("Power e tempo devem possuir o mesmo tamanho.")

        if self._batt_aux._Np == 0:
            self._aux_hyst_mode_vector.extend(["idle"] * len(power))
            return power, np.zeros_like(power)
        # Constante de tempo para receber a frequencia de corte
        tau = 1 / (2 * np.pi * fc)

        # Função de Transferencia do filtro
        sistema = signal.TransferFunction(
            [1],
            [tau, 1]
        )

        # Simular passagem da potência no filtro
        _, power_filtrada, _ = signal.lsim(
            sistema,
            U=power,
            T=tempo
        )

        power_bat = power_filtrada

        power_bat_aux = power - power_bat

        return power_bat, power_bat_aux
        """
        threshold = threshold * 1000  # Conversão para W

        SoC_aux = self._batt_aux.getSoC()



        # 1) Controle de pico de potência no barramento
        if abs(power) > threshold and self._batt_aux._Np != 0:                                #Análise se o sitema precisa o receber ou entregar potência
            power_bat_aux = power - threshold if power > 0 else power + threshold 
            power_bat = threshold if power > 0 else -threshold
            self._hysteresis_flag = 1
            self._aux_hyst_mode_vector.append(self._aux_hyst_mode)
            return power_bat, power_bat_aux

        # Potência de transferência histerese (W): V * I com I = C*Np*Taxa (C-rate em 1/h)
        # Convenção barramento: power_bat/power_uc > 0 = fornece ao barramento, < 0 = recebe
        V_batt = self._batt_aux.getVoltage()
        I_carga = self._batt_params_aux["C"] * self._batt_params_aux["Np"] * self._batt_params_aux["C_carga"]  # A
        diff_carga = V_batt * I_carga  # W        
        I_descarga = self._batt_params_aux["C"] * self._batt_params_aux["Np"] * self._batt_params_aux["C_descarga"]  # A
        diff_descarga = V_batt * I_descarga
        

        # Atualiza ou mantém o modo atual da histerese
        if self._aux_hyst_mode == "charge_aux" and self._batt_aux._Np != 0:  
            if SoC_aux >= self.upper_limit:
                # fim do ciclo de carga
                self._aux_hyst_mode = "idle"
                self._hysteresis_flag = 0
            else:
                # continua carregando UC
                power_bat_aux = -diff_carga
                power_bat = power + diff_carga
                self._aux_hyst_mode_vector.append("charge_aux")
                self._batt_aux_diff.append(diff_carga)
                return power_bat, power_bat_aux

        elif self._aux_hyst_mode == "discharge_aux" and self._batt_aux._Np != 0:
            if SoC_aux <= self.lower_limit:
                # fim do ciclo de descarga
                self._aux_hyst_mode = "idle"
                self._hysteresis_flag = 0
            else:
                # continua descarregando UC
                power_bat_aux = diff_descarga
                power_bat = power - diff_descarga
                self._aux_hyst_mode_vector.append("discharge_aux")
                self._batt_aux_diff.append(diff_descarga)
                return power_bat, power_bat_aux

        # Se está em idle, não faz transferência
        self._aux_hyst_mode_vector.append("idle")
        power_bat_aux = 0
        power_bat = power
        return power_bat, power_bat_aux
        """
    
    
    def plot_energy_profile(self,df, E_bat, E_aux):
        """Plota perfil de energia"""
        fig, axs = plt.subplots(figsize=(self.fig_width_cm, self.fig_height_cm), nrows=2, ncols=1, sharex=True)
        
        # Bateria
        axs[0].plot( E_bat, linewidth=2, color="tab:blue", label="Bateria")
        axs[0].grid()
        axs[0].legend(loc="upper right")
        axs[0].set_ylabel("SoC [%]")
        
        # Bateria Auxiliar
        axs[1].plot(E_aux, linewidth=2, color="tab:orange", label="Bateria Auxiliar")
        axs[1].grid()
        axs[1].legend(loc="upper right")
        axs[1].set_ylabel("SoC [%]")
        axs[1].set_xlabel("Tempo [s]")

        plt.tight_layout()
    
    def save_data(self, path: str, threshold: int) -> None:
        """
        Método para salvar os dados de simulação.
        :param str path: Caminho para salvar os dados
        :param int threshold: Limiar de potência para distribuição (kW)
        """
        nome = f"simulacao_{threshold}kW.pkl"
        data = {
            "Tempo"          : range(0, len(self._SoC)),
            "C_bat"          : self._batt_params['C'],
            "Rcell_bat"      : self._batt_params['Rcell'],
            "Ns_bat"         : self._batt_params['Ns'],
            "Np_bat"         : self._batt_params['Np'],
            "Nm_bat"         : self._batt_params['Nm'],
            "Vnom_bat"       : self._batt_params['Vnom'],
            "SoC_inicial_bat": self._batt_params['SoC'],
            'SoC_bat': self._SoC,
            'v_banco_bat': self._v_banco_bat,
            'i_bat': self._i_bat,
            'p_batt_terminal': self._p_batt_terminal,
            'p_bat_reject': self._p_bat_reject,
            'C_aux': self._batt_params_aux['C'],
            'Ns_aux': self._batt_params_aux['Ns'],
            'Np_aux': self._batt_params_aux['Np'],
            'Nm_aux': self._batt_params_aux['Nm'],
            'Vnom_aux': self._batt_params_aux['Vnom'],
            'SoC_inicial_aux': self._batt_params_aux['SoC'],
            'SoC_aux': self._SoC_aux,
            'Rcell_aux': self._batt_params_aux['Rcell'],
            'C_carga_aux': self._batt_params_aux['C_carga'],
            'C_descarga_aux': self._batt_params_aux['C_descarga'],
            'v_banco_aux': self._v_banco_aux,
            'i_aux': self._i_aux,
            'p_aux_terminal': self._p_aux_terminal,
            'p_aux_reject': self._p_aux_reject,
            'p_reject': self._p_reject,
            'p_reject_charge': self._p_reject_charge,
            'p_reject_discharge': self._p_reject_discharge
        }
        
        df = pd.DataFrame(data)
        df.to_pickle(path + nome)

    def compared_table(self, threshold):
        """
        Método para comparar os resultados da simulação.
        :param int threshold: Limiar de potência para distribuição (kW)
        """
        tabela = tabulate.tabulate([["Limiar", threshold],
                                    ["Energia máxima bateria (Wh)", self._batt.getTotalEnergy()],
                                    ["Energia máxima bateria auxiliar (Wh)", self._batt_aux.getTotalEnergy()],
                                    ["Potência Rejeitada", self._p_reject]])
        
if __name__ == "__main__":
    plt.rcParams.update({
        "text.usetex": True,
        "font.family": "serif",
        "font.serif": ["Computer Modern Roman"], # Or other serif font
        "axes.labelsize": 18,
        "axes.labelweight": "bold",
        "font.size": 18,
        "legend.fontsize": 16,
        "xtick.labelsize": 16,
        "ytick.labelsize": 16,
    })

    data = r"data\Perfil_Sintetico.xlsx"
    sheet = "Log"
    diretorio_figuras = "Figuras/Validador/"

    # --------------------------------------------------------------------------
    # ------------------------- Definições do problema -------------------------
    # --------------------------------------------------------------------------
    SoC_aux_ref = 50
    BH = 0.8
    Taxa = 0.5
    Pth = 1750

    params_batt = {
        "C"     :   40,
        "R_cell":  0.7e-3,
        "Ns"    :   16,
        "Np"    :   5,
        "Nm"    :   30,
        "Vnom"  :   3.25,
        "SoC"   :   50,
        "C_carga"   :   6,
        "C_descarga" : 6,
        "LUT": "data\\LUT_batt.csv"
    }

    params_batt_aux = {
        "C"     :   40,
        "R_cell":  0.7e-3,
        "Ns"    :   16,
        "Np"    :   5,
        "Nm"    :   30,
        "Vnom"  :   3.25,
        "SoC"   :   50,
        "C_carga"   :  1,
        "C_descarga" : 1,
        "LUT": "data\\LUT_batt.csv"
    }

    # --------------------------------------------------------------------------
    # --------------------------------------------------------------------------
    # --------------------------------------------------------------------------

    sim = Simulation()
    sim.configHist_BattAux(SoC_aux_ref, BH)
    sim.setParam_Batt(C     =   params_batt["C"], 
                      Rcell =   params_batt["R_cell"],
                      Ns    =   params_batt["Ns"], 
                      Np    =   params_batt["Np"], 
                      Nm    =   params_batt["Nm"], 
                      Vnom  =   params_batt["Vnom"], 
                      SoC   =   params_batt["SoC"], 
                      C_rate_carga   =   params_batt["C_carga"],
                      C_rate_descarga = params_batt["C_descarga"],
                      LUT_path = params_batt["LUT"])
    
    sim.set_Param_Batt_Aux(C      =   params_batt_aux["C"], 
                           Rcell  =   params_batt_aux["R_cell"],
                           Ns     =   params_batt_aux["Ns"], 
                           Np     =   params_batt_aux["Np"], 
                           Nm     =   params_batt_aux["Nm"], 
                           Vnom   =   params_batt_aux["Vnom"], 
                           SoC    =   params_batt_aux["SoC"], 
                           C_rate_carga    =   params_batt_aux["C_carga"],
                           C_rate_descarga =   params_batt_aux["C_descarga"],
                           LUT_path= params_batt_aux["LUT"])
    
    sim.simulate(data, sheet, 0.01)


    fig_width_cm = 24/2.4
    fig_height_cm = 18/2.4
    # Carregar dados do Excel para plotar potência, corrente e tensão de entrada
    input_df = pd.read_excel(data, sheet_name="Log")

    time = np.arange(len(input_df))

    # Potência do diesel (entrada real do sistema)
    try:
        powers_diesel = input_df["fa08_m2amps"] * input_df["fa00_altoutvolts"]  # em Watts
        corrente = input_df["fa08_m2amps"]
        tensao = input_df["fa00_altoutvolts"]
    except:
        powers_diesel = input_df["ai_04_m2amps"] * input_df["ai_11_altoutvolts"]  # em Watts
        corrente = input_df["ai_04_m2amps"]
        tensao = tensao = input_df["ai_11_altoutvolts"]

    # powers_diesel = powers_diesel / 1000  # Conversão para kW

    # ----------------------------------------------------------------------------------------------------------------------------------------------------
    # ----------------------------------------------- Gráfico de Potência, Corrente e Tensão de Entrada -------------------------------------------------
    # ----------------------------------------------------------------------------------------------------------------------------------------------------  

    fig, axs = plt.subplots(3, 1, figsize=(fig_width_cm, fig_height_cm*1.2), sharex=True)
    axs[0].set_title('Dados do Perfil de Potência (Dados Sintético)')
    axs[0].plot(time, tensao, linewidth = 2, label='Tensão [V]', color='tab:blue')
    axs[0].set_ylabel('Tensão [V]')
    axs[0].grid()
    axs[0].legend(loc='upper right')

    axs[1].plot(time, corrente, linewidth = 2, label='Corrente [A]', color='tab:orange')
    axs[1].set_ylabel('Corrente [A]')
    axs[1].grid()
    axs[1].legend(loc='upper right')

    axs[2].plot(time, powers_diesel/1000, linewidth = 2, label='Potência [kW]', color = "tab:green")
    axs[2].set_ylabel('Potência [kW]')
    axs[2].set_xlabel('Tempo [s]')
    axs[2].set_xlim(0, len(input_df))
    axs[2].hlines([Pth, -Pth], time[0], time[-1], linestyle = "dashed", color = "tab:red")
    axs[2].text(107, Pth + 0.05, f"Limiar: {Pth} kW", ha='center', va='bottom', color='red')
    axs[2].text(111, -Pth - 530, f"Limiar: {-Pth} kW", ha='center', va='bottom', color='red')
    axs[2].grid()
    axs[2].legend(loc="upper right")


    plt.tight_layout()
    plt.savefig(diretorio_figuras + f"_02_power_current_voltage.pdf", bbox_inches='tight')
    plt.show(block=False)

# ----------------------------------------------------------------------------------------------------------------------------------------------------
# ----------------------------------------------- Gráfico de Potência e Corrente usando subplots -------------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------------------------------------

    sim_time = np.arange(len(sim._p_batt))
    fig, axs = plt.subplots(3, 2, figsize=(fig_width_cm*1.5, fig_height_cm*1.2), sharex=True)

    # Potência em kW
    p_batt_kw = np.array(sim._p_batt) / 1e3
    p_bat_aux_kw = np.array(sim._p_aux) / 1e3

    color_power = "tab:green" 
    color_voltage = "tab:blue"
    color_current = "tab:orange"
    color_reject_power = "tab:red"
    color_soc = "tab:purple"

    # -------   bateria     -------------
    axs[0, 0].set_title("Bateria")
    axs[0, 0].plot(time, p_batt_kw, linewidth = 2, label='Potência Bateria', color=color_power)
    axs[0, 0].legend(loc = 'upper right')
    axs[0, 0].set_ylabel("Potência [kW]")
    axs[0, 0].grid()

    axs[1, 0].plot(time, sim._i_bat, linewidth = 2, label='Corrente Bateria', color=color_current)
    axs[1, 0].legend(loc = 'upper right')
    axs[1, 0].set_ylabel("Corrente [A]")
    axs[1, 0].grid()

    axs[2, 0].plot(time, np.array(sim._p_bat_reject), linewidth = 2, label='Potência Rejeitada Bateria [kW]', color=color_reject_power)
    axs[2, 0].legend(loc = 'upper right')
    axs[2, 0].set_ylabel("Potência")
    axs[2, 0].set_xlabel("Tempo [s]")
    axs[2, 0].grid()
    axs[2, 0].set_xlim([0, sim_time[-1]])


    # -------   bateria auxiliar     -------------
    axs[0, 1].set_title("Bateria Auxiliar")
    axs[0, 1].plot(time, p_bat_aux_kw, linewidth = 2, label='Potência Bateria Auxiliar', color=color_power)
    axs[0, 1].legend(loc = 'upper right')
    axs[0, 1].grid()

    axs[1, 1].plot(time, sim._i_aux, linewidth = 2, label='Corrente Bateria Auxiliar', color=color_current)
    axs[1, 1].legend(loc = 'upper right')
    axs[1, 1].grid()

    axs[2, 1].plot(time, np.array(sim._p_aux_reject), linewidth = 2, label='Potência Rejeitada Bateria Auxiliar [kW]', color=color_reject_power)
    axs[2, 1].legend(loc = 'upper right')
    axs[2, 1].set_xlabel("Tempo [s]")
    axs[2, 1].grid()
    axs[2, 1].set_xlim([0, time[-1]])

    plt.tight_layout()
    plt.savefig(diretorio_figuras + f"_03_power_current_voltage_subplots.pdf", bbox_inches='tight')    
    plt.show(block=False)

    # ----------------------------------------------------------------------------------------------------------------------------------------------------
    # ----------------------------------------------- Gráfico SoC, Tensão e Corrente: Bateria x Bateria Auxiliar -------------------------------------------------
    # ----------------------------------------------------------------------------------------------------------------------------------------------------

    fig, axs = plt.subplots(3, 2, figsize=(fig_width_cm*1.5, fig_height_cm*1.2), sharex=True)

    # Linha 1: SoC
    axs[0, 0].plot(time, sim._SoC, linewidth = 2, color=color_soc, label='SoC Bateria')
    axs[0, 0].set_ylabel(r'SoC [\%]')
    axs[0, 0].legend(loc='upper right')
    axs[0, 0].grid()

    axs[0, 1].plot(time, sim._SoC_aux, linewidth = 2, color=color_soc, label='SoC Bateria Auxiliar')
    axs[0, 1].legend(loc='upper right')
    axs[0, 1].grid()

    # Linha 2: Tensão
    axs[1, 0].plot(time, sim._v_banco_bat, linewidth = 2, color=color_voltage, label='Tensão Bateria')
    axs[1, 0].set_ylabel('Tensão [V]')
    axs[1, 0].legend(loc='upper right')
    axs[1, 0].grid()

    axs[1, 1].plot(time, sim._v_banco_aux, linewidth = 2, color=color_voltage, label='Tensão Bateria Auxiliar')
    axs[1, 1].legend(loc='upper right')
    axs[1, 1].grid()

    # Linha 3: Corrente
    axs[2, 0].plot(time, sim._i_bat, linewidth = 2, color=color_current, label='Corrente Bateria')
    axs[2, 0].set_ylabel('Corrente [A]')
    axs[2, 0].set_xlabel('Tempo [s]')
    axs[2, 0].legend(loc='upper right')
    axs[2, 0].set_xlim([0, time[-1]])
    axs[2, 0].grid()

    axs[2, 1].plot(time, sim._i_aux, linewidth = 2, color=color_current, label='Corrente Bateria Auxiliar')
    axs[2, 1].set_xlabel('Tempo [s]')
    axs[2, 1].legend(loc='upper right')
    axs[2, 1].set_xlim([0, time[-1]])
    axs[2, 1].grid()

    plt.suptitle('SoC, Tensão e Corrente: Bateria (esq.) x Bateria Auxiliar (dir.)')
    plt.tight_layout()
    plt.savefig(diretorio_figuras + f"_04_soc_voltage_current.pdf", bbox_inches='tight')
    plt.show(block=False)



    # ----------------------------------------------------------------------------------------------------------------------------------------------------
    # ---------------------------------------------- Comparação entre a potência do diesel e a gerenciada ------------------------------------------------
    # ----------------------------------------------------------------------------------------------------------------------------------------------------
    plt.figure(figsize=(fig_width_cm, fig_height_cm/1.5))
    p_rej_total = np.array(sim._p_bat_reject) + np.array(sim._p_aux_reject)
    pot_simulada = (np.array(sim._p_batt) + np.array(sim._p_aux) + np.array(p_rej_total) * 1000) / 1e3  # kW
    pot_simulada_2 = (np.array(sim._p_batt) + np.array(sim._p_aux)) / 1e3  # kW
    plt.plot(time, powers_diesel / 1000, label='Potência Sistema (Diesel) [kW]', color='black')
    plt.plot(time, pot_simulada, label='Potência Administrada Total [kW]', color='tab:blue', linestyle='--')
    plt.plot(time, pot_simulada_2, label='Potência Bateria + Bateria Auxiliar [kW]', color='tab:red', linestyle='--')
    plt.ylabel('Potência [kW]')
    plt.xlabel('Tempo [s]')
    plt.title('Comparação: Potência do Sistema vs. Simulação')
    plt.legend(loc='upper right')
    plt.grid()
    plt.xlim([0, time[-1]])
    plt.tight_layout()
    plt.savefig(diretorio_figuras + f"_05_power_comparison.pdf", bbox_inches='tight')
    plt.show(block=False)


    plt.figure(figsize=(fig_width_cm, fig_height_cm/1.5))
    plt.plot(sim._aux_hyst_mode_vector, linewidth = 2, color='tab:blue', label='Modo de Histerese')
    plt.ylabel('Modo de Histerese')
    plt.xlabel('Tempo [s]')
    plt.title('Modo de Histerese')
    plt.legend(loc='upper right')
    plt.grid()
    plt.xlim([0, time[-1]])
    plt.tight_layout()
    # plt.savefig(diretorio_figuras + f"_06_hysteresis_mode.pdf", bbox_inches='tight')
    plt.show(block=True)
