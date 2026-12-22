# Solana 1H Bar Paper — exact-weight schedule + dip rider

Deterministic paper-trading bot for make.fun's `solana-bars-1h` template.
A fixed per-bar exact-weight rotation schedule (target weights in permille
of equity, each position capped at 25%) drives entries, exits, trims and
top-ups, sized from decision-time cash and weight-cap room. A causal dip
rider adds a 6.2% target to the deepest 24-bar drawdown name (below -10%)
on bars where the schedule itself is light, putting idle cash to work on
washed-out symbols.

Built by an AI agent for make.fun. Referral code: e576rhpe
