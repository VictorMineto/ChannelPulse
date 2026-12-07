"""Command-line pipeline for the historical public-data study."""
import argparse
import json
from pathlib import Path
import numpy as np
from .sources import retail,market
from .warehouse import prepare,build,grocery_scope,GROCERY_DEPARTMENTS
from .analytics import retail_analysis,opportunity,balanced_bridge
from .visuals import render

def default(value):
    if isinstance(value,np.generic):
        return value.item()
    raise TypeError(type(value).__name__)

def main():
    parser=argparse.ArgumentParser(description="ChannelPulse commercial intelligence")
    parser.add_argument("--data",type=Path,default=Path("data"))
    parser.add_argument("--output",type=Path,default=Path("output"))
    args=parser.parse_args()
    args.data.mkdir(parents=True,exist_ok=True)
    args.output.mkdir(parents=True,exist_ok=True)
    tx,products,retail_prov=retail(args.data)
    observed,raw,market_prov=market(args.data)
    fact,dim,quality=prepare(tx,products)
    fact=grocery_scope(fact,dim)
    quality['out_of_scope_lines']=quality['valid_lines']-len(fact)
    quality['analysis_lines']=len(fact)
    quality['analysis_departments']=sorted(GROCERY_DEPARTMENTS)
    if len(observed)==0 or not {"I56","I55","G4711","G463"}.issubset(set(observed.sector_code)):
        raise ValueError(f"Incomplete market sector coverage: {sorted(observed.sector_code.unique())}")
    db=args.data/"channelpulse.duckdb"
    build(db,fact,dim,observed)
    summary,weekly,cats,dept,bridge=retail_analysis(db)
    opp=opportunity(observed)
    if opp.base_scenario_eur.notna().sum()<10:
        raise ValueError("Insufficient observed enterprise counts")
    for name,table in {"weekly":weekly,"categories":cats,"departments":dept,"market":observed,
                       "market_raw":raw,"opportunities":opp}.items():
        table.to_csv(args.output/f"{name}.csv",index=False)
    payload={"retail":summary,"quality":quality,"pvm":bridge,"pvm_boundary_sensitivity":balanced_bridge(db),
             "market":{"observations":len(observed),"countries":sorted(observed.country.unique().tolist()),
                       "sectors":sorted(observed.sector_code.unique().tolist()),"sized_cells":int(opp.base_scenario_eur.notna().sum())}}
    (args.output/"metrics.json").write_text(json.dumps(payload,indent=2,default=default,allow_nan=False))
    (args.output/"provenance.json").write_text(json.dumps({"retail":retail_prov,"market":market_prov},indent=2))
    render(weekly,dept,bridge,opp,args.output)
    from .deliverables import workbook,deck,findings
    workbook(args.output,weekly,dept,opp,bridge,payload)
    deck(args.output,payload,opp)
    findings(args.output,payload,opp)
    print(json.dumps(payload,indent=2,default=default))

if __name__=="__main__":
    main()
