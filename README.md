# Bloco D: perfuração e reservatório com os dados abertos do campo de Volve

Trabalho computacional da disciplina PPGGF0123, Tópicos Especiais em IA (UFPA, 2026.2), prof. José Jadsom Sampaio de Figueiredo.

> **English summary.** Computational project of block D (PPGGF0123, UFPA, 2026.2) on the open Volve field data (Equinor). Three studies compare a physics-based reference model, machine learning and a hybrid model, always validated on wells left out of training: D1 rate of penetration (Bourgoyne-Young), D2 production forecasting (Arps decline) and D3 injector-producer connectivity (capacitance-resistance model). The data follow the Equinor Open Data Licence.

Pergunta do bloco: **o ML ganha do modelo físico, e o XAI recupera a física?** Cada trabalho compara um modelo físico de referência, modelos de ML e um híbrido, validados por poço.

| Trabalho | Aluno | Modelo físico | ML | Híbrido | Pasta |
|---|---|---|---|---|---|
| D1 Taxa de penetração (ROP) | Francisco Flavio de Brito Borges | Bourgoyne-Young e MSE de Teale | Random Forest, XGBoost, MLP, LSTM | ML sobre o resíduo de B-Y | [`D1/`](D1/) |
| D2 Previsão de produção | Gleidson Henrique Brito de Souza | Declínio de Arps | XGBoost, LSTM, TCN | ML sobre o resíduo de Arps | [`D2/`](D2/) |
| D3 Conectividade injetor-produtor | José Pedro da Rocha dos Santos | CRM (capacitância e resistência) | XGBoost, LSTM | Rede com as restrições do CRM | [`D3/`](D3/) |

## Perguntas de pesquisa

- **D1:** em poços de Volve não vistos no treino, modelos de ML e um híbrido que corrige o resíduo de Bourgoyne-Young reduzem o erro absoluto médio da ROP em relação ao modelo físico calibrado, e quantos metros iniciais de um poço de outra campanha de perfuração são necessários para que essa vantagem se mantenha?
- **D2:** quando o deep learning supera Arps, e por quanto tempo à frente a previsão continua confiável?
- **D3:** a importância que o XAI atribui a cada injetor coincide com os ganhos λ do CRM?

## Dados

| Fonte | Usada por | Onde está |
|---|---|---|
| Volve production data (produção e injeção diárias) | D2, D3 | [`dados/Volve production data.xlsx`](dados/) e volume do Databricks |
| Volve WITSML real-time drilling data e relatórios diários de perfuração | D1 | volume `equinor_asa_volve_data_village` no Databricks; o que o D1 usa foi exportado uma vez para [`dados/d1/`](dados/d1/) |
| USROP, conjunto de referência de ROP (Tunkiel et al., 2021) | D1 | clonado de github.com/AndrzejTunkiel/USROP pelo notebook `D1/notebooks/10_usrop_reproducao.ipynb` |

Fonte: Volve Data Village, https://equinor.com/energy/volve-data-sharing (descrição na SEG Wiki: https://wiki.seg.org/wiki/The_North_Sea_Volve_Data_Village). Os dados pertencem a Equinor (operadora), ExxonMobil e Bayerngas (parceiras) e à Norwegian Petroleum Directorate (hoje Sodir) e são publicados pela Equinor ASA. Desde setembro de 2020 valem os termos da Equinor Open Data Licence, que substituiu a CC BY-NC-SA 4.0 original: uso livre para fins acadêmicos e de pesquisa, revenda proibida e atribuição obrigatória aos donos dos dados quando compartilhados. O texto que acompanha os arquivos está em [`dados/license.txt`](dados/license.txt). Os dados são fornecidos "como estão" e podem conter erros.

## Recorte comum e partições

A unidade de separação nos três trabalhos é o **poço físico (slot)**: sidetracks do mesmo slot ficam sempre do mesmo lado (treino ou teste). A tabela [`compartilhado/splits/pocos_bloco_d.csv`](compartilhado/splits/pocos_bloco_d.csv) lista o papel de cada poço em cada trabalho.

