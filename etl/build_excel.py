"""
Gera excel/olist_analise.xlsx a partir das tabelas gold (data/gold/*.csv).
Tudo o que é cálculo fica em fórmula, para a planilha recalcular sozinha.

Uso: python etl/build_excel.py
"""
from pathlib import Path
from datetime import date
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment

RAIZ = Path(__file__).resolve().parents[1]
GOLD = RAIZ / "data" / "gold"
SAIDA = RAIZ / "excel" / "olist_analise.xlsx"

FONTE = "Arial"
AZUL_INPUT = Font(name=FONTE, color="0000FF", bold=True)
NORMAL = Font(name=FONTE, size=10)
NEGRITO = Font(name=FONTE, size=10, bold=True)
TITULO = Font(name=FONTE, size=14, bold=True)
CAB = Font(name=FONTE, size=10, bold=True, color="FFFFFF")
FUNDO_CAB = PatternFill("solid", fgColor="1F3A5F")
AMARELO = PatternFill("solid", fgColor="FFF2CC")
FINA = Side(style="thin", color="D0D0D0")
BORDA = Border(bottom=FINA)

REAL = 'R$ #,##0;(R$ #,##0);-'
REAL2 = 'R$ #,##0.00;(R$ #,##0.00);-'
INT = '#,##0;(#,##0);-'
PCT = '0.0%;-0.0%;-'
DATA = 'dd/mm/yyyy'

# Feriados nacionais e bancários de 2017 e 2018 (calendário bancário brasileiro).
FERIADOS = [
    (date(2017, 1, 1), "Confraternização Universal"), (date(2017, 2, 27), "Carnaval"),
    (date(2017, 2, 28), "Carnaval"), (date(2017, 4, 14), "Sexta-feira Santa"),
    (date(2017, 4, 21), "Tiradentes"), (date(2017, 5, 1), "Dia do Trabalho"),
    (date(2017, 6, 15), "Corpus Christi"), (date(2017, 9, 7), "Independência"),
    (date(2017, 10, 12), "Nossa Senhora Aparecida"), (date(2017, 11, 2), "Finados"),
    (date(2017, 11, 15), "Proclamação da República"), (date(2017, 12, 25), "Natal"),
    (date(2018, 1, 1), "Confraternização Universal"), (date(2018, 2, 12), "Carnaval"),
    (date(2018, 2, 13), "Carnaval"), (date(2018, 3, 30), "Sexta-feira Santa"),
    (date(2018, 4, 21), "Tiradentes"), (date(2018, 5, 1), "Dia do Trabalho"),
    (date(2018, 5, 31), "Corpus Christi"), (date(2018, 9, 7), "Independência"),
    (date(2018, 10, 12), "Nossa Senhora Aparecida"), (date(2018, 11, 2), "Finados"),
    (date(2018, 11, 15), "Proclamação da República"), (date(2018, 12, 25), "Natal"),
]


