# Previsão de Vendas por armazém com o Chronos-2

[English summary](#english-summary)

Previsão a 6 meses, de **10/2026 a 03/2027**, sobre dados **fictícios** de **Supply Chain** (cadeia de abastecimento): vendas de 368 produtos em 2 armazéns.

O projeto responde a duas perguntas, para cada armazém:
- quanto se vai faturar em cada mês;
- quantas unidades de cada produto se vão vender.

**Autor:** Ronaldo ([RCCMenezes](https://github.com/RCCMenezes))

É um exemplo de apoio a decisões de reposição de stock, compras e distribuição de produtos entre armazéns.

![Painel de faturação](imagens/painel_faturacao.png)

## Resultados

Faturação prevista, em euros, sem IVA (Imposto sobre o Valor Acrescentado), portes e notas de crédito. **P50** é o valor central. Espera-se que o valor real fique entre **P10** e **P90** em 80 % dos casos.

**Armazém A1**

| Mês | P10 | P50 | P90 |
|---|---|---|---|
| 10/2026 | 1.800.479,87 | 2.043.734,50 | 2.256.549,00 |
| 11/2026 | 1.709.613,75 | 1.983.517,25 | 2.196.697,00 |
| 12/2026 | 1.323.462,12 | 1.619.051,00 | 1.926.901,25 |
| 01/2027 | 1.740.328,50 | 2.045.570,37 | 2.296.609,75 |
| 02/2027 | 1.643.176,00 | 1.989.174,50 | 2.259.308,00 |
| 03/2027 | 1.855.030,00 | 2.145.070,50 | 2.398.830,25 |

**Armazém A2**

| Mês | P10 | P50 | P90 |
|---|---|---|---|
| 10/2026 | 1.343.537,50 | 1.561.494,25 | 1.716.834,00 |
| 11/2026 | 1.091.952,87 | 1.385.102,00 | 1.595.676,12 |
| 12/2026 | 1.040.636,56 | 1.336.659,75 | 1.585.448,00 |
| 01/2027 | 1.418.702,00 | 1.633.096,75 | 1.773.811,00 |
| 02/2027 | 1.069.980,12 | 1.408.777,62 | 1.655.240,50 |
| 03/2027 | 1.414.375,75 | 1.643.063,75 | 1.796.418,75 |

- A soma dos 6 meses (P50) é de 11.826.118,12 € no A1 e de 8.968.194,12 € no A2. Fica 19,16 % e 21,28 % acima dos mesmos 6 meses do ano anterior.
- O modelo prevê uma quebra em dezembro, como em todos os anos do histórico, e recuperação em janeiro.
- As previsões por produto estão em `resultados/previsoes.csv` e no separador «Carteira» do painel.

![Previsão por produto](imagens/painel_carteira.png)

## O modelo

O [Chronos-2](https://huggingface.co/amazon/chronos-2) é um modelo da Amazon para previsão de séries temporais, com cerca de 120 milhões de parâmetros. Funciona de forma parecida com um modelo de linguagem: foi treinado previamente com muitas séries de várias áreas e aprendeu padrões gerais, como tendência e sazonalidade.

### Porquê usar o Chronos-2

Numa cadeia de abastecimento há muitas séries curtas e diferentes entre si: produtos com venda regular, produtos com meses a zero e produtos lançados há pouco. Criar e afinar um modelo para cada uma dá muito trabalho. O Chronos-2 foi escolhido por estas razões:

- **Não precisa de treino.** Recebe o histórico de cada série e devolve logo a previsão. Aqui não foi treinado nem ajustado com estes dados.
- **Um só modelo para tudo.** As 1.107 séries, de faturação e de quantidade, usam o mesmo modelo, sem configuração por produto.
- **Funciona com pouco histórico.** Estes dados têm no máximo 45 meses, e há produtos com apenas 16.
- **Dá intervalos, não só um número.** Os quantis P10, P50 e P90 mostram a incerteza, útil para definir o stock de segurança. Nos testes, o valor real ficou dentro do intervalo em 80 % a 88 % dos casos, perto dos 80 % esperados.
- **Corre no próprio computador.** As séries foram previstas em cerca de 20 segundos, sem placa gráfica e sem enviar dados para fora.
- **É aberto.** A licença Apache 2.0 permite usar e partilhar o modelo.
- **Pode crescer com o projeto.** O Chronos-2 aceita também informação adicional, como preços ou promoções. Este projeto ainda não a usa.

Estas razões são de simplicidade e de medida da incerteza. Não significam que seja sempre o método mais exato: os testes abaixo só o comparam com duas regras simples.

### Do ficheiro de vendas à previsão

1. Juntam-se as linhas às faturas e retiram-se as 2.594 notas de crédito.
2. Somam-se a faturação e as quantidades por mês e por armazém.
3. Constroem-se 1.107 séries mensais: 3 de faturação e 1.104 de quantidade (368 produtos × A1, A2 e os dois em conjunto).
4. O Chronos-2 prevê os 6 meses seguintes de cada série.

## O modelo acerta?

Fizeram-se 4 testes no passado. Em cada um, o modelo só viu as vendas até 09/2024, 03/2025, 09/2025 ou 03/2026 e previu os 6 meses seguintes, já conhecidos. O erro é a soma dos desvios a dividir pelas vendas reais. Comparou-se com duas regras simples: a média dos últimos 3 meses e o mesmo mês do ano anterior.

| Previsão | Armazém | Erro Chronos (%) | Erro média 3 meses (%) | Erro mesmo mês do ano anterior (%) | Desvio do total (%) | Real entre P10 e P90 (%) |
|---|---|---|---|---|---|---|
| Faturação | A1 | 13,30 | 20,30 | 22,61 | -7,51 | 83,33 |
| Faturação | A2 | 12,55 | 15,22 | 18,87 | -3,31 | 87,50 |
| Faturação | Ambos | 10,41 | 17,59 | 20,94 | -3,49 | 87,50 |
| Quantidade por produto | A1 | 38,95 | 40,28 | 43,52 | -12,94 | 80,25 |
| Quantidade por produto | A2 | 39,85 | 42,95 | 47,34 | -12,40 | 81,65 |
| Quantidade por produto | Ambos | 17,96 | 20,29 | 18,93 | -6,09 | 82,00 |

- **Faturação:** no conjunto dos 4 testes, o Chronos-2 erra menos do que as duas regras simples nos dois armazéns. Em testes isolados a média dos 3 meses chegou a ser ligeiramente melhor.
- **Quantidade por produto e armazém:** o erro é alto e a vantagem é pequena. Aqui deve usar-se o intervalo P10–P90, não só o P50.
- **O total tende a ficar abaixo do real**, como mostra a coluna «Desvio do total».

Só entram séries com pelo menos 12 meses de histórico; os meses sem mês homólogo ficam de fora. O detalhe de cada teste está em `resultados/avaliacao.csv`.

## Os dados

Os dados são fictícios. Simulam vendas de 02/01/2023 a 30/09/2026, em dois ficheiros ligados por `fatura_id`:

| Ficheiro | Linhas | Conteúdo |
|---|---|---|
| `dados/vendas_faturas.parquet` | 132.500 | Um registo por documento: tipo, data, cliente, vendedor, canal, valores, vencimento e pagamento |
| `dados/vendas_linhas.parquet` | 578.141 | Um registo por linha: produto, armazém, quantidade, preço, desconto, valor e custo |

Clientes, vendedores, produtos e armazéns aparecem só como códigos.

## Como usar

É preciso ter o Python 3.11.

**Windows:** `INICIAR_APP.bat` abre o painel; `PREVER.bat` refaz as previsões. Na primeira vez instalam as bibliotecas.

**Outros sistemas:**

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # painel
python app.py                              # http://127.0.0.1:8067

pip install -r requirements-previsao.txt   # modelo, só para refazer as previsões
python gerar_previsoes.py
python avaliar.py
```

O modelo ocupa 477.930.472 bytes. O GitHub não aceita ficheiros com mais de 100 MB, por isso está dividido em 10 partes em `modelos/chronos-2/partes/`. O programa junta-as na primeira previsão.

Para usar outras vendas, substituir os dois ficheiros de `dados/`, com os mesmos nomes e colunas, e refazer as previsões.

## Conteúdo

| Ficheiro | O que é |
|---|---|
| `dados.py` | Lê as vendas e constrói as séries mensais |
| `previsor.py` | Chama o modelo Chronos-2 |
| `gerar_previsoes.py` | Faz a previsão a 6 meses |
| `avaliar.py` | Mede o erro no passado |
| `formatos.py` | Formato único de números, valores e datas |
| `app.py`, `assets/` | Painel em Dash (biblioteca Python para painéis) |
| `modelos/chronos-2/` | Modelo Chronos-2, da Amazon, e respetiva licença |
| `LICENSE` | Licença MIT do código |
| `resultados/` | Previsões, em CSV (Excel) e Parquet, e avaliação, em CSV |

## Opções e limitações

- A faturação é o valor líquido das linhas. Os portes ficam de fora porque só existem por fatura, não por armazém.
- Cada produto começa no mês da primeira venda. Os meses seguintes sem vendas contam como zero.
- A previsão para os dois armazéns em conjunto é própria e pode não ser igual à soma de A1 e A2.
- Previsões negativas passam a zero. Os números são cortados a 2 casas, sem arredondar.
- O modelo só conhece o histórico: não sabe de promoções, preços ou ruturas de stock.

## Licenças

- **Código deste projeto:** licença MIT (ver `LICENSE`), de Ronaldo.
- **Modelo Chronos-2:** é da **Amazon**, não do autor deste projeto, e tem licença própria, a Apache 2.0 (ver `modelos/chronos-2/LICENSE` e `NOTICE`). A licença MIT não o abrange. Os pesos incluídos são os originais, apenas divididos em partes.

> Ansari et al. (2025). *Chronos-2: From Univariate to Universal Forecasting*. [arXiv:2510.15821](https://arxiv.org/abs/2510.15821)

## English summary

**Six-month sales forecast by warehouse, using Amazon's Chronos-2 model.**

This project forecasts monthly revenue and units sold for 368 products in 2 warehouses (A1 and A2), from 10/2026 to 03/2027. It is an example of how forecasting can support stock replenishment, purchasing and the distribution of products between warehouses. **The data is fictitious Supply Chain data**, covering 02/01/2023 to 30/09/2026.

Numbers use the Portuguese format (1.234,56) and dates are dd/mm/yyyy.

### Why Chronos-2

- **No training needed.** It reads the history of each series and returns the forecast. It was not trained or fine-tuned on this data.
- **One model for everything.** The same model handles all 1.107 series, with no per-product setup.
- **Works with short histories.** There are at most 45 months of data, and some products have only 16.
- **Gives ranges, not just one number.** P50 is the central value. The actual value is expected to fall between P10 and P90 in 80 % of cases, which helps to set safety stock.
- **Runs locally.** All series were forecast in about 20 seconds without a graphics card.
- **Open licence** (Apache 2.0).

These reasons are about simplicity and measuring uncertainty. They do not mean it is always the most accurate method.

### Results

Total forecast revenue for the six months (P50), excluding VAT, shipping and credit notes:

| Warehouse | Revenue | Change from the same months a year earlier |
|---|---|---|
| A1 | 11.826.118,12 € | +19,16 % |
| A2 | 8.968.194,12 € | +21,28 % |

### How accurate is it?

The model was tested on 4 past periods of 6 months, seeing only the sales before each one. The error is the sum of absolute deviations divided by actual sales.

| Forecast | Warehouse | Chronos-2 error | 3-month average error | Same month last year error |
|---|---|---|---|---|
| Revenue | A1 | 13,30 % | 20,30 % | 22,61 % |
| Revenue | A2 | 12,55 % | 15,22 % | 18,87 % |
| Units per product | A1 | 38,95 % | 40,28 % | 43,52 % |
| Units per product | A2 | 39,85 % | 42,95 % | 47,34 % |

### Limitations

- The error per product and warehouse is high, and the gain over the simple rules is small. Use the P10–P90 range, not just P50.
- Forecast totals tend to fall below actual sales.
- The model was only compared with two simple rules.
- It only knows past sales, not promotions, prices or stock-outs.

### How to run

Python 3.11 is required. On Windows, `INICIAR_APP.bat` opens the dashboard and `PREVER.bat` runs the forecast again. On other systems, use the commands in [Como usar](#como-usar). The dashboard is in Portuguese.

### Licences

The code is under the MIT licence. Chronos-2 belongs to **Amazon** and has its own licence, Apache 2.0.
