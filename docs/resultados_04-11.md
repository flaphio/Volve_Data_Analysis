# Resultados do bloco D até 04/11

Galeria das figuras e tabelas geradas pelos notebooks. Todas são refeitas por `python rodar_tudo.py`, exceto a do D1/01a, que vem do Databricks.

## D1 Taxa de penetração (ROP)

### Dados WITSML em profundidade

ROP com broca no fundo, em bins de 0,5 m, em três poços da base. Fonte: `D1/notebooks/01a_abrir_um_arquivo.ipynb` (Databricks).

![ROP contra profundidade](../D1/results/figuras/rop_profundidade.png)

Base em profundidade: cerca de 31 km perfurados em 19 wellbores de 10 slots; 2047 logs catalogados, 257 com ROP, WOB e rotação; filtros físicos removem menos de 1% das linhas. Detalhes em `D1/docs/diario_de_bordo.md`.

### Reprodução do USROP (Tunkiel et al., 2021)

Cenário All for One: treina em 6 poços e testa no 7º. Fonte: `D1/notebooks/10_usrop_reproducao.ipynb`.

![MAE por poço no USROP](../D1/results/figuras/usrop_mae_por_poco.png)

| Modelo | MAE aqui (m/h) | MAE no artigo (m/h) |
|---|---|---|
| Gradient Boosting | 10,88 | 10,73 |
| Bingham calibrado no treino | 14,61 | 14,61 |
| Bingham calibrado no poço de teste | 9,36 | não reportado |

Bingham, com dois parâmetros e calibrado no próprio poço, supera o Gradient Boosting em 4 dos 7 poços. É a motivação da curva de transferência do D1.

## D2 Previsão de produção

### Histórico e Arps no F-1 C

Fonte: `D2/notebooks/02_arps_exponencial_F-1C.ipynb`.

![Histórico de óleo do F-1 C](../D2/results/figuras/historico_oleo_F-1C.png)

![Arps exponencial no F-1 C](../D2/results/figuras/arps_exponencial_F-1C.png)

746 dias registrados, 42% com produção zero; Arps exponencial ajustado nos 430 dias com produção: qᵢ = 697,4 m³/d e D = 0,00203 por dia.

### Reprodução de Ng et al. (2022)

Poço F-14, 1093 dias desde 01/07/2013, últimos 25% como caso cego. Fonte: `D2/notebooks/03_reproducao_ng2022.ipynb`.

![Caso cego do F-14](../D2/results/figuras/ng2022_caso_cego_F-14.png)

| Modelo, caso cego | R² | RMSE (m³/d) |
|---|---|---|
| SVR, 9 entradas do artigo | −3,65 | 71,0 |
| FNN, 9 entradas do artigo | −4,70 | 78,6 |
| SVR sem tempo | 0,39 | 25,7 |
| SVR só operacionais (sem tempo, gás e água) | −2,26 | 59,4 |
| Regressão linear só com o gás do dia | 0,92 | 9,5 |
| Arps exponencial ajustado na modelagem | 0,68 | 18,5 |

Treino, validação e teste batem com o artigo; o caso cego não (o artigo reporta R² de 0,95). A boa previsão do artigo depende do gás medido no mesmo dia que o óleo, que é vazamento pela regra da disciplina.

## D3 Conectividade injetor-produtor

### Inspeção dos dados de produção

Fonte: `D3/notebooks/01_inspecao_dados_producao.py`.

![Injeção e produção do campo](../D3/results/relatorio_inspecao_volve/análise%20exploratória%20%28EDA%29/eda_04_injecao_vs_producao.png)

![Operação, interrupções e ausentes](../D3/results/relatorio_inspecao_volve/análise%20exploratória%20%28EDA%29/eda_03_operacao_interrupcoes_ausentes.png)

15.634 registros diários de 2007 a 2016; 5 produtores e 2 injetores; pressão e temperatura de fundo ausentes em 43% dos dias.

### CRM (Yousef et al., 2006)

Fonte: `D3/notebooks/02_crm_yousef2006.ipynb`.

![Ganhos do CRM e ajuste](../D3/results/figuras/crm_ganhos_e_ajuste.png)

| Injetor | F-1 C | F-11 | F-12 | F-14 | F-15 D |
|---|---|---|---|---|---|
| F-4 | 0,00 | 0,02 | 0,54 | 0,44 | 0,00 |
| F-5 | 0,14 | 0,22 | 0,26 | 0,31 | 0,05 |

Os ganhos se repetem com passo semanal. A previsão no teste (20% finais) é fraca: o modelo ainda não tem o termo de pressão de fundo.
