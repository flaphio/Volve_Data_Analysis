# D1 Taxa de penetração (ROP): Bourgoyne-Young versus ML versus híbrido

Responsável: Francisco Flavio de Brito Borges

## Pergunta

Em poços de Volve não vistos no treino, modelos de ML e um híbrido que corrige o resíduo de Bourgoyne-Young reduzem o erro absoluto médio da ROP em relação ao modelo físico calibrado, e quantos metros iniciais de um poço de outra campanha de perfuração são necessários para que essa vantagem se mantenha?

## Métodos previstos

| Parte | Métodos |
|---|---|
| Modelo físico | Bourgoyne-Young ajustado por regressão em ln(ROP); energia mecânica específica (MSE) de Teale como atributo, só com defasagem |
| Supervisionado | Random Forest, XGBoost, MLP; LSTM sobre a sequência em profundidade; híbrido que aprende o resíduo de B-Y |
| Não supervisionado | K-means ou GMM sobre ROP, MSE, WOB e torque para separar regimes de perfuração |
| XAI e incerteza | SHAP e dependência parcial de WOB, rotação e vazão comparados com os expoentes de B-Y; intervalos por regressão quantílica |
| Validação | divisão por poço do conjunto de referência USROP; curva de transferência com 0, 50, 100, 200 e 400 m do poço novo no treino; divisão aleatória só para medir o otimismo |
| Métricas | MAE (decisão), RMSE, MAPE e WMAPE |

## Dados

- **USROP** (Tunkiel et al., 2021): 7 poços de Volve em profundidade com diâmetro da broca. Clonado de github.com/AndrzejTunkiel/USROP pelo notebook 10.
- **Volve WITSML** (Equinor, 2018): logs em tempo real lidos direto do volume `equinor_asa_volve_data_village` no Databricks. Os poços da campanha 2013-14 (F-1, F-11, F-15 D), que não estão no USROP, são o "novo regime".

## Conteúdo

| Arquivo | O que faz | Saída |
|---|---|---|
| `notebooks/00_setup.ipynb` | caminhos, schema e funções comuns (chamado pelos outros com `%run`) | |
| `notebooks/01_catalogo_witsml.ipynb` | catálogo dos cabeçalhos dos ~7150 XMLs de log | tabela `catalogo_logs` |
| `notebooks/01a_abrir_um_arquivo.ipynb` | abre um XML, converte unidades e plota ROP contra profundidade | `results/figuras/rop_profundidade.png` |
| `notebooks/02_qualidade.ipynb` | padronização de unidades e teste de qualidade por amostra | tabela `qualidade_logs` |
| `notebooks/03_grade_profundidade.ipynb` | broca no fundo, filtros físicos e grade de 0,5 m | tabelas `rop_md_bruto`, `rop_md_05m` |
| `notebooks/04_metadados_bha.ipynb` | corridas de BHA: diâmetro da broca, motor, RSS, jatos | tabelas `metadados_xml`, `corridas_broca` |
| `notebooks/05_relatorios_diarios.ipynb` | inventário dos relatórios diários (pressão de poros, diâmetro) | em andamento |
| `notebooks/10_usrop_reproducao.ipynb` | reprodução do cenário All for One de Tunkiel et al. (2021); roda em qualquer lugar | `results/tabelas/usrop_all_for_one.csv`, `results/figuras/usrop_mae_por_poco.png` |
| `docs/diario_de_bordo.md` | achados e decisões de cada etapa, com os números | |

## Como rodar

- **Notebooks 00 a 05** leem os logs WITSML do volume `equinor_asa_volve_data_village` e só rodam no Databricks (Runtime ML ou Serverless). Importe a pasta `notebooks/` no workspace, ou use uma Git folder, e rode na ordem; cada um salva o resultado como tabela Delta em `workspace.volve_rop` e recarrega o que precisa das tabelas anteriores. Os números de cada etapa estão em `docs/diario_de_bordo.md`.
- **Notebook 10** roda no Databricks ou localmente; só precisa de acesso ao GitHub para clonar o USROP em `dados_externos/` (fora do Git). Na raiz do repositório, `python rodar_tudo.py` executa e confere este notebook junto com os do D2 e do D3.

## Resultados até 04/11

- 2047 grupos de log catalogados; 257 com ROP, WOB e rotação, em três convenções de unidade.
- Base em profundidade: cerca de 31 km perfurados em 19 wellbores de 10 slots; filtros físicos removem menos de 1% das linhas.
- Reprodução do USROP: Gradient Boosting com MAE de 10,89 m/h no Databricks e 10,88 m/h localmente (artigo: 10,73) e Bingham com 14,61 m/h (artigo: 14,61). Bingham calibrado no próprio poço de teste chega a 9,36 m/h.

## Referências

- Bourgoyne, A. T., Young, F. S. (1974). A multiple regression approach to optimal drilling and abnormal pressure detection. *SPE Journal* 14(4), 371-384. https://doi.org/10.2118/4238-PA
- Teale, R. (1965). The concept of specific energy in rock drilling. *Int. J. Rock Mech. Min. Sci.* 2, 57-73. https://doi.org/10.1016/0148-9062(65)90022-7
- Tunkiel, A. T., Sui, D., Wiktorski, T. (2021). Reference dataset for rate of penetration benchmarking. *J. Pet. Sci. Eng.* 196, 108069. https://doi.org/10.1016/j.petrol.2020.108069
- Barbosa, L. F. F. M., Nascimento, A., Mathias, M. H., Carvalho Jr., J. A. (2019). Machine learning methods applied to drilling rate of penetration prediction and optimization: a review. *J. Pet. Sci. Eng.* 183, 106332. https://doi.org/10.1016/j.petrol.2019.106332
- Tunkiel, A. T., Wiktorski, T., Sui, D. (2020). Real-time well log prediction from drilling data using deep learning. arXiv:2001.10156
