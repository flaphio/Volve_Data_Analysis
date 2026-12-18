# D3 Conectividade injetor-produtor: CRM versus ML interpretável

Responsável: José Pedro da Rocha dos Santos

## Pergunta

A importância que o XAI atribui a cada injetor coincide com os ganhos de conectividade λ estimados pelo modelo de capacitância e resistência (CRM)?

## Métodos da análise original

| Etapa | O que faz |
|---|---|
| 1 Inspeção e preparação | leitura da planilha, ausentes, tipos, duplicidades por poço e data, classificação injetor ou produtor (`FLOW_KIND` conferido com `WELL_TYPE`), séries de óleo, gás, água produzida e água injetada |
| 2 Análise não supervisionada | correlações de Pearson e Spearman com defasagens de 0 a 180 dias por par injetor-produtor, tempo de resposta, k-means dos produtores (2 a 4 grupos pela silhueta) e projeção por PCA |
| 3 CRM | filtro exponencial da injeção, ganhos λ entre 0 e 1 com soma por injetor até 1, τ entre 1 e 730 dias, otimização SLSQP com cinco pontos iniciais (Yousef et al., 2006) |
| 4 Previsão do líquido | média, Ridge, XGBoost (ou HistGradientBoosting) e LSTM com a injeção defasada em 0, 7, 14, 30, 60 e 90 dias; teste nos 30% finais e divisão aleatória como diagnóstico |
| 5 XAI e incerteza | permutation importance agrupada por injetor (30 repetições), SHAP opcional, intervalo P10 a P90 por regressão quantílica e cobertura |
| 6 CRM versus XAI | rankings dos injetores por produtor, Spearman, Kendall, acerto do primeiro colocado e sobreposição dos três primeiros |
| 7 Óleo e água | previsão separada de óleo e água por produtor, teste nos 90 dias finais, Ridge, gradient boosting e híbrido ponderado pelo RMSE de validação (`TimeSeriesSplit`) |

## Dados

Aba `Daily Production Data` de `Volve production data.xlsx` (Equinor): 15.634 registros diários de setembro de 2007 a dezembro de 2016; 5 produtores (F-1 C, F-11, F-12, F-14, F-15 D) e 2 injetores (F-4, F-5). O notebook lê a planilha de `/Volumes/equinor_asa_volve_data_village/public/volve/Production_data` no Databricks; uma cópia está em [`../dados/`](../dados/).

## Conteúdo

| Arquivo | O que faz |
|---|---|
| [`d17.ipynb`](d17.ipynb) | notebook de exploração do D3 |
| [`02_d17_execucao_completa.ipynb`](02_d17_execucao_completa.ipynb) | execução histórica do d17: etapas 1 a 12, com LOPO, SHAP e LIME, robustez multi-horizonte e walk-forward |
| [Relatório D3 no Colab](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D3/docs/relatorio/relatorio_D3_colab.ipynb) | auditoria de injeção, comparação temporal e incerteza de CRM e SHAP |
| `docs/relatorio/relatorio_D3_v1.pdf` | relatório do D3, versão 1 (dezembro de 2026) |

A versão de 04/11 (script de inspeção `notebooks/01_inspecao_dados_producao.py`, CRM mensal `notebooks/02_crm_yousef2006.ipynb` e seus resultados em `results/`) foi substituída por este notebook em 30/11 e continua no histórico do Git (commit `2c9bf90`).

## Como rodar

No Databricks, com acesso ao catálogo `equinor_asa_volve_data_village`: importar o notebook e executar. As saídas de cada etapa (tabelas em CSV e XLSX, gráficos em PNG, relatórios em TXT e HTML) vão para pastas `etapa_01_...` a `etapa_07_...` dentro da pasta de resultados definida no início do notebook. XGBoost, PyTorch e SHAP são usados quando instalados; sem eles o notebook usa HistGradientBoosting e pula a LSTM e o SHAP.

## Resultados exploratórios do notebook de 30/11

