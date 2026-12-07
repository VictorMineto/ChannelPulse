# ChannelPulse

**FMCG Sales & Market Intelligence**

ChannelPulse is an end-to-end business intelligence project designed around the commercial decisions faced by international consumer goods companies. It combines retail receipt-level analysis with European market statistics to explain sales performance, identify the drivers of growth, assess distribution-channel opportunities and turn complex data into management-ready recommendations.

The study answers two complementary questions: **what drives observed retail revenue, and which offline channel-sector segments merit further commercial investigation?** The pipeline combines Python, SQL, DuckDB, financial KPI reconciliation, scenario modelling and automated Excel and PowerPoint reporting. It deliberately separates observed data from assumptions rather than presenting hypothetical sales as company results.

| Source transactions | In-scope receipt lines | Observed retail sales | European markets |
|:---:|:---:|:---:|:---:|
| **1,469,307** | **1,019,033** | **$2.66M** | **7** |
| Complete Journey | Six grocery-oriented departments | Retailer-reported USD | 28 country-sector opportunities |

[Excel report](docs/results/Commercial_Report.xlsx) · [Management briefing](docs/results/Management_Briefing.pptx) · [Power BI implementation kit](powerbi/README.md) · [Full findings](docs/results/FINDINGS.md)

---

## 1. Data and architecture

![ChannelPulse architecture](docs/pipeline.svg)

