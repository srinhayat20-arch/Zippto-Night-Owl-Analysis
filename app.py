from pathlib import Path
import json
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='Zippto | Night Owl',page_icon='🌙',layout='wide')
st.markdown("""<style>[data-testid="stMetric"]{background:#f2f5f8;border:1px solid #dbe3e9;padding:12px;border-radius:10px;color:#13253b} [data-testid="stMetricLabel"]{color:#13253b} </style>""",unsafe_allow_html=True)
@st.cache_data
def load():
 return pd.read_parquet(ROOT/'data/orders_clean.parquet')
data=load()
st.title("Zippto | Night Owl")
st.caption("India • 16 weeks • All figures in INR • Launch: 28 Sep 2026")
with st.sidebar:
 st.header("Explore orders")
 period=st.radio("Period",["Since launch","All 16 weeks","Pre-launch"])
 city=st.multiselect("City",sorted(data.city.unique()),default=sorted(data.city.unique()))
 band=st.multiselect("Hour band",['Day','Night'],default=['Day','Night'])
 minw,maxw= (9,16) if period=="Since launch" else ((1,8) if period=="Pre-launch" else (1,16))
 weeks=st.slider("Week range",minw,maxw,(minw,maxw))
 group=st.multiselect("Experiment group",sorted(data.experiment_group.unique()),default=sorted(data.experiment_group.unique()))
 st.caption("Experiment groups reflect assignment, including for pre-launch history.")
f=data[data.city.isin(city)&data.hour_band.isin(band)&data.week.between(*weeks)&data.experiment_group.isin(group)].copy()
def money(x): return f"₹{x:,.2f}"
def num(x): return f"{x:,}"
if f.empty:
 st.warning("No orders match these filters. Adjust the selections.")
 st.stop()
n=len(f); repeat=f.groupby('customer_id').size()
cols=st.columns(3)
cols[0].metric("Delivered orders",num(n)); cols[1].metric("Gross GMV",money(f.gmv.sum())); cols[2].metric("Net GMV",money(f.net_gmv.sum()))
cols=st.columns(4)
cols[0].metric("AOV",money(f.gmv.mean())); cols[1].metric("Margin / order",money(f.margin.mean())); cols[2].metric("Repeat customers",f"{repeat.ge(2).mean():.1%}"); cols[3].metric("On-time",f"{f.on_time.mean():.1%}")
st.caption("Repeat = customers with at least two orders in the selected period and filters. Margin uses cost-sheet revenue and allocated night-store cost. Refunds are tracked separately.")
overview,unit,experiment,detail=st.tabs(["Performance","Unit economics","Experiment","Drill-down"])
with overview:
 left,right=st.columns(2)
 weekly=f.groupby(['week','hour_band']).size().unstack(fill_value=0)
 left.subheader("Weekly order volume"); left.line_chart(weekly)
 left.subheader("Daily demand"); left.line_chart(f.groupby(['date','hour_band']).size().unstack(fill_value=0))
 right.subheader("Orders by hour"); right.bar_chart(f.groupby('hour').size().reindex(range(24),fill_value=0))
 right.subheader("Net GMV by city"); right.bar_chart(f.groupby('city').net_gmv.sum())
 st.subheader("Service by city and hour band")
 z=f.groupby(['city','hour_band']).agg(orders=('order_id','size'),aov=('gmv','mean'),on_time_pct=('on_time',lambda x:100*x.mean()),refunds=('refund_amount','sum'),gmv=('gmv','sum'))
 z['refund_rate_pct']=100*z.refunds/z.gmv
 st.dataframe(z.round(2),use_container_width=True)
with unit:
 st.subheader("Margin build-up per order")
 components=pd.DataFrame({'Revenue':f.net_revenue,'Rider cost':-f.rider_cost_per_order,'Packaging':-f.packaging_cost,'Store cost':-f.night_store_cost,'Margin':f.margin}).mean()
 st.bar_chart(components)
 st.subheader("Margin per order by city")
 st.bar_chart(f.groupby(['city','hour_band']).margin.mean().unstack())
 m=f.groupby(['city','hour_band']).agg(orders=('order_id','size'),gross_gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),revenue=('net_revenue','sum'),rider=('rider_cost_per_order','sum'),packaging=('packaging_cost','sum'),store=('night_store_cost','sum'),total_margin=('margin','sum'),margin_per_order=('margin','mean'))
 st.dataframe(m.round(2),use_container_width=True)
 st.caption("Fixed store costs are allocated over each store-night; no scheduled store-night had zero orders in this dataset. Filtered totals use the assigned order-level allocation.")
with experiment:
 st.subheader("Randomized free-delivery experiment")
 st.caption("Full eight-week post-launch experiment, not changed by sidebar filters. Assigned-user denominator includes zero-order customers.")
 e=json.loads((ROOT/'results/experiment.json').read_text())
 st.metric("Night orders / assigned user — relative lift",f"{e['relative_lift_pct']:.2f}%",f"95% CI {e['lift_ci_pct'][0]:.2f}% to {e['lift_ci_pct'][1]:.2f}%")
 st.write(f"Assignment counts: {e['assigned_free']:,} free, {e['assigned_control']:,} control. Sample ratio p={e['srm_p']:.3f}; city balance p={e['city_balance_p']:.3f}.")
 t=pd.DataFrame(e['metrics']).T.loc[['conversion','night_orders','aov','variable_margin','night_margin','margin_per_order']]
 st.dataframe(t.style.format('{:.4f}'),use_container_width=True)
 w=pd.read_csv(ROOT/'results/weekly_experiment.csv').set_index('week')
 st.line_chart(w[['free','control']])
 st.line_chart(w[['lift_pct']])
 st.caption("Weekly effects are exploratory; significance is based on customer-level observations, not individual orders.")
with detail:
 st.subheader("Drill down")
 dcity=st.selectbox("Drill-down city",sorted(f.city.unique()))
 d=f[f.city==dcity]
 dw=st.selectbox("Week",sorted(d.week.unique()))
 d=d[d.week==dw]
 st.line_chart(d.groupby(['date','hour_band']).size().unstack(fill_value=0))
 st.dataframe(d[['order_id','store_id','date','hour','hour_band','experiment_group','gmv','refund_amount','margin','on_time']].sort_values(['date','hour']),use_container_width=True,hide_index=True)
 st.download_button("Export filtered results",f.to_csv(index=False).encode(),"zippto_filtered.csv","text/csv")
