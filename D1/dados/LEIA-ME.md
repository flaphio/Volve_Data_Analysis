# D1/dados: dados derivados do Volve usados pelo D1

Arquivos exportados do Volve Data Village (Equinor, 2018) pelo notebook `D1/notebooks/05a_exportar_para_local.ipynb` e gerados pelos notebooks 05b a 15 do D1.

Fonte: Volve Data Village, https://equinor.com/energy/volve-data-sharing (descrição na SEG Wiki: https://wiki.seg.org/wiki/The_North_Sea_Volve_Data_Village).

Donos dos dados: Equinor (operadora), ExxonMobil e Bayerngas (parceiras) e Norwegian Petroleum Directorate (hoje Sodir). Publicados pela Equinor ASA sob a Equinor Open Data Licence (que desde setembro de 2020 substitui a CC BY-NC-SA 4.0): uso acadêmico e de pesquisa permitido, revenda proibida, atribuição obrigatória quando compartilhados. Termos completos na página da Equinor acima; texto original em [`../../dados/license.txt`](../../dados/license.txt). Os dados são fornecidos "como estão" e podem conter erros.

| Arquivo | Origem |
|---|---|
| `rop_md_05m.csv` | grade de 0,5 m dos logs WITSML em tempo real (notebook 03) |
| `corridas_broca.csv` | corridas de BHA com broca (notebook 04) |
| `bitsize_bruto.csv` | canal BITSIZE dos logs WITSML |
| `ddr_pocos_F/` | relatórios diários de perfuração (HTML) dos poços F |
| `ddr_*.csv` | diâmetro do poço, pressão de poros e densidade da lama extraídos dos relatórios (notebook 05b) |
| `trajetoria.csv`, `topos.csv`, `litologia_lis_volve.csv` | exportações para testar TVD, formação e litologia categórica (05d–05g) |
| `base_d1.csv.gz`, `regimes_d1.csv.gz`, `pred_*.csv.gz` | base de modelagem e predições dos notebooks 06 a 15 |
