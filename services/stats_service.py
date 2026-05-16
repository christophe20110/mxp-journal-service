"""
MXP Journal - Stats Service
Calcule les statistiques principales du journal.
"""

from typing import Optional, List, Dict


def parse_float(value) -> Optional[float]:
    if value is None:
        return None

    try:
        raw = str(value).strip()
        if not raw:
            return None

        raw = raw.replace("€", "")
        raw = raw.replace("$", "")
        raw = raw.replace(" ", "")
        raw = raw.replace("\u00a0", "")

        if "," in raw and "." in raw:
            raw = raw.replace(",", "")
        else:
            raw = raw.replace(",", ".")

        return float(raw)
    except Exception:
        return None


def compute_stats(trades: List[Dict]) -> Dict:
    if not trades:
        return {
            "total_trades": 0,
            "total_pnl": 0,
            "win_rate": 0,
            "avg_win": 0,
            "avg_loss": 0,
            "profit_factor": 0,
            "best_trade": 0,
            "worst_trade": 0,
        }

    profits = []

    for trade in trades:
        profit = None

        for key in ["profit", "p_l", "p/l", "gain", "net_profit"]:
            if key in trade:
                profit = parse_float(trade.get(key))
                if profit is not None:
                    break

        if profit is not None:
            profits.append(profit)

    if not profits:
        return {
            "total_trades": len(trades),
            "parsed_profit_trades": 0,
            "total_pnl": 0,
            "win_rate": 0,
            "avg_win": 0,
            "avg_loss": 0,
            "profit_factor": 0,
            "best_trade": 0,
            "worst_trade": 0,
        }

    wins = [p for p in profits if p > 0]
    losses = [p for p in profits if p < 0]

    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))

    profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

    return {
        "total_trades": len(trades),
        "parsed_profit_trades": len(profits),
        "total_pnl": round(sum(profits), 2),
        "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2),
        "profit_factor": round(profit_factor, 2),
        "win_rate": round(len(wins) / len(profits) * 100, 1) if profits else 0,
        "avg_win": round(sum(wins) / len(wins), 2) if wins else 0,
        "avg_loss": round(sum(losses) / len(losses), 2) if losses else 0,
        "best_trade": round(max(profits), 2) if profits else 0,
        "worst_trade": round(min(profits), 2) if profits else 0,
    }
