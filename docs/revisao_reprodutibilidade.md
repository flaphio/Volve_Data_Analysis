# Revisão de reprodutibilidade do Bloco D

## D1 — Perfuração

O [relatório individual em inglês](../D1/docs/relatorio/relatorio_D1.pdf) foi formatado em LaTeX Elsevier. O [Colab](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D1/docs/relatorio/relatorio_D1_colab.ipynb) reproduz o percurso do relatório e tem opção de recomputar os resultados. Os notebooks 00–05a usam o WITSML bruto no Databricks. O pipeline local usa as entradas derivadas que estão no GitHub.

O F-15 D tem como poço-mãe o F-15. Nenhuma trajetória desse slot está no treino, mas o slot aparece nos dois testes. A [sensibilidade sem F-15](../D1/results/tabelas/sensibilidade_slot_f15.csv) preserva a conclusão. B-Y teve MAE de 13,12 e 8,35 m/h nos dois testes, ante 17,57 e 10,99 m/h do XGBoost e 13,82 e 11,46 m/h do híbrido selecionado. O resultado refere-se à previsão sem atualização no poço-alvo.

- Conferência a partir da raiz: `python D1/rodar_d1.py --conferir`.
- Execução completa: `python D1/rodar_d1.py` após instalar `D1/requirements.txt`.

## D2 — Produção

[Abrir o Colab do D2](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D2/docs/relatorio/relatorio_D2_colab.ipynb).

A avaliação compara persistência, Arps exponencial e hiperbólico, Ridge, XGBoost, LSTM, TCN e Arps–XGBoost em cinco poços. Após o histórico inicial de 30 dias, três cortes de treino (60%, 70% e 80%) usam janelas de teste de 20% do calendário cada. As janelas adjacentes se sobrepõem. Os horizontes são 1, 7, 15, 30, 45 e 60 dias de calendário. As previsões usam informação disponível na origem e mantêm a última condição operacional. São 1.122 zeros de produção medidos e 175 datas ausentes. Os dias ausentes ficam fora dos alvos avaliados.

A persistência teve o menor MAE de um dia nos 15 recortes. Na janela final do F-1 C, o MAE foi 13,67 m³/d para persistência, 22,11 para XGBoost, 38,05 para TCN e 46,34 para LSTM. A sete dias, cinco comparações exploratórias favoreceram redes frente à persistência e às duas curvas de Arps. Os intervalos pareados usam blocos de calendário e ficam em branco onde faltam blocos. A tabela permite verificar cada combinação e a diferença entre o erro no dia-alvo e o RMSE médio ao longo da trajetória.

- [Script](../D2/validar_calendario.py) e [figura da última janela](../D2/results/figuras/validacao_calendario.png).
- [Cobertura](../D2/results/tabelas/cobertura_calendario.csv), [métricas pareadas](../D2/results/tabelas/validacao_calendario.csv) e [previsões por origem e dia-alvo](../D2/results/tabelas/previsoes_calendario.csv.gz).
- Da raiz, após instalar as dependências, rode `python D2/validar_calendario.py`.

## D3 — Conectividade

[Abrir o Colab do D3](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D3/docs/relatorio/relatorio_D3_colab.ipynb).

A [auditoria](../D3/results/tabelas/auditoria_injecao.csv) registrou 782 volumes ausentes (12,1% de 6.473 linhas de injeção) e 287 zeros medidos. A [sensibilidade por resolução](../D3/results/tabelas/sensibilidade_crm.csv) e a [comparação anterior de modelos](../D3/results/tabelas/comparacao_modelos_injecao.csv) usavam apenas injeção e servem de referência.

O CRM atualizado compara o efeito da injeção com dois controles, a persistência da vazão líquida e o mesmo CRM sem injeção. A análise usa a vazão líquida do dia anterior e os volumes injetados já observados. O XGBoost, com e sem injeção, é avaliado nas mesmas datas. Agrupam-se os valores SHAP de todas as defasagens de cada injetor. Os intervalos de MAE, ganho e atribuição usam blocos de 28 dias, com 200 reajustes do CRM por janela.

Em duas janelas temporais disjuntas, sete recortes de poço e janela tinham amostra suficiente. Seis deram R² positivo para o CRM com injeção, mas nenhum teve redução de MAE validada frente aos dois controles. Os sete intervalos da diferença entre os ganhos de F-4 e F-5 incluem zero. A comparação CRM–SHAP ficou sem ordenação física validada com os dados disponíveis.

- [Script](../D3/validar_conectividade.py), [métricas no teste](../D3/results/tabelas/validacao_crm_temporal.csv), [ganhos e SHAP](../D3/results/tabelas/validacao_crm_shap.csv) e [figura](../D3/results/figuras/validacao_crm_temporal.png).
- Da raiz, após instalar as dependências, rode `python D3/validar_conectividade.py`.

Os testes finais foram executados em Python 3.12, XGBoost 2.1.4, scikit-learn 1.7.2 e PyTorch 2.7.1 CPU. Da raiz, `python rodar_tudo.py --d2-d3 --rapido` confere as saídas versionadas.

Nos três Colabs, a revisão `b8531fb` fornece os dados, os scripts de análise e as saídas para conferência. Com `RECALCULAR` desativado, os notebooks abrem as tabelas e figuras arquivadas.
