# D1 Taxa de penetração (ROP): Bourgoyne-Young versus ML versus híbrido

Responsável: Francisco Flavio Borges de Carvalho. Bloco D (campo de Volve), PPGGF0123, UFPA, 2026.2.

## Pergunta

Em poços de Volve não vistos no treino, modelos de ML e um híbrido que corrige o resíduo de Bourgoyne-Young reduzem o erro absoluto médio da ROP em relação ao modelo físico calibrado, e quantos metros iniciais de um poço de outra campanha de perfuração são necessários para que essa vantagem se mantenha?

## Resposta curta

Não reduzem. Treze configurações, incluindo a referência Bourgoyne-Young, foram ordenadas só pela validação dentro do treino (um slot de fora por vez); o XGBoost foi o melhor e é o modelo que segue para a transferência, o XAI e a incerteza (notebook 12b). Em poços não vistos, nem o ML puro (Ridge, KNN, Random Forest, XGBoost, MLP, LSTM, CNN 1D), nem o híbrido, nem o ML com hiperparâmetros escolhidos por busca aninhada superam de forma relevante o Bourgoyne-Young calibrado por fase do poço. Os primeiros metros do poço novo não ajudam nenhum modelo, porque estão em outra fase. Por fase, o XGBoost precisa de cerca de 400 m do início da fase do poço novo para empatar com o B-Y, e o ganho não é estatisticamente distinguível de zero. No conjunto de referência USROP, a vantagem do ML que aparece no esquema publicado desaparece quando se removem dois vazamentos: poços do mesmo slot tratados como independentes e um arquivo (F-7) que contém dados de outro poço (F-9).

| MAE (m/h), sem ROP controlada | B-Y por fase | XGBoost (escolhido na validação) | Híbrido XGBoost (escolhido na validação) |
|---|---|---|---|
| treino, slot de fora (critério da escolha) | 16,58 | 15,88 | 17,12 |
| teste comum do bloco (F-14, F-15) | 10,44 | 11,92 | 11,01 |
| novo regime (campanha 2013-14) | 8,39 | 10,71 | 11,21 |

Escolhendo pelo teste, o candidato seria o híbrido com corretor Ridge (10,25 e 8,50), que só empata com o B-Y; essa escolha usaria o teste como treino e não é a usada. A tabela completa está em `results/tabelas/escolha_modelo_validacao.csv`.

Os números de cada etapa, as decisões e as limitações estão em `docs/diario_de_bordo.md`.

## Métodos

| Parte | Métodos |
|---|---|
| Modelo físico | Bourgoyne-Young reduzido (termos de compactação, pressão de poros, diferencial de pressão, WOB/d e rotação), ajustado em ln(ROP) com a1 por diâmetro de broca; energia mecânica específica (MSE) de Teale só para descrever regimes |
| Supervisionado | Ridge e KNN (referência mínima), Random Forest, XGBoost, MLP, LSTM e CNN 1D (as duas últimas com janelas de 20 m); híbridos com Ridge, Random Forest ou XGBoost no resíduo do B-Y |
| Não supervisionado | PCA das variáveis de operação; K-means e GMM sobre ROP, MSE, WOB e torque (regimes de perfuração) |
| XAI | SHAP (TreeSHAP do XGBoost), importância por permutação nos testes, dependência parcial de WOB, rotação e vazão versus os expoentes do B-Y |
| Incerteza | regressão quantílica com XGBoost, correção conforme calibrada com o slot de fora, quantis do resíduo do B-Y, deep ensemble da LSTM; cobertura do intervalo de 90% |
| Validação | slot inteiro de fora (sidetracks juntos); divisão aleatória só para medir o otimismo; teste comum do bloco; novo regime; curva de transferência com 0 a 400 m do poço novo; busca de hiperparâmetros aninhada |
| Métricas | MAE (decisão), RMSE, MAPE, WMAPE |

## Dados, licença e atribuição

