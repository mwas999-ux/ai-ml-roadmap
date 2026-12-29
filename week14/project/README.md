# Week 14: sentiment-enhanced EUR/USD signal

```
Test days: 58 (2026-10-05 to 2026-12-24), cost 1.0 pip per trade

                   trades  right  win_%  pips
Price alone            58     27   46.6  -202
Price + news veto      42     19   45.2  -201
News alone             30     14   46.7  -197

Days vetoed by news: 16
Random vetoes did as well: 6433 of 10,000
```

## Method
Google News headlines, main-subject filter, FinBERT, dollar news flipped. Price signal is the Week 13 walk-forward XGBoost model.

## Limits
- Small sample, about 3 months.
- Many headlines have a date but no real time, so they are used a day late.
- Broker day opening time is assumed.
- Headline sources differ from the live FXStreet collector.
- FinBERT judges tone, not currency direction, and makes mistakes.
- Study project, not trading advice.