- Correlação com defasagem: as maiores são F-5 com F-14 (r = 0,60) e F-5 com F-12 (r = 0,58), ambas com defasagem zero; o F-11 tem r = 0,20 com o F-4 e 0,09 com o F-5.
- CRM: maiores ganhos de F-5 para F-12 (λ = 0,359) e de F-4 para F-12 (0,282), seguidos de F-5 para F-14 (0,276) e F-4 para F-14 (0,189). Soma dos ganhos: 0,488 (F-4) e 0,663 (F-5), dentro da restrição. τ de 1 dia em quatro produtores e 6,48 dias no F-15 D; R² do ajuste de 0,375 (F-12), 0,378 (F-14) e abaixo de 0,031 nos demais. O F-5 ficou fora dos produtores por falta de observações completas.
- Previsão do líquido (média dos produtores, 30% finais): RMSE de 1.021,8 m³/d na Ridge, 1.111,3 no gradient boosting e 1.175,5 na média do treino, todos com R² negativo. Na divisão aleatória o gradient boosting cai para 454,4 m³/d (59% abaixo da temporal).
- XAI versus CRM: o injetor dominante da permutation importance coincide com o do CRM em 3 de 5 produtores na Ridge (F-12, F-14 e F-15 D) e em 2 de 4 no gradient boosting (F-1 C e F-12). Spearman agregado de 0,05 (Ridge) e −0,19 (gradient boosting).
- Intervalos P10 a P90 (nominal de 80%): cobertura de 76% no F-1 C, 54% no F-14, 21% no F-12, 17% no F-15 D e 3% no F-11.
- Apresentação individual histórica: [`../docs/apresentacoes/D3_apresentacao.pptx`](../docs/apresentacoes/D3_apresentacao.pptx).

## Validação do CRM com histórico integral

O [script](validar_crm_integral.py) filtra toda a injeção no calendário diário antes de cruzar com os alvos de produção. Mede o líquido em m³/d de operação como `24 × (óleo + água) / ON_STREAM_HRS`, separa as paradas e compara limites mínimos de 1 h e 12 h. Preserva o volume efetivamente injetado em cada dia de calendário. Para as lacunas, compara extrapolação causal com um limite inferior de contribuição. O CRM inclui uma aproximação de produção primária e a variação defasada de pressão de fundo.

O CRM sem ancoragem na última vazão ficou com R² negativo nos 14 recortes. A versão ancorada superou a persistência e o CRM ancorado sem injeção no F-12 e no F-14 na terceira janela. O R² foi 0,856 e 0,263, respectivamente. Os ganhos absolutos de MAE sobre a persistência foram pequenos, 0,18 e 0,53 m³/d. As constantes de tempo ajustadas ficaram entre 4 e 730 dias, com seis no limite superior. As sensibilidades de operação e de injeção ausente também estão nas tabelas.

O modelo sintético definiu os ganhos antes da análise. O CRM recuperou o injetor dominante em 36 de 36 recortes. TreeSHAP acertou 100 de 108 comparações e a permutação agrupada, 101 de 108. Em Volve, os dois métodos de explicação divergiram em 27 de 42 comparações entre sementes, poços e janelas. A ordenação física no campo segue inconclusiva. Os cenários sintéticos pertencem à família de modelos do CRM.

- [Calendário e cobertura](results/tabelas/crm_integral_operacao.csv), [janelas](results/tabelas/crm_integral_janelas.csv) e [métricas em teste](results/tabelas/crm_integral_metricas.csv).
- [Constantes de tempo e ganhos](results/tabelas/crm_integral_ganhos.csv), [robustez das explicações](results/tabelas/crm_integral_xai.csv), [gabarito sintético](results/tabelas/crm_integral_sintetico.csv) e [explicações sintéticas](results/tabelas/crm_integral_sintetico_xai.csv).
- [Figura da avaliação](results/figuras/crm_integral_validacao.png) e [Colab da revisão `014646f`](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D3/docs/relatorio/relatorio_D3_colab.ipynb).
- Da raiz, após instalar as dependências, execute `python D3/validar_crm_integral.py`.

