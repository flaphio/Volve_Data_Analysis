# Diário de bordo: dados e decisões

Registro do que cada etapa mostrou e das decisões tomadas por causa disso. Serve de base para a seção de dados e métodos do relatório.

## Fontes

O conjunto USROP (Tunkiel et al., 2021) é a base de comparação exigida pelo bloco D: 7 poços de Volve em profundidade (F-9 A, F-7, F-14, F-15, F-15S, F-5, F-9), 12 atributos, com diâmetro da broca. Ele não tem força de impacto do jato, gradiente de pressão de poros nem desgaste dos dentes (seção 5.3 do artigo), então Bourgoyne-Young entra na forma reduzida nesses poços.

Os logs WITSML em tempo real de Volve (Equinor, 2018) fornecem os poços da campanha 2013-2014 que não estão no USROP: F-1, F-1 A, B e C, F-11 A, B e T2, F-15 D. Eles formam o "novo regime" da pergunta de transferência.

## Catálogo WITSML (notebook 01)

2047 grupos de log; 257 com ROP, WOB e RPM (125 em tempo, 132 em profundidade). Três convenções de unidade:

| Família | ROP | WOB | RPM | Torque | Vazão | Densidade |
|---|---|---|---|---|---|---|
| A | ROP [m/h] | SWOB [kkgf] | RPM [rpm] | TQA [kN.m] | TFLO [L/min] | MDOA, ECD_* [g/cm3] |
| B | ROP_AVG [m/s] | WOB_AVG [N] | SURF_RPM [c/s] | TORQUE_AVG [N.m] | FLOWIN [m3/s] | MWIN, ECDBIT [kg/m3] |
| C | ROP_AVG [m/h] | WOB_AVG [tonne] | SURF_RPM [RPM] | TORQUE_AVG [kN.m] | FLOWIN [L/min] | sem densidade |

Armadilhas: ROPI está em s/m (inverso da ROP); MWIN no F-10 está em mS/m (condutividade); alguns canais não têm unidade e ficam de fora. Conversão feita pela unidade, nunca pelo nome.

## Qualidade (notebook 02)

75 de 179 grupos aprovados (pelo menos 200 linhas com broca no fundo, 20 valores distintos de ROP, menos de 95% de ROP repetida). Depois da conversão as medianas ficam em faixas normais: ROP 12 a 56 m/h, WOB 17 a 137 kN, rotação 84 a 210 rpm, torque até 26 kN.m.

Os logs em tempo são reprovados em geral porque ROP_AVG é calculada por passo de profundidade e repete por vários segundos. A base passa a ser o log em profundidade.

F-9 tem torque mediano de 0,2 a 3,9 kN.m e não tem densidade: fica fora de qualquer análise com torque ou MSE.

## Grade de 0,5 m (notebook 03)

Filtros físicos: ROP 0,5 a 150 m/h, WOB 1 a 400 kN, rotação 5 a 350 rpm, torque 0 a 80 kN.m, densidade 0,8 a 2,5 g/cm3. Removeram menos de 1% das linhas no fundo (310.926 para 309.239).

Cerca de 31 km perfurados em 19 wellbores de 10 slots. Onde duas fontes cobrem a mesma profundidade (33.581 bins), a ROP difere em mediana 0,1% e no p90 9%, então juntar fontes no mesmo poço é seguro.

Os sidetracks compartilham o slot (F-1 A, B e C saem do F-1 entre 1364 e 2616 m), portanto a validação deixa o slot inteiro fora.

Família A não tem rotação na broca em F-10, F-12, F-15 (main, A e S), F-4, F-7 e F-9. F-1 B e F-9 A não têm densidade.

## Metadados de BHA (notebook 04)

Só os 8 wellbores B/C têm `bhaRun`, `tubular` e `wbGeometry`. Das 113 corridas, 31 têm broca e só 16 têm intervalo de profundidade. `diaBit` vem quase sempre -999,25; o diâmetro sai do `od` da broca.

`wbGeometry` traz retratos contraditórios do mesmo poço (F-11 B: poço aberto de 12¼" até 6000 m num arquivo, liner de 7" até 4767 m em outro) e foi descartado para diâmetro.

Erro identificado: a corrida "15/9-F-1 - 3" registra broca de 17½" entre 2605 e 3632 m, abaixo de revestimento de 13⅜" com ID 12,347". Regra de checagem adotada: a broca tem que ser menor que o ID do último revestimento acima.

Canal BITSIZE existe em 3 grupos de F-1 e 3 de F-11 da base; logs B têm canal `Time`, que permite ligar corridas pelo horário.

Hierarquia para o diâmetro: canal BITSIZE; corrida com intervalo de profundidade que passe na checagem; corrida ligada pelo horário; relatório diário; fase inferida pelas sapatas (suposição documentada).

## Relatórios diários (notebook 05)

