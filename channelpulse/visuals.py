"""Consistent, publication-ready figures from computed aggregates."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

NAVY="#17354A"
TEAL="#007F86"
ORANGE="#BD693B"
GRAY="#607485"
BG="#F4F7FA"

def setup(title,subtitle,size=(11,5.5)):
    fig,ax=plt.subplots(figsize=size)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    fig.text(.075,.95,"CHANNELPULSE  /  COMMERCIAL INTELLIGENCE",color=TEAL,fontsize=10,weight="bold")
    fig.text(.075,.885,title,color=NAVY,fontsize=20,weight="bold")
    fig.text(.075,.835,subtitle,color=GRAY,fontsize=11)
    fig.subplots_adjust(left=.11,right=.94,bottom=.15,top=.75)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.spines["bottom"].set_color("#CED9E1")
    ax.tick_params(colors=GRAY,length=0)
    ax.grid(axis="y",alpha=.22)
    ax.set_axisbelow(True)
    return fig,ax

def save(fig,out,name,footer):
    fig.text(.075,.04,footer,color=GRAY,fontsize=9)
    fig.savefig(Path(out)/name,dpi=160,facecolor=BG)
    plt.close(fig)

def render(weekly,dept,bridge,opportunities,out):
    fig,ax=setup("Grocery-oriented retail performance across 52 weeks","Observed retailer sales in USD; separate from European market statistics.")
    ax.plot(weekly.week,weekly.sales/1000,color=TEAL,lw=2.4)
    ax.fill_between(weekly.week,weekly.sales/1000,alpha=.12,color=TEAL)
    ax.axvline(26.5,ls="--",color=GRAY,lw=1)
    ax.text(13,.95,"H1",transform=ax.get_xaxis_transform(),ha="center",color=GRAY)
    ax.text(40,.95,"H2",transform=ax.get_xaxis_transform(),ha="center",color=GRAY)
    ax.set(xlabel="Study week",ylabel="Retail sales (USD thousands)")
    save(fig,out,"retail-trends.png","Source: 84.51° Complete Journey; six selected grocery-oriented departments, weeks 1–52.")

    fig,ax=setup("What drove the change in sales?","Exact sequential price-volume-mix bridge from H1 to H2.")
    vals=np.array([bridge[k] for k in ["h1_sales","volume","mix","realized_price","h2_sales"]])/1e6
    pos=vals[0]
    for i,val in enumerate(vals):
        if i in (0,4):
            bottom,height,col=0,val,NAVY
        else:
            bottom,height,col=min(pos,pos+val),abs(val),TEAL if val>=0 else ORANGE
        ax.bar(i,height,bottom=bottom,color=col,width=.64,zorder=3)
        top=bottom+height
        ax.annotate(f"{val:+.3f}" if i in (1,2,3) else f"{val:.3f}",(i,top),xytext=(0,8),textcoords="offset points",ha="center",color=col,weight="bold")
        if i<4:
            level=val if i==0 else pos+val
            ax.plot([i+.32,i+1-.32],[level,level],color=GRAY,ls=":",lw=1)
            pos=level
    ax.set_xticks(range(5),["H1","Volume","Mix","Realized price","H2"])
    ax.set_ylabel("Retail sales (USD millions)")
    ax.set_ylim(0,max(vals[0],vals[-1],*(np.cumsum(vals[:4]))) * 1.18)
    save(fig,out,"growth-bridge.png","Effects reconcile exactly; realized price includes promotions and within-category product mix.")

    top=dept.groupby("department").sales.sum().nlargest(8).index
    d=dept[dept.department.isin(top)].pivot(index="department",columns="period",values="sales").fillna(0).reindex(top[::-1])
    fig,ax=setup("Category contribution to retail performance","Six grocery-oriented departments, selected to exclude incompatible fuel quantities.",(11,6.3))
    fig.subplots_adjust(left=.28,top=.75)
    y=np.arange(len(d))
    ax.barh(y-.17,d.get("H1",0)/1000,height=.3,color="#91A9BC",label="H1")
    ax.barh(y+.17,d.get("H2",0)/1000,height=.3,color=TEAL,label="H2")
    ax.set_yticks(y,[str(s).title() for s in d.index],fontsize=9)
    ax.set_xlabel("Retail sales (USD thousands)")
    ax.grid(axis="x",alpha=.2);ax.grid(axis="y",visible=False)
    ax.legend(frameon=False,loc="lower right")
    save(fig,out,"category-performance.png","Source quantity is not standardized for package size; departments are not Ferrero categories.")

    o=opportunities.dropna(subset=["base_scenario_eur"]).head(10).iloc[::-1]
    fig,ax=setup("Screening potential distribution opportunities","Illustrative annual revenue scenarios based on 2023 enterprise counts.",(12,6.5))
    fig.subplots_adjust(left=.29,top=.75)
    labels=o.country+" / "+o.sector_code
    y=np.arange(len(o))
    lo=o.low_scenario_eur/1e6; hi=o.high_scenario_eur/1e6; base=o.base_scenario_eur/1e6
    ax.hlines(y,lo,hi,color="#A9BDCB",linewidth=5,label="Low–high scenario")
    ax.scatter(base,y,color=TEAL,s=65,zorder=4,label="Base scenario")
    ax.set_yticks(y,labels)
    ax.set_xlabel("Illustrative annual revenue (EUR millions)")
    ax.grid(axis="x",alpha=.2);ax.grid(axis="y",visible=False)
    ax.legend(frameon=False,loc="lower right")
    save(fig,out,"market-opportunities.png","Eurostat SBS; enterprise counts are account proxies, not stores. Assumptions: 1/3/5% × €500/1,000/1,500.")

    x=opportunities.dropna(subset=["turnover_growth","turnover_eur_m","enterprises"])
    fig,ax=setup("European channel context","2023 sector turnover versus 2022–2023 nominal growth; size reflects enterprise count.")
    for sec,g in x.groupby("sector_code"):
        ax.scatter(g.turnover_eur_m/1000,100*g.turnover_growth,s=20+180*g.enterprises/max(x.enterprises.max(),1),alpha=.7,label=sec)
    for _,r in x.nlargest(6,"turnover_eur_m").iterrows():
        ax.annotate(r.country+" "+r.sector_code,(r.turnover_eur_m/1000,100*r.turnover_growth),fontsize=8,xytext=(4,4),textcoords="offset points")
    ax.axhline(0,color=GRAY,lw=.8);ax.set(xlabel="Sector net turnover (EUR billions)",ylabel="Nominal growth (%)")
    ax.legend(frameon=False,ncol=4,fontsize=9,loc="best")
    save(fig,out,"market-context.png","Eurostat sbs_ovw_act; sector turnover includes non-confectionery activity and is not brand addressable market.")
