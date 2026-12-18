# Organização do código

- `src/`: código principal (`main.py`, `Plots.py`, `simulation.py`, `simulation_sem_filtro.py` e `batt.py`).
- `testes/`: scripts de teste e simulação.
- `LUT/`: geradores e ferramentas relacionadas às tabelas LUT.

Os scripts podem ser executados a partir da raiz do projeto, por exemplo:

```powershell
python src\main.py
python src\Plots.py
python testes\Teste_filtro.py
python testes\Teste_LUT.py
python LUT\Gerador_LUT_SOCxTensao.py
```
