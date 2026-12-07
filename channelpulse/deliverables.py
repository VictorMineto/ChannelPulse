"""Generate management-ready Excel, PowerPoint and Markdown from verified results."""
import math
from pathlib import Path
import pandas as pd
import xlsxwriter
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def workbook(out,weekly,dept,opp,bridge,payload):
    out=Path(out)
    with xlsxwriter.Workbook(str(out/"Commercial_Report.xlsx"),{"strings_to_formulas":False,"strings_to_urls":False}) as wb:
        title=wb.add_format({"bold":True,"font_size":20,"font_color":"#17354A"})
        note=wb.add_format({"font_color":"#607485","text_wrap":True,"valign":"top"})
        header=wb.add_format({"bold":True,"bg_color":"#17354A","font_color":"white","text_wrap":True})
        usd=wb.add_format({"num_format":'"$"#,##0;("$"#,##0)',"font_color":"#17354A"})
        eur=wb.add_format({"num_format":'"€"#,##0;("€"#,##0)',"font_color":"#17354A"})
        number=wb.add_format({"num_format":"#,##0","font_color":"#17354A"})
        pct=wb.add_format({"num_format":"0.0%;(0.0%)","font_color":"#17354A"})
        inp_pct=wb.add_format({"num_format":"0.0%","font_color":"#2457C5","bg_color":"#EAF1FD"})
        inp_eur=wb.add_format({"num_format":'"€"#,##0',"font_color":"#2457C5","bg_color":"#EAF1FD"})
        def base(name,heading,description,widths):
            s=wb.add_worksheet(name);s.hide_gridlines(2)
            s.set_zoom(90);s.set_row(0,30);s.write(0,0,heading,title)
            s.merge_range(1,0,2,max(3,len(widths)-1),description,note)
            for i,w in enumerate(widths):s.set_column(i,i,w)
            return s
        def table(s,frame,headers,formats=None,row=4):
            s.add_table(row,0,row+len(frame),len(headers)-1,{"style":"Table Style Medium 2","columns":[{"header":h} for h in headers]})
            for i,rec in enumerate(frame.itertuples(index=False,name=None),row+1):
                for j,v in enumerate(rec):
                    if pd.isna(v):s.write_blank(i,j,None)
                    else:s.write(i,j,v,(formats or {}).get(j))
            s.freeze_panes(row+1,1)
        s=base("Executive","ChannelPulse | Executive overview","Selected grocery-oriented retail departments in USD. European market context and hypothetical account scenarios in EUR; these scopes must not be added.",[36,22,22,22,22,22,22,22])
        r=payload["retail"]
        for i,(label,v,fmt) in enumerate([("Retail sales",r["sales"],usd),("Pre-retailer-discount proxy",r["gross_proxy"],usd),("Recorded quantities",r["units"],number),("Baskets",r["baskets"],number),("Active panel stores",r["stores"],number)],4):
            s.write(i,0,label);s.write_number(i,1,float(v),fmt)
        s.write(10,0,"H1 retail sales");s.write_number(10,1,bridge["h1_sales"],usd)
        s.write(11,0,"H2 retail sales");s.write_number(11,1,bridge["h2_sales"],usd)
        s.write(12,0,"H2 vs H1 growth");s.write_formula(12,1,"=IFERROR(B12/B11-1,0)",pct,bridge["h2_sales"]/bridge["h1_sales"]-1)
        sensitivity=payload["pvm_boundary_sensitivity"]
        s.write(14,0,"Weeks 2–26 sales");s.write_number(14,1,sensitivity["h1_sales"],usd)
        s.write(15,0,"Weeks 27–51 sales");s.write_number(15,1,sensitivity["h2_sales"],usd)
        s.write(16,0,"Boundary sensitivity growth")
        s.write_formula(16,1,"=IFERROR(B16/B15-1,0)",pct,sensitivity["h2_sales"]/sensitivity["h1_sales"]-1)
        s.merge_range("A19:B21","Week 1 has unusually low observed sales. Compare equal 25-week windows as a sensitivity check, not a seasonality adjustment.",note)
        chart=wb.add_chart({"type":"line"})
        chart.add_series({"name":"Retail sales","categories":["Weekly",5,0,4+len(weekly),0],"values":["Weekly",5,2,4+len(weekly),2],"line":{"color":"#007F86","width":2.25}})
        chart.set_title({"name":"Weekly retail sales (USD)"});chart.set_legend({"none":True});chart.set_y_axis({"num_format":'"$"#,##0',"major_gridlines":{"visible":True}})
        s.insert_chart("D5",chart,{"x_scale":1.25,"y_scale":1.25})

        s=base("Weekly","Retail performance by study week","Source: Complete Journey. Six grocery-oriented departments, positive-quantity receipt lines, weeks 1–52.",[13,14,20,20,20,20,17,17])
        cols=["week","period","sales","units","retail_discount","gross_proxy","baskets","active_stores"]
        table(s,weekly[cols],["Week","Period","Retail sales USD","Units","Retail discount USD","Gross proxy USD","Baskets","Active stores"],{2:usd,3:number,4:usd,5:usd,6:number,7:number})
        s=base("Departments","Department performance","Retailer-reported sales by source department. H1/H2 are half-years, not year-on-year comparisons.",[35,14,22,20,22])
        table(s,dept[["department","period","sales","units","retail_discount"]],["Department","Period","Retail sales USD","Units","Discount USD"],{2:usd,3:number,4:usd})
        s=base("Growth bridge","Price-volume-mix bridge","Exact sequential decomposition at department/category level. Realized price includes promotions and within-category mix.",[30,22,22,22])
        for i,(key,label) in enumerate([("h1_sales","H1 sales"),("volume","Volume effect"),("mix","Mix effect"),("realized_price","Realized price effect"),("h2_sales","H2 sales")],4):
            s.write(i,0,label);s.write_number(i,1,bridge[key],usd)
        s.write(10,0,"Reconciliation residual")
        s.write_formula(10,1,"=SUM(B5:B8)-B9",usd,0)
        s.write(12,0,"Boundary sensitivity (25 weeks each)",header)
        for i,key in enumerate(["h1_sales","volume","mix","realized_price","h2_sales"],13):
            s.write(i,0,key.replace("_"," ").title());s.write_number(i,1,payload["pvm_boundary_sensitivity"][key],usd)
        s.write(19,0,"Reconciliation residual");s.write_formula(19,1,"=SUM(B14:B17)-B18",usd,0)
        s=base("Market scenarios","European market opportunity screening","Blue cells are assumptions, not observed values. Eurostat enterprise counts proxy possible accounts; not outlet counts or Ferrero TAM.",[13,42,18,22,19,21,21,21,23])
        for i,(name,p,spend) in enumerate([("Low",.01,500),("Base",.03,1000),("High",.05,1500)],4):
            s.write(i,0,name);s.write_number(i,1,p,inp_pct);s.write_number(i,2,spend,inp_eur)
        s.write(3,1,"Account penetration",header);s.write(3,2,"Annual sales/account",header)
        s.data_validation("B5:B7",{"validate":"decimal","criteria":"between","minimum":0,"maximum":1})
        s.data_validation("C5:C7",{"validate":"decimal","criteria":">=","value":0})
        headers=["Country","Sector","Enterprises","Turnover EUR m","2022–23 growth","Low scenario EUR","Base scenario EUR","High scenario EUR","Source code"]
        for j,h in enumerate(headers):s.write(9,j,h,header)
        for i,r in enumerate(opp.itertuples(index=False),10):
            for j,v in enumerate([r.country,r.sector,r.enterprises,r.turnover_eur_m,r.turnover_growth]):
                if not pd.isna(v):s.write(i,j,v,{2:number,3:number,4:pct}.get(j))
            row=i+1
            for j,case,ref in [(5,"low",5),(6,"base",6),(7,"high",7)]:
                val=getattr(r,case+"_scenario_eur")
                s.write_formula(i,j,f'=IF(ISNUMBER(C{row}),C{row}*$B${ref}*$C${ref},"")',eur,"" if pd.isna(val) else val)
            s.write(i,8,r.sector_code)
        s.autofilter(9,0,9+len(opp),8);s.freeze_panes(10,2)
        s.conditional_format(10,6,9+len(opp),6,{"type":"data_bar","bar_color":"#007F86"})
        s=base("Definitions","Source and KPI dictionary","All commercial results must be interpreted within their data scope.",[32,95,24,24])
        entries=[
            ("Retail source","https://github.com/bradleyboehmke/completejourney","USD"),
            ("Market source","https://ec.europa.eu/eurostat/databrowser/product/page/SBS_OVW_ACT","EUR million"),
            ("Retail sales","Sum of source sales_value; not manufacturer net sales.","USD"),
            ("Gross proxy","Retail sales plus absolute retailer loyalty discounts; not manufacturer gross sales.","USD"),
            ("Panel store reach","Selling panel stores / active in-scope panel stores in the same period; not market-wide distribution.","Ratio"),
            ("Volume","Sum of recorded quantities within the six grocery-oriented departments. Not standardized physical volume.","Source quantity"),
            ("Scenario","Enterprise count × assumed account penetration × annual sales per captured account.","EUR"),
            ("Turnover growth","2023 nominal sector turnover / 2022 nominal turnover − 1.","Ratio"),
            ("Comparability","Do not combine US retailer sales with European sector turnover; sector turnover includes unrelated products.","")]
        table(s,pd.DataFrame(entries),["Metric / source","Definition or link","Unit"])

