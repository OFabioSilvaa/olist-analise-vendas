# Dicionário de dados

## Regras de negócio

| Regra | Onde | Por quê |
|---|---|---|
| Período de jan/2017 a ago/2018 | silver | Os meses de 2016 e de set–out/2018 têm poucos pedidos e distorcem médias |
| Pedidos `canceled` e `unavailable` fora | silver | Não geraram receita |
| Receita = produtos + frete | silver | É o valor que o cliente pagou pelo pedido |
| Avaliação mais recente por pedido | silver | Alguns pedidos têm mais de uma avaliação |
| Tipo de pagamento = o de maior valor | silver | Um pedido pode ser pago com mais de um meio |
| Cliente = `customer_unique_id` | silver | `customer_id` muda a cada pedido; o `unique_id` identifica a pessoa |
| Dia útil = segunda a sexta | gold | No SQL não há tabela de feriados; no Excel, os feriados são descontados |

## silver.pedidos (uma linha por pedido)

| Coluna | Tipo | Descrição |
|---|---|---|
| pedido_id | texto | Identificador do pedido |
| cliente_id | texto | Identificador único do cliente |
| uf | texto | Estado do cliente |
| status | texto | Status do pedido (`delivered`, `shipped`...) |
| data_compra | data | Dia da compra |
| data_entrega | data | Dia em que o cliente recebeu |
| data_prevista | data | Dia de entrega prometido na compra |
| qtd_itens | inteiro | Itens no pedido |
| valor_produtos | decimal | Soma dos preços dos itens (R$) |
| valor_frete | decimal | Soma do frete (R$) |
| valor_total | decimal | Produtos + frete (R$) |
| tipo_pagamento | texto | Meio de pagamento principal |
| parcelas | inteiro | Parcelas do pagamento principal |
| nota | inteiro | Nota da avaliação, de 1 a 5 |
| dias_entrega | inteiro | Dias entre compra e entrega |
| dias_atraso | inteiro | Entrega menos data prevista. Positivo = atrasou |

## silver.itens (uma linha por item vendido)

| Coluna | Descrição |
|---|---|
| pedido_id, item_seq | Pedido e posição do item nele |
| produto_id, vendedor_id | Produto e vendedor |
| preco, frete | Valores do item (R$) |
| categoria | Categoria do produto em português |

## Tabelas gold

| Tabela | Grão | Principais colunas |
|---|---|---|
| vendas_mensais | mês | pedidos, clientes, receita, ticket_medio, crescimento_pct |
| vendas_diarias | dia | pedidos, receita, dia_semana, dia_util |
| projecao | dia | realizado, proj_dias_corridos, proj_dias_uteis, real_fechado, erros |
| categorias | categoria | receita, pct_receita, pct_acumulado (Pareto) |
| entrega_nota | faixa de atraso | pedidos, nota_media, pct_notas_ruins |
| estados | UF | receita, ticket, frete_pct_produto, dias_entrega_medio, pct_atrasados, nota_media |
| pagamentos | meio de pagamento | pedidos, ticket_medio, parcelas_media |
