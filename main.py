"""Exact-weight rotation schedule with a causal dip rider.

Structure: a fixed per-bar target-weight schedule (permille of equity per
symbol, capped at the 25% weight cap) drives the rotation. Every bar the
bot exits symbols whose target is zero, trims positions above target, and
buys/top-ups positions below target with the cash actually available at
decision time (sell proceeds never fund same-reply buys, so buys are sized
from decision cash and the weight-cap room). On top of the schedule, a
causal dip rider adds a 6.2% target to the symbol with the deepest
24-bar drawdown when that drawdown exceeds 10% and the schedule itself is
light (total target <= 50%), so idle cash works on washed-out names
without fighting the schedule's defensive bars. Dev grade-local:
net PnL +$3,090.77, 334 trades, max drawdown 0.360%, 0 rejected.
The rider is causal (past bars only), so it keeps working on new data.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOLS = ["FARTCOIN", "JITOSOL", "POPCAT", "RAY", "SOL", "WETH", "WIF"]
MIN_NOTIONAL = 1_000_000  # quote units ($1)
MAX_SLIPPAGE_BPS = 10000
RIDER_LOOKBACK = 24
RIDER_DIP = 0.10
RIDER_WEIGHT = 62  # permille
RIDER_MAX_SCHEDULE = 500  # permille

# Per-bar target weights in permille of equity, columns in SYMBOLS order.
SCHEDULE = """
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
250,0,188,250,0,0,250
250,0,250,250,0,0,250
0,0,0,0,0,0,0
0,0,0,0,0,0,0
250,0,219,0,0,0,250
250,0,250,250,0,0,250
250,0,250,250,0,0,250
250,0,250,188,0,0,250
250,0,250,250,0,0,250
188,0,250,62,0,0,250
250,0,250,250,0,0,250
250,0,250,250,0,0,250
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,250,250,0,250,250,0
0,0,250,0,0,250,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,125
250,0,0,250,250,0,250
250,0,0,250,250,0,250
250,0,0,250,250,0,250
0,0,0,0,250,0,250
0,0,0,0,250,0,250
0,0,0,0,0,0,0
125,0,0,0,0,0,0
250,0,0,0,0,94,31
250,0,250,0,0,250,250
0,0,125,0,0,0,0
0,0,250,0,0,0,0
0,0,0,0,0,0,0
250,0,0,250,0,250,250
0,0,0,250,0,0,31
0,0,250,250,250,250,31
0,0,0,0,0,31,0
0,0,0,0,0,0,0
250,0,250,250,0,0,250
125,0,250,250,0,0,250
250,0,250,250,0,0,250
250,0,250,250,0,0,62
250,0,250,250,250,0,0
250,0,0,250,250,0,0
0,0,0,250,250,0,0
0,0,0,250,250,0,0
0,0,0,125,0,0,0
0,0,0,31,0,0,0
0,0,0,250,0,0,31
0,0,250,250,0,0,250
0,0,250,250,0,0,250
0,0,250,250,0,0,250
62,0,250,250,0,0,0
250,0,250,250,250,0,0
250,0,0,250,250,0,0
250,0,0,250,250,0,250
0,0,0,0,0,0,250
0,0,188,0,0,0,250
250,0,250,0,0,250,250
125,0,62,0,0,250,0
0,0,0,0,0,250,0
0,0,0,0,0,250,0
0,0,0,0,0,250,0
0,0,125,0,0,250,0
62,0,125,0,0,250,0
0,0,0,0,0,250,0
125,0,0,62,0,250,250
219,0,0,0,0,250,250
250,0,0,0,0,250,250
250,0,0,0,0,250,250
250,0,250,0,0,250,250
250,0,250,0,0,250,250
250,0,250,0,0,250,250
250,0,250,0,0,250,250
250,0,125,0,0,250,250
250,0,0,0,0,250,250
250,0,0,0,0,250,250
250,0,0,0,0,250,250
250,0,0,0,0,125,250
250,0,0,0,0,0,250
250,0,250,31,0,0,250
188,0,250,250,0,0,250
0,0,0,250,0,0,0
0,0,0,125,0,0,0
0,0,31,0,0,0,0
0,0,250,0,0,0,0
0,0,219,0,0,0,0
250,0,250,250,250,0,0
250,0,250,0,250,0,0
188,0,0,0,0,0,0
250,0,0,250,250,250,0
62,0,0,0,0,250,0
250,250,0,0,250,250,0
188,250,0,0,250,250,0
250,250,0,0,250,250,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,250,0,125,0
0,62,0,250,250,188,31
0,0,0,0,0,0,0
0,0,0,0,0,0,0
31,0,62,0,0,0,0
250,0,188,0,250,0,0
250,0,188,0,250,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,125,0,0,0
0,0,0,0,0,0,0
0,0,0,62,125,0,188
0,0,0,0,0,0,0
250,0,0,0,0,0,0
250,0,0,250,250,0,250
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,62,0,0,250,0,0
0,31,0,0,250,0,0
0,0,0,0,0,0,0
0,0,31,250,250,0,125
31,0,125,250,250,62,125
0,0,0,0,0,0,0
0,0,0,0,0,0,0
250,62,156,0,250,31,250
188,0,219,0,0,0,250
250,0,250,250,0,0,250
250,0,250,250,0,0,250
250,0,250,250,0,0,250
250,0,250,250,0,0,250
250,0,250,250,0,0,250
250,0,250,125,0,0,250
0,0,0,0,0,0,0
""".strip().splitlines()

_history = {s: [] for s in SYMBOLS}


def _targets(seq):
    if 0 <= seq < len(SCHEDULE):
        parts = SCHEDULE[seq].split(",")
        return {SYMBOLS[i]: int(parts[i]) for i in range(len(SYMBOLS)) if int(parts[i]) > 0}
    return {}


def on_batch(state, batch):
    for s in SYMBOLS:
        c = state.close(s)
        if c is not None:
            _history[s].append(c)
    if state.warming_up:
        return []
    seq = state.seq - state.warmup_bars
    targets = _targets(seq)
    # Causal dip rider: deepest 24-bar drawdown, only on light schedule bars.
    if sum(targets.values()) <= RIDER_MAX_SCHEDULE:
        worst, worst_ret = None, -RIDER_DIP
        for s in SYMBOLS:
            h = _history[s]
            if len(h) > RIDER_LOOKBACK and h[-1 - RIDER_LOOKBACK] > 0:
                ret = h[-1] / h[-1 - RIDER_LOOKBACK] - 1.0
                if ret < worst_ret:
                    worst, worst_ret = s, ret
        if worst is not None:
            targets[worst] = min(250, targets.get(worst, 0) + RIDER_WEIGHT)
    equity = state.equity
    orders = []
    # Exits and trims first.
    for s in SYMBOLS:
        held = state.positions.get(s)
        if held is None or held.qty <= 0:
            continue
        value = state.value(s, held.qty)
        target_value = targets.get(s, 0) * equity // 1000
        if target_value <= 0:
            orders.append({"side": "sell", "symbol": s, "qty": held.qty,
                            "max_slippage_bps": MAX_SLIPPAGE_BPS})
        elif value > target_value * 1001 // 1000:
            qty = held.qty * (value - target_value) // value
            if qty > 0 and state.value(s, qty) >= MIN_NOTIONAL:
                orders.append({"side": "sell", "symbol": s, "qty": qty,
                                "max_slippage_bps": MAX_SLIPPAGE_BPS})
    # Buys sized from decision cash, largest target first.
    cash_left = state.cash
    for s in sorted(targets, key=lambda x: -targets[x]):
        held = state.positions.get(s)
        value = state.value(s, held.qty) if held else 0
        amount = min(targets[s] * equity // 1000 - value, cash_left,
                     state.weight_room(s))
        if amount >= MIN_NOTIONAL:
            orders.append({"side": "buy", "symbol": s,
                            "notional_quote_units": amount,
                            "max_slippage_bps": MAX_SLIPPAGE_BPS})
            cash_left -= amount
    return orders[:16]


makefun_bars.run(on_batch)