def cabecalho(ws, linha, nomes, larguras=None):
    for i, nome in enumerate(nomes, start=1):
        c = ws.cell(row=linha, column=i, value=nome)
        c.font, c.fill = CAB, FUNDO_CAB
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if larguras:
        for i, w in enumerate(larguras, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    ws.freeze_panes = ws.cell(row=linha + 1, column=1)


def fonte_padrao(ws):
    for row in ws.iter_rows():
        for c in row:
            if c.font == Font() or c.font.name != FONTE:
                c.font = Font(name=FONTE, size=c.font.size or 10, bold=c.font.bold,
                              color=c.font.color)


def limpar_grafico(ch):
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.overlay = False
    if ch.title is not None:
        ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False


def main():
    vm = pd.read_csv(GOLD / "vendas_mensais.csv", dtype={"mes": str})
    vd = pd.read_csv(GOLD / "vendas_diarias.csv", parse_dates=["data"], dtype={"mes": str})
    cat = pd.read_csv(GOLD / "categorias.csv")
    uf = pd.read_csv(GOLD / "estados.csv")
    en = pd.read_csv(GOLD / "entrega_nota.csv")
    pg = pd.read_csv(GOLD / "pagamentos.csv")

    wb = Workbook()

    # ---------------- Leia-me ----------------
    ws = wb.active
    ws.title = "Leia-me"
    textos = [
        ("Análise de vendas Olist (jan/2017 a ago/2018)", TITULO),
        ("", NORMAL),
        ("O que tem em cada aba", NEGRITO),
        ("Resumo: os números principais do período, calculados a partir das outras abas.", NORMAL),
        ("Projecao: simulador de fechamento do mês. Escolha o mês e o dia de corte nas células amarelas.", NORMAL),
        ("Vendas_mensais: pedidos, receita, ticket médio e crescimento mês a mês.", NORMAL),
        ("Diario: vendas por dia, base da projeção.", NORMAL),
        ("Categorias: receita por categoria e curva de Pareto (80/20).", NORMAL),
        ("Estados: pedidos, frete, prazo de entrega e nota por UF.", NORMAL),
        ("Entrega_x_Nota: como o atraso na entrega derruba a nota do cliente.", NORMAL),
        ("Pagamentos: meios de pagamento e parcelas.", NORMAL),
        ("Feriados: feriados nacionais e bancários usados no cálculo de dias úteis.", NORMAL),
        ("", NORMAL),
        ("Convenções", NEGRITO),
        ("Texto azul em fundo amarelo = célula para você alterar. Texto preto = fórmula.", NORMAL),
        ("Receita = valor dos produtos + frete, sem pedidos cancelados ou indisponíveis.", NORMAL),
        ("", NORMAL),
        ("Fonte dos dados", NEGRITO),
        ("Brazilian E-Commerce Public Dataset by Olist (Kaggle), licença CC BY-NC-SA 4.0.", NORMAL),
        ("As tabelas foram geradas pelo pipeline SQL do projeto (camadas bronze, silver e gold).", NORMAL),
        ("Os dados vão até 29/08/2018, então agosto de 2018 está incompleto.", NORMAL),
    ]
    for i, (t, f) in enumerate(textos, start=1):
        ws.cell(row=i, column=1, value=t).font = f
    ws.column_dimensions["A"].width = 110

    # ---------------- Vendas_mensais ----------------
    ws = wb.create_sheet("Vendas_mensais")
    cabecalho(ws, 1, ["Mês", "Pedidos", "Clientes", "Receita (R$)", "Ticket médio (R$)", "Crescimento vs mês anterior"],
              [10, 12, 12, 16, 16, 16])
    for i, r in enumerate(vm.itertuples(), start=2):
        ws.cell(row=i, column=1, value=r.mes)
        ws.cell(row=i, column=2, value=int(r.pedidos)).number_format = INT
        ws.cell(row=i, column=3, value=int(r.clientes)).number_format = INT
        ws.cell(row=i, column=4, value=float(r.receita)).number_format = REAL
        ws.cell(row=i, column=5, value=f"=IFERROR(D{i}/B{i},0)").number_format = REAL2
        ws.cell(row=i, column=6, value=None if i == 2 else f"=IFERROR(D{i}/D{i-1}-1,0)").number_format = PCT
    ult_vm = len(vm) + 1
    ch = LineChart()
    ch.title = "Receita mensal (R$)"
    ch.add_data(Reference(ws, min_col=4, min_row=1, max_row=ult_vm), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=ult_vm))
    ch.height, ch.width = 8, 18
    ch.legend = None
    limpar_grafico(ch)
    ws.add_chart(ch, "H2")

    # ---------------- Diario ----------------
    ws = wb.create_sheet("Diario")
    cabecalho(ws, 1, ["Data", "Mês", "Dia da semana", "Pedidos", "Receita (R$)"], [12, 10, 14, 10, 14])
    nomes_dia = {1: "segunda", 2: "terça", 3: "quarta", 4: "quinta", 5: "sexta", 6: "sábado", 7: "domingo"}
    for i, r in enumerate(vd.itertuples(), start=2):
        ws.cell(row=i, column=1, value=r.data.date()).number_format = DATA
        ws.cell(row=i, column=2, value=f'=TEXT(A{i},"yyyy-mm")')
        ws.cell(row=i, column=3, value=nomes_dia[int(r.dia_semana)])
        ws.cell(row=i, column=4, value=int(r.pedidos)).number_format = INT
        ws.cell(row=i, column=5, value=float(r.receita)).number_format = REAL2
    ult_d = len(vd) + 1

    # ---------------- Feriados ----------------
    ws = wb.create_sheet("Feriados")
    cabecalho(ws, 1, ["Data", "Feriado"], [12, 30])
    for i, (d, nome) in enumerate(FERIADOS, start=2):
        ws.cell(row=i, column=1, value=d).number_format = DATA
        ws.cell(row=i, column=2, value=nome)
    ult_f = len(FERIADOS) + 1
    ws.cell(row=ult_f + 2, column=1, value="Fonte: calendário de feriados nacionais e bancários do Brasil. "
            "Carnaval incluído porque não há expediente bancário.").font = Font(name=FONTE, size=9, italic=True)
    FER = f"Feriados!$A$2:$A${ult_f}"

    # ---------------- Projecao ----------------
    ws = wb.create_sheet("Projecao", 1)
    ws["A1"] = "Simulador de fechamento do mês"
    ws["A1"].font = TITULO
    ws["A2"] = "Escolha o mês e o dia de corte nas células amarelas. O resto é fórmula."
    ws["A2"].font = Font(name=FONTE, size=10, italic=True)
    linhas = [
        (4, "Mês (aaaa-mm)", "2018-03", None),
        (5, "Dia de corte (quantos dias já passaram)", 15, '0'),
        (7, "Primeiro dia do mês", '=DATE(VALUE(LEFT(B4,4)),VALUE(RIGHT(B4,2)),1)', DATA),
        (8, "Data de corte", '=B7+B5-1', DATA),
        (9, "Último dia do mês", '=EOMONTH(B7,0)', DATA),
        (11, "Realizado até o corte (R$)",
         f'=SUMIFS(Diario!$E$2:$E${ult_d},Diario!$A$2:$A${ult_d},">="&B7,Diario!$A$2:$A${ult_d},"<="&B8)', REAL),
        (12, "Dias corridos decorridos", '=B5', '0'),
        (13, "Dias corridos no mês", '=DAY(B9)', '0'),
        (14, "Dias úteis decorridos", f'=NETWORKDAYS(B7,B8,{FER})', '0'),
        (15, "Dias úteis no mês", f'=NETWORKDAYS(B7,B9,{FER})', '0'),
        (16, "Dias úteis restantes", '=B15-B14', '0'),
        (18, "Média por dia útil (R$)", '=IFERROR(B11/B14,0)', REAL),
        (19, "Projeção por dias úteis: realizado ÷ úteis decorridos × úteis do mês", '=B18*B15', REAL),
        (20, "Mesma conta, outro caminho: realizado + média × úteis restantes", '=B11+B18*B16', REAL),
        (22, "Média por dia corrido (R$)", '=IFERROR(B11/B12,0)', REAL),
        (23, "Projeção por dias corridos: realizado ÷ dias decorridos × dias do mês", '=B22*B13', REAL),
        (25, "Real fechado no mês (R$)",
         f'=SUMIFS(Diario!$E$2:$E${ult_d},Diario!$A$2:$A${ult_d},">="&B7,Diario!$A$2:$A${ult_d},"<="&B9)', REAL),
        (26, "Erro da projeção por dias úteis", '=IFERROR(B19/B25-1,0)', PCT),
        (27, "Erro da projeção por dias corridos", '=IFERROR(B23/B25-1,0)', PCT),
    ]
    for lin, rot, val, fmt in linhas:
        ws.cell(row=lin, column=1, value=rot).font = NORMAL
        c = ws.cell(row=lin, column=2, value=val)
        c.font = NORMAL
        if fmt:
            c.number_format = fmt
    for ref in ("B4", "B5"):
        ws[ref].font, ws[ref].fill = AZUL_INPUT, AMARELO
    ws["B4"].comment = Comment("Digite um mês entre 2017-01 e 2018-08, no formato aaaa-mm.", "Fábio")
    ws["B5"].comment = Comment("Quantos dias do mês já passaram (1 a 31).", "Fábio")
    for lin in (19, 23):
        ws.cell(row=lin, column=1).font = NEGRITO
        ws.cell(row=lin, column=2).font = NEGRITO
    ws["A29"] = ("Por que as linhas 19 e 20 dão o mesmo número: realizado + média × restantes "
                 "= média × decorridos + média × restantes = média × dias do mês.")
    ws["A29"].font = Font(name=FONTE, size=9, italic=True)
    ws["A30"] = ("Dias úteis aqui descontam fins de semana e os feriados da aba Feriados. "
                 "No SQL do projeto, só fins de semana.")
    ws["A30"].font = Font(name=FONTE, size=9, italic=True)
    dv = DataValidation(type="list", formula1=f"=Vendas_mensais!$A$2:$A${ult_vm}", allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("B4")
    dv2 = DataValidation(type="whole", operator="between", formula1="1", formula2="31")
    ws.add_data_validation(dv2)
    dv2.add("B5")

    # tabela dia a dia do mês escolhido: como a projeção converge para o real
    ws["D3"] = "Dia a dia do mês escolhido"
    ws["D3"].font = NEGRITO
    hdr = ["Dia", "Data", "Realizado acumulado (R$)", "Projeção dias úteis (R$)",
           "Projeção dias corridos (R$)", "Real fechado (R$)"]
    for j, h in enumerate(hdr):
        c = ws.cell(row=4, column=4 + j, value=h)
        c.font, c.fill = CAB, FUNDO_CAB
        c.alignment = Alignment(horizontal="center", wrap_text=True)
    for k in range(31):
        r = 5 + k
        ws.cell(row=r, column=4, value=k + 1)
        ws.cell(row=r, column=5, value=f'=IF(D{r}<=$B$13,$B$7+D{r}-1,"")').number_format = DATA
        ws.cell(row=r, column=6, value=(f'=IF(E{r}="","",SUMIFS(Diario!$E$2:$E${ult_d},'
                                        f'Diario!$A$2:$A${ult_d},">="&$B$7,Diario!$A$2:$A${ult_d},"<="&E{r}))')
                ).number_format = REAL
        ws.cell(row=r, column=7, value=(f'=IF(E{r}="","",IFERROR(F{r}/NETWORKDAYS($B$7,E{r},{FER})*$B$15,""))')
                ).number_format = REAL
        ws.cell(row=r, column=8, value=f'=IF(E{r}="","",F{r}/D{r}*$B$13)').number_format = REAL
        ws.cell(row=r, column=9, value=f'=IF(E{r}="","",$B$25)').number_format = REAL
    ws.column_dimensions["A"].width = 62
    ws.column_dimensions["B"].width = 16
    for col, w in zip("DEFGHI", [6, 12, 16, 16, 16, 16]):
        ws.column_dimensions[col].width = w
    ch = LineChart()
    ch.title = "A projeção converge para o real ao longo do mês"
    ch.add_data(Reference(ws, min_col=7, max_col=9, min_row=4, max_row=35), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=4, min_row=5, max_row=35))
    ch.height, ch.width = 9, 20
    ch.legend.position = "b"
    limpar_grafico(ch)
    ws.add_chart(ch, "K4")

    # ---------------- Categorias ----------------
    ws = wb.create_sheet("Categorias")
    cabecalho(ws, 1, ["Ranking", "Categoria", "Itens vendidos", "Receita (R$)", "% da receita", "% acumulado"],
              [9, 30, 14, 16, 12, 12])
    n = len(cat) + 1
    for i, r in enumerate(cat.itertuples(), start=2):
        ws.cell(row=i, column=1, value=int(r.ranking))
        ws.cell(row=i, column=2, value=r.categoria)
        ws.cell(row=i, column=3, value=int(r.itens)).number_format = INT
        ws.cell(row=i, column=4, value=float(r.receita)).number_format = REAL
        ws.cell(row=i, column=5, value=f"=D{i}/SUM($D$2:$D${n})").number_format = PCT
        ws.cell(row=i, column=6, value=f"=SUM($D$2:D{i})/SUM($D$2:$D${n})").number_format = PCT
    ws.cell(row=n + 2, column=2, value="Categorias que somam 80% da receita").font = NEGRITO
    ws.cell(row=n + 2, column=4, value=f'=COUNTIF(F2:F{n},"<=0.8005")')
    ch = BarChart()
    ch.title = "Top 15 categorias por receita (R$)"
    ch.type = "bar"
    ch.add_data(Reference(ws, min_col=4, min_row=1, max_row=16), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=2, max_row=16))
    ch.y_axis.scaling.orientation = "minMax"
    ch.x_axis.scaling.orientation = "maxMin"
    ch.height, ch.width, ch.legend = 10, 18, None
    limpar_grafico(ch)
    ws.add_chart(ch, "H2")

    # ---------------- Estados ----------------
    ws = wb.create_sheet("Estados")
    cabecalho(ws, 1, ["UF", "Pedidos", "Receita (R$)", "Ticket médio (R$)", "Frete / produto",
                      "Dias até a entrega", "% pedidos atrasados", "Nota média"],
              [6, 10, 16, 14, 12, 12, 12, 10])
    for i, r in enumerate(uf.itertuples(), start=2):
        ws.cell(row=i, column=1, value=r.uf)
        ws.cell(row=i, column=2, value=int(r.pedidos)).number_format = INT
        ws.cell(row=i, column=3, value=float(r.receita)).number_format = REAL
        ws.cell(row=i, column=4, value=f"=C{i}/B{i}").number_format = REAL2
        ws.cell(row=i, column=5, value=float(r.frete_pct_produto) / 100).number_format = PCT
        ws.cell(row=i, column=6, value=float(r.dias_entrega_medio)).number_format = '0.0'
        ws.cell(row=i, column=7, value=float(r.pct_atrasados) / 100).number_format = PCT
        ws.cell(row=i, column=8, value=float(r.nota_media)).number_format = '0.00'

    # ---------------- Entrega_x_Nota ----------------
    ws = wb.create_sheet("Entrega_x_Nota")
    cabecalho(ws, 1, ["Faixa de entrega", "Pedidos", "% dos pedidos", "Nota média", "% notas 1 ou 2"],
              [32, 10, 12, 10, 14])
    m = len(en) + 1
    for i, r in enumerate(en.itertuples(), start=2):
        ws.cell(row=i, column=1, value=r.faixa_entrega)
        ws.cell(row=i, column=2, value=int(r.pedidos)).number_format = INT
        ws.cell(row=i, column=3, value=f"=B{i}/SUM($B$2:$B${m})").number_format = PCT
        ws.cell(row=i, column=4, value=float(r.nota_media)).number_format = '0.00'
        ws.cell(row=i, column=5, value=float(r.pct_notas_ruins) / 100).number_format = PCT
    ch = BarChart()
    ch.title = "Nota média por faixa de entrega"
    ch.add_data(Reference(ws, min_col=4, min_row=1, max_row=m), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=m))
    ch.height, ch.width, ch.legend = 8, 18, None
    limpar_grafico(ch)
    ws.add_chart(ch, "G2")

    # ---------------- Pagamentos ----------------
    ws = wb.create_sheet("Pagamentos")
    cabecalho(ws, 1, ["Tipo de pagamento", "Pedidos", "% dos pedidos", "Ticket médio (R$)", "Parcelas (média)"],
              [20, 10, 12, 14, 14])
    nomes_pg = {"credit_card": "Cartão de crédito", "boleto": "Boleto", "voucher": "Voucher",
                "debit_card": "Cartão de débito", "nao_informado": "Não informado"}
    p = len(pg) + 1
    for i, r in enumerate(pg.itertuples(), start=2):
        ws.cell(row=i, column=1, value=nomes_pg.get(r.tipo_pagamento, r.tipo_pagamento))
        ws.cell(row=i, column=2, value=int(r.pedidos)).number_format = INT
        ws.cell(row=i, column=3, value=f"=B{i}/SUM($B$2:$B${p})").number_format = PCT
        ws.cell(row=i, column=4, value=float(r.ticket_medio)).number_format = REAL2
        ws.cell(row=i, column=5, value=float(r.parcelas_media)).number_format = '0.0'

    # ---------------- Resumo ----------------
    ws = wb.create_sheet("Resumo", 1)
    ws["A1"] = "Resumo do período (jan/2017 a ago/2018)"
    ws["A1"].font = TITULO
    kpis = [
        ("Pedidos", f"=SUM(Vendas_mensais!B2:B{ult_vm})", INT),
        ("Receita (R$)", f"=SUM(Vendas_mensais!D2:D{ult_vm})", REAL),
        ("Ticket médio (R$)", "=B4/B3", REAL2),
        ("Receita jan a ago/2017 (R$)", f'=SUMPRODUCT((LEFT(Vendas_mensais!A2:A{ult_vm},4)="2017")*(VALUE(RIGHT(Vendas_mensais!A2:A{ult_vm},2))<=8)*Vendas_mensais!D2:D{ult_vm})', REAL),
        ("Receita jan a ago/2018 (R$)", f'=SUMPRODUCT((LEFT(Vendas_mensais!A2:A{ult_vm},4)="2018")*(VALUE(RIGHT(Vendas_mensais!A2:A{ult_vm},2))<=8)*Vendas_mensais!D2:D{ult_vm})', REAL),
        ("Crescimento jan a ago, 2018 vs 2017", "=B7/B6-1", PCT),
        ("Melhor mês (receita, R$)", f"=MAX(Vendas_mensais!D2:D{ult_vm})", REAL),
        ("Mês do pico", f"=INDEX(Vendas_mensais!A2:A{ult_vm},MATCH(B9,Vendas_mensais!D2:D{ult_vm},0))", None),
        ("Categorias que fazem 80% da receita", f"=Categorias!D{len(cat) + 3}", '0'),
        ("Total de categorias", f"=COUNTA(Categorias!B2:B{len(cat) + 1})", '0'),
        ("Pedidos entregues com atraso", f"=SUM(Entrega_x_Nota!B4:B{m})/SUM(Entrega_x_Nota!B2:B{m})", PCT),
        ("Nota média com mais de 7 dias de atraso", f"=Entrega_x_Nota!D{m}", '0.00'),
        ("Nota média entregue no prazo ou antes", "=SUMPRODUCT(Entrega_x_Nota!B2:B3,Entrega_x_Nota!D2:D3)/SUM(Entrega_x_Nota!B2:B3)", '0.00'),
        ("Receita de SP, RJ e MG", f'=SUM(SUMIFS(Estados!C:C,Estados!A:A,{{"SP","RJ","MG"}}))/SUM(Estados!C2:C{len(uf) + 1})', PCT),
        ("Pedidos pagos com cartão de crédito", "=Pagamentos!C2", PCT),
    ]
    for i, (rot, f, fmt) in enumerate(kpis, start=3):
        ws.cell(row=i, column=1, value=rot).font = NORMAL
        c = ws.cell(row=i, column=2, value=f)
        c.font = NEGRITO
        if fmt:
            c.number_format = fmt
        c.alignment = Alignment(horizontal="right")
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 18

    fonte_padrao(wb["Leia-me"])
    SAIDA.parent.mkdir(exist_ok=True)
    wb.save(SAIDA)
    print("salvo:", SAIDA)


if __name__ == "__main__":
    main()
