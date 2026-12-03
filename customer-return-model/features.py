"""Build one row per customer as of a cutoff date, plus whether they bought again afterward."""
import numpy as np
import pandas as pd

FEATURES = [
    "recency_days", "tenure_days", "orders", "total_spend", "avg_order",
    "orders_last_90", "spend_last_90", "products", "orders_per_month", "is_uk",
]


def build_snapshot(df: pd.DataFrame, cutoff, horizon_days: int = 90) -> pd.DataFrame:
    """Features use only transactions before `cutoff`.

    The label `returned` is 1 if the customer places any order in the `horizon_days` after the cutoff.
    Only customers who had bought at least once before the cutoff are included.
    """
    cutoff = pd.Timestamp(cutoff)
    horizon = pd.Timedelta(days=horizon_days)
    past = df[df["invoice_date"] < cutoff]
    future = df[(df["invoice_date"] >= cutoff) & (df["invoice_date"] < cutoff + horizon)]

    orders = (past.groupby(["customer_id", "invoice"])
              .agg(order_date=("invoice_date", "min"), order_value=("revenue", "sum"))
              .reset_index())
    by_cust = orders.groupby("customer_id")

    snap = pd.DataFrame({
        "recency_days": (cutoff - by_cust["order_date"].max()).dt.days,
        "tenure_days": (cutoff - by_cust["order_date"].min()).dt.days,
        "orders": by_cust.size(),
        "total_spend": by_cust["order_value"].sum(),
        "avg_order": by_cust["order_value"].mean(),
    })

    recent = orders[orders["order_date"] >= cutoff - horizon].groupby("customer_id")
    snap["orders_last_90"] = recent.size().reindex(snap.index, fill_value=0)
    snap["spend_last_90"] = recent["order_value"].sum().reindex(snap.index, fill_value=0)
    snap["products"] = past.groupby("customer_id")["stock_code"].nunique()
    # Months active, floored at one so a brand-new customer's rate isn't inflated.
    snap["orders_per_month"] = snap["orders"] / np.maximum(snap["tenure_days"] / 30.4, 1)
    main_country = past.groupby("customer_id")["country"].agg(lambda s: s.mode().iloc[0])
    snap["is_uk"] = (main_country == "United Kingdom").astype(int)

    snap["returned"] = snap.index.isin(future["customer_id"].unique()).astype(int)
    snap["cutoff"] = cutoff
    return snap