**Proposta em discussão:** F-14 e F-15 D como poços de teste comuns do bloco, porque aparecem nos dados de perfuração e nos de produção. Assim a figura do artigo mostra o mesmo poço em D1, D2 e D3.

Dentro dessa regra, cada trabalho segue a validação que o documento da disciplina define: D1 deixa o slot inteiro de fora nos logs WITSML (treino F-4, F-5, F-7, F-9, F-10, F-12; teste comum F-14 e F-15 com F-15 A e F-15 S; novo regime F-1, F-11 e F-15 D, da campanha 2013-14) e repete a comparação no conjunto de referência USROP; D2 usa os últimos 20% da história de cada poço e walk-forward; D3 valida no tempo.

## Métricas e figuras comuns

- Regressão: RMSE e MAPE em todos os trabalhos (pedidos pelo documento da disciplina), mais MAE e R², por poço e no total. D1 decide pelo MAE; D2 acrescenta o erro na produção acumulada. A divisão aleatória também é reportada, para medir o otimismo que ela produz.
- Incerteza: intervalo P10 a P90.
- Figuras: matplotlib, largura de 1 coluna (8,5 cm) ou 2 colunas (17,5 cm), fonte de 8 pt, PNG a 300 dpi, mesmas cores para modelo físico, ML e híbrido nos três trabalhos.

## Estrutura

```
README.md                 este arquivo
requirements.txt          dependências dos três trabalhos
rodar_tudo.py             executa e confere tudo o que roda fora do Databricks
.gitignore
compartilhado/splits/     partição por poço comum ao bloco
dados/                    dados de produção do Volve (D2, D3), dados derivados do D1 (dados/d1) e licença
docs/                     auditoria, galeria de resultados e apresentação do bloco
D1/                       taxa de penetração (ROP)
D2/                       previsão de produção
D3/                       conectividade injetor-produtor
```

Cada trabalho segue o mesmo padrão:

```
Dx/
  README.md       pergunta, métodos, dados, conteúdo, como rodar, resultados, referências
  notebooks/      código numerado na ordem de execução (01_, 02_, ...)
  results/        figuras e tabelas geradas pelos notebooks
  docs/           opcional: registro de decisões
```

## Como rodar

```
pip install -r requirements.txt
python rodar_tudo.py
```

`rodar_tudo.py` executa todos os notebooks que rodam fora do Databricks, grava as figuras e tabelas em `results/` de cada trabalho e confere os números citados nos READMEs. O D1 é executado pelo próprio [`D1/rodar_d1.py`](D1/rodar_d1.py) (cerca de 40 minutos); para pular a execução do D1 e só conferir os números dele, use `python rodar_tudo.py --rapido`. Requer Python 3.10 ou mais recente. Os notebooks 00 a 05 do D1 e o 01 do D2 leem os logs WITSML no Databricks e rodam lá, como explicado no README de cada trabalho. A galeria com todas as figuras está em [`docs/resultados_04-11.md`](docs/resultados_04-11.md).

## Situação

A conferência dos itens pedidos para 04/11 está em [`docs/auditoria_04-11.md`](docs/auditoria_04-11.md).

- **D1 (23/11):** os seis itens obrigatórios e a pergunta respondidos; resumo, tabela de resultados e limitações em [`D1/README.md`](D1/README.md), números e decisões em [`D1/docs/diario_de_bordo.md`](D1/docs/diario_de_bordo.md).

## Cronograma

| Data | Marco |
|---|---|
| 04/11 | dados abertos, repositório, código de referência reproduzido, pergunta em uma frase; recorte e partições do bloco |
| 18/11 | checkpoint 1: dados, exploratória e baseline (5 min por aluno) |
| 02/12 | checkpoint 2: primeira versão da figura principal do bloco |
| 14/12 | entrega: repositório que roda do início ao fim e relatório de 8 a 12 páginas em inglês |
| 16/12 | apresentação do bloco D |