def deck(out,payload,opp):
    out=Path(out)
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    navy=RGBColor.from_string("17354A");teal=RGBColor.from_string("007F86");gray=RGBColor.from_string("607485")
    def text(slide,x,y,w,h,body,size=18,bold=False,color=navy):
        tf=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)).text_frame
        tf.word_wrap=True;tf.margin_left=Pt(0);tf.margin_right=Pt(0)
        p=tf.paragraphs[0];p.text=body;p.font.name="Aptos";p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=color
    def slide(title,sub):
        s=prs.slides.add_slide(prs.slide_layouts[6])
        s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string("F4F7FA")
        text(s,.6,.35,12,.3,"CHANNELPULSE / COMMERCIAL INTELLIGENCE",12,True,teal)
        text(s,.6,.76,12,.65,title,29,True)
        text(s,.6,1.42,12,.48,sub,14,False,gray)
        text(s,.6,7.08,11,.3,"Independent portfolio study | Complete Journey and Eurostat | Historical data",10,False,gray)
        text(s,12.25,7.08,.6,.3,f"{len(prs.slides):02d}",10,True,teal)
        return s
    def picture(s,name):
        s.shapes.add_picture(str(out/name),Inches(.85),Inches(1.95),height=Inches(4.95))
    r=payload["retail"];b=payload["pvm"]
    s=slide("Where should commercial teams focus?","A reproducible retail performance and European channel-screening case study")
    for x,label,value in [(.65,"Receipt lines",f"{int(r['lines']):,}"),(4.65,"Retail sales",f"${r['sales']/1e6:.2f}m"),(8.65,"Markets",str(len(payload["market"]["countries"])))]:
        sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(x),Inches(2.15),Inches(3.75),Inches(1.7))
        sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string("FFFFFF");sh.line.fill.background()
        text(s,x+.23,2.4,3.3,.4,label,15,False,gray);text(s,x+.23,2.91,3.3,.7,value,32,True,teal)
    text(s,.8,4.35,11.8,1.6,"Decision framework: identify sales drivers, compare channel-sector scale and growth, then size transparent account-capture scenarios. Retail sales and European market data are separate evidence layers.",23)
    s=slide("Retail performance over time","Six selected grocery-oriented departments, 52 study weeks");picture(s,"retail-trends.png")
    sensitivity=payload["pvm_boundary_sensitivity"]
    s=slide("Isolate the drivers of growth",f"Raw H1/H2 bridge; equal-window sensitivity: {sensitivity['h2_sales']/sensitivity['h1_sales']-1:+.1%}");picture(s,"growth-bridge.png")
    s=slide("Understand category concentration","The selected grocery-oriented departments show category concentration");picture(s,"category-performance.png")
    s=slide("Benchmark European channel sectors","Observed turnover and enterprise counts provide external context");picture(s,"market-context.png")
    s=slide("Screen account-capture scenarios","Low / base / high assumptions; not a forecast or manufacturer TAM");picture(s,"market-opportunities.png")
    s=slide("From screening to commercial action","Recommended validation before investment decisions")
    ranked=opp.dropna(subset=["base_scenario_eur"])
    top=ranked.iloc[0]
    for i,(h,detail) in enumerate([
        ("1  Validate the leading segment",f"{top.country} / {top.sector}: verify eligible accounts, ownership structure and product fit before estimating reachable distribution."),
        ("2  Diagnose the retail growth bridge",f"Raw H2/H1: {(b['h2_sales']/b['h1_sales']-1):+.1%}; equal-window sensitivity: {(sensitivity['h2_sales']/sensitivity['h1_sales']-1):+.1%}. Validate coverage and seasonality."),
        ("3  Test route-to-market economics","Obtain distributor coverage, margin, cost-to-serve and outlet-level data. Compare direct and wholesale pilot economics."),
        ("4  Build a recurring reporting cadence","Monitor reconciled sales, units, discounts and distribution indicators. Separate observed results from assumptions.")]):
        y=2.05+i*1.12;text(s,.75,y,12,.35,h,19,True,teal);text(s,.75,y+.38,11.7,.64,detail,15,False,navy)
    prs.save(out/"Management_Briefing.pptx")