1759 relatórios de 26 poços, todos os poços F presentes (1.384 deles são dos poços F, os usados no notebook 05b). Pressão de poros aparece em 30 a 74% dos relatórios dos poços USROP (F-4 0,74; F-12 0,50; F-14 0,50; F-5 0,30) e em menos nos B/C (F-1 B 0,04; F-15 D 0,16). Termos de broca e diâmetro aparecem em 3 a 33% dos relatórios. Estrutura das tabelas em análise.

## Reprodução do USROP (notebook 10)

Cenário All for One (treina em 6 poços, testa no 7o), Gradient Boosting do scikit-learn com parâmetros padrão e Bingham ajustado por mínimos quadrados. Resultados em `results/tabelas/usrop_all_for_one.csv`.

| Modelo | MAE (m/h) | WMAPE | Artigo (MAE) |
|---|---|---|---|
| Gradient Boosting | 10,89 | 43,6% | 10,73 |
| Bingham ajustado no treino | 14,61 | 58,5% | 14,61 |
| Bingham ajustado no poço de teste | 9,36 | 37,5% | não reportado |

Bingham ajustado no treino reproduz o artigo poço a poço (diferenças de até 0,1 m/h), então o artigo calibrou Bingham nos poços de treino. O GB fica 0,16 m/h acima do artigo no total; por poço a maior diferença é no poço 1 (8,27 contra 11,1), atribuível a versão do scikit-learn ou ao conjunto de entradas.

Bingham com só dois parâmetros, quando calibrado no próprio poço, supera o GB treinado nos outros seis em 4 de 7 poços (F-9 A, F-14, F-15 e F-9; no F-15S empata, 9,50 contra 9,43). É o argumento direto para a pergunta de transferência: quanto dado do poço novo basta para o modelo físico recalibrado ou o híbrido passarem o ML.

## Base de modelagem (notebooks 05b e 06, 23/11)

A partir daqui tudo roda localmente. Uma célula no Databricks exportou para `D1/dados/` a grade de 0,5 m (`rop_md_05m`, 62.000 bins, 31 km), as corridas de BHA (`corridas_broca`), as leituras brutas do canal BITSIZE (9 grupos de log, 74.960 linhas) e os 1384 relatórios diários em HTML dos poços F.

Diâmetro da broca, por ordem de prioridade: canal BITSIZE; diâmetro do USROP nos 7 poços que ele cobre; relatório diário (`Hole Dia (in)` no intervalo perfurado em cada dia); corrida de BHA que passe nas checagens; preenchimento entre dois trechos com o mesmo diâmetro; diâmetro dominante do grupo de log. Com isso a base fica com diâmetro em praticamente 100% dos bins (só 26 m sem diâmetro no F-11 B, F-11 T2 e F-15).

O relatório diário concorda com o canal BITSIZE em 100% dos 11.790 bins em que os dois existem. Com o USROP concorda em 75% de 5.114 bins; fora do F-15, as discordâncias são trechos curtos na troca de fase (o relatório é diário). No F-15, entre 1381 e 2536 m, o USROP traz 17,5 pol, mas o relatório de 26/09/2008 diz "Drilled 12 1/4" section from 1416 m" e os dias seguintes continuam em 12 1/4" até 2536 m. Nesse trecho vale o relatório (1.072 bins corrigidos). É um erro no conjunto de referência que afeta o termo WOB/d de Bingham e de Bourgoyne-Young no F-15.

A checagem das corridas barrou a "15/9-F-1 - 3" (17,5 pol entre 2605 e 3632 m), que contradiz o canal BITSIZE (8,5 pol no mesmo trecho).

Pressão de poros: 589 registros nos relatórios (501 estimados, 88 medidos), cerca de um por dia, entre 0,85 e 1,36 g/cm3. Fica em `D1/dados/ddr_pressao_poros.csv` para o termo de pressão de Bourgoyne-Young, interpolado em profundidade.

Partição, sempre pelo slot inteiro: treino F-4, F-5, F-7, F-9 (com F-9 A), F-10, F-12 (9,2 km); teste comum do bloco F-14 e F-15 (com F-15 A e F-15 S, 4,7 km); novo regime, campanha 2013-14, F-1 (com A, B e C), F-11 (A, B e T2) e F-15 D (17,1 km). Nenhum slot aparece em treino e teste. O F-15 D está no slot do F-15, mas os dois ficam fora do treino. O F-11 é treino no CSV do bloco e novo regime no D1; como D2 e D3 usam o F-11 só na produção, não há vazamento entre trabalhos, mas o CSV precisa ser atualizado com o bloco.

Rotação na broca: 94% dos bins no novo regime, 21% no teste comum e 5% no treino. Nos demais vale a rotação de superfície, o que precisa entrar na discussão (motor de fundo).

## ROP controlada (notebook 06)

