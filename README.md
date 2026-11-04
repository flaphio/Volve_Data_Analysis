# Bloco D: perfuração e reservatório com os dados abertos do campo de Volve

Trabalho computacional da disciplina PPGGF0123, Tópicos Especiais em IA (UFPA, 2026.2), prof. José Jadsom Sampaio de Figueiredo.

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
| Volve WITSML real-time drilling data | D1 | volume `equinor_asa_volve_data_village` no Databricks (lido direto, não copiado) |
| USROP, conjunto de referência de ROP (Tunkiel et al., 2021) | D1 | clonado de github.com/AndrzejTunkiel/USROP pelo notebook `D1/notebooks/10_usrop_reproducao.ipynb` |

Os dados de Volve são publicados pela Equinor sob licença CC BY-NC-SA 4.0 (ver `dados/license.txt`).

## Recorte comum e partições

A unidade de separação nos três trabalhos é o **poço físico (slot)**: sidetracks do mesmo slot ficam sempre do mesmo lado (treino ou teste). A tabela [`compartilhado/splits/pocos_bloco_d.csv`](compartilhado/splits/pocos_bloco_d.csv) lista o papel de cada poço em cada trabalho.

**Proposta em discussão:** F-14 e F-15 D como poços de teste comuns do bloco, porque aparecem nos dados de perfuração e nos de produção. Assim a figura do artigo mostra o mesmo poço em D1, D2 e D3.

Dentro dessa regra, cada trabalho segue a validação que o documento da disciplina define: D1 usa a divisão por poço do conjunto de referência USROP (um poço inteiro fora por vez); D2 usa os últimos 20% da história de cada poço e walk-forward; D3 valida no tempo.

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
dados/                    dados de produção do Volve (D2, D3) e licença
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

`rodar_tudo.py` executa todos os notebooks que rodam fora do Databricks (D1/10, D2/02, D2/03, D3/01 e D3/02), grava as figuras e tabelas em `results/` de cada trabalho e confere os números citados nos READMEs. Os notebooks 00 a 05 do D1 e o 01 do D2 leem os logs WITSML no Databricks e rodam lá, como explicado no README de cada trabalho. A galeria com todas as figuras está em [`docs/resultados_04-11.md`](docs/resultados_04-11.md).

## Situação

A conferência dos itens pedidos para 04/11 está em [`docs/auditoria_04-11.md`](docs/auditoria_04-11.md).

## Cronograma

| Data | Marco |
|---|---|
| 04/11 | dados abertos, repositório, código de referência reproduzido, pergunta em uma frase; recorte e partições do bloco |
| 18/11 | checkpoint 1: dados, exploratória e baseline (5 min por aluno) |
| 02/12 | checkpoint 2: primeira versão da figura principal do bloco |
| 14/12 | entrega: repositório que roda do início ao fim e relatório de 8 a 12 páginas em inglês |
| 16/12 | apresentação do bloco D |
