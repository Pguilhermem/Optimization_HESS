# Despacho de dois bancos de baterias

Experimento independente de `src/main.py`. A base anterior é compartilhada pelos dois pesquisadores. Execute na raiz do repositório com Python 3.12 em ambiente dedicado. Os nomes das duas planilhas esperadas em `data/` estão em `ic_hess/dados.py`.

```powershell
py -3.12 -m venv .venv-ic
.\.venv-ic\Scripts\python.exe -m pip install -r ic_hess/requirements.txt
.\.venv-ic\Scripts\python.exe -m unittest -v ic_hess.test_ic
.\.venv-ic\Scripts\python.exe -m ic_hess.rodar --saida resultados_ic/base
.\.venv-ic\Scripts\python.exe -m ic_hess.rodar --config ic_hess/refino.json --saida resultados_ic/refino
```

Use outra pasta de saída para repetir. Em Linux substitua o executável por `.venv-ic/bin/python`. Para uma planilha isolada, acrescente `--perfis UMAX`. Para dados externos, use `--dados CAMINHO`. Não versione dados derivados sem autorização.

## Convenções

Amostra de 1 s. A média do produto tensão × corrente M2 estima potência em kW, positiva em tração. O limite comum é aplicado antes da alocação. Para cada banco, potência assinada x no barramento e energia acima do mínimo em kW·s seguem E' = E − x − perdas. A janela começa no limite inferior do SOC. O estado inicial de OPT é livre e periódico. As regras causais partem de meia janela e repetem o ciclo para medir o regime periódico. O filtro de primeira ordem é inicializado na órbita periódica do sinal repetido, equivalente ao aquecimento. Não use esse ensaio para estimar desempenho a frio.

Os dois bancos têm limites nominais simétricos. Os parâmetros são cenários exploratórios. As resistências aproximam perdas pela corrente nominal equivalente. Os conversores usam uma curva simétrica de perdas sem consumo em vazio. As perdas são interpoladas linearmente nos mesmos nós para todas as regras. Em `config.json`, b e c são adimensionais e a perda do conversor é escala × (b q + c q²/Q), q = |x| e Q = potência nominal do banco. Escala zero mantém as perdas da bateria. Nenhum coeficiente é uma medição de DAB.

LPF filtra a potência para o banco 1 e realoca o residual factível. PROP divide pelas potências nominais. MIN_BAT e MIN ordenam segmentos por perda marginal de célula ou total para atender ao máximo instantâneo. OPT maximiza a energia entregue no ciclo por programação linear esparsa. A relaxação permite preencher segmentos fora de ordem. O replay obrigatório verifica os estados físicos reconstruídos das potências e rejeita resultados inviáveis. Se o replay fecha, a solução física atinge o limite superior da relaxação para o modelo linear por partes. Empates podem mudar as trajetórias. Não se exige um único despacho ótimo.

## Resultados e calibração

`resumo.csv` traz métricas por execução, `execucao.json` contém configuração e hashes, `comparacao.png` compara déficits relativos à referência na maior escala. Cada série inclui tempo, potência solicitada, potências por banco, energias iniciais de cada passo acima do mínimo em kWh e perdas em kW. Os sufixos 1 e 2 seguem a ordem das células no JSON. Energia de tração é a contribuição do armazenamento. Retorno percentual usa a frenagem após o teto do barramento. Déficit indefinido aparece vazio.

Para ajustar o modelo, forneça CSV com cabeçalho `banco,p_pu,perda_pu`, nomes LFP e LTO, potência absoluta e perdas divididas pela potência nominal de cada porta. Use um arquivo por condição de tensão e sentido para diagnosticar assimetrias. Execute `python -m ic_hess.ajustar curvas.csv ajustado.json` e depois `python -m ic_hess.rodar --config ajustado.json --saida resultados_ic/ajuste`. O ajuste é quadrático não negativo sem intercepto e exige cobertura de baixa e plena carga. Teste em pontos independentes. Se houver assimetria importante, consumo em vazio ou descontinuidades, a curva simétrica não se aplica. Não extrapole os resultados para validação térmica, projeto de hardware ou previsão de vida útil.

## Sensibilidade ao momento da descarga

Execute `python -m ic_hess.tempo --saida resultados_ic/tempo.csv`. Mantém MIN e limita só a descarga a uma fração fixa da soma das potências nominais. Repete o ciclo para cada teto. Ganho em kWh refere-se a MIN sem redução. Compare também captura e perdas. Selecionar um teto após observar uma viagem constitui ajuste retrospectivo. Para testar transferência, aplique o valor congelado ao outro perfil sem reajuste.

## Fronteira de corrente de carga

Execute `python -m ic_hess.corrente --saida resultados_ic/corrente.csv`. A cada teto de corrente de carga imposto somente à LFP, o LP maximiza a energia líquida entregue pelo conjunto. Os segmentos superiores são truncados sem redimensionar as portas ou as células. A coluna servico_pct usa como referência OPT sem redução de teto no mesmo perfil, composição e cenário de perdas. Para um serviço externo, selecione o menor teto testado com capacidade de atender à meta. A malha fornece um intervalo para o limiar. Correntes são equivalentes em tensão nominal e não constituem estimativa de envelhecimento. O despacho ótimo pode não ser único.

## Descarga imediata e distribuída

Execute `python -m ic_hess.subida --saida resultados_ic/subida.csv`. Seleciona trechos contínuos acima de 50 kW por pelo menos 50 s. A potência positiva não confirma a inclinação. O ensaio é isolado, com SOC inicial de 50% e janela centrada, partilha proporcional às potências nominais e conversão ×1. A referência entrega o orçamento no início. A segunda política limita cada banco para entregar a mesma energia útil no trecho. A terceira iguala a energia retirada internamente de cada banco e compara a entrega útil. A duração completa é conhecida, logo os tetos são retrospectivos. A taxa C equivale à potência da porta dividida pela energia nominal. SOC é uma aproximação energética. O ensaio não prevê envelhecimento.