Em parte dos trechos a ROP fica presa em dois ou três valores por centenas de metros enquanto WOB e rotação variam. No F-10, entre 1600 e 2600 m, a ROP oscila entre 16,9 e 17,3 m/h com WOB de 2 a 30 kN. É ROP fixada pelo sondador (limite para limpeza do poço; os relatórios diários registram, por exemplo, "drilled ... with limit" no F-15). Ali a ROP não responde a WOB e rotação, e nem Bourgoyne-Young nem um modelo de ML que trate a ROP como resposta se aplicam.

Marca `rop_controlada`: janela de 20 m (40 bins) em que pelo menos 80% dos valores ficam a até 3% da mediana móvel. Marca 27,5% da base: 25% do treino, 14% do teste comum e 33% do novo regime; F-11 B e F-15 D passam de 45%. Os poços do USROP quase não têm (F-14, F-5, F-7 e F-9 com 0%, F-9 A com 6%). A marca não exclui nada da base; cada etapa declara o que faz com ela. Na modelagem, o erro é reportado com e sem esses trechos.

## Exploratória e regimes (notebook 07)

Sem os trechos de ROP controlada, a correlação de Spearman da ROP com o WOB é praticamente nula (0,02) e com a rotação também (-0,04). As maiores correlações são com a profundidade (-0,33), o diâmetro da broca (0,24) e o torque (-0,21). A MSE tem -0,55, mas isso é em boa parte construção, porque a ROP está no denominador. A rotação muda de sinal entre os conjuntos (0,06 no treino, -0,26 no novo regime). A relação marginal está confundida pela fase do poço; Bourgoyne-Young descreve o efeito do WOB com profundidade e diâmetro fixos, e é isso que o SHAP e a dependência parcial vão ter de mostrar.

PCA das variáveis de operação, sem a ROP: PC1 com 44% da variância, carregada por profundidade (0,53), diâmetro (-0,49), vazão (-0,39) e torque (0,39), ou seja, a fase do poço. PC2 com 20%, carregada por WOB (0,64) e vazão (0,46). Os poços formam faixas próprias no plano PC1 x PC2 (efeito de poço), o que justifica a validação por slot.

Regimes: K-means e GMM sobre ln(ROP), ln(MSE), WOB e torque, escala e modelos ajustados só no treino e aplicados aos demais. Não há número natural de grupos: silhueta entre 0,30 e 0,37 para K de 2 a 8 e BIC caindo sem cotovelo. Ficou K = 4 pela leitura física:

| Regime | ROP (m/h) | MSE (MPa) | WOB (kN) | Torque (kN.m) | Prof. (m) | Broca mais comum |
|---|---|---|---|---|---|---|
| 0 raso e eficiente | 29,7 | 90 | 40 | 8,3 | 1218 | 17,5 |
| 1 raso com peso alto | 30,3 | 151 | 118 | 13,8 | 1663 | 17,5 |
| 2 fundo normal | 23,8 | 1182 | 72 | 20,2 | 3184 | 8,5 |
| 3 fundo ineficiente | 8,7 | 2804 | 74 | 19,4 | 3014 | 8,5 |

ARI entre K-means e GMM de 0,39, entre regime e diâmetro de 0,22 e entre regime e poço de 0,03: os grupos são só em parte robustos ao método, refletem a fase do poço e não são um rótulo de poço. A composição muda entre conjuntos: o novo regime tem 58% no regime 2, contra 38% no treino, e o teste comum tem 42% no regime 0. Essa mudança de distribuição é um dos motivos esperados para o ML perder desempenho no poço novo. Os rótulos ficam em `D1/dados/regimes_d1.csv.gz` e servem para separar o erro por regime; não entram como atributo, porque usam a ROP.

## Bourgoyne-Young (notebook 08)

Forma reduzida (termos x2 a x6; sem desgaste dos dentes e sem força de impacto do jato), unidades de campo, ajuste por mínimos quadrados em ln(ROP) no treino sem ROP controlada (13.842 bins). Profundidade medida no lugar da vertical. Pressão de poros dos relatórios diários interpolada em profundidade, poço a poço, e pelo slot quando o poço não tem registro (F-9 A, F-15 S). ECD do log; onde falta, densidade da lama na entrada e depois a densidade da lama do relatório diário (1.551 amostras de lama extraídas no 05b). Limiar (W/d)t = 0.

Coeficientes da versão por fase (a1 próprio para cada diâmetro): a2 = 4,0e-5, a3 = 6,9e-5, a4 = 1,7e-5, a5 = 0,0044, a6 = 0,55. Sem restrição os cinco saem positivos, como a física pede, então a versão restrita coincide com a livre. O expoente do WOB (a5) é praticamente zero: Bourgoyne-Young também não encontra efeito do peso sobre a broca nesses dados, o que concorda com a correlação nula da exploratória. A rotação tem expoente 0,55, dentro da faixa usual.

MAE (m/h), sem ROP controlada; treino com um slot de fora, testes com o ajuste no treino inteiro:

