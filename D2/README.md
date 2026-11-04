# D2 Previsão de produção: declínio de Arps versus deep learning

Responsável: Gleidson Henrique Brito de Souza

## Pergunta

Quando o deep learning supera a curva de declínio de Arps, e por quanto tempo à frente a previsão continua confiável?

## Métodos previstos

| Parte | Métodos |
|---|---|
| Modelo físico | declínio exponencial e hiperbólico de Arps ajustado por poço |
| Supervisionado | XGBoost com defasagens e variáveis operacionais (horas em produção, choke, pressões); LSTM e TCN; híbrido que corrige o resíduo de Arps |
| Não supervisionado | agrupamento das curvas normalizadas de produção (K-means com DTW) |
| XAI e incerteza | SHAP sobre as variáveis operacionais; previsões P10, P50 e P90 por regressão quantílica ou ensembles |
| Validação | últimos 20% da história de cada poço e walk-forward; teste adicional treinando em uns poços e prevendo outros |
| Métricas | RMSE, MAPE e erro na produção acumulada |

## Dados

Aba `Daily Production Data` de `Volve production data.xlsx` (Equinor): produção diária por poço de 2007 a 2016. No Databricks é lida de `/Volumes/equinor_asa_volve_data_village/public/volve/Production_data/`; uma cópia está em `../dados/`.

## Conteúdo

| Arquivo | O que faz | Saída |
|---|---|---|
| `notebooks/01_leitura_metafile_witsml.ipynb` | primeira leitura de um arquivo do Volve no Databricks (MetaFileInfo do poço F-4) | |
| `notebooks/02_arps_exponencial_F-1C.ipynb` | lê a produção diária, plota o histórico de óleo do F-1 C, ajusta Arps exponencial e mostra a estatística descritiva (código original, separado em células, com as figuras salvas) | `results/figuras/historico_oleo_F-1C.png`, `results/figuras/arps_exponencial_F-1C.png` |
| `notebooks/03_reproducao_ng2022.ipynb` | reprodução do exemplo de referência (Ng et al., 2022) no F-14, teste sem as entradas medidas junto com o óleo e Arps no mesmo caso cego | `results/tabelas/ng2022_*.csv`, `results/figuras/ng2022_caso_cego_F-14.png` |

## Como rodar

- **Notebook 01** lê um arquivo WITSML no volume da Equinor e só roda no Databricks.
- **Notebooks 02 e 03** rodam no Databricks ou localmente: procuram a planilha no volume da Equinor e, se não acharem, em `../../dados/`. Na raiz, `python rodar_tudo.py` executa os dois e confere os resultados.

## Resultados até 04/11

- F-1 C: 746 dias registrados, mediana de 200,7 m³/d e pico de 1549,8 m³/d; 42% dos dias com produção zero.
- Arps exponencial ajustado nos 430 dias com produção positiva: qᵢ = 697,4 m³/d e D = 0,00203 por dia.
- Reprodução de Ng et al. (2022), F-14, 1093 dias desde 01/07/2013: treino, validação e teste batem com o artigo (R² acima de 0,94), mas o caso cego dos últimos 25% não (R² de −3,6 no SVR, contra 0,95 no artigo).
- A previsão do artigo depende do volume de gás do mesmo dia (correlação de 0,996 com o óleo): uma regressão linear só com ele dá R² de 0,92 no caso cego. Sem gás, água e tempo, SVR e FNN perdem para Arps exponencial ajustado na modelagem (R² de 0,68 e RMSE de 18,5 m³/d no caso cego).

## Origem

Repositório `gleidsonbritosouza-droid/volve-ml-bloco-d` (commit 2defdbd). Os notebooks foram renomeados para seguir o padrão do bloco: `Leitura_Dados_Volve_Gleidson. (2).ipynb` → `01_leitura_metafile_witsml.ipynb` e `New Notebook 2026-10-27 17_29_35.ipynb` → `02_arps_exponencial_F-1C.ipynb`. As figuras foram extraídas das saídas do notebook 02.

## Referências

- Arps, J. J. (1945). Analysis of decline curves. *Transactions of the AIME* 160(1), 228-247. https://doi.org/10.2118/945228-G
- Hochreiter, S., Schmidhuber, J. (1997). Long short-term memory. *Neural Computation* 9(8), 1735-1780. https://doi.org/10.1162/neco.1997.9.8.1735
- Ng, C. S. W., Jahanbani Ghahfarokhi, A., Nait Amar, M. (2022). Well production forecast in Volve field: application of rigorous machine learning techniques and metaheuristic algorithm. *J. Pet. Sci. Eng.* 208, 109468. https://doi.org/10.1016/j.petrol.2021.109468 (exemplo de referência da aula, NTNU)
- Bai, S., Kolter, J. Z., Koltun, V. (2018). An empirical evaluation of generic convolutional and recurrent networks for sequence modeling. arXiv:1803.01271
