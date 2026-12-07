# ChannelPulse

**FMCG Sales & Market Intelligence**

ChannelPulse is a reproducible commercial analytics case study focused on the decisions faced by international FMCG sales and distribution teams. It separates two complementary evidence layers: observed grocery-oriented retail transactions from 84.51° Complete Journey and official European enterprise statistics from Eurostat. The objective is to explain retail sales performance, identify price-volume-mix drivers, compare offline channel-sector opportunities and translate findings into management-ready reporting.

## Analytical scope

| Retail performance | European channel screening |
|---|---|
| Receipt-line sales, units, loyalty discounts, basket and store counts | Foodservice, accommodation, food-oriented retail and wholesale sector context |
| US grocery-oriented retailer sample / USD | FR, DE, IT, ES, NL, BE, LU / EUR |
| H1 vs H2 within the study year | 2022 vs 2023 nominal turnover |
| Exact PVM bridge, category and panel-store reach analysis | Account-capture scenarios with explicit assumptions |

The retail analysis is restricted to grocery, frozen grocery, nutrition, pastry, packaged meat and packaged seafood departments to avoid mixing fuel and other incompatible quantity scales. Recorded quantities are not standardized physical volumes. The data are real public observations, but do not describe Ferrero's internal sales. Enterprise counts are proxies for potential accounts, not outlet counts. Scenario revenue is hypothetical, not a forecast or company TAM. The retailer sales and European market context are never added or joined.

## Architecture

```mermaid
flowchart LR
    A["Complete Journey receipts + products"] --> C["Validation / retail star schema"]
    B["Eurostat SBS"] --> D["JSON-stat decoding / market fact"]
    C --> E["DuckDB / SQL analytics"]
    D --> E
    E --> F["Retail KPIs / PVM / reach"]
    E --> G["Market benchmark / scenario sizing"]
    F --> H["Excel / PowerPoint / figures"]
    G --> H
    F --> I["Power BI import kit"]
    G --> I
```

## Results and deliverables

The [public-data workflow](.github/workflows/report.yml) generates the result bundle, including measured KPI tables, five report figures, Excel reporting and a seven-slide management presentation. Results are published only after successful tests and execution.

- [Power BI implementation kit](powerbi/README.md) (CSV model inputs, DAX and report specification; native PBIX not included)
- [SQL commercial metrics](sql/commercial_metrics.sql)

## Reproduce

Python 3.10+ and internet access to public sources.

```bash
pip install -e ".[dev]"
pytest -q
channelpulse
```

Raw downloads and local DuckDB database remain in `data/`; generated outputs in `output/`. The retail source is pinned to a Git revision and both downloads are hashed for provenance. Eurostat is revised periodically.

Sources: [Complete Journey](https://bradleyboehmke.github.io/completejourney/reference/get_transactions.html), [Eurostat SBS](https://ec.europa.eu/eurostat/databrowser/product/page/SBS_OVW_ACT). This independent case study was developed with AI assistance.