| Conjunto | Mediana do treino | B-Y livre | B-Y físico | B-Y por fase |
|---|---|---|---|---|
| treino | 16,72 | 16,25 | 15,88 | 16,58 |
| teste comum | 12,99 | 10,69 | 10,69 | 10,44 |
| novo regime | 8,57 | 8,51 | 8,51 | 8,39 |

O modelo físico ganha da mediana constante no teste comum (cerca de 20%) e praticamente empata no novo regime. Ele acompanha a tendência com a profundidade e as trocas de fase, mas não a variação de curto prazo. O erro é maior no regime 3 (fundo ineficiente), onde B-Y superestima a ROP em média por um fator de e^1,0 ≈ 2,8; esse é o espaço que o híbrido pode ocupar. O MAE do novo regime é menor que o dos outros conjuntos porque a ROP ali varia menos, e não porque o problema seja mais fácil; por isso o WMAPE também é reportado (33,8% no novo regime, 46,9% no teste comum).

As predições, inclusive as feitas com o slot de fora no treino, ficam em `D1/dados/pred_by.csv.gz` e são a entrada do híbrido.

## ML clássico (notebook 09)

Entradas que existem no instante da predição: profundidade, WOB, rotação na broca, torque, vazão, ECD, diâmetro da broca e pressão de poros. Nada calculado com a ROP. Mesmo protocolo do B-Y: treino sem ROP controlada (13.842 bins), slot de fora dentro do treino, testes com o modelo treinado no treino inteiro. Hiperparâmetros fixos, sem busca: Ridge com alfa por validação interna, KNN com k = 25 ponderado pela distância, Random Forest com 300 árvores e folha mínima de 5, XGBoost com 600 árvores, taxa 0,03 e profundidade 6.

Otimismo da divisão aleatória, medido nos mesmos dados de treino (MAE em m/h):

| Modelo | 5 dobras sorteadas | Slot de fora | Otimismo |
|---|---|---|---|
| Ridge | 15,12 | 17,09 | 12% |
| KNN | 5,75 | 22,03 | 74% |
| Random Forest | 4,57 | 16,52 | 72% |
| XGBoost | 5,12 | 15,88 | 68% |

Com a divisão aleatória, os modelos flexíveis parecem reduzir o erro a um terço; com o poço de fora, eles ficam no nível do B-Y. É o efeito da autocorrelação em profundidade: o vizinho de 0,5 m está no treino. O modelo linear quase não muda, porque não tem como memorizar o vizinho.

MAE (m/h), sem ROP controlada:

| Conjunto | Mediana | B-Y por fase | Ridge | KNN | RF | XGBoost |
|---|---|---|---|---|---|---|
| treino (slot de fora) | 16,72 | 16,58 | 17,09 | 22,03 | 16,52 | 15,88 |
| teste comum | 12,99 | 10,44 | 13,10 | 13,76 | 11,62 | 11,92 |
| novo regime | 8,57 | 8,39 | 8,74 | 12,84 | 10,21 | 10,71 |

Nos poços que não estão no treino, nenhum modelo de ML supera o Bourgoyne-Young por fase: no teste comum o melhor (RF) fica 11% acima e no novo regime 22% acima. Só dentro do treino, com o slot de fora, o XGBoost fica 4% abaixo do B-Y. Por poço, o B-Y é o melhor em 7 dos 19, o XGBoost em 5, o Ridge em 5 e o RF em 2. Os modelos de árvore pioram justamente no novo regime, que é o conjunto com distribuição mais diferente do treino (notebook 07). Até aqui a resposta à primeira metade da pergunta é negativa: o ML puro não reduz o MAE em relação ao modelo físico calibrado em poços não vistos. O híbrido e a curva de transferência são os próximos testes.

## Deep learning (notebook 11)

MLP (duas camadas de 64, dropout 0,1) sobre o bin isolado e LSTM (32 unidades) sobre as entradas dos últimos 20 m (40 bins) do mesmo trecho contínuo, sem a ROP passada, para não virar autorregressão. Alvo ln(ROP) com perda L1; ensemble de 3 sementes, épocas fixas (60 e 25). O desvio entre sementes fica em `D1/dados/pred_dl.csv.gz` para o passo de incerteza.

MAE sem ROP controlada: MLP 21,30 (treino, slot de fora), 12,27 (teste comum) e 11,74 (novo regime); LSTM 17,23, 11,77 e 10,15. A LSTM empata com o Random Forest e o MLP fica pior que todos os modelos de árvore. O contexto em profundidade da LSTM ajuda em relação ao MLP (de 11,74 para 10,15 no novo regime), mas não a leva abaixo do B-Y.

## Híbrido (notebook 12)

