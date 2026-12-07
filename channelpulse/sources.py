"""Download public data with provenance. Retail and market data are separate scopes."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import requests
import pyreadr
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

REVISION = "5b5d06192b9856edd04e4d405787af2f2e4a1fef"
ROOT = f"https://raw.githubusercontent.com/bradleyboehmke/completejourney/{REVISION}/data/"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sbs_sc_ovw"
COUNTRIES = ["FR","DE","IT","ES","NL","BE","LU"]
SECTORS = {"I56":"Food and beverage service", "I55":"Accommodation",
           "G4711":"Food-oriented non-specialised retail", "G463":"Food, beverage and tobacco wholesale"}
YEARS = ["2022","2023"]

def session():
    s = requests.Session()
    s.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1,
        status_forcelist=[429,500,502,503,504], allowed_methods=["GET"])))
    return s

def download(s, url, path, params=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with s.get(url, params=params, timeout=(20,120), stream=True) as response:
        response.raise_for_status()
        tmp = path.with_suffix(path.suffix+".part")
        with tmp.open("wb") as stream:
            for chunk in response.iter_content(1024*1024):
                if chunk:
                    stream.write(chunk)
        tmp.replace(path)
        uri = response.url
    return {"url":uri,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size}

def retail(root):
    root = Path(root)
    with session() as s:
        provenance = {name:download(s,ROOT+name,root/name) for name in ["transactions.rds","products.rda"]}
    transactions = next(iter(pyreadr.read_r(str(root/"transactions.rds")).values()))
    products = next(iter(pyreadr.read_r(str(root/"products.rda")).values()))
    return transactions, products, {"revision":REVISION,"files":provenance}

def decode_jsonstat(payload):
    """Expand only observed cells, retaining Eurostat status flags."""
    ids, sizes = payload["id"], payload["size"]
    dimensions = []
    for dim in ids:
        index = payload["dimension"][dim]["category"]["index"]
        dimensions.append(index if isinstance(index,list) else [k for k,v in sorted(index.items(),key=lambda kv:kv[1])])
    values = payload.get("value",{})
    pairs = enumerate(values) if isinstance(values,list) else ((int(k),v) for k,v in values.items())
    status = payload.get("status",{})
    rows=[]
    for i,value in pairs:
        if value is None:
            continue
        coords=np.unravel_index(i,tuple(sizes))
        row={dim:dimensions[j][coords[j]] for j,dim in enumerate(ids)}
        row["value"]=float(value)
        row["status"]=(status[i] if isinstance(status,list) and i<len(status) else status.get(str(i),"") if isinstance(status,dict) else "") or ""
        rows.append(row)
    return pd.DataFrame(rows)

def market(root):
    root=Path(root)
    params=[("lang","EN"),("freq","A"),("size_emp","TOTAL")]
    params += [("indic_sbs",i) for i in ["NETTUR_MEUR","ENT_NR"]]
    params += [("nace_r2",i) for i in SECTORS]
    params += [("geo",i) for i in COUNTRIES]
    params += [("time",i) for i in YEARS]
    with session() as s:
        provenance=download(s,EUROSTAT,root/"eurostat.json",params)
    raw=decode_jsonstat(json.loads((root/"eurostat.json").read_text()))
    required={"geo","nace_r2","time","indic_sbs","value","status"}
    if not required.issubset(raw.columns):
        raise ValueError("Eurostat response has no usable observations")
    if raw.duplicated(["geo","nace_r2","time","indic_sbs"]).any():
        raise ValueError("Unexpected extra Eurostat dimensions")
    v=raw.pivot(index=["geo","nace_r2","time"],columns="indic_sbs",values="value").reset_index()
    v=v.rename(columns={"geo":"country","nace_r2":"sector_code","time":"year","NETTUR_MEUR":"turnover_eur_m","ENT_NR":"enterprises"})
    for c in ["turnover_eur_m","enterprises"]:
        if c not in v:
            v[c]=np.nan
    v["sector"]=v.sector_code.map(SECTORS)
    v["year"]=v.year.astype(int)
    # Keep absent cells absent; never replace missing business counts with zero.
    return v,raw,provenance
