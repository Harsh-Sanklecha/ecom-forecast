# app/agent_core.py
from typing import Dict, Any, List
import pandas as pd
import math
from datetime import datetime, timedelta

# forecasting logic
def run_36_month_forecast(start_month: str, assumptions: Dict[str,Any], marketing_plan: List[float]=None):
    """
    assumptions: dict with keys:
      - start_total_customers (int)
      - baseline_marketing (float)
      - starting_cac (float)
      - starting_aov (float)
      - starting_avg_orders (float)
      - churn_rate (monthly fraction)
      - aov_monthly_growth (fraction)
      - avg_orders_monthly_growth (fraction)
    marketing_plan: optional list of length 36 overriding baseline marketing per month
    Returns: pandas DataFrame with months and computed fields
    """
    months = []
    start_date = pd.to_datetime(start_month)
    tc = int(assumptions.get("start_total_customers", 0))
    cac = float(assumptions.get("starting_cac", 100.0))
    aov = float(assumptions.get("starting_aov", 100.0))
    avg_orders = float(assumptions.get("starting_avg_orders", 1.0))
    churn = float(assumptions.get("churn_rate", 0.02))
    aov_growth = float(assumptions.get("aov_monthly_growth", 0.0))
    avg_orders_growth = float(assumptions.get("avg_orders_monthly_growth", 0.0))
    baseline_marketing = float(assumptions.get("baseline_marketing", 1000.0))

    for t in range(36):
        mdate = (start_date + pd.DateOffset(months=t)).normalize()
        marketing = marketing_plan[t] if marketing_plan and t < len(marketing_plan) else baseline_marketing
        # Avoid division by zero:
        new_customers = 0
        if cac > 0:
            new_customers = int(round(marketing / cac))
        churned = int(round(tc * churn))
        tc = max(0, tc + new_customers - churned)
        avg_orders = avg_orders * (1 + avg_orders_growth)
        aov = aov * (1 + aov_growth)
        gmv = tc * avg_orders * aov
        months.append({
            "month_start": mdate.strftime("%Y-%m-%d"),
            "marketing": marketing,
            "cac": cac,
            "new_customers": new_customers,
            "churned": churned,
            "total_customers": tc,
            "avg_orders": avg_orders,
            "aov": aov,
            "gmv": gmv
        })
        # optionally decay/increase CAC or other dynamics as hooks
        # cac = cac * 1.0  # no change by default
    df = pd.DataFrame(months)
    return df

# Agent orchestration to "gather" required variables:
def agent_prepare_assumptions(retrieved_docs: List[Dict], user_inputs: Dict[str,Any]):
    """
    - retrieved_docs: list of dicts returned by Chroma containing 'documents', 'metadatas' etc
    - user_inputs: any direct user-provided overrides
    Purpose: compose final assumptions dict, mark missing keys
    """
    keys = ["start_total_customers","baseline_marketing","starting_cac","starting_aov","starting_avg_orders","churn_rate","aov_monthly_growth","avg_orders_monthly_growth"]
    assumptions = {}
    Src = {}
    # populate from retrieved metadata docs first (high priority)
    for doc in retrieved_docs:
        # chroma query returns nested lists; adapt based on your query result shape
        meta = doc.get("metadata") or {}
        # example: node stored as metadata with 'id' and 'default_prior'
        if isinstance(meta, dict):
            for k in keys:
                if k in meta and k not in assumptions:
                    assumptions[k] = meta[k]
                    Src[k] = {"source":"kg_node","id":meta.get("id")}
    # override with user inputs
    for k,v in (user_inputs or {}).items():
        if v is not None:
            assumptions[k] = v
            Src[k] = {"source":"user_override"}

    # identify missing
    missing = [k for k in keys if k not in assumptions]
    return assumptions, missing, Src
