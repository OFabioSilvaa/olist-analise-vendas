"""
Pipeline completo: CSV brutos -> bronze -> silver -> gold -> exportação.

Uso (na raiz do projeto):
    python etl/run_pipeline.py

Gera:
    data/olist.duckdb          banco com as três camadas
    data/gold/*.csv            tabelas gold para Excel e Power BI
    dashboard/data.js          dados do dashboard em HTML
"""
from pathlib import Path
import json
import duckdb

RAIZ = Path(__file__).resolve().parents[1]
SQL = RAIZ / "sql"
GOLD_CSV = RAIZ / "data" / "gold"
TABELAS_GOLD = ["vendas_mensais", "vendas_diarias", "categorias", "entrega_nota",
                "estados", "pagamentos", "projecao"]


def rodar_sql(con, arquivo):
    print(f"-> {arquivo.name}")
    con.execute(arquivo.read_text(encoding="utf-8"))


def checar_qualidade(con):
    """Testes simples: se algum falhar, o pipeline para."""
    testes = {
        "pedido duplicado na silver":
            "SELECT COUNT(*) - COUNT(DISTINCT pedido_id) FROM silver.pedidos",
        "pedido sem valor":
            "SELECT COUNT(*) FROM silver.pedidos WHERE valor_total IS NULL OR valor_total <= 0",
        "nota fora de 1 a 5":
            "SELECT COUNT(*) FROM silver.avaliacoes WHERE nota NOT BETWEEN 1 AND 5",
        "receita mensal diferente da silver":
            "SELECT ABS((SELECT SUM(receita) FROM gold.vendas_mensais)"
            " - (SELECT SUM(valor_total) FROM silver.pedidos)) > 1",
        "pareto não fecha em 100%":
            "SELECT ABS(MAX(pct_acumulado) - 100) > 0.2 FROM gold.categorias",
    }
    for nome, consulta in testes.items():
        falhas = con.execute(consulta).fetchone()[0]
        status = "ok" if not falhas else f"FALHOU ({falhas})"
        print(f"   teste: {nome:<40} {status}")
        if falhas:
            raise SystemExit(f"Teste de qualidade falhou: {nome}")


def exportar(con):
    GOLD_CSV.mkdir(parents=True, exist_ok=True)
    dados = {}
    for t in TABELAS_GOLD:
        df = con.execute(f"SELECT * FROM gold.{t}").df()
        df.to_csv(GOLD_CSV / f"{t}.csv", index=False, encoding="utf-8")
        dados[t] = json.loads(df.to_json(orient="records", date_format="iso"))
    resumo = con.execute("""
        SELECT COUNT(*) AS pedidos, COUNT(DISTINCT cliente_id) AS clientes,
               ROUND(SUM(valor_total), 2) AS receita,
               ROUND(SUM(valor_total) / COUNT(*), 2) AS ticket_medio,
               ROUND(AVG(nota), 2) AS nota_media,
               ROUND(100.0 * AVG(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END), 1) AS pct_atrasados
        FROM silver.pedidos""").df()
    dados["resumo"] = json.loads(resumo.to_json(orient="records"))[0]
    (RAIZ / "dashboard" / "data.js").write_text(
        "window.OLIST = " + json.dumps(dados, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"-> exportado: {len(TABELAS_GOLD)} tabelas gold + dashboard/data.js")


def main():
    con = duckdb.connect(str(RAIZ / "data" / "olist.duckdb"))
    # os caminhos dos CSVs no SQL são relativos à raiz do projeto
    import os
    os.chdir(RAIZ)
    for arquivo in sorted(SQL.glob("*.sql")):
        rodar_sql(con, arquivo)
    checar_qualidade(con)
    exportar(con)
    con.close()


if __name__ == "__main__":
    main()