| Evidence layer | Source | Grain and scope |
|---|---|---|
| Retail performance | [84.51° Complete Journey](https://bradleyboehmke.github.io/completejourney/reference/get_transactions.html) | US grocery retail receipt lines, weeks 1–52; USD |
| Market context | [Eurostat SBS](https://ec.europa.eu/eurostat/databrowser/product/page/SBS_OVW_ACT) | Country × NACE sector × year; 2022 and 2023; EUR |

**Data quality.** The pipeline loads 1,469,307 transaction lines, excludes 33,601 invalid or out-of-period lines and restricts the analysis to six grocery-oriented departments (grocery, frozen grocery, nutrition, pastry, packaged meat and packaged seafood), excluding a further 416,673 lines. Fuel and miscellaneous quantities have incompatible source scales and are therefore outside the analytical scope. Remaining quantities are recorded purchase quantities, not standardized physical volumes. The retail star schema reconciles joined receipt counts and sales with the fact table.

The Eurostat layer covers France, Germany, Italy, Spain, the Netherlands, Belgium and Luxembourg. It remains separate from the US retail facts: the currencies, population and data grain differ.

## 2. Retail performance

### 2.1 Executive KPIs

| Indicator | Observed result |
|---|---:|
| Retailer-reported sales | $2,662,294 |
| Pre-retailer-discount proxy | $3,204,523 |
| Retailer loyalty discount magnitude | $542,229 |
| Discount / pre-discount proxy | 16.9% |
| Recorded purchase quantities | 1,364,345 |
| Baskets | 122,651 |
| Households | 2,461 |
| Active in-scope panel stores | 413 |

The pre-discount proxy adds source retailer loyalty discounts to reported retail sales. It is not manufacturer Gross Sales, and retailer sales are not manufacturer Net Sales.

![Weekly retail performance](docs/results/retail-trends.png)

*Figure 1. Observed weekly retail sales. Week 1 is unusually low, motivating the boundary sensitivity check below.*

### 2.2 Price-volume-mix decomposition

![Price-volume-mix growth bridge](docs/results/growth-bridge.png)

*Figure 2. Exact sequential bridge from H1 to H2; USD millions.*

| Growth component | Weeks 1–26 vs 27–52 | Sensitivity: weeks 2–26 vs 27–51 |
|---|---:|---:|
| Starting sales | $1,298,464 | $1,291,659 |
| Volume effect | +$48,871 | −$4,938 |
| Mix effect | +$10,807 | +$8,939 |
| Realized price effect | +$5,689 | +$3,574 |
| Ending sales | $1,363,830 | $1,299,233 |
| **Growth** | **+5.03%** | **+0.59%** |

The bridge holds the starting weighted realized price constant for the volume effect, applies the change in category shares at starting category prices, then accounts for changes in realized category revenue per unit. The effects reconcile exactly to the sales difference. Realized price incorporates promotions and within-category mix; it is not a pure list-price change.

**Commercial interpretation:** the apparent growth of 5.03% falls to 0.59% when using two equal 25-week windows that omit the boundary weeks. The volume contribution also changes sign. It would be premature to attribute the raw difference to underlying commercial expansion without validating period coverage and seasonality.

### 2.3 Category and distribution indicators

![Category performance](docs/results/category-performance.png)

*Figure 3. Department-level sales comparison for the selected retail scope.*

The [category output](docs/results/categories.csv) includes sales, purchase quantities, discount magnitude and panel-store reach at category/period grain. Panel-store reach is the number of stores with observed category sales divided by all active in-scope panel stores in the same period. It is a panel proxy, not market-wide numeric or weighted distribution.

## 3. Offline channel market intelligence

The European analysis uses four non-overlapping NACE activities as broad proxies for relevant distribution-channel sectors:

| NACE Rev. 2 | Sector | Commercial relevance |
|---|---|---|
| I56 | Food and beverage services | Foodservice, restaurants, cafés, QSR |
| I55 | Accommodation | Hospitality / HoReCa |
| G4711 | Food-oriented non-specialised retail | Food retail and convenience context |
| G463 | Food, beverage and tobacco wholesale | Wholesalers and distributor context |

![European sector benchmark](docs/results/market-context.png)

*Figure 4. 2023 sector turnover versus 2022–2023 nominal turnover growth. Bubble size reflects enterprise count.*

### 3.1 Opportunity sizing

Annual scenario revenue is computed as **observed enterprise count × assumed account penetration × assumed annual sales per captured account**. The inputs are editable in the Excel workbook.

| Scenario | Account penetration | Annual sales/account |
|---|---:|---:|
| Low | 1% | €500 |
| Base | 3% | €1,000 |
| High | 5% | €1,500 |

![Opportunity screening scenario ranges](docs/results/market-opportunities.png)

*Figure 5. Ten largest illustrative opportunities under common assumptions. I56 = foodservice, I55 = accommodation, G463 = wholesale.*

| Market / sector | Enterprises (2023) | Sector turnover growth | Illustrative base scenario |
|---|---:|---:|---:|
| Italy / Foodservice | 269,338 | +15.0% | €8.08M |
| Spain / Foodservice | 262,987 | +11.0% | €7.89M |
| France / Foodservice | 233,453 | +11.1% | €7.00M |
| Germany / Foodservice | 185,065 | +13.9% | €5.55M |
| Netherlands / Foodservice | 70,505 | +12.9% | €2.12M |

These are scenario calculations, not predicted revenue. With identical assumptions, the ranking is driven by enterprise count; the turnover growth benchmark offers a separate signal. Enterprise counts are not individual outlets, and sector turnover includes unrelated product activity. The figures do not represent Ferrero's addressable market.

## 4. Management recommendations

| Finding | Recommended action |
|---|---|
| Raw retail growth is sensitive to boundary coverage | Introduce comparable-week reporting and validate seasonality before drawing growth conclusions. |
| Foodservice has the largest account-count opportunities under common assumptions | Start with Italy, Spain and France; validate eligible accounts, assortment fit and distributor access. |
| Wholesale has a different account structure from foodservice | Model direct versus distributor economics separately; include margin, coverage, cost-to-serve and customer investment. |
| Different source scopes prevent direct market-sales comparisons | Establish standardized country and channel definitions before consolidating internal commercial reporting. |

## 5. Management deliverables

| Deliverable | What it contains |
|---|---|
| [Commercial_Report.xlsx](docs/results/Commercial_Report.xlsx) | Six Excel sheets, filterable KPI tables, sales trend chart, formulas, two growth bridges and editable market scenarios |
| [Management_Briefing.pptx](docs/results/Management_Briefing.pptx) | Seven-slide executive presentation with measured charts and recommended next steps |
| [Power BI kit](powerbi/README.md) | Aggregate CSVs, DAX measures, Power Query function and three-page report specification |
| [Findings and metrics](docs/results/FINDINGS.md) | Detailed output and interpretation; [machine-readable metrics](docs/results/metrics.json) |
| [SQL queries](sql/commercial_metrics.sql) | Sales, discount, category reach and market indicators |

A native Power BI .pbix file is not included because Power BI Desktop is required to build and validate it. No proprietary company data are used.

## 6. Reproducibility

Python 3.10+ and internet access to the public data sources.

```bash
git clone https://github.com/VictorMineto/ChannelPulse.git
cd ChannelPulse
pip install -e ".[dev]"
pytest -q
channelpulse
```

The pipeline generates all report files in `output/`. Raw source downloads and the local DuckDB database remain in `data/`. The retail source is pinned to a Git revision, source files are hashed, and Eurostat response flags are preserved. See the [data provenance](docs/results/provenance.json) and [successful full execution](https://github.com/VictorMineto/ChannelPulse/actions/runs/47821669507).

```text
channelpulse/       Ingestion, warehouse, commercial analytics, visuals, reports
sql/                Reusable KPI queries
powerbi/            DAX measures, Power Query and report design
tests/              Data-quality and financial-reconciliation tests
docs/results/       Measured results, charts, Excel and PowerPoint
.github/workflows/  Automated public-data execution
```

**Stack:** Python, SQL, DuckDB, pandas, NumPy, Matplotlib, Excel, PowerPoint, DAX, Power Query, pytest.

Independent portfolio case study developed with AI assistance; not affiliated with Ferrero or the data providers.
