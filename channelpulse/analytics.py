"""Observed retail metrics, exact PVM bridge, and explicitly hypothetical market sizing."""
import numpy as np
import pandas as pd
from .warehouse import query

def pvm(frame):
    """Sequential exact bridge: volume at H1 average price, mix at H1 prices, then price.
    New/discontinued categories use the observed price in their available period.
    Prices are realized revenue per unit; price effect includes promotion and within-category mix.
    """
    g=frame.groupby(["category","period"])[["units","sales"]].sum().unstack(fill_value=0)
    q0=g["units"].get("H1",pd.Series(0.,index=g.index)).astype(float)
    q1=g["units"].get("H2",pd.Series(0.,index=g.index)).astype(float)
    s0=g["sales"].get("H1",pd.Series(0.,index=g.index)).astype(float)
    s1=g["sales"].get("H2",pd.Series(0.,index=g.index)).astype(float)
    if q0.sum()<=0 or q1.sum()<=0:
        raise ValueError("Both periods require positive volume")
    p0=s0.div(q0.replace(0,np.nan))
    p1=s1.div(q1.replace(0,np.nan))
    p0=p0.fillna(p1).fillna(0)
    p1=p1.fillna(p0)
    total0,total1=q0.sum(),q1.sum()
    w0,w1=q0/total0,q1/total1
    volume=(total1-total0)*(w0*p0).sum()
    mix=total1*((w1-w0)*p0).sum()
    price=total1*(w1*(p1-p0)).sum()
    out={"h1_sales":float(s0.sum()),"volume":float(volume),"mix":float(mix),
         "realized_price":float(price),"h2_sales":float(s1.sum())}
    if not np.isclose(out["h1_sales"]+volume+mix+price,out["h2_sales"],atol=1e-6):
        raise ValueError("PVM bridge does not reconcile")
    return out

def retail_analysis(db):
    summary=query(db,"""SELECT count(*) AS lines, count(DISTINCT basket_id) AS baskets,
         count(DISTINCT household_id) AS households, count(DISTINCT store_id) AS stores,
         sum(quantity) AS units, sum(sales_value) AS sales,
         sum(retail_discount) AS retail_discount,
         sum(pre_retail_discount_proxy) AS gross_proxy FROM fact_sales""").iloc[0].to_dict()
    weekly=query(db,"""SELECT week,period,sum(quantity) AS units,sum(sales_value) AS sales,
         sum(retail_discount) AS retail_discount,sum(pre_retail_discount_proxy) AS gross_proxy,
         count(DISTINCT basket_id) AS baskets,count(DISTINCT store_id) AS active_stores
         FROM fact_sales GROUP BY week,period ORDER BY week""")
    cats=query(db,"""SELECT department,product_category,period,sum(quantity) AS units,
         sum(sales_value) AS sales,sum(retail_discount) AS retail_discount,
         count(DISTINCT store_id) AS stores FROM sales_enriched
         GROUP BY department,product_category,period ORDER BY department,product_category,period""")
    cats["category"]=cats.department+" / "+cats.product_category
    # Comparable denominator: all observed selling stores in the same half-year.
    universe=query(db,"SELECT period,count(DISTINCT store_id) AS panel_stores FROM fact_sales GROUP BY period")
    cats=cats.merge(universe,on="period",validate="many_to_one")
    cats["panel_store_reach"]=cats.stores/cats.panel_stores
    dept=query(db,"""SELECT department,period,sum(sales_value) AS sales,
        sum(quantity) AS units,sum(retail_discount) AS retail_discount
        FROM sales_enriched GROUP BY department,period ORDER BY department,period""")
    return summary,weekly,cats,dept,pvm(cats)

def opportunity(market, penetration=(.01,.03,.05), annual_sales_per_account=(500,1000,1500)):
    """Count of enterprises is a proxy for possible accounts, not outlet counts or brand TAM."""
    latest=market[market.year==2023].copy()
    prior=market[market.year==2022][["country","sector_code","turnover_eur_m"]].rename(columns={"turnover_eur_m":"prior_turnover_eur_m"})
    x=latest.merge(prior,on=["country","sector_code"],how="left",validate="one_to_one")
    x["turnover_growth"]=x.turnover_eur_m/x.prior_turnover_eur_m.replace(0,np.nan)-1
    x["turnover_per_enterprise_eur"]=x.turnover_eur_m*1e6/x.enterprises.replace(0,np.nan)
    for name,p,r in zip(["low","base","high"],penetration,annual_sales_per_account):
        x[name+"_penetration"]=p
        x[name+"_annual_sales_per_account_eur"]=r
        x[name+"_scenario_eur"]=x.enterprises*p*r
    return x.sort_values("base_scenario_eur",ascending=False,na_position="last").reset_index(drop=True)

def balanced_bridge(db):
    """Boundary sensitivity: equal 25-week windows, excluding weeks 1 and 52."""
    frame=query(db,"""SELECT department,product_category,period,sum(quantity) AS units,
        sum(sales_value) AS sales FROM sales_enriched WHERE week BETWEEN 2 AND 51
        GROUP BY department,product_category,period""")
    frame["category"]=frame.department+" / "+frame.product_category
    return pvm(frame)
