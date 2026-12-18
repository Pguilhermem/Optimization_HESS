import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os


class Batt():
    fig_width_cm = 24/2.4
    fig_height_cm = 18/2.4

    def __init__(self):
            """Inicializa os atributos da bateria."""

            # Parâmetros da bateria
            self._C = None
            self._Ns = None
            self._Np = None
            self._Nm = None
            self._Vnom = None

            # Estado inicial
            self._SoC = 50

            # Limites operacionais
            self._min_SoC = 20
            self._max_SoC = 80

            # Parâmetros elétricos
            self._C_rate_carga = None
            self._C_rate_descarga = None
            self._r_cell = 0.7e-3

            # LUTs
            self._LUT_path = None
            self._LUT_saude_path = None

            # Variáveis calculadas
            self._v_cel = None
            self._v_ocv = None
            self._total_energy = None
            self._SoC_Energy = None
            self._r_banco = None
            self._v_banco = None

    def setParams(self, C: float, Rcell: float, Ns: int, Np: int, Nm: int, Vnom: float, SoC: float, C_rate_carga: float = None, C_rate_descarga: float = None, DoD: float = None) -> None:
        """
        Configura os parâmetros da bateria
        :param float C: Taxa de descarga da bateria (Ah)
        :param float Rcell: Resistência interna da célula (Ohms)
        :param int Ns: Número de baterias em série
        :param int Np: Número de baterias em paralelo
        :param int Nm: Número de módulos
        :param float Vnom: Tensão nominal por célula (V)
        :param float SoC: Estado de carga inicial da bateria (%)
        :param float C_rate: Taxa C máxima permitida (opcional)
        :param float DoD: Depth of Discharge desejado (opcional, 0.0 a 1.0)
        :raises ValueError: Se os parâmetros forem inválidos
        """
        if any(x <= 0 for x in [C, Rcell, Ns, Nm, Vnom]):
            raise ValueError("Todos os parâmetros devem ser positivos")
        
        if not 0 <= SoC <= 100:
            raise ValueError("SoC deve estar entre 0% e 100%")

        self._C = C
        self._r_cell = Rcell
        if(Np != 0):
            self._r_banco = self._r_cell * (Ns * Nm)/Np
        else:
            self._r_banco = 0
        self._Ns = Ns
        self._Np = Np
        self._Nm = Nm
        self._Vnom = Vnom
        self._SoC = SoC
        self._total_energy = (Np * C) * (Ns * Nm * Vnom)  # Wh
        self._SoC_Energy = (SoC/100) * self._total_energy
        if C_rate_carga is not None:
            self._C_rate_carga = C_rate_carga
        if C_rate_descarga is not None:
            self._C_rate_descarga = C_rate_descarga
        if DoD is not None:
            self.setDoD(DoD)
        else:
            # Configura DoD padrão de 20% se não especificado
            self.setDoD(0.8)

        if self._Np == 0:
            self._SoC = 0.0
            self._SoC_Energy = 0.0
            self._min_SoC = 0.0
            self._max_SoC = 0.0
            self._v_cel = 0.0
            self._v_ocv = 0.0
            self._v_banco = 0.0

    def LUT(self, SoC: float, LUT_path: str) -> float:
        """
        Calcula a tensão da bateria de acordo com o SoC usando interpolação
        :param float SoC: Estado de carga da célula (%)
        :param str LUT_path: Caminho para o arquivo de lookup table
        :return float: Tensão correspondente (V)
        """
        try:
            df = pd.read_csv(LUT_path, sep=";")
            indice_proximo = (df['SoC'] - SoC).abs().idxmin() #encontra o ponto mais próximo
            tensao = df.loc[indice_proximo, 'Tensao'] #encontra o valor na tabela
            return float(tensao)
        except Exception as e:
            raise ValueError(f"Erro ao carregar LUT '{LUT_path}': {e}")

    def set_LUT(self, LUT_path: str):
        self._LUT_path = LUT_path

        try:
            if not isinstance(LUT_path, str) or not LUT_path.strip():
                raise TypeError("O caminho da LUT deve ser uma string não vazia.")

            if not os.path.isfile(LUT_path):
                raise FileNotFoundError(f"Arquivo LUT não encontrado: {LUT_path}")
            if self._SoC is None:
                raise ValueError("SoC não foi configurado.")

            if self._Ns is None or self._Ns <= 0:
                raise ValueError("Ns deve ser um número positivo.")

            if self._Nm is None or self._Nm <= 0:
                raise ValueError("Nm deve ser um número positivo.")

            if self._Np == 0:
                self._SoC = 0.0
                self._SoC_Energy = 0.0
                self._v_cel = 0.0
                self._v_ocv = 0.0
                self._v_banco = 0.0
                return

            self._v_cel = self.LUT(self._SoC, self._LUT_path)
            self._v_ocv = self._v_cel * self._Ns * self._Nm

            # Inicialmente, corrente zero
            self._v_banco = self._v_ocv - self._r_banco * 0

        except (ValueError, TypeError) as e:
            raise ValueError(f"Erro ao configurar a LUT da bateria: {e}")
    def Energy2SoC(self, energy: float) -> float:
        """
        Calcula o SoC da bateria baseado na energia armazenada
        :param float energy: Energia total armazenada (Wh)
        :return float: Estado de carga (%)
        """
        return (energy * 100) / self._total_energy

    def setCurrent(self, power: float) -> (float | float):
        """
        Calcula a corrente por célula baseada na potência requerida
        :param float power: Potência requerida (W)
        :return float i_sat: Corrente por célula (A)
        :return float p_reject: Potência rejeitada (kW)
        """
    
        if self._Np == 0:
            return 0.0, 0.0

        delta = self._v_ocv**2 - 4 * self._r_banco * power
        if delta < 0:
            delta = 0.0  # Evita raiz de número negativo (saturação de potência)
        i = (self._v_ocv - np.sqrt(delta)) / (2 * self._r_banco)  # Corrente calculada usando a equação quadrática
        i_sat = np.clip(i, -self._C_rate_carga * self._Np * self._C, self._C_rate_descarga * self._Np * self._C)       # Limita corrente usando taxa C
        v_banco = self._v_ocv - self._r_banco * i_sat                                                 # Cálcula tensão do banco                          # Calcula corrente rejeitada
        p_aceitavel = v_banco * i_sat
        p_reject = (power - p_aceitavel) / 1000                                                      # Calcula potência rejeitada
        return i_sat, p_reject

    def getTotalEnergy(self) -> float:
        """
        Retorna a energia total armazenada na bateria
        :return float: Energia total (Wh)
        """
        return self._total_energy
    
    
    def updateEnergy(self, current: float, dt: float) -> tuple[float, float, float, float, float, float]:
        """
        Atualiza a energia total da bateria usando contador de Coulomb
        :param float current: Corrente da bateria (A, + carga, - descarga)
        :param float dt: Intervalo de tempo (s)
        :return float SoC: SoC da bateria
        :return float v_banco: Tensão total do pack de bateria
        :return float p_reject: Potência rejeitada (kW)
        :return float i_bat: Corrente limitada por SoC e maximo/minimo de corrente (A)
        :return float p_actual: Potência associada à variação de energia armazenada no passo (W)
        :return float p_terminal: Potência elétrica nos terminais no passo (W)
        """
        # Calcula variação de energia
        if self._Np == 0:
            self._SoC = 0.0
            self._SoC_Energy = 0.0
            self._v_cel = 0.0
            self._v_ocv = 0
            self._v_banco = 0.0
            p_reject = 0
            i_bat = 0
            p_actual = 0.0
            p_terminal = 0.0
        else:
            # 1. Atualiza OCV com o SoC inicial do passo
            self._v_cel = self.LUT(self._SoC, self._LUT_path)
            self._v_ocv = self._v_cel * self._Ns * self._Nm

            # 2. Calcula variação de energia
            charge = -current * dt / 3600
            energy_variation = self._v_ocv * charge

            # 3. Atualiza e limita energia
            new_energy = self._SoC_Energy + energy_variation

            clip_energy = np.clip(
                new_energy,
                (self._min_SoC / 100) * self._total_energy,
                (self._max_SoC / 100) * self._total_energy
            )

            # 4. Calcula potência e corrente efetivas
            p_reject = -((new_energy - clip_energy) * 3600 / dt) / 1000   #kW

            i_bat = -((clip_energy - self._SoC_Energy) * 3600 / dt) / self._v_ocv

            # Potência associada à energia armazenada no passo (W)
            p_actual = -(clip_energy - self._SoC_Energy) * 3600 / dt
            # Usa a tensão de circuito aberto anterior à atualização do SoC neste passo.
            v_terminal = self._v_ocv - self._r_banco * i_bat
            p_terminal = v_terminal * i_bat

            # 5. Atualiza o estado da bateria
            self._SoC_Energy = clip_energy
            self._SoC = self.Energy2SoC(clip_energy)

            # 6. Atualiza OCV com o novo SoC
            self._v_cel = self.LUT(self._SoC, self._LUT_path)
            self._v_ocv = self._v_cel * self._Ns * self._Nm

            # 7. Calcula tensão terminal
            self._v_banco = self._v_ocv - self._r_banco * i_bat
                    
        return self._SoC, self._v_banco, p_reject, i_bat, p_actual, p_terminal
    
    # def verificaPotencia(self, Ed : float, dt : float) -> (float):
    #     """
    #     Método para verificar se o banco consegue absorver/fornecer energia
    #     :param float E_d: Energia que se deseja absorver/fornecer
    #     :param float dt: Tempo em segundos para se absorver a energia
    #     return power: potencia máxima que pode ser gerenciada pelo 
    #     """
    #     # ---------------------------------------- Restrição por Estado de Carga ----------------------------------------
        
        
    #     energia_maxima_absorvivel = (self._max_SoC/100) * self._total_energy - self._SoC_Energy
    #     energia_minima_absorvivel = (self._min_SoC/100) * self._total_energy - self._SoC_Energy

    #     clip_energy = np.clip(Ed, energia_minima_absorvivel, energia_maxima_absorvivel)

    #     # ------------------------------------------- Restrição por Corrente --------------------------------------------
    #     corrente_maxima_absorvivel = ( self._Np * 40 ) - self._i_bat
    #     corrente_minima_absorvivel = (-1 * self._Np * 40) - self._i_bat

    #     corrente_desejada = (Ed * dt) / self._v_ocv 

    #     clip_current = np.clip(corrente_desejada, corrente_minima_absorvivel, corrente_maxima_absorvivel)

    #     clip_energy_corrente = (self._v_ocv * clip_current) / dt

    #     return min([clip_energy, clip_energy_corrente])


    def setC_rate(self, C_rate_carga: float, C_rate_descarga: float) -> None:
        """
        Define a taxa C máxima permitida para a bateria.
        :param float C_rate: Taxa C desejada
        """
        if C_rate_carga <= 0:
            raise ValueError("A taxa C deve ser positiva.")
        if C_rate_descarga <= 0:
            raise ValueError("A taxa C deve ser positiva.")
        self._C_rate_carga = C_rate_carga
        self._C_rate_descarga = C_rate_descarga

    def getSoC(self) -> float:
            return self._SoC

    def setDoD(self, DoD: float) -> None:
        """
        Define o Depth of Discharge (DoD) da bateria.
        :param float DoD: DoD desejado (0.0 a 1.0, onde 0.2 = 20%)
        """
        if not 0.0 <= DoD <= 1.0:
            raise ValueError("DoD deve estar entre 0.0 e 1.0")
        
        # Calcula os limites baseado no SoC inicial e DoD
        half_DoD = DoD / 2
        self._min_SoC = self._SoC - (half_DoD * 100)
        self._max_SoC = self._SoC + (half_DoD * 100)
        
        # Garante que os limites não ultrapassem 0% ou 100%
        self._min_SoC = max(0, self._min_SoC)
        self._max_SoC = min(100, self._max_SoC)


    def batteryHealth(self, cycles_used: int, maximum_cycles: int, LUT_saude_path: str = None) -> float:
        """
        Calcula a saúde da bateria baseado no número de ciclos usados
        :param int cycles_used: Número de ciclos usados
        :param int maximum_cycles: Número máximo de ciclos antes da falha
        :return float: Saúde da bateria (%)
        """
        try:
            self._LUT_saude_path = LUT_saude_path
            df = pd.read_csv(self._LUT_saude_path, sep=";")
            indice_proximo = (df['Ciclos'] - (cycles_used % maximum_cycles)).abs().idxmin()
            health = df.loc[indice_proximo, 'Saude']
            # print(f"Indice: {indice_proximo}    ;   Ciclos: {cycles_used}   ;   Saúde da bateria: {health}%")
            return float(health)
        except Exception as e:
            print("Erro ao ler LUT de saúde da bateria:", e)
            raise
        
    def getVoltage(self) -> float:
        """
        Método para pegar a tensão atual do banco de baterias.
        """        
        return self._v_banco

    def plotBatterySoCGraph(self):
        """
        Plota o gráfico de Tensão x SoC da bateria
        """
        try:
            df = pd.read_csv(self._LUT_path, sep=";")
            df["SoC"] = 100 - df["SoC"]  # Inverte SoC para corresponder ao padrão de carga
            plt.figure(figsize=(self.fig_width_cm, self.fig_height_cm/1.5))
            plt.plot(df['SoC'], df['Tensao'], color = 'tab:blue', linewidth = 2, label = "Tensão da bateria")
            plt.grid()
            plt.xlim([0,100])
            # plt.ylim([2.5, 4.2])
            plt.xlabel(r"Estado de Carga [\%]")
            plt.ylabel("Tensão da célula [V]")
            plt.title("Curva característica da bateria")
            plt.tight_layout()
            plt.savefig("Figuras\\curva_soc_bateria.pdf", dpi=300, bbox_inches='tight')
            plt.show(block = False)
        except Exception as e:
            print("Erro ao plotar gráfico de SoC da bateria:", e)

    def plotBatteryHealthGraph(self):
        """
        Plota o gráfico de saúde da bateria
        """
        try:
            df = pd.read_csv(self._LUT_saude_path, sep=";")
            df.sort_values(by='Ciclos', inplace=True)
            plt.figure(figsize=(self.fig_width_cm, self.fig_height_cm/1.5))
            plt.plot(df['Ciclos'], df['Saude'], color = 'tab:blue', linewidth = 2, label = "Saúde da bateria")
            plt.grid()
            plt.xlim([0,5300])
            plt.ylim([60, 100])
            plt.xlabel("Número de Ciclos")
            plt.ylabel(r"Saúde da bateria [\%]")
            plt.title("Saúde da bateria por ciclos")
            plt.tight_layout()
            plt.savefig("Figuras\\curva_degradacao_bateria.pdf", dpi=300, bbox_inches='tight')
            plt.show(block = False)
        except Exception as e:
            print("Erro ao plotar gráfico de saúde da bateria:", e)


if __name__ == "__main__":
    batt = Batt()
    batt.setParams(40, 0.7e-3, 16, 3, 24, 3.25, 50, 10)
    batt.set_LUT("data\\LUT_batt.csv")
    batt.plotBatterySoCGraph()
    batt.batteryHealth(2000, 5500, "data\\LUT_saude_batt.csv")
    batt.plotBatteryHealthGraph()


    plt.show(block = True)
