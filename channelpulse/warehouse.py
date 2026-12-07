"""Retail star schema and reconciliation checks."""
import duckdb
import numpy as np
import pandas as pd

TX = ["household_id","store_id","basket_id","product_id","quantity","sales_value","retail_disc","coupon_disc","coupon_match_disc","week"]
PROD = ["product_id","department","product_category","brand"]

def prepare(tx, products):
    if not set(TX).issubset(tx) or not set(PROD).issubset(products):
        raise ValueError("Unexpected source schema")
    f=tx[TX].copy()
    p=products[PROD].copy()
    for c in ["household_id","store_id","basket_id","product_id"]:
        f[c]=f[c].astype("string")
    p.product_id=p.product_id.astype("string")
    if p.product_id.isna().any() or p.product_id.duplicated().any():
        raise ValueError("Product dimension must have unique non-null keys")
    for c in TX[4:]:
        f[c]=pd.to_numeric(f[c],errors="coerce")
    valid=f[TX].notna().all(axis=1)&(f.quantity>0)&(f.sales_value>=0)&f.week.between(1,52)&(f.week%1==0)
    # Source receipt lines do not have a unique line ID: do not deduplicate identical purchases.
    clean=f.loc[valid].copy()
    if clean.empty:
        raise ValueError("No valid positive-volume sale lines")
    # Normalize discount magnitude, but do not claim reconstructed manufacturer gross sales.
    clean["retail_discount"]=clean.retail_disc.abs()
    clean["pre_retail_discount_proxy"]=clean.sales_value+clean.retail_discount
    clean["period"]=np.where(clean.week<=26,"H1","H2")
    clean["week"]=clean.week.astype(int)
    p[["department","product_category","brand"]]=p[["department","product_category","brand"]].astype("string").fillna("Unknown")
    absent=clean.loc[~clean.product_id.isin(p.product_id),"product_id"].unique()
    if len(absent):
        p=pd.concat([p,pd.DataFrame({"product_id":absent,"department":"Unknown","product_category":"Unknown","brand":"Unknown"})],ignore_index=True)
    quality={"source_lines":len(tx),"valid_lines":len(clean),"excluded_lines":int((~valid).sum()),
             "unmatched_product_keys":len(absent),"retail_discount_negative_lines":int((clean.retail_disc<0).sum()),
             "retail_discount_positive_lines":int((clean.retail_disc>0).sum())}
    return clean,p,quality

def build(database, fact, products, market):
    with duckdb.connect(str(database)) as conn:
        conn.register("input_fact",fact)
        conn.register("input_product",products)
        conn.register("input_market",market)
        conn.execute("CREATE OR REPLACE TABLE fact_sales AS SELECT * FROM input_fact")
        conn.execute("CREATE OR REPLACE TABLE dim_product AS SELECT * FROM input_product")
        conn.execute("CREATE OR REPLACE TABLE market_observations AS SELECT * FROM input_market")
        conn.execute("""CREATE OR REPLACE VIEW sales_enriched AS
           SELECT f.*,p.department,p.product_category,p.brand
           FROM fact_sales f JOIN dim_product p USING(product_id)""")
        n,s=conn.execute("SELECT count(*),sum(sales_value) FROM sales_enriched").fetchone()
        if n!=len(fact) or not np.isclose(s,fact.sales_value.sum()):
            raise ValueError("Star schema join failed reconciliation")

def query(database, sql):
    with duckdb.connect(str(database), read_only=True) as conn:
        return conn.execute(sql).df()

# Keep the volume bridge within grocery-oriented departments. Fuel and miscellaneous
# have incompatible source quantity scales. Recorded quantities still mix package sizes;
# they are not kilograms or standardized consumer units.
GROCERY_DEPARTMENTS = {"GROCERY","FROZEN GROCERY","NUTRITION","PASTRY","MEAT-PCKGD","SEAFOOD-PCKGD"}

def grocery_scope(fact, products):
    keys=products.loc[products.department.str.upper().isin(GROCERY_DEPARTMENTS),"product_id"]
    scoped=fact.loc[fact.product_id.isin(keys)].copy()
    if scoped.empty:
        raise ValueError("No grocery-oriented transactions")
    return scoped