ln ROP = ln ROP_BY + g_ML(x), com B-Y por fase. Em cada dobra com um slot de fora, o B-Y é reajustado sem o slot antes de calcular o resíduo, para que o resíduo de treino não seja otimista. Corretores: XGBoost raso (profundidade 4, folha mínima 20), Random Forest (folha mínima 20) e Ridge.

MAE (m/h), sem ROP controlada:

| Conjunto | B-Y por fase | XGBoost | LSTM | Híbrido XGB | Híbrido RF | Híbrido Ridge |
|---|---|---|---|---|---|---|
| treino (slot de fora) | 16,58 | 15,88 | 17,23 | 17,12 | 17,46 | 17,21 |
| teste comum | 10,44 | 11,92 | 11,77 | 11,01 | 10,26 | 10,25 |
| novo regime | 8,39 | 10,71 | 10,15 | 11,21 | 10,96 | 8,50 |

O híbrido com corretor linear melhora o teste comum em 2% e empata no novo regime (+1%). Os corretores flexíveis melhoram pouco o teste comum e pioram o novo regime em cerca de 30%, como os modelos de ML puro. Por regime, o XGBoost e o híbrido XGB reduzem o erro no regime 3 (fundo ineficiente: de 12,94 para 11,0 a 11,2), que é onde o B-Y erra mais, mas pioram muito no regime 2 (fundo normal: de 7,61 para 10,4 e 11,8), que domina o novo regime. A hipótese é extrapolação: o novo regime tem mais perfuração funda em 8,5 pol do que o treino (notebook 07), e as árvores não extrapolam; isso vai ser checado no XAI.

Resposta à primeira metade da pergunta: em poços não vistos, nem o ML puro (árvores, MLP, LSTM) nem o híbrido reduzem o MAE de forma relevante em relação ao Bourgoyne-Young por fase. Falta a segunda metade, a curva de transferência com 0 a 400 m do poço novo no treino.

## Curva de transferência (notebook 13)

Para cada wellbore do novo regime, os primeiros k metros (k = 0, 50, 100, 200, 400; só bins sem ROP controlada) entram no treino e a avaliação é sempre no trecho depois dos primeiros 400 m, para as curvas serem comparáveis. Os demais wellbores do novo regime ficam fora. Modelos: B-Y por fase do treino (fixo); B-Y recalibrado (expoentes do treino, a1 deslocado pela mediana do resíduo nos k metros); XGBoost no treino mais os k metros, com peso 10 nos bins novos; híbrido (B-Y recalibrado mais XGBoost raso no resíduo, peso 10).

Versão "primeiros metros do poço" (8 wellbores, avaliação de 185 a 2304 m cada), MAE agregado (m/h):

| Modelo | 0 m | 50 m | 100 m | 200 m | 400 m |
|---|---|---|---|---|---|
| B-Y fixo | 8,05 | 8,05 | 8,05 | 8,05 | 8,05 |
| B-Y recalibrado | 8,05 | 10,39 | 10,11 | 10,23 | 9,04 |
| XGBoost | 10,26 | 9,99 | 9,68 | 9,82 | 9,33 |
| Híbrido | 11,05 | 13,18 | 11,51 | 10,77 | 10,27 |

Nenhum modelo usa bem os primeiros metros do poço: eles estão numa fase (diâmetro e formação) diferente do trecho avaliado, e a recalibração feita no topo piora o resto.

Versão "primeiros metros de cada fase" (11 trechos wellbore x fase com pelo menos 100 m depois dos primeiros 400 m), MAE agregado (m/h):

| Modelo | 0 m | 50 m | 100 m | 200 m | 400 m |
|---|---|---|---|---|---|
| B-Y fixo | 8,04 | 8,04 | 8,04 | 8,04 | 8,04 |
| B-Y recalibrado | 8,04 | 11,69 | 14,18 | 13,08 | 8,94 |
| XGBoost | 10,53 | 9,97 | 9,54 | 8,71 | 7,74 |
| Híbrido | 11,10 | 12,40 | 10,35 | 9,77 | 8,63 |

Diferença do XGBoost para o B-Y fixo, com IC de 95% por bootstrap dos 11 trechos: +2,49 (0,43 a 4,16) sem dado novo; +1,93 com 50 m; +1,50 com 100 m; +0,66 (-0,92 a 2,17) com 200 m; -0,31 (-2,03 a 0,91) com 400 m, com probabilidade bootstrap de 0,66 de ser melhor. Sensibilidade ao peso dos bins novos com 400 m: 8,13 (peso 1), 7,74 (peso 10), 7,83 (peso 50).

Resposta à segunda metade da pergunta: o XGBoost precisa de cerca de 400 m do início da fase do poço novo para alcançar o Bourgoyne-Young calibrado no treino, e mesmo aí a vantagem não é estatisticamente distinguível de zero. A recalibração do B-Y com poucos metros piora muito o erro; a explicação provável é que o começo de cada fase é a saída da sapata (corte de cimento, teste de absorção), com ROP que não representa o resto da fase. O resultado vale para 11 trechos de uma única campanha e para hiperparâmetros fixos.

