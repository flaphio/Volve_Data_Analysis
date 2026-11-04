# Auditoria da entrega de 04/11

Conferência dos itens que a aula pede até 04/11 ("O que fazer até 04/11") e das exigências do documento da disciplina (Trabalho Computacional PPGGF0123 2026.2), feita em 04/11/2026.

Legenda: **ok** cumprido com evidência; **parcial** feito em parte; **pendente** não feito.

## Itens individuais

| Item da aula | D1 Francisco | D2 Gleidson | D3 José Pedro |
|---|---|---|---|
| 1. Baixar os dados e abrir pelo menos um arquivo em Python | **ok**: XMLs WITSML lidos no Databricks (`D1/notebooks/01a_abrir_um_arquivo.ipynb`, figura em `D1/results/figuras/`) | **ok**: planilha de produção lida no Databricks (`D2/notebooks/02_arps_exponencial_F-1C.ipynb`) | **ok**: planilha de produção lida em Python (`D3/notebooks/01_inspecao_dados_producao.py`) |
| 2. Criar o repositório no GitHub e compartilhar o link | **ok**: `flaphio/volve-rop-d1` | **ok**: `gleidsonbritosouza-droid/volve-ml-bloco-d` | **parcial**: `josepedro5443-collab/D3---...`; o trabalho está num ramo do Codespace que não foi juntado ao `main` |
| 3. Reproduzir um exemplo do código de referência | **ok**: cenário All for One do USROP (Tunkiel et al., 2021) | **ok**, a revisar pelo Gleidson: Ng et al. (2022) reproduzido em `D2/notebooks/03_reproducao_ng2022.ipynb` | **ok**, a revisar pelo José Pedro: CRM de Yousef et al. (2006) em `D3/notebooks/02_crm_yousef2006.ipynb` |
| 4. Escrever a pergunta de pesquisa em uma frase | **ok**: versão própria, mais precisa que a da aula | **ok**: a da aula | **ok**: a da aula |

## Itens do bloco

| Item da aula | Situação | Evidência |
|---|---|---|
| Pedir acesso ao Volve | **ok** | os três leem o volume `equinor_asa_volve_data_village` no Databricks |
| Fechar o recorte comum dos dados | **parcial**: proposta, falta acordo dos três | `README.md`, seção "Recorte comum e partições" |
| Gerar e versionar as partições (lista de poços) | **parcial**: arquivo criado como proposta | `compartilhado/splits/pocos_bloco_d.csv` |
| Combinar as métricas e o formato das figuras | **parcial**: proposta, falta acordo | `README.md`, seção "Métricas e figuras comuns" |
| Repositório do bloco publicado e link compartilhado | **pendente** | pasta organizada, falta subir ao GitHub |

## Execução completa

`python rodar_tudo.py`, na raiz, executa tudo o que roda fora do Databricks (D1/10, D2/02, D2/03, D3/01 e D3/02) e confere 14 itens: os números citados nos READMEs e na apresentação, a restrição dos ganhos do CRM e a existência das figuras. Na última execução, os 5 programas rodaram sem erro e os 14 itens passaram. Os notebooks 00 a 05 do D1 e o 01 do D2 leem os logs WITSML no Databricks e não entram nessa execução.

## Verificação independente dos números

Os resultados abaixo foram recalculados nesta auditoria fora do Databricks, a partir dos mesmos dados e do mesmo código.

| Trabalho | O que foi conferido | Valor no trabalho | Valor recalculado | Situação |
|---|---|---|---|---|
| D1 | MAE do Gradient Boosting, USROP All for One | 10,89 m/h | 10,88 m/h | confere (diferença de versão do scikit-learn, 1.9.1 aqui) |
| D1 | MAE de Bingham calibrado no treino | 14,61 m/h | 14,61 m/h | confere, e igual ao artigo |
| D1 | MAE de Bingham calibrado no poço de teste | 9,36 m/h | 9,36 m/h | confere |
| D2 | parâmetros de Arps exponencial do F-1 C | qᵢ = 697,4; D = 0,00203 | qᵢ = 697,4; D = 0,00203 | confere |
| D2 | estatística do F-1 C | 746 dias, mediana 200,7, máximo 1549,8 m³/d | idem | confere |
| D3 | tabelas da inspeção (5 CSVs) | arquivos do ramo do Codespace | script rodado de novo sobre a mesma planilha | idênticos byte a byte |
| D3 | pressão de fundo ausente | 6654 de 15.634 dias | 42,6% | confere |

