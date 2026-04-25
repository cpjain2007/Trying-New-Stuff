"""Local Dash app for the trade-level correlation dataset.

Run:
  python scripts/trade_level_dash_app.py

Then open:
  http://127.0.0.1:8051
"""

from __future__ import annotations

import csv
from pathlib import Path

from dash import Dash, Input, Output, dash_table, dcc, html


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "sample_correlation_trades.csv"


def load_rows() -> tuple[list[str], list[dict[str, object]]]:
    with DATA_FILE.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [dict(row) for row in reader]

    numeric_columns = {
        "TradeID",
        "Notional",
        "Corr01",
        "Corr01_-30",
        "Corr01_3M",
        "Corr01_6M",
        "Corr01_12M",
        "Corr01_2Y",
        "Corr01_>2Y",
        "Corr01_-30_3M",
        "Corr01_-30_6M",
        "Corr01_-30_12M",
        "Corr01_-30_2Y",
        "Corr01_-30_>2Y",
    }
    for row in rows:
        for column in numeric_columns:
            row[column] = int(row[column])

    return list(reader.fieldnames or []), rows


COLUMNS, ROWS = load_rows()
MICRO_ROWS = [row for row in ROWS if row["Notional"] == 100]
TOTAL_NOTIONAL = sum(row["Notional"] for row in ROWS)
TOTAL_CORR01 = sum(row["Corr01"] for row in ROWS)
MAX_ABS_CORR01 = max(abs(row["Corr01"]) for row in ROWS)


app = Dash(__name__)
app.title = "Trade-Level Correlation Dashboard"

app.layout = html.Div(
    [
        html.Div(
            [
                html.H1("Trade-Level Correlation Dashboard"),
                html.P(
                    f"Loaded {len(ROWS):,} rows from {DATA_FILE.relative_to(ROOT)}.",
                    className="subtitle",
                ),
            ],
            className="header",
        ),
        html.Div(
            [
                html.Div([html.Span(f"{len(ROWS):,}"), html.Label("Trades")], className="stat"),
                html.Div(
                    [html.Span(f"{len(MICRO_ROWS):,}"), html.Label("$100 Notional Trades")],
                    className="stat",
                ),
                html.Div(
                    [html.Span(f"{TOTAL_NOTIONAL:,}"), html.Label("Total Notional")],
                    className="stat",
                ),
                html.Div(
                    [html.Span(f"{TOTAL_CORR01:,}"), html.Label("Total Corr01")],
                    className="stat",
                ),
                html.Div(
                    [html.Span(f"{MAX_ABS_CORR01:,}"), html.Label("Max Abs Corr01")],
                    className="stat",
                ),
            ],
            className="stats",
        ),
        html.Div(
            [
                dcc.Input(
                    id="search",
                    type="search",
                    placeholder="Search trade name, pair, or trade ID...",
                    debounce=True,
                ),
                dcc.Checklist(
                    id="micro-only",
                    options=[{"label": "Only $100 notional trades", "value": "micro"}],
                    value=[],
                    className="checklist",
                ),
            ],
            className="controls",
        ),
        dash_table.DataTable(
            id="trade-table",
            columns=[{"name": column, "id": column} for column in COLUMNS],
            data=ROWS,
            page_size=50,
            sort_action="native",
            filter_action="native",
            fixed_rows={"headers": True},
            style_table={"height": "72vh", "overflowX": "auto", "overflowY": "auto"},
            style_cell={
                "fontFamily": "Consolas, monospace",
                "fontSize": "12px",
                "padding": "6px 8px",
                "textAlign": "right",
                "minWidth": "92px",
                "maxWidth": "220px",
                "whiteSpace": "normal",
            },
            style_cell_conditional=[
                {"if": {"column_id": "TradeName"}, "textAlign": "left", "minWidth": "180px"},
                {"if": {"column_id": "Pairs"}, "textAlign": "left"},
            ],
            style_header={
                "backgroundColor": "#20242a",
                "color": "#f2f4f8",
                "fontWeight": "700",
                "border": "1px solid #343a46",
            },
            style_data={"backgroundColor": "#111418", "color": "#e6e8eb", "border": "1px solid #2a2f38"},
            style_data_conditional=[
                {
                    "if": {"filter_query": "{Notional} = 100"},
                    "backgroundColor": "#3a2f16",
                    "color": "#fff4cc",
                }
            ],
        ),
    ],
    className="page",
)

app.index_string = """
<!DOCTYPE html>
<html>
  <head>
    {%metas%}
    <title>{%title%}</title>
    {%favicon%}
    {%css%}
    <style>
      body {
        margin: 0;
        background: #0f1115;
        color: #e6e8eb;
        font-family: Arial, sans-serif;
      }
      .page {
        padding: 24px;
      }
      .header h1 {
        margin: 0 0 6px;
        font-size: 26px;
      }
      .subtitle {
        margin: 0 0 20px;
        color: #a9b0bc;
      }
      .stats {
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 12px;
        margin-bottom: 18px;
      }
      .stat {
        border: 1px solid #303641;
        background: #171b21;
        border-radius: 10px;
        padding: 14px;
      }
      .stat span {
        display: block;
        font-size: 20px;
        font-weight: 700;
        margin-bottom: 4px;
      }
      .stat label {
        color: #a9b0bc;
        font-size: 12px;
      }
      .controls {
        display: flex;
        align-items: center;
        gap: 16px;
        margin-bottom: 16px;
      }
      #search {
        width: 360px;
        padding: 8px 10px;
        border-radius: 8px;
        border: 1px solid #303641;
        background: #171b21;
        color: #e6e8eb;
      }
      .checklist label {
        color: #d4d8df;
      }
    </style>
  </head>
  <body>
    {%app_entry%}
    <footer>
      {%config%}
      {%scripts%}
      {%renderer%}
    </footer>
  </body>
</html>
"""


@app.callback(
    Output("trade-table", "data"),
    Input("search", "value"),
    Input("micro-only", "value"),
)
def filter_rows(search: str | None, micro_only: list[str]) -> list[dict[str, object]]:
    query = (search or "").strip().lower()
    show_micro_only = "micro" in micro_only

    filtered_rows = []
    for row in ROWS:
        if show_micro_only and row["Notional"] != 100:
            continue

        if query and not (
            query in str(row["TradeID"]).lower()
            or query in row["TradeName"].lower()
            or query in row["Pairs"].lower()
        ):
            continue

        filtered_rows.append(row)

    return filtered_rows


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8051)