## Interpretabilidade (notebook 14)

XGBoost do notebook 09, treinado no treino inteiro. TreeSHAP calculado pelo próprio XGBoost (`pred_contribs`), porque o pacote shap 0.49 não lê o modelo do XGBoost 3.

Média de |SHAP| no treino (m/h): profundidade 10,96; torque 3,45; vazão 2,28; rotação 2,21; pressão de poros 2,09; ECD 1,78; WOB 1,56; diâmetro 0,63. A profundidade domina. Na permutação dentro do novo regime, só profundidade (2,89), vazão (0,88), rotação (0,39), torque (0,35) e pressão de poros (0,28) ajudam; embaralhar ECD, WOB e diâmetro reduz o erro (-0,12, -0,04, -0,08), ou seja, o que o modelo aprendeu com eles no treino não vale no poço novo.

Elasticidades (inclinação de ln ROP contra ln x na dependência parcial, entre os percentis 10 e 90 do treino): WOB 0,05 no XGBoost (0,04 só em 8,5 pol) contra a5 = 0,004 no B-Y; rotação 0,19 (0,22) contra a6 = 0,55; vazão -0,14 (-0,56), sem termo no B-Y reduzido. ML e física concordam que o WOB quase não explica a ROP nesses dados. O ML dá à rotação um terço do efeito que o B-Y dá. O efeito negativo da vazão contraria a física de limpeza do fundo e é provavelmente confusão com a fase (vazões altas nas fases rasas de diâmetro grande).

Extrapolação: só 16% dos bins do novo regime ficam fora da faixa do treino (percentis 0,5 a 99,5), quase todos pela pressão de poros, e o XGBoost erra mais que o B-Y também dentro da faixa (10,49 contra 8,25). A hipótese de extrapolação do notebook 12 não se sustenta.

O erro do XGBoost no novo regime é de nível, não de forma: correlação com a ROP medida de 0,36 (B-Y 0,16), mas média prevista de 19,5 m/h para 24,8 medidos (22% abaixo; B-Y 22,2). A contribuição SHAP média da profundidade cai de +0,5 m/h no treino para -7,5 no novo regime: o modelo transfere para o poço novo o perfil de ROP com a profundidade dos poços de treino. Corrigir só o nível com os primeiros k metros de cada fase não resolve (MAE 18,4 com 50 m, 11,9 com 400 m, contra 8,0 do B-Y fixo), pelo mesmo motivo da recalibração do B-Y: o começo da fase não representa o resto.

## Incerteza (notebook 15)

Intervalos de 90%, sem ROP controlada; treino com o slot de fora:

| Método | Cobertura treino | Cobertura teste comum | Cobertura novo regime | Largura média no novo regime (m/h) |
|---|---|---|---|---|
| Regressão quantílica XGBoost | 0,50 | 0,68 | 0,58 | 22,5 |
| Regressão quantílica com correção conforme por slot | 0,90 | 0,98 | 0,98 | 59,8 |
| B-Y com quantis do resíduo fora da amostra | 0,90 | 0,94 | 0,99 | 85,3 |
| Deep ensemble da LSTM (3 sementes) | 0,16 | 0,37 | 0,51 | 17,3 |

A cobertura de 0,90 no treino dos dois métodos calibrados (conforme e resíduo do B-Y) é construção: eles são calibrados exatamente nesses dados fora da amostra. Só os dois conjuntos de teste avaliam a cobertura. A regressão quantílica pura e o deep ensemble subestimam muito a incerteza em poço novo: o ensemble mede só a discordância entre sementes (desvio mediano de 3,4 m/h) e não a mudança de poço. A correção conforme (CQR, Romano et al., 2019), calibrada nos escores do treino com o slot de fora, alarga o intervalo por um fator 2,11 em cada ponta e recupera a cobertura, com folga nos testes (0,98). Os intervalos honestos são largos: em poço novo, a ROP só pode ser prevista dentro de um fator de cerca de 2 a 3. O intervalo conforme do XGBoost é 30% mais estreito que o do B-Y com a mesma cobertura, a única vantagem clara do ML encontrada até aqui. A mediana da regressão quantílica, como preditor pontual, tem MAE de 11,26 no novo regime, igual aos outros modelos de árvore.

## Busca de hiperparâmetros aninhada (notebook 09b)

Para responder à objeção de que o ML perdeu por estar mal ajustado. Camada externa: um slot do treino de fora (6 slots: F-10, F-12, F-4, F-5, F-7 e F-9 com F-9 A). Camada interna: nos slots restantes, cada combinação é avaliada deixando um slot de fora e a de menor MAE é retreinada. Grade: XGBoost com profundidade 3 ou 6, folha mínima 5 ou 50, 300 ou 800 árvores; RF com folha mínima 5, 20 ou 50 e fração de entradas 0,33 ou 0,7.

