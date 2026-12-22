"""Causal washout-bounce bot for hourly Solana bars.

Fresh design from this bounty's scoring (net_pnl on a forward 72h window,
min 8 trades, max drawdown 25%, beat buy-and-hold) and its board profile:
the paid places are dominated by dip/washout entries with a few dozen
trades, not by constant rotation. So: buy only a real 8-hour washout
(down at least 3%), size it at 24% of equity (under the 25% weight cap),
hold at most four names, bank a 3.5% bounce, cut a 5% failure, and give
up after 24 hours. Deterministic, causal (only bars already seen), no
clock, no randomness, no network.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 8          # hours over which the washout is measured
DIP = 0.03            # buy only after a >=3% fall over the lookback
TAKE = 0.035          # bank the bounce at +3.5%
STOP = -0.05          # cut a failed bounce at -5%
MAX_HOLD = 24         # hours; a bounce that has not come is not coming
SIZE_BPS = 2400       # 24% of equity per name (cap is 2500 bps)
MAX_NAMES = 4
COOLDOWN = 2          # bars before re-buying a name just sold
SLIPPAGE_BPS = 300    # generous bound; impact on these pools is far smaller

history = {}          # symbol -> list of closes (ints, price_scale units)
entry_price = {}      # symbol -> close when the buy was decided
held_since = {}       # symbol -> seq when the buy was decided
cooldown_until = {}   # symbol -> first seq it may be bought again


def on_batch(state, batch):
    if state.warming_up:
        for bar in batch["bars"]:
            history.setdefault(bar["symbol"], []).append(int(bar["c"]))
        return []

    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))

    orders = []
    selling = set()

    # Exits first: bounce banked, failure cut, or time expired.
    for symbol, holding in sorted(state.positions.items()):
        close = state.close(symbol)
        if close is None or symbol not in entry_price:
            continue
        ret = close / entry_price[symbol] - 1.0
        age = state.seq - held_since.get(symbol, state.seq)
        if ret >= TAKE or ret <= STOP or age >= MAX_HOLD:
            orders.append({
                "side": "sell",
                "symbol": symbol,
                "qty": holding.qty,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            selling.add(symbol)
            cooldown_until[symbol] = state.seq + COOLDOWN
            entry_price.pop(symbol, None)
            held_since.pop(symbol, None)

    # Entries: deepest washouts first, only with cash already in hand
    # (sell proceeds from this same reply cannot fund a buy).
    slots = MAX_NAMES - (len(state.positions) - len(selling))
    if slots > 0:
        candidates = []
        for symbol, closes in history.items():
            if symbol in state.positions or symbol in selling:
                continue
            if state.seq < cooldown_until.get(symbol, -1):
                continue
            if len(closes) <= LOOKBACK:
                continue
            change = closes[-1] / closes[-1 - LOOKBACK] - 1.0
            if change <= -DIP:
                candidates.append((change, symbol))
        candidates.sort()
        budget = state.cash
        for _change, symbol in candidates[:slots]:
            notional = state.equity * SIZE_BPS // 10000
            room = state.weight_room(symbol)
            notional = min(notional, room, budget)
            if notional < 2_000_000:  # below $2, not worth the fees
                continue
            impact = state.impact_bps(symbol, notional)
            if impact is not None and impact > 60:
                continue  # thin pool: impact would eat the bounce
            orders.append({
                "side": "buy",
                "symbol": symbol,
                "notional_quote_units": notional,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            budget -= notional
            entry_price[symbol] = history[symbol][-1]
            held_since[symbol] = state.seq

    return orders[:16]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
