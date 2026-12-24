"""Zippto Night Owl | aggregate-only dashboard, no external services."""
import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Zippto | Night Owl", page_icon="🌙", layout="wide")
st.markdown("""<style>
.block-container{padding-top:2rem;max-width:1440px}
[data-testid="stMetric"]{border:1px solid #293548;padding:18px;border-radius:16px;background:#111c2e}
[data-testid="stMetricLabel"]{color:#a1b2c7}
.hero{padding:24px 28px;border:1px solid #30435c;border-radius:20px;background:linear-gradient(105deg,#142840,#16243a 65%,#202942);margin-bottom:18px}
.hero h1{font-size:2.7rem;margin:0;color:#f4f8ff}.hero p{color:#b6c7db;margin:8px 0 0}
</style>""", unsafe_allow_html=True)

@st.cache_data
def load():
    return (pd.read_csv(ROOT/"results/daily.csv",parse_dates=["day"]),
            json.loads((ROOT/"results/answers.json").read_text()),
            json.loads((ROOT/"results/audit.json").read_text()))

daily,answers,audit=load()
def ans(n): return pd.DataFrame(answers[f"Q{n:02}"]["rows"])
def money(x): return f"₹{x:,.2f}"
def compact_money(x):
    if abs(x)>=100000: return f"₹{x/100000:,.2f}L"
    if abs(x)>=1000: return f"₹{x/1000:,.2f}k"
    return money(x)
def pct(x): return f"{x:.2f}%"
def ratio(a,b): return a/b if b else 0
def summary(df, group):
    columns=["orders","gmv","refund","net_gmv","on_time_orders","revenue","rider_cost","packaging","fixed_cost","total_cm","store_nights","zero_order_store_nights"]
    out=df.groupby(group,as_index=False)[columns].sum()
    for col,num,scale in [("cm_per_order","total_cm",1),("aov","gmv",1),("on_time_pct","on_time_orders",100),("refund_rate_pct","refund",100)]:
        denom=out.gmv if col=="refund_rate_pct" else out.orders
        out[col]=(out[num]*scale/denom.replace(0,float("nan"))).fillna(0)
    return out
def chart(fig):
    fig.update_layout(template="plotly_dark",paper_bgcolor="#0c1422",plot_bgcolor="#0c1422",margin=dict(l=20,r=20,t=35,b=20),font=dict(color="#c6d5e7"))
    st.plotly_chart(fig,use_container_width=True)
def table(df,**kwargs): st.dataframe(df,hide_index=True,use_container_width=True,**kwargs)

st.markdown('<div class="hero"><h1>ZIPPTO / NIGHT OWL</h1><p>Night delivery intelligence · India AI Open · Official v1.1 challenge data</p></div>',unsafe_allow_html=True)
st.caption("Observed 28 Sep–22 Nov 2026 IST · aggregate historical data, not live operations · INR")
cities=st.sidebar.multiselect("Cities",sorted(daily.city.unique()),default=sorted(daily.city.unique()))
window=st.sidebar.date_input("Launch-period dates",(daily.day.min().date(),daily.day.max().date()),min_value=daily.day.min().date(),max_value=daily.day.max().date())
st.sidebar.caption("Filters affect operating metrics, not official all-cohort answers or experiment.")
if len(window)!=2 or not cities:
    st.warning("Select at least one city and a complete date range."); st.stop()
f=daily[daily.city.isin(cities)&daily.day.between(pd.Timestamp(window[0]),pd.Timestamp(window[1]))]
if f.empty: st.warning("No data for selection."); st.stop()
p=summary(f,"period").set_index("period")
night=p.loc["Night"]; day=p.loc["Day"]
a,b,c,d=st.columns(4)
a.metric("Night orders",f"{int(night.orders):,}",f"{ratio(night.orders,night.orders+day.orders)*100:.2f}% share",delta_color="off")
b.metric("Night CM / order",money(night.cm_per_order),money(night.cm_per_order-day.cm_per_order)+" vs day",delta_color="off")
c.metric("Night on-time",pct(night.on_time_pct),f"{night.on_time_pct-day.on_time_pct:+.2f} pp vs day")
d.metric("Night contribution",compact_money(night.total_cm),help=f"Exact total: {money(night.total_cm)}. L = lakh; k = thousand.")
t1,t2,t3,t4,t5=st.tabs(["Executive overview","City economics","Service & retention","Experiment","12 answers & audit"])
with t1:
    st.subheader("Night volume and unit economics")
    n=summary(f,["day","period"])
    l,r=st.columns(2)
    with l: chart(px.line(n,x="day",y="orders",color="period",color_discrete_map={"Night":"#81a9ff","Day":"#15c998"},title="Delivered orders by date"))
    with r: chart(px.line(n,x="day",y="cm_per_order",color="period",color_discrete_map={"Night":"#81a9ff","Day":"#15c998"},title="Contribution per order (₹)"))
    st.subheader("Decision: targeted pilot, not national rollout")
    st.write("Full-cohort evidence: negative night contribution despite strong repeat and service. Prioritize Bengaluru, test store consolidation and improve refund performance. The decision is a recommendation, not a causal result.")
    st.info("Contribution follows the supplied cost-sheet formula: 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost. Refunds are attributed separately for net GMV and refund rate.")
    table(summary(f,"period")[["period","orders","net_gmv","aov","on_time_pct","cm_per_order","total_cm"]].round(2))
