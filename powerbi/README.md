# Power BI implementation kit

The repository provides measured aggregate CSVs, DAX measures and a reproducible report design. A native .pbix file is not included: Power BI Desktop is needed to create and validate that file.

1. Download `docs/results` locally. In Power BI Desktop, Get Data > Text/CSV, import weekly.csv, departments.csv, categories.csv, opportunities.csv and market.csv as Weekly, Departments, Categories, Opportunities and Market.
Alternatively, create a ResultsFolder text parameter and use the provided [Power Query function](import_csv.pq) to load the CSVs.
2. Set week/year to whole number; sales, turnover and scenario values to decimal number; country/sector/period to text; ratios to decimal then percentage formatting. Keep the retail and European external market facts disconnected; no common transaction grain exists.
3. Create measures from measures.dax individually. Do not treat sums of category-store counts as distinct distribution, or add weekly and department sales to each other.
4. Use a disconnected period slicer only where explicitly intended, or independent slicers for each fact table.

## Pages

**Retail executive overview:** Weekly net retailer sales, discount proxy, units, trend by week, H1/H2 change. Cards use Weekly measures; period filters affect the weekly visuals.

**Category performance:** Departments and Categories tables, department sales by period, category panel-store reach at category/period grain. Use a matrix, not a summed reach measure.

**Market opportunity:** country and sector slicers on Opportunities, 2023 enterprise counts, sector turnover, scenario range and growth. Scenario values are hypothetical and in EUR; retail values are observed USD.

## KPI cautions

Source sales_value is not manufacturer Net Sales. Pre-discount proxy is not manufacturer Gross Sales. Panel-store reach is not external distribution. Eurostat enterprise counts are not individual outlets. Use the Excel workbook for interactive editable scenario assumptions.

Suggested palette: #17354A (navy), #007F86 (teal), #BD693B (negative/contrast), #F4F7FA (background).
