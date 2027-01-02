# CRT side test (EUR/USD, 1H range, then 15M range)

**Verdict: no tradable edge found. Apart from a 2-trade sample, every version lost after costs. Do not trade it with real money.**

A separate rule backtest. It is not part of Trading Bot v1.

## Data
MT5 demo bars to 2026-12-31. Trades from 2025-09-03 (where 5M history allows). Cost: 1 pip per trade.

## Rules (entry and management rules fixed before profit results)
- **Setup:** a 1H candle sweeps one side of the previous 1H candle and closes back inside, closing 09:00-17:00 server time.
- **4H trend:** last close past a swing high (up) or swing low (down), 2 candles each side, closed candles only.
- **4H zone:** Week 11 supply/demand rules (indecision candle, first return only). The sweep candle must be the first 1H candle to return.
- **Aggressive entry:** open of the first 5M/15M candle after the sweep closes.
- **FVG entry:** first gap within 3 hours. Cancel if the range end or stop level is reached before entry.
- **Management (on M5):** stop 1 pip past the sweep, half off at 1:1, rest at the range end, close at 00:00 server. Skip if the range end is closer than 1:1. One trade at a time. Stop and target in one candle counts as the stop.

## Results: 1H range (pips after cost)
| Layer | Entry | Trades | Win % | Pips | Avg R |
|---|---|---|---|---|---|
| Plain | Aggressive (5M = 15M) | 498 | 33.7 | -702.3 | -0.26 |
| 4H trend | Aggressive | 262 | 36.3 | -282.5 | -0.20 |
| Plain | FVG 5M | 118 | 29.7 | -206.6 | -0.30 |
| 4H trend | FVG 5M | 58 | 31.0 | -96.9 | -0.24 |
| Plain | FVG 15M | 26 | 46.2 | -48.6 | -0.09 |
| 4H trend | FVG 15M | 14 | 35.7 | -59.8 | -0.26 |
| Trend + zone | Aggressive | 3 | 0.0 | -24.3 | -1.18 |
| Trend + zone | FVG 5M and 15M | 0 | | | |

## Second try: 15M range, 5M entry
Same rules and dates, run after seeing the 1H results. Zone first returns are checked on 15M, from March 2024.
Bar fixed before results: money after cost with at least 100 trades. **No version passed.**

| Layer | Entry | Trades | Win % | Pips before cost | Pips after cost | Avg R | Avg stop (pips) |
|---|---|---|---|---|---|---|---|
| Plain | Aggressive | 1585 | 36.7 | +114.3 | -1470.7 | -0.32 | 4.0 |
| Plain | FVG | 63 | 38.1 | +26.4 | -36.6 | -0.22 | 5.7 |
| 4H trend | Aggressive | 867 | 38.2 | +193.7 | -673.3 | -0.29 | 4.0 |
| 4H trend | FVG | 31 | 41.9 | +7.1 | -23.9 | -0.18 | 5.5 |
| Trend + zone | Aggressive | 2 | 50.0 | +13.4 | +11.4 | -0.12 | 10.8 |
| Trend + zone | FVG | 0 | | | | | |

Before cost some versions were slightly above zero (about 0.2 pips a trade at best for the larger samples). A 1-pip cost is far bigger than that, about a quarter of a 4-pip stop. Whether the small gain is more than luck was not tested.

## Limits
- One pair, about 16 months.
- 14 trades or fewer is too few to judge (FVG 15M trend, and the zone layer: 7 setups, 3 trades).
- Order blocks, rejection blocks, breakers, CSD and "high quality" judgement were left out, so this does not test discretionary CRT.
- Bid-price bars; real spread changes and slippage are only covered by the 1-pip cost.

## Run order
`day1/day1.py`, `day1/day1b.py`, `day1/day1c.py`, `day2/day2.py`, `day2/day2b.py`, `day3/day3.py`, `day4/day4.py` (from the repo root, MT5 open for `day1.py`).