- **Volve Data Village (Equinor, 2018)**: https://equinor.com/energy/volve-data-sharing. Descrição do conjunto na SEG Wiki: https://wiki.seg.org/wiki/The_North_Sea_Volve_Data_Village. Os logs WITSML em tempo real e os relatórios diários de perfuração foram lidos do volume `equinor_asa_volve_data_village` no Databricks (notebooks 00 a 05a). A grade de 0,5 m, as corridas de BHA, o canal BITSIZE e os 1.384 relatórios diários dos poços F foram exportados uma vez para `dados/`; daí em diante tudo roda localmente.
- **USROP** (Tunkiel et al., 2021), conjunto de referência de ROP da Universidade de Stavanger: https://hdl.handle.net/11250/2731307, dados em https://github.com/AndrzejTunkiel/USROP. Clonado pelo notebook 10 em `dados_externos/` (fora do Git).

Os dados do Volve pertencem a Equinor (operadora), ExxonMobil e Bayerngas (parceiras) e à Norwegian Petroleum Directorate (hoje Sodir), e são publicados pela Equinor ASA. Desde setembro de 2020 valem os termos da Equinor Open Data Licence, que substituiu a CC BY-NC-SA 4.0 original: uso livre para fins acadêmicos e de pesquisa, proibida a revenda e obrigatória a atribuição aos donos dos dados quando compartilhados. Os termos completos estão na página da Equinor acima e o texto que acompanha os arquivos está em `../dados/license.txt`. Os dados são fornecidos "como estão" e podem conter erros (este trabalho documenta alguns, no diário de bordo). Os arquivos em `dados/` são derivados do Volve e seguem a mesma licença; este repositório não tem fim comercial.

Partição por slot entre treino e teste: treino F-4, F-5, F-7, F-9 (com F-9 A), F-10, F-12; teste comum F-14 e F-15 (com F-15 A e F-15 S); novo regime F-1 (com A, B e C), F-11 (A, B e T2) e F-15 D. O slot F-15 está nos dois testes e fora do treino. Sem as trajetórias desse slot, o MAE de B-Y e XGBoost é de 13,12 e 17,57 m/h no teste comum e 8,35 e 10,99 m/h na campanha. O [CSV](results/tabelas/sensibilidade_slot_f15.csv) inclui os híbridos. Em 27,5% da base a ROP foi fixada pelo sondador (coluna `rop_controlada`); esses trechos ficam fora do treino e a métrica principal é calculada sem eles.

## Como rodar

```
cd D1
python -m pip install -r requirements.txt
python rodar_d1.py --conferir
python rodar_d1.py
```

`--conferir` verifica as tabelas do repositório. A execução completa refaz os resultados, as análises de sensibilidade e as figuras e pode levar cerca de 40 min ou mais, dependendo da máquina. Requer Python 3.10 ou mais recente. Os notebooks de importação dos arquivos brutos do Volve usam Databricks. A execução local começa com as entradas derivadas versionadas em `dados/`.

O `requirements.txt` fixa XGBoost 2.1.4 e scikit-learn 1.7.2. Essas versões reproduzem os MAEs publicados do XGBoost. Versões mais novas podem mudar os resultados das árvores.

