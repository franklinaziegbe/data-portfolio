# Which Customers Will Order Again? A Repeat-Purchase Model

Predicts which existing customers of an online retailer will place another order in the next 90 days, using
the same 1M+ real transactions as the [cohort retention project](../cohort-retention-pvm/).

**Tools:** Python, pandas, scikit-learn (logistic regression, gradient boosting), matplotlib

## Findings

Tested on a held-out cutoff (Sep 2011, 5,216 customers, 42.8% ordered again):

| Approach | ROC AUC | Top 10% hit rate | Top 20% hit rate |
|---|---|---|---|
| Recency rule (no model) | 0.760 | 75.6% | 73.8% |
| Logistic regression | 0.787 | 91.9% | 82.4% |
| Gradient boosting | 0.794 | 92.7% | 83.8% |

- **The model beats the simple rule where it counts.** 93% of its top 10% came back, compared with 76% for "whoever ordered most recently."
- **It also flags who's slipping away.** Only 12% of the bottom 20% came back, which makes them the group a win-back email should target.
- **Recency and order frequency do most of the work.** Country, tenure and product variety add almost nothing.
- **The ranking holds up, but the probabilities run low.** The model predicted 33% on average against an actual 42.8%. The latest training periods sat around 33%, and the test window was the busy pre-holiday stretch. So use the score to rank customers, not as an exact forecast.
- **New customers are hard to call.** With under 90 days of history, AUC drops to 0.66.

## How it works

1. **Clean** the transactions with `../cohort-retention-pvm/retail.py`. That handles cancellations, duplicates and missing customer IDs.
2. **Snapshot** (`features.py`): for a cutoff date, build one row per customer from history *before* the cutoff (recency, frequency, spend, recent activity, product variety, country). The label is whether they ordered in the 90 days *after*.
3. **Split by time, not at random.** Train on six quarterly cutoffs (Mar 2010 to Jun 2011) and tune on the last one. Test once on Sep 2011. A random split would put the same customer on both sides and make the scores look better than they really are.
4. **Compare** against a no-model baseline, then check calibration and feature importance (permutation importance on the test set).

## Run it

```bash
pip install -r ../requirements.txt
python ../cohort-retention-pvm/download_data.py   # real data; otherwise a synthetic sample is used
jupyter notebook analysis.ipynb
```

## Limitations

- All results come from a single test period. A spring cutoff could look different, especially for calibration.
- Many customers are wholesalers, so "ordering again" is closer to a reorder cycle than to a shopper coming back.
- Customers without an ID (about 23% of rows) are excluded.