MAE sem ROP controlada: RF ajustado 17,43 (treino), 11,32 (teste comum), 9,70 (novo regime); XGBoost ajustado 17,39, 11,96 e 10,92. B-Y por fase: 16,58, 10,44 e 8,39. A escolha muda de slot para slot (o XGBoost escolheu quatro configurações diferentes em seis dobras) e, dentro do treino, a busca aninhada fica pior que os valores fixos (15,88 para o XGBoost), sinal de que os valores fixos tiveram alguma sorte e de que não há configuração claramente melhor. A conclusão não muda: ajustado, o ML continua acima do B-Y nos dois testes.

## Física, ML e híbrido no USROP (notebook 10b)


Mesmo cenário All for One do notebook 10 (7 poços, treina em 6 e testa no 7o, MAE agregado sobre 198.928 linhas). B-Y por fase com a profundidade vertical e a densidade da lama do USROP e a pressão de poros dos relatórios diários. As linhas com rotação zerada (289 no F-9 A, 37 nos demais) ficam limitadas a 1 rpm, como o Bingham do notebook 10 faz com o WOB.

No esquema do artigo, o ML ganha: XGBoost com as 11 entradas do USROP 9,80, com as entradas do D1 9,87, GB do artigo 10,88; B-Y por fase 12,20 (11,93 com o diâmetro do F-15 corrigido); Bingham 14,61. Híbrido XGB 11,05 e híbrido Ridge 15,01 (o corretor linear extrapola no F-15, com 21,58).

Dois vazamentos explicam a vantagem:

1. O esquema do artigo trata F-15 e F-15 S, e F-9 e F-9 A, como poços distintos, embora compartilhem o slot. Deixando o slot inteiro de fora: B-Y 12,37, XGBoost 10,56 (11 entradas) e 10,98 (entradas do D1).
2. O arquivo do F-7 no USROP contém dados do F-9. Entre 301 e 633 m, ele concorda com o log WITSML do F-9 (correlação da ROP 0,93, diferença mediana 0,00 m/h, correlação do WOB 0,92) e não com o do F-7 (-0,19 e 20,7 m/h). Nas 6.147 linhas com a mesma profundidade medida nos dois arquivos do USROP, ROP e WOB são idênticos em 99,3%. Com o F-7 de teste, o modelo tem a resposta no treino; é por isso que o XGBoost chega a 2,95 m/h no F-7, contra 8,27 do GB na minha reprodução (11,1 no artigo, figura 6a de Tunkiel et al.) e 22,9 do B-Y. Nos logs WITSML originais o F-7 e o F-9 não têm nenhum valor em comum: a duplicação foi introduzida na montagem do USROP.

Deixando o slot de fora e tratando o F-7 junto com o F-9: B-Y 12,81, XGBoost 13,20 (11 entradas) e 13,74 (entradas do D1). Sem avaliar o F-7: 12,19, 12,31 e 12,83. Sem os vazamentos, o resultado do USROP concorda com o do D1: o ML não supera o Bourgoyne-Young calibrado em poço não visto. O MAE de 10,73 do GB publicado por Tunkiel et al. (2021) é otimista pelos dois motivos.

Consequência para o notebook 06: o diâmetro do F-7 que veio do USROP (147,5 m, 17,5 pol) é na verdade o do F-9. Como o relatório diário do F-7 também registra 17,5 pol nesse trecho, o valor não muda.

## CNN 1D (notebook 11b, 10/12)

Mesma janela de 20 m (40 bins) e mesmas entradas da LSTM, sem ROP passada. Duas convoluções 1D (32 filtros, núcleo 5, a segunda com dilatação 2), média da janela junto com a posição atual, camada densa; ln(ROP), perda L1, 25 épocas, 3 sementes. Sem limite, a ReLU extrapola e algumas janelas passam de 1.000 m/h nos slots de fora (F-12 chegou a 6.431 m/h); a predição foi limitada a 0,5-150 m/h, a faixa dos filtros físicos da base.

MAE sem ROP controlada: 32,66 (treino, slot de fora), 15,09 (teste comum), 14,65 (novo regime). É o pior candidato. Dentro do treino inteiro o erro é 8,58: a rede decora os poços de treino e não generaliza. Uma versão menor (8 filtros, dropout 0,3, 10 épocas) chegou a 25,72, 13,08 e 12,99, ainda a pior na validação. A CNN 1D não muda a escolha nem as conclusões.

## Escolha do modelo (notebook 12b, 10/12)

Até aqui a apresentação mostrava, como "melhor ML" e "melhor híbrido", o Random Forest com busca e o híbrido Ridge, que são os melhores no teste comum. Isso é escolher olhando o teste. Tunkiel et al. (2021, seção 3.5) dizem o mesmo para o USROP: qualquer seleção de modelo tem de usar só os dados disponíveis para treino em cada iteração.

