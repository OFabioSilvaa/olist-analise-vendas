# Análise de vendas Olist: do pedido ao insight

**[Abrir o dashboard](https://ofabiosilvaa.github.io/olist-analise-vendas/dashboard/)** · **[Baixar o Excel](excel/olist_analise.xlsx)**

Projeto de análise de dados com a base pública de e-commerce da Olist: 98 mil pedidos de janeiro de 2017 a agosto de 2018. Os dados passam por um pipeline em SQL com três camadas (bronze, silver e gold) e terminam em uma planilha Excel com fórmulas e em um dashboard em HTML.

![Dashboard](docs/dashboard.png)

## Perguntas de negócio

| # | Pergunta | Onde está a resposta |
|---|---|---|
| 1 | Como as vendas evoluíram mês a mês? | `gold.vendas_mensais` |
| 2 | Dá para prever o fechamento do mês no meio dele? | `gold.projecao` e aba **Projecao** do Excel |
| 3 | Atraso na entrega derruba a nota do cliente? | `gold.entrega_nota` |
| 4 | Quais categorias concentram a receita? | `gold.categorias` |
| 5 | Onde estão os clientes e quanto o frete pesa em cada estado? | `gold.estados` |
| 6 | Como os clientes pagam? | `gold.pagamentos` |

## Principais resultados

- **A receita cresceu 140%** de jan–ago/2017 para jan–ago/2018 (R$ 3,57 mi para R$ 8,59 mi), mas ficou estável perto de R$ 1 milhão por mês ao longo de 2018. O pico foi novembro de 2017, mês da Black Friday.
- **Atraso derruba a nota.** Pedidos entregues no prazo ou antes têm nota média de 4,3. Com mais de 7 dias de atraso, a média cai para 1,7 e 79% das notas são 1 ou 2.
- **17 de 74 categorias fazem 80% da receita.** Beleza e saúde, relógios e cama, mesa e banho lideram.
- **Frete e prazo pesam no Norte e no Nordeste.** O frete equivale a 22% do valor do produto (14% em SP) e a entrega leva 20 dias, contra 9 em SP.
- **97% dos clientes compraram uma única vez**, o que indica espaço para ações de recompra.
- **A projeção de fechamento funciona a partir da metade do mês.** Feita no dia 15, ela erra em média 5% a 6% em meses sem evento. Em novembro de 2017 nenhum método acerta, porque a Black Friday cai no fim do mês.

## Projeção de fechamento do mês

É a conta usada para acompanhar meta: o que já foi realizado, dividido pelos dias que passaram, multiplicado pelos dias do mês.

```
projeção por dias corridos = realizado ÷ dias decorridos × dias do mês
projeção por dias úteis    = realizado ÷ dias úteis decorridos × dias úteis do mês
                           = realizado + (média por dia útil × dias úteis restantes)
```

As duas formas da última linha dão o mesmo número, porque média × decorridos + média × restantes = média × dias do mês. A aba **Projecao** do Excel faz a conta para qualquer mês e dia de corte, com feriados nacionais e bancários descontados pela função `DIATRABALHOTOTAL` (`NETWORKDAYS`). No dashboard, o simulador mostra como a projeção converge para o real ao longo do mês.

## Arquitetura

```
data/raw/*.csv  ──►  bronze  ──►  silver  ──►  gold  ──►  Excel (excel/)
  (Kaggle)          (bruto)     (limpo)     (pronto)  └─►  Dashboard (dashboard/)
```

| Camada | Arquivo | O que faz |
|---|---|---|
| Bronze | [`sql/01_bronze.sql`](sql/01_bronze.sql) | Carrega os 9 CSVs sem tratamento |
| Silver | [`sql/02_silver.sql`](sql/02_silver.sql) | Uma linha por pedido, com valores, pagamento, nota e atraso. Remove cancelados e indisponíveis. Usa `QUALIFY` e `ROW_NUMBER` para ficar com a avaliação mais recente |
| Gold | [`sql/03_gold.sql`](sql/03_gold.sql) | Sete tabelas, uma por pergunta. Usa funções de janela para crescimento (`LAG`), Pareto (soma acumulada) e projeção |
| Qualidade | [`etl/run_pipeline.py`](etl/run_pipeline.py) | Testes que param o pipeline se houver pedido duplicado, valor vazio, nota inválida ou totais que não batem |

Regras de negócio e o significado de cada coluna estão no [dicionário de dados](docs/dicionario_de_dados.md).

## Ferramentas

SQL (DuckDB) · Python (pandas, openpyxl) · Excel · HTML e Chart.js · GitHub Pages

## Como rodar

```bash
pip install duckdb pandas openpyxl
# baixe a base em https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
# e descompacte os CSVs em data/raw/
python etl/run_pipeline.py     # SQL bronze -> silver -> gold, testes e exportação
python etl/build_excel.py      # gera excel/olist_analise.xlsx
# abra dashboard/index.html no navegador
```

## Fonte dos dados

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), Kaggle, licença CC BY-NC-SA 4.0. Os dados vão até 29/08/2018, então agosto de 2018 está incompleto.

---

Feito por **Fábio Silva** · [LinkedIn](https://www.linkedin.com/in/f%C3%A1bio-andre-silva/) · [Portfólio](https://fabio-silva-portfolio.vercel.app)
