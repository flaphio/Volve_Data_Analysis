# Revisão de reprodutibilidade do Bloco D

## D1 — Perfuração

O [relatório individual em inglês](../D1/docs/relatorio/relatorio_D1.pdf) foi formatado em LaTeX Elsevier. O [Colab](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D1/docs/relatorio/relatorio_D1_colab.ipynb) reproduz o percurso do relatório e tem opção de recomputar os resultados. Os notebooks 00–05a usam o WITSML bruto no Databricks. O pipeline local usa as entradas derivadas que estão no GitHub.

O F-15 D tem como poço-mãe o F-15. Nenhuma trajetória desse slot está no treino, mas o slot aparece nos dois testes. A [sensibilidade sem F-15](../D1/results/tabelas/sensibilidade_slot_f15.csv) preserva a conclusão. B-Y teve MAE de 13,12 e 8,35 m/h nos dois testes, ante 17,57 e 10,99 m/h do XGBoost e 13,82 e 11,46 m/h do híbrido selecionado. O resultado refere-se à previsão sem atualização no poço-alvo.

- Conferência a partir da raiz: `python D1/rodar_d1.py --conferir`.
- Execução completa: `python D1/rodar_d1.py` após instalar `D1/requirements.txt`.

## D2 — Produção

[Experimento complementar](../D2/revisao_persistencia.py) com persistência, Arps hiperbólico e XGBoost em cinco poços, com três janelas e horizontes em registros de produção positiva. O XGBoost mantém as condições operacionais conhecidas na origem, e Arps avança o relógio um dia por passo, sem consultar as datas futuras. Nas janelas de teste, as origens são espaçadas a cada cinco registros. O IC é pareado, calculado por blocos de origens, e fica vazio quando a janela contém menos de três blocos. O RMSE médio por origem é a média dos RMSEs de cada trajetória. Para horizonte 1, ele é a média dos erros absolutos nas origens amostradas.

Na janela final do F-1 C, em um registro, a persistência teve erro médio de 35,30 m³/d e o XGBoost com operação fixa, 47,77 m³/d. A diferença XGBoost menos persistência foi de 12,47 m³/d (IC 95% de 0,79 a 31,12). A [tabela completa](../D2/results/tabelas/revisao_persistencia.csv) permite verificar a dependência com poço, horizonte e janela.

LSTM e TCN também foram treinadas no F-1 C, nas mesmas três janelas, com 30 registros históricos e operação fixa na previsão. Na janela final, os erros médios de um registro foram 61,89 e 89,11 m³/d, respectivamente. A comparação com as redes está restrita a esse poço. A hipótese em dias de calendário requer incluir o calendário diário e definir o tratamento das paradas.

## D3 — Conectividade

A [auditoria de injeção](../D3/results/tabelas/auditoria_injecao.csv) encontrou 9.928 células ausentes de volume injetado em 15.634 linhas (63,5%). Nas 6.473 linhas de injeção, 782 volumes estão ausentes (12,1%) e 287 são zeros registrados. No intervalo entre o primeiro e o último registro de injeção de cada poço, há 53 dias sem linha para F-4 e 160 para F-5. O [script](../D3/auditar_injecao.py) preserva essas categorias.

O [CRM recalibrado](../D3/results/tabelas/sensibilidade_crm.csv) foi testado em bases diária, semanal e mensal e com dois limites inferiores de τ (0,25 e 1 dia). Foram usados intervalos com dados observados nos dois injetores, sem criar zeros para as lacunas. Nas bases agregadas, cada série precisa cobrir pelo menos 80% do período. O filtro é reinicializado após uma lacuna. A constante de tempo usa 7 dias por semana e 30,4375 dias por mês. O ajuste usa os primeiros 70% do calendário e a avaliação usa os 30% finais. Todas as combinações elegíveis tiveram R² negativo no teste. Alguns valores de τ ficaram no limite ou mudaram de forma substancial conforme a agregação. O resultado não sustenta interpretar esses ganhos como referência física validada para SHAP.

A [comparação preditiva](../D3/results/tabelas/comparacao_modelos_injecao.csv) treinou Ridge, HistGradientBoosting, XGBoost e LSTM com as mesmas seis defasagens de injeção, sem usar a injeção do dia previsto. O corte temporal de 70/30 foi aplicado por produtor sobre as datas com variáveis completas. Ridge teve o menor RMSE em três produtores e LSTM nos outros dois. O R² ficou negativo nos cinco produtores. Para estimar incerteza útil dos ganhos e voltar a confrontá-los com SHAP, é preciso primeiro obter um CRM com ajuste temporal defensável.

Os experimentos complementares D2 e D3 foram executados com Python 3.12, XGBoost 3.4.1, scikit-learn 1.10.0 e PyTorch 2.7.1 CPU. Eles usam a planilha versionada do Volve.
