# D3 Conectividade injetor-produtor: CRM versus ML interpretável

Responsável: José Pedro da Rocha dos Santos

## Pergunta

A importância que o XAI atribui a cada injetor coincide com os ganhos de conectividade λ estimados pelo modelo de capacitância e resistência (CRM)?

## Métodos previstos

| Parte | Métodos |
|---|---|
| Modelo físico | CRM ajustado por mínimos quadrados com restrições (λ ≥ 0 e soma por injetor ≤ 1), com as vazões de injeção de água e de produção de líquido |
| Supervisionado | XGBoost e LSTM com as vazões de injeção defasadas; rede com as mesmas restrições do CRM na arquitetura |
| XAI e incerteza | SHAP e permutation importance por injetor; bootstrap para intervalos dos ganhos |
| Validação | por tempo, com os poços de teste comuns do bloco |

## Dados

Aba `Daily Production Data` de `../dados/Volve production data.xlsx` (Equinor): 15.634 registros diários de setembro de 2007 a dezembro de 2016; 5 produtores (F-1 C, F-11, F-12, F-14, F-15 D) e 2 injetores (F-4, F-5).

## Conteúdo

| Arquivo | O que faz | Saída |
|---|---|---|
| `notebooks/01_inspecao_dados_producao.py` | inspeção da planilha (abas, ausentes, classificações, duplicidades) e análise exploratória | `results/relatorio_inspecao_volve/` |
| `notebooks/02_crm_yousef2006.ipynb` | CRM com as restrições de Yousef et al. (2006), ajuste mensal com validação no tempo e teste de robustez semanal | `results/tabelas/crm_*.csv`, `results/figuras/crm_ganhos_e_ajuste.png` |

## Como rodar

```
pip install -r ../requirements.txt
python notebooks/01_inspecao_dados_producao.py
```

O script pede o arquivo de entrada e a pasta de saída (janela ou console). Use `../dados/Volve production data.xlsx` e `results/`. O notebook 02 lê `../../dados/Volve production data.xlsx` sozinho, ou o volume do Databricks. Na raiz, `python rodar_tudo.py` executa os dois sem perguntas e confere os resultados.

## Resultados até 04/11

- Sem duplicidade de poço e data; pressão e temperatura de fundo ausentes em 43% dos dias.
- F-5 passa de injetor a produtor em 2016 e F-1 C tem 2 registros como injetor: classificações a revisar antes do CRM.
- Gráficos de volumes e de injeção contra produção em `results/relatorio_inspecao_volve/`.
- CRM (forma com um τ por produtor, sem termo de pressão de fundo), fev/2008 a mar/2016: o F-4 se liga ao F-12 (λ = 0,54) e ao F-14 (0,44); o F-5 se distribui, com mais peso no F-14 (0,31) e no F-12 (0,26). A estrutura se repete com passo semanal.
- No teste (20% finais) o CRM tem R² negativo nos cinco produtores; é o ponto de partida para incluir pressão de fundo e bootstrap dos ganhos.

## Origem

Repositório `josepedro5443-collab/D3---Conectividade-injetor-produtor---Topicos-especiais-em-IA`, ramo `codespace-ominous-waddle-qv6r9w6vgrjq2r49` (commit 1308ab3), ainda não juntado ao `main`. O script `prompt trabalho de IA` foi renomeado para `notebooks/01_inspecao_dados_producao.py`, sem mudança no código.

## Referências

- Yousef, A. A., Gentil, P., Jensen, J. L., Lake, L. W. (2006). A capacitance model to infer interwell connectivity from production and injection rate fluctuations. *SPE Reservoir Evaluation & Engineering* 9(6), 630-646. https://doi.org/10.2118/95322-PA
- Sayarpour, M., Zuluaga, E., Kabir, C. S., Lake, L. W. (2009). The use of capacitance-resistance models for rapid estimation of waterflood performance and optimization. *J. Pet. Sci. Eng.* 69(3-4), 227-238. https://doi.org/10.1016/j.petrol.2009.09.006
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS*. arXiv:1705.07874
- Chen, T., Guestrin, C. (2016). XGBoost: a scalable tree boosting system. *KDD '16*. arXiv:1603.02754