O notebook 10 vem primeiro porque baixa o USROP, que também fornece diâmetros de referência para o notebook 06. Para rodar sem baixar de novo, coloque os sete arquivos `USROP_A*.csv` do [USROP](https://github.com/AndrzejTunkiel/USROP/tree/master/Code) em `dados_externos/USROP/` ou `dados_externos/USROP/Code/`. A [ordem completa](rodar_d1.py) inclui 08b, 08c, 11c e a sensibilidade do slot F-15.

[Relatório em inglês (PDF)](docs/relatorio/relatorio_D1.pdf) · [Fonte LaTeX](docs/relatorio/latex/relatorio_D1.tex) · [Colab com a versão da análise fixada](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D1/docs/relatorio/relatorio_D1_colab.ipynb)

## Conteúdo

| Notebook | O que faz | Onde roda | Saídas principais |
|---|---|---|---|
| `00_setup` | caminhos, schema e funções comuns (chamado com `%run`) | Databricks | |
| `01_catalogo_witsml` | catálogo dos cabeçalhos dos ~7.150 XMLs de log | Databricks | tabela `catalogo_logs` |
| `01a_abrir_um_arquivo` | abre um XML, converte unidades e plota ROP versus profundidade | Databricks | figura 01 |
| `02_qualidade` | padronização de unidades e qualidade por amostra | Databricks | tabela `qualidade_logs` |
| `03_grade_profundidade` | broca no fundo, filtros físicos e grade de 0,5 m | Databricks | tabelas `rop_md_bruto`, `rop_md_05m` |
| `04_metadados_bha` | corridas de BHA: diâmetro, motor, RSS, jatos | Databricks | tabelas `metadados_xml`, `corridas_broca` |
| `05_relatorios_diarios` | inventário dos relatórios diários | Databricks | |
| `05a_exportar_para_local` | exporta o que os notebooks locais precisam | Databricks | `dados/` |
| `05b_ddr_local` | diâmetro do poço, pressão de poros e densidade da lama dos relatórios diários | local | `ddr_*.csv` |
| `06_base_modelagem` | diâmetro por bin, ROP controlada, partição e base final | local | `base_d1.csv.gz`, `particao_d1.csv`, figura 02 |
| `07_exploratoria_regimes` | descritiva, correlações, PCA, MSE, regimes | local | figuras 03 a 08 |
| `08_bourgoyne_young` | B-Y reduzido em três versões | local | `by_*.csv`, `pred_by.csv.gz`, figura 10 |
| `08b_tvd_litologia.py` / `08c_by_litologia_lis.py` | sensibilidade de B-Y a TVD, formação e litologia LIS | local | `by_tvd_litologia.csv`, `by_litologia_lis.csv` |
| `09_ml_classico` | Ridge, KNN, RF, XGBoost; otimismo da divisão aleatória | local | `ml_*.csv`, `pred_ml.csv.gz`, figuras 11 e 12 |
| `09b_busca_hiperparametros` | busca aninhada por slot para RF e XGBoost (cerca de 15 min) | local | `busca_hiperparametros_*.csv` |
| `10_usrop_reproducao` | reprodução do cenário All for One de Tunkiel et al. (2021) | local ou Databricks | `usrop_all_for_one.csv`, figura 09 |
| `10b_usrop_modelos` | B-Y, XGBoost e híbrido no USROP; vazamentos do benchmark (cerca de 4 min) | local | `usrop_*.csv`, figuras 14 e 15 |
| `11_deep_learning` | MLP e LSTM, ensemble de 3 sementes (cerca de 7 min) | local | `dl_metricas.csv`, `pred_dl.csv.gz` |
| `11b_cnn1d.py` | CNN 1D na mesma janela de 20 m da LSTM, ensemble de 3 sementes (cerca de 3 min) | local | `pred_cnn.csv.gz`, `cnn_metricas.csv` |
| `11c_parada_antecipada.py` | sensibilidade de MLP, LSTM e CNN à parada antecipada | local | `es_ckpt_metricas_*.csv` |
| `12_hibrido` | B-Y corrigido por ML no resíduo; comparação de todos os modelos | local | `comparacao_*.csv`, `pred_hibrido.csv.gz`, figura 13 |
| `12c_hibridos_variantes.py` | outros híbridos sem vazamento (encolhimento, corretor só de operação) e versão em tempo real; escolha só na validação (cerca de 1 min) | local | `hibridos_variantes.csv` |
| `12b_escolha_do_modelo.py` | escolha do modelo que segue, só pela validação com slot de fora; bootstrap por slot | local | `escolha_modelo_*.csv` |
| `12d_sensibilidade_slot_f15.py` | compara o MAE dos testes com e sem as trajetórias do slot F-15 | local | `sensibilidade_slot_f15.csv` |
| `13_transferencia` | curva de transferência por poço e por fase, bootstrap, peso (cerca de 5 min) | local | `transferencia_*.csv`, figura 16 |
| `14_xai` | SHAP, permutação, dependência parcial, extrapolação, nível versus forma | local | `xai_*.csv`, figuras 17 e 18 |
| `15_incerteza` | intervalos de 90% e cobertura | local | `incerteza_cobertura.csv`, `pred_intervalos.csv.gz`, figura 19 |

Pastas: `notebooks/`, `results/figuras/` (numeradas na ordem da apresentação), `results/tabelas/`, `docs/diario_de_bordo.md` e `docs/relatorio/` (relatório em inglês, PDF, Word e fonte LaTeX). Todas as figuras do relatório, do artigo do bloco e dos slides estão em inglês e com fontes grandes, geradas por `docs/figuras_d1_artigo.py` em `results/figures_artigo/` (ou, com `D1_SLIDES=1`, em `results/figures_en_slides/`); o script copia as figuras para `docs/relatorio/figuras` e `../docs/artigo/figs`. Os dados intermediários ficam em `dados/`. O USROP é clonado pelo notebook 10 em `dados_externos/`, fora do Git.

## Limitações

- A comparação principal usa profundidade medida e pressão de poros estimada a partir dos relatórios diários. TVD e topos de formação foram avaliados em sensibilidade (08b). A litologia categórica dos arquivos LIS foi avaliada nos trechos com cobertura (08c), que representam 39% do treino e 44% do teste comum.
- Rotação na broca só em 5% do treino; no resto, rotação de superfície.
- Curva de transferência com 11 trechos de fase de uma única campanha.
- Hiperparâmetros fixos nos notebooks 09 a 15; a busca aninhada (09b) mostra que isso não muda a conclusão.
- A comparação principal usa redes com épocas fixas. A parada antecipada (11c) foi avaliada em separado e não alterou a escolha do XGBoost. O MAE de validação da LSTM caiu de 17,23 para 16,43 m/h.

## Referências

Dados

- Equinor (2018). Volve field data village. https://equinor.com/energy/volve-data-sharing
- SEG Wiki. The North Sea Volve Data Village. https://wiki.seg.org/wiki/The_North_Sea_Volve_Data_Village
- Tunkiel, A. T., Sui, D., Wiktorski, T. (2021). Reference dataset for rate of penetration benchmarking. *J. Pet. Sci. Eng.* 196, 108069. https://doi.org/10.1016/j.petrol.2020.108069. Dados: https://hdl.handle.net/11250/2731307 e https://github.com/AndrzejTunkiel/USROP

Modelos físicos

- Bourgoyne, A. T., Young, F. S. (1974). A multiple regression approach to optimal drilling and abnormal pressure detection. *SPE Journal* 14(4), 371-384. https://doi.org/10.2118/4238-PA
- Teale, R. (1965). The concept of specific energy in rock drilling. *Int. J. Rock Mech. Min. Sci.* 2, 57-73. https://doi.org/10.1016/0148-9062(65)90022-7

ML para ROP

- Barbosa, L. F. F. M., Nascimento, A., Mathias, M. H., Carvalho Jr., J. A. (2019). Machine learning methods applied to drilling rate of penetration prediction and optimization: a review. *J. Pet. Sci. Eng.* 183, 106332. https://doi.org/10.1016/j.petrol.2019.106332. Versão aberta: https://repositorio.unesp.br/handle/11449/189525
- Kanfar, R., Shaikh, O., Yousefzadeh, M., Mukerji, T. (2020). Real-time well log prediction from drilling data using deep learning. arXiv:2001.10156

Métodos

- Breiman, L. (2001). Random forests. *Machine Learning* 45, 5-32. https://doi.org/10.1023/A:1010933404324
- Chen, T., Guestrin, C. (2016). XGBoost: a scalable tree boosting system. *Proc. 22nd ACM SIGKDD*, 785-794. https://doi.org/10.1145/2939672.2939785
- Hochreiter, S., Schmidhuber, J. (1997). Long short-term memory. *Neural Computation* 9(8), 1735-1780. https://doi.org/10.1162/neco.1997.9.8.1735
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS 30*. arXiv:1705.07874
- Romano, Y., Patterson, E., Candès, E. (2019). Conformalized quantile regression. *NeurIPS 32*. arXiv:1905.03222
- Pedregosa, F. et al. (2011). Scikit-learn: machine learning in Python. *JMLR* 12, 2825-2830.
- Paszke, A. et al. (2019). PyTorch: an imperative style, high-performance deep learning library. *NeurIPS 32*. arXiv:1912.01703
