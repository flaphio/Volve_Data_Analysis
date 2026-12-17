# D2 Previsão de produção: declínio de Arps versus deep learning

Responsável: Gleidson Henrique Brito de Souza

## Pergunta

Quando o deep learning supera a curva de declínio de Arps, e por quanto tempo à frente a previsão continua confiável?

## Métodos da análise original

| Parte | Métodos |
|---|---|
| Modelo físico | declínio exponencial e hiperbólico de Arps, ajustado só nos 80% iniciais da história do poço |
| Supervisionado | Ridge (referência linear), XGBoost, LSTM e TCN; híbridos com XGBoost ou LSTM sobre o resíduo de Arps hiperbólico |
| Não supervisionado | PCA das variáveis operacionais e agrupamento das curvas normalizadas de todos os produtores (k-means com DTW) |
| XAI e incerteza | SHAP do XGBoost; previsões P10, P50 e P90 por regressão quantílica |
| Validação | divisão cronológica (80% iniciais para ajuste, 20% finais para teste); previsão recursiva de 1, 7, 15, 30, 45 e 60 registros positivos; validação deixando um poço de fora; divisão aleatória só como referência do otimismo |
| Métricas | RMSE, MAE, MAPE, R², NRMSE, WAPE, sMAPE e erro na produção acumulada |

Poço principal: F-1 C (`NO 15/9-F-1 C`).

## Dados

Aba `Daily Production Data` de `Volve production data.xlsx` (Equinor): produção diária por poço de 2007 a 2016. O notebook lê a planilha de `/Volumes/equinor_asa_volve_data_village/public/volve/Production_data/` no Databricks; uma cópia está em [`../dados/`](../dados/).

## Conteúdo

| Arquivo | O que faz |
|---|---|
| `notebooks/01_previsao_producao_F-1C.ipynb` | notebook único do D2, seções 0 a 12: dados, Arps, Ridge, XGBoost, híbridos, LSTM e TCN, tabela de 1 passo à frente, previsão recursiva, incerteza, SHAP, DTW, validação por poço, métricas complementares e figura final a 300 dpi |
| `results/figuras/`, `results/tabelas/` | figuras e tabelas da etapa de 04/11 (histórico e Arps do F-1 C, reprodução de Ng et al., 2022) |

Os notebooks da etapa de 04/11 (`01_leitura_metafile_witsml`, `02_arps_exponencial_F-1C` e `03_reproducao_ng2022`) foram retirados da pasta em 24/11 e continuam no histórico do Git (commit `2c9bf90`). As figuras e tabelas que eles geraram ficaram em `results/`.

## Como rodar

No Databricks, com acesso ao catálogo `equinor_asa_volve_data_village`: importar o notebook e executar. A primeira linha instala as dependências (`%pip install -q openpyxl xgboost tslearn shap torch`). A figura final é gravada em `figuras_d2/` na pasta de trabalho do Databricks. Para rodar localmente, troque `caminho_arquivo` por `../../dados/Volve production data.xlsx`.

## Resultados históricos em registros positivos (F-1 C, teste cronológico)

Os horizontes da comparação histórica contam registros com vazão positiva. Nas previsões recursivas abaixo, o XGBoost usa as condições operacionais observadas para cada registro futuro.

- Um passo à frente, o XGBoost teve o menor erro (RMSE de 61,88 m³/d, MAE de 43,78 m³/d, R² de 0,585), 34% abaixo do RMSE do Arps exponencial (93,71 m³/d, R² de 0,049). A Ridge ficou no meio (73,71 m³/d); LSTM (85,26 m³/d) e TCN (94,58 m³/d) não superaram a Ridge.
- Os híbridos com resíduo estático pioraram em relação às partes isoladas (Arps com resíduo de XGBoost: 125,89 m³/d; com resíduo de LSTM: 98,66 m³/d). O híbrido aditivo com resíduo dinâmico chegou a 72,27 m³/d e, ajustado por busca em grade, a 68,61 m³/d (R² de 0,490; 67,67 m³/d com as vazões negativas zeradas), ainda acima do XGBoost puro.
- A divisão aleatória deu R² maior (0,636) com RMSE quase duas vezes maior (119,27 m³/d), sinal de que mede outra coisa.
- Na previsão recursiva, XGBoost e LSTM ficam próximos a um registro (47,43 e 46,70 m³/d); de 7 a 60 registros o XGBoost tem o menor RMSE (77,35 a 99,41 m³/d) e, em 60 registros, fica perto do Arps hiperbólico (102,44 m³/d).
- Nos cinco produtores, o XGBoost teve RMSE menor que o Arps hiperbólico em quatro (no F-11, 133,68 versus 595,96 m³/d); no F-15 D o Arps foi melhor (34,14 versus 48,20 m³/d). Deixando um poço de fora, R² de 0,901 (RMSE 425,86 m³/d), versus 0,944 (RMSE 323,52 m³/d) na divisão aleatória entre poços.
- O intervalo P10 a P90 da regressão quantílica cobriu 80,0% do teste do F-1 C. No SHAP, a vazão de óleo do dia anterior (OIL_LAG_1) domina. O agrupamento DTW separou os produtores em dois grupos (silhueta 0,198).
- Apresentação individual histórica: [`../docs/apresentacoes/D2_apresentacao.pptx`](../docs/apresentacoes/D2_apresentacao.pptx).