Os notebooks 01 a 05 do D1 rodam só no Databricks, porque leem o volume da Equinor. Os resultados deles foram conferidos pelas saídas das execuções de 04/11, registradas em `D1/docs/diario_de_bordo.md`.

## Conferência contra o documento da disciplina

| Exigência | D1 | D2 | D3 |
|---|---|---|---|
| Validação definida | divisão por poço do USROP, como pede o documento | últimos 20% e walk-forward | no tempo |
| Métricas do documento | MAE, RMSE, MAPE (mais WMAPE) | RMSE, MAPE, erro acumulado | a definir |
| Referências do documento na pasta | 4 de 5: falta o PDF de Tunkiel, Wiktorski e Sui (2020), arXiv:2001.10156 | Arps (1945), Bai et al. (2018) e Ng et al. (2022) presentes; falta Hochreiter e Schmidhuber (1997) | Yousef et al. (2006), SHAP e XGBoost presentes |
| `requirements.txt` | na raiz, cobre os três | idem | idem |

## Reproduções de referência de D2 e D3

Os dois notebooks foram escritos e executados nesta revisão, a pedido do bloco, e salvos com as saídas. Os responsáveis precisam revisá-los e assumi-los.

- **D2, Ng et al. (2022):** mesmo poço (F-14), janela, entradas, normalização, divisão e hiperparâmetros do SVR do artigo. Treino, validação e teste reproduzem as Tabelas 6 e 7; o caso cego não (R² de −3,6 contra 0,95). O resultado do artigo depende do gás medido no mesmo dia do óleo, que é vazamento pela regra da aula.
- **D3, Yousef et al. (2006):** CRM com λ ≥ 0 e soma por injetor ≤ 1, ajustado nos 80% iniciais da série mensal. Os ganhos são estáveis entre o passo mensal e o semanal; a previsão no período de teste é fraca, o que motiva incluir a pressão de fundo.

## Correções feitas nesta auditoria

1. Os três trabalhos passaram ao mesmo padrão: `README.md`, `notebooks/` numerados em `.ipynb` e `results/figuras` e `results/tabelas`. Os notebooks do D1, antes em formato fonte do Databricks (`.py`), viraram `.ipynb` com as mesmas células; o 10 passou a rodar também fora do Databricks. Os READMEs seguem o mesmo roteiro (pergunta, métodos, dados, conteúdo, como rodar, resultados, origem, referências).
2. D1: o README estava em inglês e descrevia um repositório individual; foi reescrito no padrão do bloco. A validação foi alinhada ao documento (divisão do USROP), e entraram a vazão no XAI, a regressão quantílica e a referência que faltava (Tunkiel, Wiktorski e Sui, 2020).
3. D2: notebooks renomeados (`01_`, `02_`) e figuras extraídas das saídas para `results/figuras/`. Na apresentação, "pelo menos 25% dos dias com produção zero" virou o valor medido, 42%.
4. D3: script renomeado para `notebooks/01_inspecao_dados_producao.py`, sem mudar o código, e saídas movidas para `results/`.
5. PDFs de artigos, aula e apresentações originais foram para `material/`, fora do Git (direitos autorais). Cópias repetidas foram para `_duplicados/`, também fora do Git.
6. A apresentação do bloco (`docs/apresentacao_bloco_D_04-11.pptx`) entrou no repositório.

## Pendências

| Quem | O quê |
|---|---|
| Bloco | concordar com a proposta de recorte, partições e métricas, ou ajustar |
| Bloco | publicar este repositório no GitHub e enviar o link ao professor |
| D2 | revisar e assumir o notebook 03 (reprodução de Ng et al., 2022), feito nesta revisão |
| D3 | juntar o ramo do Codespace ao `main`; revisar e assumir o notebook 02 (CRM), feito nesta revisão |
| Apresentação | slides 1. Introdução (só o mapa) e 2. Metodologia são do grupo e não foram revisados aqui |
