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

1759 relatórios de 26 poços, todos os poços F presentes. Pressão de poros aparece em 30 a 74% dos relatórios dos poços USROP (F-4 0,74; F-12 0,50; F-14 0,50; F-5 0,30) e em menos nos B/C (F-1 B 0,04; F-15 D 0,16). Termos de broca e diâmetro aparecem em 3 a 33% dos relatórios. Estrutura das tabelas em análise.

## Reprodução do USROP (notebook 10)

Cenário All for One (treina em 6 poços, testa no 7o), Gradient Boosting do scikit-learn com parâmetros padrão e Bingham ajustado por mínimos quadrados. Resultados em `results/tabelas/usrop_all_for_one.csv`.

| Modelo | MAE (m/h) | WMAPE | Artigo (MAE) |
|---|---|---|---|
| Gradient Boosting | 10,89 | 43,6% | 10,73 |
| Bingham ajustado no treino | 14,61 | 58,5% | 14,61 |
| Bingham ajustado no poço de teste | 9,36 | 37,5% | não reportado |

Bingham ajustado no treino reproduz o artigo poço a poço (diferenças de até 0,1 m/h), então o artigo calibrou Bingham nos poços de treino. O GB fica 0,16 m/h acima do artigo no total; por poço a maior diferença é no poço 1 (8,27 contra 11,1), atribuível a versão do scikit-learn ou ao conjunto de entradas.

Bingham com só dois parâmetros, quando calibrado no próprio poço, supera o GB treinado nos outros seis em 5 de 7 poços. É o argumento direto para a pergunta de transferência: quanto dado do poço novo basta para o modelo físico recalibrado ou o híbrido passarem o ML.

## Pendências

- Estrutura das tabelas dos DDR e extração de pressão de poros e diâmetro.
- Repositório no GitHub.