with t2:
    st.subheader("City contribution and break-even")
    cn=summary(f[f.period.eq("Night")],"city")
    cn["base_cm_per_order"]=(cn.total_cm+cn.fixed_cost)/cn.orders.replace(0,float("nan"))
    cn["orders_per_store_night"]=cn.orders/cn.store_nights.replace(0,float("nan"))
    cn["break_even_orders_per_store_night"]=(cn.fixed_cost/cn.store_nights)/cn.base_cm_per_order.where(cn.base_cm_per_order.gt(0))
    l,r=st.columns(2)
    with l: chart(px.bar(cn.sort_values("cm_per_order"),x="city",y="cm_per_order",color="cm_per_order",color_continuous_scale=["#ef6478","#f5bd72","#12c99c"],title="Night CM per delivered order (₹)"))
    with r: chart(px.bar(cn.melt(id_vars="city",value_vars=["orders_per_store_night","break_even_orders_per_store_night"]),x="city",y="value",color="variable",barmode="group",title="Actual vs break-even orders / store-night"))
    table(cn[["city","orders","fixed_cost","cm_per_order","total_cm","orders_per_store_night","break_even_orders_per_store_night"]].round(2))
    st.caption("Break-even assumes unchanged unit variable economics and store-night cost. All eligible store nights included, even zero-order ones.")
    st.subheader("Net GMV by city")
    chart(px.bar(summary(f,"city").sort_values("net_gmv",ascending=False),x="city",y="net_gmv",color_discrete_sequence=["#15c998"]))
with t3:
    st.subheader("Delivery performance")
    k=summary(f,"period")
    l,r=st.columns(2)
    with l: chart(px.bar(k,x="period",y="on_time_pct",color="period",title="On-time delivery (%)"))
    with r: chart(px.bar(k,x="period",y="refund_rate_pct",color="period",title="Refunded GMV (%)"))
    repeat=ans(8).iloc[0]
    st.metric("Night repeat rate · full cohort",pct(repeat.repeat_rate_pct))
    st.caption(f"{int(repeat.repeat_customers):,} of {int(repeat.night_customers):,} unique night customers ordered twice or more. Not city/date-filtered.")
with t4:
    st.subheader("Free delivery experiment · intention to treat")
    exp=ans(12)
    st.metric("Relative night-order lift",pct(exp.loc[exp.experiment_group.eq("free_delivery"),"lift_vs_control_pct"].iloc[0]))
    chart(px.bar(exp,x="experiment_group",y="orders_per_user",color="experiment_group",title="Night orders per assigned user"))
    table(exp.round(4))
    st.warning("Includes every assigned user, even zero-order users. Lift is descriptive without uncertainty estimates or treatment-group profitability analysis; it does not prove incremental profit.")
with t5:
    st.subheader("Reproducible official answer table · unfiltered")
    for i in range(1,13):
        with st.expander(f"Q{i:02} · "+{1:"Clean delivered orders",2:"Ranked city net GMV",3:"Night share",4:"Average order value",5:"On-time delivery",6:"Contribution margin",7:"Worst night city",8:"Night repeat",9:"Refund rates",10:"Duplicate rows",11:"UTC timestamps",12:"Experiment lift"}[i],expanded=i==1):
            table(ans(i).round(4));st.code(answers[f"Q{i:02}"]["sql"],language="sql")
    st.subheader("Cleaning audit")
    table(pd.DataFrame(audit.items(),columns=["metric","value"]))
    st.download_button("Download filtered aggregate CSV",f.to_csv(index=False),"zippto_filtered.csv","text/csv")
    st.download_button("Download all answers + SQL",json.dumps(answers,indent=2),"zippto_answers.json","application/json")
    pdf=ROOT/"report/Zippto_Night_Owl_Report.pdf"
    if pdf.exists(): st.download_button("Download full report + CFO memo",pdf.read_bytes(),pdf.name,"application/pdf")
st.divider()
st.caption("Competition dataset v1.1 · reproducible SQL + Python · AI-assisted development; participant review and independent reproduction required.")