Regra adotada: os 13 candidatos (Ridge, KNN, RF, XGBoost, MLP, LSTM, CNN 1D, RF e XGBoost com busca aninhada, híbridos Ridge, RF e XGBoost) são ordenados pelo MAE no treino com um slot de fora; o primeiro segue. MAE de validação: XGBoost 15,88; RF 16,52; (B-Y 16,58); Ridge 17,09; híbrido XGBoost 17,12; híbrido Ridge 17,21; LSTM 17,23; XGBoost com busca 17,39; RF com busca 17,43; híbrido RF 17,46; MLP 21,30; KNN 22,03; CNN 1D 32,66. Bootstrap nos 6 slots: XGBoost menos RF de -1,68 a -0,34 m/h (o XGBoost é melhor de fato); XGBoost menos B-Y de -3,77 a +1,66 (empate); híbrido XGBoost menos híbrido Ridge de -1,84 a +1,65 (empate). Por slot, o melhor ML varia (XGBoost em F-10 e F-4, LSTM em F-12, Ridge em F-5 e F-9, híbrido XGBoost em F-7).

Seguem o XGBoost e o híbrido XGBoost, que já eram os modelos dos notebooks 13 a 15 (mesmos hiperparâmetros), então transferência, XAI e incerteza não mudam. Nos testes: XGBoost 11,92 e 10,71, híbrido XGBoost 11,01 e 11,21, contra 10,44 e 8,39 do B-Y. O híbrido Ridge (10,25 e 8,50) fica registrado como o melhor a posteriori, que só empata com o B-Y.

Figuras: todas refeitas em inglês e com fontes grandes por `docs/figuras_d1.py`. A dependência parcial foi recalculada com XGBoost 3.4 (curvas quase iguais); as elasticidades citadas continuam as do notebook 14.

## Outros híbridos, sem vazamento (notebook 12c, 10/12)

Pergunta: existe híbrido que ganhe do B-Y sem olhar o teste? B-Y reajustado em cada rodada com a mesma rotina do notebook 08 (a2 a a6 >= 0, a1 médio para diâmetro ausente; reproduz o 16,58 da validação). Tudo escolhido na validação. MAE sem ROP controlada (validação, teste comum, novo regime):

| Modelo | Validação | Teste comum | Novo regime |
|---|---|---|---|
| B-Y por fase | 16,58 | 10,44 | 8,39 |
| Híbrido XGBoost (refeito, XGBoost 3.4) | 17,09 | 10,84 | 11,33 |
| B-Y + 0,4 x corretor XGBoost (lambda escolhido na validação) | 16,39 | 10,30 | 9,11 |
| corretor XGBoost só com operação (sem profundidade e diâmetro) | 17,16 | 11,83 | 11,07 |
| corretor Ridge só com operação | 16,96 | 10,11 | 8,41 |
| Tempo real, ROP medida até 30 m acima: B-Y + resíduo recente (W = 20 m) | 13,48 | 8,02 | 7,80 |
| idem, híbrido XGBoost | 13,30 | 8,71 | 8,82 |
| idem, XGBoost | 12,72 | 8,55 | 9,26 |
| Persistência (mediana da ROP dos 20 m anteriores) | 13,55 | 7,54 | 7,41 |

O encolhimento é o único híbrido abaixo do B-Y na validação, e perde na campanha. O Ridge só de operação empata nos testes (bootstrap por poço da diferença: -0,97 a 0,37 e -0,19 a 0,18), mas fica atrás na validação. Em tempo real o ganho vem da ROP medida: a persistência ganha de todos nos testes. Resposta: nenhum híbrido escolhido honestamente supera o B-Y nos dois testes.

## Conferência do protocolo de Tunkiel et al. (2021)

Conferido no PDF do artigo: há três cenários (Continuous Learning, com janelas de 30 m do próprio poço; All for One, treina em 6 poços e testa no 7o; One for All, treina em 1 e testa nos outros 6). O D1 reproduziu só o All for One. A lista de poços tem F-9 A e F-9, F-15 e F-15 S como poços separados, o que confirma o ponto do slot; o artigo não fala de slots, então é escolha de protocolo, não erro de conta. Faixas da tabela 1: F-7 de 301 a 634 m e F-9 de 225 a 634 m, compatíveis com a duplicação. Valores da figura 6a conferem: GB 10,73 e Bingham 14,61 no total, GB 11,1 no poço 1 (F-7). O artigo usa modelos sem ajuste e calibra Bingham com as mesmas divisões de treino e teste.

## Pendências

- Combinar com o bloco o papel do F-11 (novo regime no D1, treino no CSV do bloco) e atualizar `compartilhado/splits/pocos_bloco_d.csv`.
- Subir o repositório para o GitHub.
- Relatório em inglês (8 a 12 páginas) e apresentação de 15 minutos.
