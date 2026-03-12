# financial_tools.py - nastroje pre financneho agenta
# kalkulacka na ROI, CAGR atd. + pristup k portfoliu cez CSV

import math
import pandas as pd
from pathlib import Path
from langchain.tools import tool

# cesta k CSV suboru s portfoliom
DATA_PATH = Path(__file__).parent.parent / "data" / "portfolio.csv"


@tool
def calculate_finance(expression: str) -> str:
    """
    Vykonaj financny vypocet.
    Podporuje:
    - ROI: 'roi:buy=100,sell=150'
    - CAGR: 'cagr:start=1000,end=2500,years=10'
    - Percento zmeny: 'pct_change:old=380,new=495'
    - Matematicke vyrazy: '1000 * 1.05 ** 20'
    """
    try:
        expr = expression.strip().lower()

        # vypocet ROI (return on investment)
        if expr.startswith("roi:"):
            params = _parse_params(expr[4:])
            buy = float(params["buy"])
            sell = float(params["sell"])
            roi = ((sell - buy) / buy) * 100
            profit = sell - buy
            return f"ROI: {roi:.2f}% | Zisk/Strata: {profit:,.2f}"

        # vypocet CAGR (compound annual growth rate)
        elif expr.startswith("cagr:"):
            params = _parse_params(expr[5:])
            start = float(params["start"])
            end = float(params["end"])
            years = float(params["years"])
            # vzorec: (end/start)^(1/years) - 1
            cagr = ((end / start) ** (1 / years) - 1) * 100
            return f"CAGR: {cagr:.2f}% rocne za {years:.0f} rokov"

        # percentualna zmena
        elif expr.startswith("pct_change:"):
            params = _parse_params(expr[11:])
            old = float(params["old"])
            new = float(params["new"])
            change = ((new - old) / old) * 100
            if change > 0:
                direction = "narast"
            else:
                direction = "pokles"
            return f"Percentualna zmena: {change:+.2f}% ({direction})"

        else:
            # eval pre matematicke vyrazy
            # TODO: mozno by bolo lepsie pouzit nejakú kniznicu namiesto eval
            allowed = {
                "__builtins__": {},
                "sqrt": math.sqrt,
                "log": math.log,
                "exp": math.exp,
                "pow": pow,
                "abs": abs,
                "round": round,
            }
            result = eval(expr, allowed)
            return f"Vysledok: {result:,.4f}"

    except Exception as e:
        return f"Chyba pri vypocte: {str(e)}. Skontroluj format vstupu."


@tool
def get_portfolio(query: str = "all") -> str:
    """
    Nacitaj data z investicneho portfolia.
    Moznosti: 'all', 'summary', 'best', 'worst', ticker (napr 'AAPL'), sektor (napr 'Technology')
    """
    try:
        df = pd.read_csv(DATA_PATH)

        # vypocitame stlpce ktore potrebujeme
        df["invested"] = df["shares"] * df["buy_price"]
        df["current_value"] = df["shares"] * df["current_price"]
        df["pnl"] = df["current_value"] - df["invested"]
        df["pnl_pct"] = (df["pnl"] / df["invested"]) * 100

        q = query.strip().lower()

        # cele portfolio
        if q in ("all", "cele", "cely", "vsetko", ""):
            lines = ["PORTFOLIO:\n"]
            for _, row in df.iterrows():
                if row["pnl"] > 0:
                    icon = "+"
                else:
                    icon = "-"
                lines.append(
                    f"  [{icon}] {row['ticker']} ({row['name']}): "
                    f"{row['shares']} ks x ${row['current_price']:,.2f} = "
                    f"${row['current_value']:,.2f} | "
                    f"P&L: {row['pnl']:+,.2f} ({row['pnl_pct']:+.1f}%)"
                )
            return "\n".join(lines)

        # suhrn
        elif q == "summary":
            total_invested = df["invested"].sum()
            total_current = df["current_value"].sum()
            total_pnl = df["pnl"].sum()
            total_pnl_pct = (total_pnl / total_invested) * 100
            result = f"SUHRN PORTFOLIA:\n"
            result += f"  Celkovo investovane: ${total_invested:,.2f}\n"
            result += f"  Aktualna hodnota:    ${total_current:,.2f}\n"
            result += f"  Celkovy P&L:         ${total_pnl:+,.2f} ({total_pnl_pct:+.1f}%)\n"
            result += f"  Pocet pozicii:       {len(df)}"
            return result

        # top 3 pozicie
        elif q == "best":
            top = df.nlargest(3, "pnl_pct")
            lines = ["TOP 3 pozicie:\n"]
            for _, row in top.iterrows():
                lines.append(f"  {row['ticker']}: {row['pnl_pct']:+.1f}% (${row['pnl']:+,.2f})")
            return "\n".join(lines)

        # najhorsie 3
        elif q == "worst":
            worst = df.nsmallest(3, "pnl_pct")
            lines = ["Najhorsie 3 pozicie:\n"]
            for _, row in worst.iterrows():
                lines.append(f"  {row['ticker']}: {row['pnl_pct']:+.1f}% (${row['pnl']:+,.2f})")
            return "\n".join(lines)

        # hladanie podla tickera alebo sektora
        else:
            mask_ticker = df["ticker"].str.upper() == q.upper()
            mask_sector = df["sector"].str.lower() == q.lower()
            filtered = df[mask_ticker | mask_sector]

            if filtered.empty:
                return f"Nenasla sa ziadna pozicia pre: '{query}'"

            lines = []
            for _, row in filtered.iterrows():
                lines.append(
                    f"{row['ticker']} | {row['name']} | Sektor: {row['sector']}\n"
                    f"   Kusov: {row['shares']} | Nakupna cena: ${row['buy_price']:,.2f} | "
                    f"Aktualna: ${row['current_price']:,.2f}\n"
                    f"   Investicia: ${row['invested']:,.2f} | Hodnota: ${row['current_value']:,.2f} | "
                    f"P&L: {row['pnl']:+,.2f} ({row['pnl_pct']:+.1f}%)"
                )
            return "\n".join(lines)

    except Exception as e:
        return f"Chyba pri nacitavani portfolia: {str(e)}"


# pomocna funkcia na parsovanie parametrov z formatu "key=val,key2=val2"
def _parse_params(s: str) -> dict:
    result = {}
    for part in s.split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            result[k.strip()] = v.strip()
    return result
