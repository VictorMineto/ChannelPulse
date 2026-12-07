import numpy as np
import pandas as pd
import pytest
from channelpulse.analytics import pvm,opportunity,retail_analysis
from channelpulse.sources import decode_jsonstat
from channelpulse.warehouse import prepare,build,query

def test_pvm_reconciles():
    x=pd.DataFrame([("a","H1",10,20),("b","H1",20,60),("a","H2",12,36),("c","H2",6,30)],columns=["category","period","units","sales"])
    b=pvm(x)
    assert b["h1_sales"]==80
    assert b["h2_sales"]==66
    assert b["h1_sales"]+b["volume"]+b["mix"]+b["realized_price"]==pytest.approx(66)

def test_price_only():
    b=pvm(pd.DataFrame([("a","H1",10,20),("a","H2",10,30)],columns=["category","period","units","sales"]))
    assert b["realized_price"]==pytest.approx(10)
    assert b["mix"]==pytest.approx(0)
    assert b["volume"]==pytest.approx(0)

def test_jsonstat_sparse():
    data={"id":["geo","time"],"size":[2,2],"dimension":{"geo":{"category":{"index":{"FR":0,"DE":1}}},"time":{"category":{"index":{"2022":0,"2023":1}}}},"value":{"1":3,"2":5},"status":{"1":"p"}}
    d=decode_jsonstat(data)
    assert d.iloc[0].to_dict()=={"geo":"FR","time":"2023","value":3.0,"status":"p"}
    assert d.iloc[1].geo=="DE"

def test_opportunity_missing():
    m=pd.DataFrame([{"country":"FR","sector_code":"I56","year":2022,"turnover_eur_m":10,"enterprises":100},
                    {"country":"FR","sector_code":"I56","year":2023,"turnover_eur_m":12,"enterprises":100},
                    {"country":"DE","sector_code":"I56","year":2023,"turnover_eur_m":15,"enterprises":np.nan}])
    o=opportunity(m)
    assert o.iloc[0].base_scenario_eur==3000
    assert o.iloc[0].turnover_growth==pytest.approx(.2)
    assert pd.isna(o.iloc[1].base_scenario_eur)

def test_warehouse(tmp_path):
    base={"household_id":"1","store_id":"1","basket_id":"1","product_id":"1","quantity":2,"sales_value":4,"retail_disc":-1,"coupon_disc":0,"coupon_match_disc":0,"week":1}
    tx=pd.DataFrame([base,base,{**base,"week":27,"product_id":"2"},{**base,"quantity":-1}])
    p=pd.DataFrame([{"product_id":"1","department":"Grocery","product_category":"Food","brand":"National"}])
    p["brand"]=pd.Categorical([None],categories=["National"])
    fact,dim,q=prepare(tx,p)
    assert dim.loc[dim.product_id=="1","brand"].iloc[0]=="Unknown"
    assert q["valid_lines"]==3 and q["excluded_lines"]==1
    assert q["unmatched_product_keys"]==1
    db=tmp_path/"test.duckdb"
    build(db,fact,dim,pd.DataFrame({"year":[2023]}))
    s,w,c,d,b=retail_analysis(db)
    assert s["sales"]==12 and s["gross_proxy"]==15
    assert c.panel_store_reach.between(0,1).all()
    assert len(query(db,"SELECT * FROM sales_enriched"))==3

def test_duplicate_product_fails():
    p=pd.DataFrame([{"product_id":"1","department":"G","product_category":"A","brand":"B"}]*2)
    from channelpulse.warehouse import TX
    with pytest.raises(ValueError,match="unique"):
        prepare(pd.DataFrame(columns=TX),p)

def test_scope_excludes_fuel_quantities():
    from channelpulse.warehouse import grocery_scope
    fact=pd.DataFrame({"product_id":["1","2"],"quantity":[2,100000]})
    products=pd.DataFrame({"product_id":["1","2"],"department":["GROCERY","FUEL"]})
    assert grocery_scope(fact,products).quantity.sum()==2