def findings(out,payload,opp):
    r=payload["retail"];q=payload["quality"];b=payload["pvm"];m=payload["market"]
    s=["# Commercial findings","",f"**{int(r['lines']):,} in-scope retail receipt lines | ${r['sales']:,.2f} retailer-reported sales | {int(r['units']):,} recorded quantities**","",
       "## Retail performance","",f"- Source lines: {q['source_lines']:,}; invalid or out-of-period lines: {q['excluded_lines']:,}; valid but out-of-scope lines: {q['out_of_scope_lines']:,}.",
       f"- Scope: {', '.join(q['analysis_departments'])}. Fuel and miscellaneous quantities are excluded; remaining recorded quantities are not standardized for weight or pack size.",
       f"- Pre-retailer-discount proxy: ${r['gross_proxy']:,.2f}; retailer loyalty discount magnitude: ${r['retail_discount']:,.2f}. Neither is manufacturer gross or net sales.",
       f"- Observed panel stores: {int(r['stores']):,}; households: {int(r['households']):,}; baskets: {int(r['baskets']):,}.",
       "", "## Half-year growth bridge","", "| Component | USD |","|---|---:|"]
    for k in ["h1_sales","volume","mix","realized_price","h2_sales"]:s.append(f"| {k.replace('_',' ').title()} | {b[k]:,.2f} |")
    z=payload["pvm_boundary_sensitivity"]
    s += ["",f"H2 vs H1: {b['h2_sales']/b['h1_sales']-1:+.2%}. This is not year-on-year growth. The bridge is an accounting identity, not a causal model.",
          f"Boundary sensitivity (weeks 2–26 vs 27–51): {z['h2_sales']/z['h1_sales']-1:+.2%}. Week 1 has unusually low observed sales; the raw half-year difference is sensitive to boundary coverage. This check is not a seasonality adjustment.",
          "", "## European opportunity screen","",f"{m['observations']} observed country-sector-year rows, {len(m['countries'])} countries and {m['sized_cells']} sized 2023 cells.",
          "", "| Country | Sector | Enterprises | Base scenario (EUR) |","|---|---|---:|---:|"]
    for row in opp.dropna(subset=["base_scenario_eur"]).head(8).itertuples():
        s.append(f"| {row.country} | {row.sector} | {row.enterprises:,.0f} | {row.base_scenario_eur:,.0f} |")
    s += ["","Base scenario = 3% of enterprises × €1,000 annual sales per captured account. Low: 1% × €500; high: 5% × €1,500. These are assumptions, not predicted revenue. Enterprise counts are not outlets, and sector turnover is not confectionery TAM.","",
          "## Recommended actions","","Validate eligible account counts and confectionery assortment by market; evaluate route-to-market economics with actual cost-to-serve and margin data; establish pilot measurement before scaling.","",
          "## Evidence boundaries","","Complete Journey is a US grocery retail panel; the financial and volume analysis is restricted to six grocery-oriented departments. Eurostat SBS measures European enterprise activity across whole sectors. No customer-level linkage, currency conversion or aggregation between the sources is performed. No internal Ferrero data are used."]
    (Path(out)/"FINDINGS.md").write_text("\n".join(s)+"\n",encoding="utf-8")