## Extensão com simulação de reservatório

A simulação complementar com o Volve2OPM aplicou pulsos independentes de injeção. Na terceira janela do D3, o estado de março de 2015 favoreceu F‑4 em F‑12 e F‑14 aos 90 dias. A ordem em F‑14 divergiu da estimativa do CRM e de duas das três sementes do TreeSHAP. Na primeira janela, o modelo de reservatório favoreceu F‑5 em F‑14. O [suplemento com o Volve2OPM](simulacao_volve/README.md) contém parâmetros, diagnósticos de controle, respostas em óleo e água e os scripts de reprodução.

## Avaliação temporal anterior com injeção de um dia

O CRM atualizado compara o efeito da injeção com dois controles, a persistência da vazão líquida e o mesmo CRM sem injeção. A análise usa a vazão líquida do dia anterior e os volumes injetados já observados. O XGBoost, com e sem injeção, é avaliado nas mesmas datas. Agrupam-se os valores SHAP de todas as defasagens de cada injetor. Os intervalos de MAE, ganho e atribuição usam blocos de 28 dias, com 200 reajustes do CRM por janela.

Em duas janelas temporais disjuntas, sete recortes de poço e janela tinham amostra suficiente. Seis deram R² positivo para o CRM com injeção, mas nenhum teve redução de MAE validada frente aos dois controles. Os sete intervalos da diferença entre os ganhos de F-4 e F-5 incluem zero. A comparação CRM–SHAP ficou sem ordenação física validada com os dados disponíveis.

- [Script](validar_conectividade.py), [métricas no teste](results/tabelas/validacao_crm_temporal.csv), [ganhos e SHAP](results/tabelas/validacao_crm_shap.csv) e [figura](results/figuras/validacao_crm_temporal.png).
- Da raiz, após instalar as dependências, rode `python D3/validar_conectividade.py`.

A [apresentação final do Bloco D](../docs/apresentacoes/apresentacao_final_bloco_D.pptx) apresenta a validação atualizada.

## Relatório

[Abra o relatório executável no Colab](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D3/docs/relatorio/relatorio_D3_colab.ipynb) para consultar as tabelas da revisão `014646f` e recalcular os modelos.

Relatório individual em inglês, formato de artigo (Elsevier): [`docs/relatorio/relatorio_D3.pdf`](docs/relatorio/relatorio_D3.pdf), versão Word `relatorio_D3.docx` e fonte LaTeX em `docs/relatorio/latex/`. Os gráficos históricos usam a execução original do notebook e a figura da validação atual vem de `validar_crm_integral.py`.

## Origem

Repositório `josepedro5443-collab/D3---Conectividade-injetor-produtor---Topicos-especiais-em-IA` e envio direto ao repositório do bloco (30/11). O notebook foi enviado como `Book d3 camp volve.ipynb` na raiz de `D3/` e foi movido para `notebooks/01_conectividade_crm_xai.ipynb` para seguir o padrão do bloco, sem mudança no código. Ao enviar uma versão nova, use o mesmo nome e a mesma pasta, para não duplicar o arquivo.

## Referências