Até 04/11, a reprodução de Ng et al. (2022) no F-14 bateu com o artigo no treino, na validação e no teste, mas não no caso cego dos últimos 25% (R² de −3,6 no SVR, versus 0,95 no artigo); a previsão do artigo depende do volume de gás do mesmo dia (tabelas `ng2022_*.csv`).

## Validação em dias de calendário

A avaliação compara persistência, Arps exponencial e hiperbólico, Ridge, XGBoost, LSTM, TCN e Arps–XGBoost em cinco poços. Após o histórico inicial de 30 dias, três cortes de treino (60%, 70% e 80%) usam janelas de teste de 20% do calendário cada. As janelas adjacentes se sobrepõem. Os horizontes são 1, 7, 15, 30, 45 e 60 dias de calendário. As previsões usam informação disponível na origem e mantêm a última condição operacional. São 1.122 zeros de produção medidos e 175 datas ausentes. Os dias ausentes ficam fora dos alvos avaliados.

A persistência teve o menor MAE de um dia nos 15 recortes. Na janela final do F-1 C, o MAE foi 13,67 m³/d para persistência, 22,11 para XGBoost, 38,05 para TCN e 46,34 para LSTM. A sete dias, cinco comparações exploratórias favoreceram redes frente à persistência e às duas curvas de Arps. Os intervalos pareados usam blocos de calendário e ficam em branco onde faltam blocos. A tabela permite verificar cada combinação e a diferença entre o erro no dia-alvo e o RMSE médio ao longo da trajetória.

- [Script](validar_calendario.py) e [figura da última janela](results/figuras/validacao_calendario.png).
- [Cobertura](results/tabelas/cobertura_calendario.csv), [métricas pareadas](results/tabelas/validacao_calendario.csv) e [previsões por origem e dia-alvo](results/tabelas/previsoes_calendario.csv.gz).
- Da raiz, após instalar as dependências, rode `python D2/validar_calendario.py`.

A [apresentação final do Bloco D](../docs/apresentacoes/apresentacao_final_bloco_D.pptx) apresenta a validação atualizada.

## Relatório

[Abra o relatório executável no Colab](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D2/docs/relatorio/relatorio_D2_colab.ipynb) para consultar as tabelas da revisão `b8531fb` e recalcular os modelos.

Relatório individual em inglês, formato de artigo (Elsevier): [`docs/relatorio/relatorio_D2.pdf`](docs/relatorio/relatorio_D2.pdf), versão Word `relatorio_D2.docx` e fonte LaTeX em `docs/relatorio/latex/`. O notebook e os scripts em `docs/relatorio/scripts/` geram as figuras históricas, e a figura de calendário vem do script acima.

## Origem

Repositório `gleidsonbritosouza-droid/volve-ml-bloco-d` e envios diretos ao repositório do bloco (17/11 e 24/11). O notebook foi enviado como `New Notebook 2026.11.24.ipynb` e renomeado para `01_previsao_producao_F-1C.ipynb` para seguir o padrão do bloco, sem mudança no código. Ao enviar uma versão nova, use o mesmo nome, para não duplicar o arquivo.

## Referências

- Arps, J. J. (1945). Analysis of decline curves. *Transactions of the AIME* 160(1), 228-247. https://doi.org/10.2118/945228-G
- Bai, S., Kolter, J. Z., Koltun, V. (2018). An empirical evaluation of generic convolutional and recurrent networks for sequence modeling. arXiv:1803.01271. https://doi.org/10.48550/arXiv.1803.01271
- Chen, T., Guestrin, C. (2016). XGBoost: a scalable tree boosting system. *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, 785-794. https://doi.org/10.1145/2939672.2939785
- Hochreiter, S., Schmidhuber, J. (1997). Long short-term memory. *Neural Computation* 9(8), 1735-1780. https://doi.org/10.1162/neco.1997.9.8.1735
- Hoerl, A. E., Kennard, R. W. (1970). Ridge regression: biased estimation for nonorthogonal problems. *Technometrics* 12(1), 55-67. https://doi.org/10.1080/00401706.1970.10488634
- Karpatne, A. et al. (2017). Theory-guided data science: a new paradigm for scientific discovery from data. *IEEE Transactions on Knowledge and Data Engineering* 29(10), 2318-2331. https://doi.org/10.1109/TKDE.2017.2720168
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems 30*. https://doi.org/10.48550/arXiv.1705.07874
- Ng, C. S. W., Jahanbani Ghahfarokhi, A., Nait Amar, M. (2022). Well production forecast in Volve field: application of rigorous machine learning techniques and metaheuristic algorithm. *Journal of Petroleum Science and Engineering* 208, 109468. https://doi.org/10.1016/j.petrol.2021.109468
- Sakoe, H., Chiba, S. (1978). Dynamic programming algorithm optimization for spoken word recognition. *IEEE Transactions on Acoustics, Speech, and Signal Processing* 26(1), 43-49. https://doi.org/10.1109/TASSP.1978.1163055
