# Bloco D: perfuração e reservatório com os dados abertos do campo de Volve

Trabalho computacional da disciplina PPGGF0123, Tópicos Especiais em IA (UFPA, 2026.2), prof. José Jadsom Sampaio de Figueiredo.

> **English summary.** Computational project of block D (PPGGF0123, UFPA, 2026.2) on the open Volve field data published by Equinor ASA. Three studies compare a physics-based reference model, machine learning and a hybrid model, always validated on data left out of training: D1 rate of penetration (Bourgoyne-Young), D2 production forecasting (Arps decline) and D3 injector-producer connectivity (capacitance-resistance model). Code is MIT-licensed; the data follow the Equinor Open Data Licence and belong to Equinor and the former Volve licence partners (see [Credits](#créditos-e-agradecimentos)).

Pergunta do bloco: **o ML ganha do modelo físico, e o XAI recupera a física?** Cada trabalho compara um modelo físico de referência, modelos de ML e um híbrido, validados por poço ou no tempo.

| Trabalho | Aluno | Modelo físico | ML | Híbrido | Pasta |
|---|---|---|---|---|---|
| D1 Taxa de penetração (ROP) | Francisco Flavio Borges de Carvalho | Bourgoyne-Young | Ridge, KNN, Random Forest, XGBoost, MLP, LSTM, CNN 1D | ML sobre o resíduo de B-Y | [`D1/`](D1/) |
| D2 Previsão de produção | Gleidson Henrique Brito de Souza | Declínio de Arps | Ridge, XGBoost, LSTM, TCN | ML sobre o resíduo de Arps | [`D2/`](D2/) |
| D3 Conectividade injetor-produtor | José Pedro da Rocha dos Santos | CRM (capacitância e resistência) | Ridge, XGBoost, LSTM | Ridge e gradient boosting ponderados | [`D3/`](D3/) |

## Perguntas de pesquisa

- **D1:** em poços de Volve não vistos no treino, modelos de ML e um híbrido que corrige o resíduo de Bourgoyne-Young reduzem o erro absoluto médio da ROP em relação ao modelo físico calibrado, e quantos metros iniciais de um poço de outra campanha de perfuração são necessários para que essa vantagem se mantenha?
- **D2:** quando o deep learning supera Arps, e por quanto tempo à frente a previsão continua confiável?
- **D3:** CRM com histórico integral em quatro janelas, avaliação com horas de operação e caso sintético de conectividade conhecida. Os ganhos de previsão foram pontuais e a ordenação física dos injetores permanece inconclusiva. [Resultados e metodologia](D3/README.md).

## Dados

| Fonte | Usada por | Onde está |
|---|---|---|
| Volve production data (produção e injeção diárias) | D2, D3 | [`dados/Volve production data.xlsx`](dados/) e volume do Databricks |
| Volve WITSML real-time drilling data e relatórios diários de perfuração | D1 | volume `equinor_asa_volve_data_village` no Databricks; o que o D1 usa foi exportado uma vez para [`D1/dados/`](D1/dados/) |
| USROP, conjunto de referência de ROP (Tunkiel et al., 2021) | D1 | clonado de github.com/AndrzejTunkiel/USROP pelo notebook `D1/notebooks/10_usrop_reproducao.ipynb`, fora do Git |

Fonte: Volve Data Village, https://equinor.com/energy/volve-data-sharing (descrição na SEG Wiki: https://wiki.seg.org/wiki/The_North_Sea_Volve_Data_Village). Os dados pertencem a Equinor (operadora), ExxonMobil e Bayerngas (parceiras) e à Norwegian Petroleum Directorate (hoje Norwegian Offshore Directorate, Sodir) e são publicados pela Equinor ASA. Desde setembro de 2020 valem os termos da Equinor Open Data Licence, que substituiu a CC BY-NC-SA 4.0 original e se aplica retroativamente a todos os arquivos: uso livre para fins acadêmicos e de pesquisa, revenda proibida e atribuição obrigatória aos donos dos dados quando compartilhados. O texto que acompanha os arquivos está em [`dados/license.txt`](dados/license.txt). Os dados são fornecidos "como estão" e podem conter erros.

## Recorte comum e partições

No D1, treino e teste são separados por **slot de perfuração**. Os dois conjuntos de teste contêm trajetórias do slot F-15, que fica fora do treino. D2 e D3 usam divisão temporal nas análises preditivas. A tabela [`compartilhado/splits/pocos_bloco_d.csv`](compartilhado/splits/pocos_bloco_d.csv) lista o papel de cada poço em cada trabalho.

**Proposta em discussão:** F-14 e F-15 D como poços de teste comuns do bloco, porque aparecem nos dados de perfuração e nos de produção. Assim a figura do artigo mostra o mesmo poço em D1, D2 e D3.

Dentro dessa regra, cada trabalho segue a validação que o documento da disciplina define: D1 deixa o slot inteiro de fora nos logs WITSML (treino F-4, F-5, F-7, F-9, F-10, F-12; teste comum F-14 e F-15 com F-15 A e F-15 S; novo regime F-1, F-11 e F-15 D, da campanha 2013-14) e repete a comparação no conjunto de referência USROP; D2 usa três cortes temporais em cinco poços e previsão em dias de calendário; D3 compara CRM, persistência, Ridge e XGBoost em quatro janelas temporais disjuntas.

## Métricas e figuras comuns

- Regressão: RMSE e MAPE em todos os trabalhos (pedidos pelo documento da disciplina), mais MAE e R², por poço e no total. D1 decide pelo MAE; D2 acrescenta o erro na produção acumulada. A divisão aleatória também é reportada, para medir o otimismo que ela produz.
- Incerteza: D1 usa P05–P95 (90% nominal). D2 e D3 usam P10–P90 (80% nominal).
- Figuras: matplotlib, largura de 1 coluna (8,5 cm) ou 2 colunas (17,5 cm), fonte de 8 pt, PNG a 300 dpi, mesmas cores para modelo físico, ML e híbrido nos três trabalhos.

## Estrutura

```
README.md                 este arquivo
LICENSE                   licença MIT do código (os dados seguem a licença da Equinor)
CITATION.cff              como citar o repositório e os dados usados
requirements.txt          dependências dos três trabalhos
rodar_tudo.py             executa e confere tudo o que roda fora do Databricks
.gitignore
compartilhado/splits/     partição por poço comum ao bloco
dados/                    dados de produção do Volve (D2, D3), dados derivados do D1 (D1/dados) e licença
docs/                     auditoria e galeria de resultados de 04/11
docs/apresentacoes/       apresentação final do bloco e apresentações de D1, D2 e D3
docs/artigo/              artigo do bloco, texto conjunto de D1, D2 e D3 (Computers & Geosciences, cas-sc): LaTeX, PDF, Word, figuras, cover letter e highlights
D1/                       taxa de penetração (ROP), relatório individual e Colab
D2/                       previsão de produção
D3/                       conectividade injetor-produtor
```

Os três trabalhos seguem o mesmo padrão; D2 e D3 têm hoje um notebook principal cada (`01_...`), descrito no README da pasta.

```
Dx/
  README.md       pergunta, métodos, dados, conteúdo, como rodar, resultados, referências
  notebooks/      código numerado na ordem de execução (01_, 02_, ...)
  results/        figuras e tabelas geradas pelos notebooks
  docs/           opcional: registro de decisões
```

Nomes: pastas e arquivos de código, dados e resultados em minúsculas, sem espaços nem acentos, com número de ordem nos notebooks (`01_`, `02_`, ...). A exceção é `dados/Volve production data.xlsx`, que mantém o nome do arquivo publicado pela Equinor.

## Como rodar

[Colab D1](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D1/docs/relatorio/relatorio_D1_colab.ipynb) · [Colab D2](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D2/docs/relatorio/relatorio_D2_colab.ipynb) · [Colab D3](https://colab.research.google.com/github/flaphio/Volve_Data_Analysis/blob/main/D3/docs/relatorio/relatorio_D3_colab.ipynb)

Os notebooks fixam as revisões dos dados, scripts e resultados. D1 e D2 usam `b8531fb`. D3 usa `014646f`. A opção `RECALCULAR` executa os modelos em CPU.

```
pip install -r requirements.txt
python rodar_tudo.py
```

`rodar_tudo.py` executa o [D1](D1/rodar_d1.py) e as análises locais de D2 e D3. Use `python rodar_tudo.py --d2-d3` para reproduzir D2 e D3 a partir da planilha versionada e acrescente `--rapido` para conferir as saídas salvas. Requer Python 3.10 ou mais recente. Os notebooks originais também estão documentados no README de cada trabalho.

## Situação

A conferência dos itens pedidos para 04/11 está em [`docs/auditoria_04-11.md`](docs/auditoria_04-11.md).

- **D1 (23/11):** os seis itens obrigatórios e a pergunta respondidos; resumo, tabela de resultados e limitações em [`D1/README.md`](D1/README.md), números e decisões em [`D1/docs/diario_de_bordo.md`](D1/docs/diario_de_bordo.md).
- **D2:** oito modelos em cinco poços, três cortes e seis horizontes de calendário. A persistência liderou a um dia nos 15 recortes. Resultados e metodologia no [README do D2](D2/README.md).
- **D3:** CRM com histórico integral em quatro janelas, avaliação com horas de operação e caso sintético de conectividade conhecida. Os ganhos de previsão foram pontuais e a ordenação física dos injetores permanece inconclusiva. [Resultados e metodologia](D3/README.md).
- **Checkpoint de 02/12:** apresentações em [`docs/apresentacoes/`](docs/apresentacoes/): a final do bloco (`apresentacao_final_bloco_D.pptx`, que junta D1, D2 e D3 com abertura, síntese e créditos), e as apresentações individuais históricas do D1, do D2 e do D3. A do D1 abre com o slide do campo de Volve.
- **Relatórios individuais (8 a 12 páginas, PPGGF0123):** PDF, Word e fonte LaTeX de cada trabalho em [`D1/docs/relatorio/`](D1/docs/relatorio/) (11 páginas), [`D2/docs/relatorio/`](D2/docs/relatorio/) (9) e [`D3/docs/relatorio/`](D3/docs/relatorio/) (9).
- **Artigo do bloco D (texto conjunto, disciplina de Redação Científica):** LaTeX no modelo da Computers & Geosciences, PDF, Word e as figuras em [`docs/artigo/`](docs/artigo/), com cover letter e highlights em arquivos separados; `docs/artigo/scripts/` refaz as figuras de síntese. Para abrir no Overleaf, compacte a pasta e use New Project, Upload Project.

## Cronograma

| Data | Marco |
|---|---|
| 04/11 | dados abertos, repositório, código de referência reproduzido, pergunta em uma frase; recorte e partições do bloco |
| 18/11 | checkpoint 1: dados, exploratória e baseline (5 min por aluno) |
| 02/12 | checkpoint 2: primeira versão da figura principal do bloco |
| 14/12 | entrega: repositório que roda do início ao fim e relatório de 8 a 12 páginas em inglês |
| 16/12 | apresentação do bloco D |

## Créditos e agradecimentos

**Dados do campo de Volve.** Este trabalho só existe porque a Equinor ASA e os antigos parceiros da licença de Volve, ExxonMobil E&P Norway AS e Bayerngas Norge AS, decidiram em 2018 abrir todos os dados de subsuperfície e de operação do campo, com a Norwegian Petroleum Directorate (hoje Sodir) entre os donos dos dados. Ao compartilhar qualquer arquivo de [`dados/`](dados/), mantenha a atribuição abaixo, como exige a Equinor Open Data Licence:

> Volve field data: Equinor ASA and the former Volve licence partners ExxonMobil E&P Norway AS and Bayerngas Norge AS, and the Norwegian Petroleum Directorate (now the Norwegian Offshore Directorate). Published by Equinor ASA under the Equinor Open Data Licence, https://equinor.com/energy/volve-data-sharing. Provided "as is" and may contain errors and omissions.

Os arquivos de `D1/dados/` e as tabelas de `results/` são derivados desses dados e seguem a mesma licença, sem fim comercial. O acesso no Databricks foi feito pelo catálogo `equinor_asa_volve_data_village`, que reproduz o Volve Data Village.

**USROP.** Conjunto de referência de ROP de Andrzej T. Tunkiel, Dan Sui e Tomasz Wiktorski (Universidade de Stavanger), publicado em https://hdl.handle.net/11250/2731307 e https://github.com/AndrzejTunkiel/USROP sob CC BY-NC-SA 4.0. Não é redistribuído aqui: o notebook 10 do D1 o clona em uma pasta fora do Git. O diâmetro de broca que o D1 aproveita dele aparece em `D1/dados/` como dado derivado, com a mesma atribuição.

**Trabalhos de referência reproduzidos.** D1 reproduz o cenário de validação de Tunkiel et al. (2021); D2 partiu do exemplo de Ng, Jahanbani Ghahfarokhi e Nait Amar (2022, NTNU), indicado na aula; D3 implementa o CRM de Yousef et al. (2006). As referências completas estão no README de cada trabalho.

**Software.** pandas, NumPy, SciPy, scikit-learn, XGBoost, PyTorch, SHAP, tslearn e matplotlib, cada um sob a própria licença. O processamento dos dados brutos foi feito no Databricks.

**Disciplina.** PPGGF0123, Tópicos Especiais em IA, Programa de Pós-Graduação em Geofísica (CPGf) da UFPA, prof. José Jadsom Sampaio de Figueiredo, que propôs o tema e o roteiro do trabalho.

**Uso de IA.** Cada aluno declara no próprio relatório as ferramentas de IA usadas e em que etapa.

## Como citar

Cite a [versão arquivada v1.0.3 no Zenodo](https://doi.org/10.5281/zenodo.25402492) com o DOI `10.5281/zenodo.25402492`.

Use o arquivo [`CITATION.cff`](CITATION.cff) (o GitHub mostra o botão "Cite this repository"). Ao citar resultados, cite também os dados: Equinor (2018), *Volve field data set*, Equinor Open Data Licence, https://equinor.com/energy/volve-data-sharing; e, para o D1, Tunkiel, Sui e Wiktorski (2021), *Reference dataset for rate of penetration benchmarking*, J. Pet. Sci. Eng. 196, 108069, https://doi.org/10.1016/j.petrol.2020.108069.

## Licença

O código deste repositório é distribuído sob a licença MIT ([`LICENSE`](LICENSE)). Os dados do Volve e os arquivos derivados deles (em `dados/` e nas pastas `results/`) seguem a Equinor Open Data Licence descrita na seção Dados, e não a licença MIT. O USROP segue a CC BY-NC-SA 4.0 dos autores.