- Abed, S., Alshayeji, M. H. (2026). Hybrid XGBoost-LSTM model for oil well production forecasting using the Volve field dataset. *Results in Engineering* 30, 110128. https://doi.org/10.1016/j.rineng.2026.110128
- Albertoni, A., Lake, L. W. (2003). Inferring interwell connectivity only from well-rate fluctuations in waterfloods. *SPE Reservoir Evaluation & Engineering* 6(1), 6-16. https://doi.org/10.2118/83381-PA
- Bergmeir, C., Hyndman, R. J., Koo, B. (2018). A note on the validity of cross-validation for evaluating autoregressive time series prediction. *Computational Statistics & Data Analysis* 120, 70-83. https://doi.org/10.1016/j.csda.2017.11.003
- Chen, T., Guestrin, C. (2016). XGBoost: a scalable tree boosting system. *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, 785-794. https://doi.org/10.1145/2939672.2939785
- Friedman, J. H. (2001). Greedy function approximation: a gradient boosting machine. *Annals of Statistics* 29(5), 1189-1232. https://doi.org/10.1214/aos/1013203451
- Hochreiter, S., Schmidhuber, J. (1997). Long short-term memory. *Neural Computation* 9(8), 1735-1780. https://doi.org/10.1162/neco.1997.9.8.1735
- Hoerl, A. E., Kennard, R. W. (1970). Ridge regression: biased estimation for nonorthogonal problems. *Technometrics* 12(1), 55-67. https://doi.org/10.1080/00401706.1970.10488634
- Izgec, O., Kabir, C. S. (2010). Understanding reservoir connectivity in waterfloods before breakthrough. *Journal of Petroleum Science and Engineering* 75(1-2), 1-12. https://doi.org/10.1016/j.petrol.2010.10.004
- Li, W., Wang, L., Dong, Z., Wang, R., Qu, B. (2022). Reservoir production prediction with optimized artificial neural network and time series approaches. *Journal of Petroleum Science and Engineering* 215, 110586. https://doi.org/10.1016/j.petrol.2022.110586
- Liang, X. (2010). A simple model to infer interwell connectivity only from well-rate fluctuations in waterfloods. *Journal of Petroleum Science and Engineering* 70(1-2), 35-43. https://doi.org/10.1016/j.petrol.2009.08.016
- Liu, W., Pyrcz, M. J. (2023). Physics-informed graph neural network for spatial-temporal production forecasting. *Geoenergy Science and Engineering* 223, 211486. https://doi.org/10.1016/j.geoen.2023.211486
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems 30*. https://doi.org/10.48550/arXiv.1705.07874
- Nashed, S., Ejehu, O., Moghanloo, R. (2026). Advanced machine learning approaches for optimizing waterflooding: a focus on injector-producer dynamics. *Petroleum Research* 11(3), 827-837. https://doi.org/10.1016/j.ptlrs.2026.01.001
- Sayarpour, M., Zuluaga, E., Kabir, C. S., Lake, L. W. (2009). The use of capacitance-resistance models for rapid estimation of waterflood performance and optimization. *Journal of Petroleum Science and Engineering* 69(3-4), 227-238. https://doi.org/10.1016/j.petrol.2009.09.006
- Simha, S., Ujjwal, M., Modi, G. (2021). Practical considerations when using capacitance resistance modelling CRM for waterflood optimization. SPE/IATMI Asia Pacific Oil & Gas Conference and Exhibition, SPE-205650-MS. https://doi.org/10.2118/205650-MS
- Tariq, Z., Aljawad, M. S., Hasan, A., Murtaza, M., Mohammed, E., El-Husseiny, A., Alarifi, S. A., Mahmoud, M., Abdulraheem, A. (2021). A systematic review of data science and machine learning applications to the oil and gas industry. *Journal of Petroleum Exploration and Production Technology* 11(12), 4339-4374. https://doi.org/10.1007/s13202-021-01302-2
- Xiao, C., Zhang, S., Ma, X., Zhou, T., Hou, T., Chen, F. (2023). Robust production forecast and uncertainty quantification for waterflooding reservoir using hybrid recurrent auto-encoder and long short-term memory neural network. *Geoenergy Science and Engineering* 230, 212252. https://doi.org/10.1016/j.geoen.2023.212252
- Yousef, A. A., Gentil, P. H., Jensen, J. L., Lake, L. W. (2006). A capacitance model to infer interwell connectivity from production and injection rate fluctuations. *SPE Reservoir Evaluation & Engineering* 9(6), 630-646. https://doi.org/10.2118/95322-PA
