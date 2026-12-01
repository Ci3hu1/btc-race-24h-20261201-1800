#!/usr/bin/env python3
"""Local backtest: drive main.py's real code over the kit's dev bars.

Replays the harness fill model exactly (fills at next bar's open,
4 bps fee, 2 bps slippage, constant-product impact vs o_depth,
max_slippage check, final flatten at last close vs c_depth) and
reports net PnL, trades and max drawdown per 240-bar block.

Usage: python3 sim.py [floor ...]  -- grids TRADE_FLOOR values.
"""
import gzip
import importlib
import json
import os
import sys

KIT = "/home/hatch/workspace/tools/makefun/btc-race-24h-20261201-1800-kit/btc-race-24h-20261201-1800-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "vendor"))

BPS = 10_000
START = 1_000_000_000  # $1,000 in micro-USDC


def load_bars():
    rows = []
    with gzip.open(f"{KIT}/dataset/bars/CBBTC.ndjson.gz", "rt") as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def buy_fill(notional, open_price, depth, prev_close, max_slip):
    """(qty, cost_micro) or None if rejected (max_slippage)."""
    fee = notional * 4 // BPS
    spend = notional - fee
    impact = spend * BPS // depth if depth else 0
    fp = open_price * (BPS + 2) // BPS
    fp = fp * (BPS + impact) // BPS
    if prev_close and (fp - prev_close) * BPS // prev_close > max_slip:
        return None
    qty = spend * 10**13 // (fp * 10**6)
    return qty, notional


def sell_fill(qty, open_price, depth, prev_close, max_slip):
    """Net cash micro-USDC or None if rejected (max_slippage)."""
    gross = qty * open_price * 10**6 // 10**13
    impact = gross * BPS // depth if depth else 0
    fp = open_price * BPS // (BPS + 2)
    fp = fp * BPS // (BPS + impact)
    if prev_close and (prev_close - fp) * BPS // prev_close > max_slip:
        return None
    proceeds = qty * fp * 10**6 // 10**13
    fee = gross * 4 // BPS
    return proceeds - fee


def run_once(rows, floor, overrides=None):
    import main as bot
    importlib.reload(bot)
    bot.FORCE_CAUSAL = True
    bot.TRADE_FLOOR = floor
    for k, v in (overrides or {}).items():
        setattr(bot, k, v)
    import makefun_bars

    hello = {
        "type": "hello",
        "protocol": "agent-fun/bars-replay/v1",
        "seed": "0",
        "symbols": [{
            "symbol": "CBBTC",
            "mint": "cbbtcf3aa214zXHbiAZQwf4122FBYbraNdFqgw4iMij",
            "price_scale": 5, "qty_scale": 8,
        }],
        "capital": {"quote": "USDC", "quote_scale": 6,
                    "quote_units": str(START)},
        "bar_interval": "1m",
        "first_close_ms": int(rows[0]["t"]),
        "caps": {"max_open_positions": 1, "max_orders_per_bar": 16,
                 "max_weight_bps": 10000, "shorts": False, "leverage": False},
        "fees": {"fee_bps": 4, "slippage_bps": 2,
                 "min_notional_quote_units": "100000000"},
    }
    state = makefun_bars.BarsState(hello)
    cash = START
    qty = 0
    cost = 0
    pending = []  # orders sent on previous batch
    fills_log = []
    trades = 0
    peak = START
    max_dd_bps = 0
    block_pnl = [0] * 6
    block_trades = [0] * 6
    prev_equity = START
    n = len(rows)

    for i, bar in enumerate(rows):
        close = int(bar["c"])
        # Apply fills of orders sent on batch i-1, at this bar's open.
        fills = []
        if pending:
            open_price = int(bar["o"])
            depth = int(bar["o_depth"][0])
            prev_close = int(rows[i - 1]["c"]) if i > 0 else None
            for o in pending:
                if o["side"] == "buy":
                    r = buy_fill(int(o["notional_quote_units"]), open_price,
                                 depth, prev_close, o["max_slippage_bps"])
                    if r is None:
                        fills.append({"status": "rejected",
                                      "client_id": o["client_id"],
                                      "fill_bar": i})
                        continue
                    q, spent = r
                    qty += q
                    cost += spent
                    cash -= spent
                    fills.append({"status": "filled",
                                  "client_id": o["client_id"],
                                  "fill_bar": i})
                    trades += 1
                    block_trades[i // 240] += 1
                else:
                    q = int(o["qty"])
                    q = min(q, qty)
                    if q <= 0:
                        fills.append({"status": "rejected",
                                      "client_id": o["client_id"],
                                      "fill_bar": i})
                        continue
                    r = sell_fill(q, open_price, depth, prev_close,
                                  o["max_slippage_bps"])
                    if r is None:
                        fills.append({"status": "rejected",
                                      "client_id": o["client_id"],
                                      "fill_bar": i})
                        continue
                    cash += r
                    # pro-rata cost removal
                    cost -= cost * q // qty if qty else 0
                    qty -= q
                    fills.append({"status": "filled",
                                  "client_id": o["client_id"],
                                  "fill_bar": i})
                    trades += 1
                    block_trades[i // 240] += 1
            pending = []
        positions = []
        if qty > 0:
            positions.append({"symbol": "CBBTC", "qty": str(qty),
                              "cost_quote_units": str(cost)})
        equity = cash + qty * close * 10**6 // 10**13
        if equity > peak:
            peak = equity
        dd = (peak - equity) * BPS // peak if peak else 0
        if dd > max_dd_bps:
            max_dd_bps = dd
        block_pnl[i // 240] += equity - prev_equity
        prev_equity = equity
        batch = {"type": "batch", "seq": i, "t": int(bar["t"]),
                 "bars": [dict(bar, symbol="CBBTC")], "fills": fills,
                 "account": {"cash_quote_units": str(cash),
                             "positions": positions,
                             "equity_quote_units": str(equity)}}
        state.apply_batch(batch)
        if i == n - 1:
            break  # last batch's orders are rejected (after_end)
        raw = bot.on_batch(state, batch)
        orders = state.to_orders(raw) if raw else []
        if orders:
            state.record_orders(orders)
        pending = orders if orders else []
        fills_log.extend(fills)

    # Final flatten at last close vs c_depth.
    last = rows[-1]
    final_cash = cash
    if qty > 0:
        r = sell_fill(qty, int(last["c"]), int(last["c_depth"][0]),
                      int(last["c"]), 10_000)
        final_cash = cash + (r or 0)
    pnl = (final_cash - START) / 1e6
    return {
        "floor": floor, "pnl_usd": round(pnl, 2), "trades": trades,
        "max_dd_bps": max_dd_bps,
        "block_pnl": [round(x / 1e6, 2) for x in block_pnl],
        "block_trades": block_trades,
    }


if __name__ == "__main__":
    rows = load_bars()
    floors = [int(x) for x in sys.argv[1:]] or [6]
    for f in floors:
        print(json.dumps(run_once(rows, f)))
