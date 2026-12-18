# Resposta do Volve2OPM a pulsos independentes de injeção

Este experimento compara a resposta de líquido dos produtores F‑12 e F‑14 a perturbações separadas nos injetores F‑4 e F‑5. Usa o deck público [Volve2OPM de Chris Dinneen](https://github.com/dabiged/Volve2OPM/tree/8c724cfca4ec44c0a95ed880d7473eefae0a531a), derivado dos dados da Equinor, com OPM Flow 2026.10. O autor da adaptação documenta diferenças de poços, permeabilidade e falhas em relação ao modelo ECLIPSE distribuído pela Equinor. Os resultados se referem a essa realização de reservatório.

## Protocolo

1. Reproduzir o histórico do deck até um arquivo de reinício. A preparação ativa a simulação, preserva o cronograma histórico e pede saídas por poço. O OPM Flow executa a solução black-oil com a configuração padrão do solver, que ignora a palavra-chave TUNING da versão original.
2. Iniciar todos os cenários do mesmo estado salvo. Para os produtores ativos, fixar a pressão de fundo no valor simulado na data de reinício. Fixar as vazões de água de F‑4 e F‑5 no valor simulado nessa data, com limite comum de pressão de 500 bar absolutos. Os demais controles e poços fechados seguem o mesmo cronograma em todos os cenários.
3. Perturbar a vazão-alvo de um único injetor por 30 dias e restaurar a vazão de referência por mais 60 dias. Simular os dois sinais e o caso sem pulso. Comparar as respostas acumuladas em 1, 7, 30 e 90 dias.
4. Estimar, para cada par, o volume de líquido adicional por volume de água adicional injetada, em m³ de superfície por m³ de superfície. Usar a diferença entre a simulação de pulso positivo e a de pulso negativo tanto no numerador quanto no denominador. Tabular óleo e água produzida em separado.

~~~math
g_{ij}(H) = \frac{V_{liq,j}^{(+)}(H)-V_{liq,j}^{(-)}(H)}
                  {V_{inj,i}^{(+)}(H)-V_{inj,i}^{(-)}(H)}
~~~

O controle exige que a água efetivamente injetada se desvie da referência em cada sentido em pelo menos 90% do pulso esperado. A diferença de injeção de água em qualquer outro poço pode ser de até 1% desse pulso, a diferença de gás deve ficar abaixo de 1 m³ de superfície e a pressão de fundo de cada produtor controlado deve ficar a até 0,10 bar do alvo. A classificação fica indeterminada quando os dois ganhos são não positivos ou ficam separados por até 5% do maior valor absoluto. Os 5% são uma regra prática de ordenação, sem interpretação como intervalo de confiança.

## Resultados

O reinício de 6 de dezembro de 2008 compara o caso sem pulso com quatro cenários para cada amplitude (±5% e ±10%). Aos 30 e 90 dias, a ordem se repetiu nas duas amplitudes. F‑4 teve a maior resposta em F‑12 e F‑5 em F‑14. O ganhador mudou com a amplitude em F‑12 no dia 1 e em F‑14 no dia 7.

Passaram nos controles 64 de 64 linhas de produtor, injetor, amplitude e horizonte. A tabela mostra as respostas aos 90 dias. Os valores são m³ de líquido produzido por m³ de água injetada, em condições de superfície.

| Estado inicial | Pulso | Produtor | F‑4 | F‑5 | Maior resposta |
| --- | ---: | --- | ---: | ---: | --- |
| 2008-12-06 | ±10% | F-12 | 0,316 | 0,224 | F-4 |
| 2008-12-06 | ±10% | F-14 | 0,369 | 0,436 | F-5 |
| 2008-12-06 | ±5% | F-12 | 0,316 | 0,224 | F-4 |
| 2008-12-06 | ±5% | F-14 | 0,370 | 0,434 | F-5 |
| 2012-12-05 | ±10% | F-12 | 0,455 | 0,433 | indeterminado |
| 2012-12-05 | ±10% | F-14 | 0,453 | 0,480 | F-5 |
| 2015-03-05 | ±10% | F-12 | 0,186 | 0,124 | F-4 |
| 2015-03-05 | ±10% | F-14 | 0,428 | 0,384 | F-4 |

![Resposta de líquido nos quatro horizontes](resposta_dinamica_volve.png)

A linha pontilhada marca o fim do pulso. [Ganhos, volumes em óleo e água e controles](resposta_dinamica_volve.csv) · [Classificação por horizonte](ordenacao_dinamica_volve.csv) · [Parâmetros do piloto](experimento_2008-12-06.json) · [Verificação da continuidade após reinício em 2009](continuidade_reinicio.csv). [Parâmetros de W1](experimento_2012-12-05.json). [Parâmetros de W3](experimento_2015-03-05.json). 

## Comparação com o D3

A tabela compara os pulsos de ±10% aos 90 dias com o CRM, o TreeSHAP e a permutação agrupada nas janelas que contêm os estados iniciais simulados. Os intervalos do CRM estimam a diferença entre F‑4 e F‑5, condicionalmente aos tempos de resposta ajustados. As atribuições preditivas aparecem por semente.

| Janela | Estado inicial | Produtor | OPM Flow | CRM | TreeSHAP (17, 42, 2026) | Permutação (17, 42, 2026) |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | 2012-12-05 | F-12 | indeterminado | F-4 (IC inclui zero) | F-4, F-4, F-4 | F-5, indeterminado, F-5 |
| W1 | 2012-12-05 | F-14 | F-5 | F-5 (IC inclui zero) | F-4, F-4, F-4 | indeterminado, indeterminado, indeterminado |
| W3 | 2015-03-05 | F-12 | F-4 | F-4 (IC inclui zero) | F-4, F-5, F-4 | F-4, F-4, F-4 |
| W3 | 2015-03-05 | F-14 | F-4 | F-5 | F-5, F-4, F-5 | indeterminado, F-4, indeterminado |

[Resultados nos quatro horizontes e limites dos intervalos do CRM](comparacao_crm_shap_volve.csv).

Em W1, a diferença aos 90 dias ficou abaixo de 5% em F‑12. Em F‑14, F‑5 ficou à frente por cerca de 6%. Esse resultado de F‑14 coincide com a estimativa pontual do CRM. O intervalo do CRM inclui empate e o TreeSHAP apontou F‑4 nas três sementes.

Em W3, aos 90 dias, F‑4 ficou à frente nos dois produtores. Em F‑12, o resultado coincide com a estimativa pontual do CRM e com duas sementes do TreeSHAP. Em F‑14, diverge do CRM e de duas sementes do TreeSHAP. A resposta em líquido de F‑14 foi 0,428 para o pulso em F‑4 e 0,384 para o pulso em F‑5. A água correspondeu a cerca de 91% e 96% desses incrementos, respectivamente. O reinício anterior em W3, de 5 de dezembro de 2014, foi excluído porque F‑12 estava parado no histórico do modelo.

O simulador fornece a resposta de um cenário de controle definido. No D3, os ganhos do CRM são ajustados a observações e o TreeSHAP atribui previsões de um XGBoost às variáveis de entrada. A comparação usa a ordem dos injetores e preserva os resultados por semente. As magnitudes têm interpretações diferentes. Uma janela de resposta de até 90 dias não determina o ganho de longo prazo do CRM, cujos tempos ajustados em W3 foram 730 e 448 dias para F‑12 e F‑14. O deck foi adaptado de um modelo com histórico de produção, portanto fornece um referencial físico complementar. Para inferir uma ordenação no campo seria necessário avaliar outras realizações, inclusive o deck oficial, e a incerteza de ajuste com dados observados.

## Como reproduzir

A execução usa Linux, Python e as duas distribuições OPM com a mesma versão. Reserve espaço para o modelo baixado e os arquivos de reinício. Execute o histórico e os cenários em sequência em máquinas com memória limitada.

~~~bash
git clone https://github.com/dabiged/Volve2OPM.git
git -C Volve2OPM checkout 8c724cfca4ec44c0a95ed880d7473eefae0a531a
python -m venv .venv
source .venv/bin/activate
python -m pip install opm==2026.10 opm-simulators==2026.10 matplotlib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LC_ALL=C.UTF-8
python perturb_volve.py baseline Volve2OPM trabalho/historico
python run_flow.py trabalho/historico/BASE.DATA > trabalho/historico/run.log 2>&1
~~~

Para recriar o piloto, use o reinício do passo 37 (6 de dezembro de 2008).

~~~bash
python perturb_volve.py cases trabalho/historico/BASE.DATA trabalho/historico/run.log 37 trabalho/piloto --pulse-percent 5 10
for deck in trabalho/piloto/*/*.DATA; do
  python run_flow.py "$deck" > "$(dirname "$deck")/run.log" 2>&1 || exit 1
done
python summarize_volve.py trabalho/resultados --experiment trabalho/piloto - trabalho/historico/BASE.ESMRY --d3-tables ../results/tabelas
python plot_volve.py trabalho/resultados/resposta_dinamica_volve.csv trabalho/resultados/resposta_dinamica_volve.png
~~~

Para reproduzir os demais estados, use o passo registrado no JSON de cada experimento. Gere os cenários com a amplitude de 10% e repita a execução. Passe uma opção de experimento para cada pasta, seguida do número da janela e do resumo do histórico que gerou o estado inicial. As fases que deram origem aos estados salvos estão descritas no registro de execução.

Na execução arquivada, o histórico foi interrompido e retomado dos passos 64 (3 de agosto de 2009) e 101 (8 de agosto de 2010). A entrada e o resumo de cada trecho foram preservados até a extração dos estados. Os diagnósticos no [primeiro](continuidade_reinicio.csv) e no [segundo](continuidade_reinicio_2010.csv) reinícios mostram injeção idêntica nos pontos comparados. No segundo, a maior diferença de vazão de óleo foi de 29 m³/d (1,28%) e a maior de pressão de fundo, de 0,77 bar. Os cenários de cada experimento reiniciaram do mesmo arquivo binário.

O repositório Volve2OPM contém o deck e sua licença. A extensão inclui os scripts, parâmetros e resultados tabulares gerados para o D3. Consulte a [documentação da interface Python do OPM Flow](https://opm.github.io/opm-python-documentation/master/simulators.html) e o [inventário oficial do Volve](https://www.equinor.com/content/dam/statoil/documents/what-we-do/Equinor-HRS-Terms-and-conditions-for-licence-to-data-Volve.pdf#page=7).
