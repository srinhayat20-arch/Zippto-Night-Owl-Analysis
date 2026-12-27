"""Reproducible analysis. Run: python analysis.py /path/to/extracted_dataset"""
from pathlib import Path
import sys,json,sqlite3
import numpy as np
import pandas as pd
from scipy import stats

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'; OUT=ROOT/'results'
DATA.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'raw'
launch=pd.Timestamp('2026-09-28'); end=launch+pd.Timedelta(weeks=8)
raw=pd.read_csv(src/'orders.csv',keep_default_na=False)
stores=pd.read_csv(src/'stores.csv')
assign=pd.read_csv(src/'experiment_assignment.csv')
customers=pd.read_csv(src/'customers.csv')
cost=json.loads((src/'cost_sheet.json').read_text())
riders=pd.read_csv(src/'cost_rider_by_hour.csv')
mapping={'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
o=raw.copy()
o['city']=o.city.str.strip().str.lower().map(mapping)
utc=raw.created_at.str.endswith('Z')
assert (utc==raw.source_system.eq('legacy_pos')).all()
o['created_at_ist']=pd.to_datetime(raw.created_at.str.replace('T',' ',regex=False).str.rstrip('Z'),format='%Y-%m-%d %H:%M:%S')+pd.to_timedelta(utc*330,unit='m')
o=o.drop(columns=['created_at','source_system'])
assert o.city.notna().all() and o.created_at_ist.notna().all()
d=o.drop_duplicates().copy()
assert d.order_id.is_unique
r=d[(d.status=='REFUNDED')&~d.is_test].copy()
assert r.order_id.str.endswith('-R').all() and (r.gmv<0).all()
r['original_order_id']=r.order_id.str[:-2]
refund=r.groupby('original_order_id').gmv.sum().mul(-1).rename('refund_amount')
c=d[(d.status=='DELIVERED')&~d.is_test].copy()
assert refund.index.isin(c.order_id).all() and c.order_id.is_unique
c=c.merge(refund,left_on='order_id',right_index=True,how='left',validate='one_to_one')
c['refund_amount']=c.refund_amount.fillna(0)
c['net_gmv']=c.gmv-c.refund_amount
c['delivered_minutes']=pd.to_numeric(c.delivered_minutes)
c['on_time']=(c.delivered_minutes<=c.promised_minutes).astype(int)
c['hour']=c.created_at_ist.dt.hour
c['hour_band']=np.where(c.hour<4,'Night','Day')
c['date']=c.created_at_ist.dt.normalize()
c['week']=((c.date-pd.Timestamp('2026-08-03')).dt.days//7+1).astype(int)
c['since_launch']=(c.created_at_ist>=launch).astype(int)
c=c.merge(assign[['customer_id','experiment_group']],on='customer_id',how='left',validate='many_to_one')
assert c.experiment_group.notna().all()
c=c.merge(riders,on='hour',validate='many_to_one')
c['packaging_cost']=cost['packaging_cost_per_order']
# Cost sheet explicitly defines net revenue using gross GMV minus discount.
c['net_revenue']=cost['gross_margin_on_goods']*(c.gmv-c.discount)+c.delivery_fee
c['variable_margin']=c.net_revenue-c.rider_cost_per_order-c.packaging_cost
night=c[(c.hour_band=='Night')&c.since_launch.eq(1)]
schedule=stores.loc[stores.night_enabled,['store_id','city']].merge(pd.DataFrame({'date':pd.date_range(launch,end-pd.Timedelta(days=1))}),how='cross')
schedule=schedule.merge(night.groupby(['store_id','date']).size().rename('n').reset_index(),on=['store_id','date'],how='left')
schedule['n']=schedule.n.fillna(0).astype(int)
schedule['store_cost']=cost['night_store_cost_per_store_per_night_inr']
assert len(night)==schedule.n.sum()
schedule['allocation']=schedule.store_cost/schedule.n.replace(0,np.nan)
c=c.merge(schedule[['store_id','date','allocation']],on=['store_id','date'],how='left',validate='many_to_one')
c['night_store_cost']=np.where(c.hour_band.eq('Night')&c.since_launch.eq(1),c.allocation.fillna(0),0)
# Empty store-night cost is included: allocate to active orders in same city/date; retain residual if entire city has none.
idle=schedule.query('n == 0').groupby(['city','date']).store_cost.sum()
city_n=night.groupby(['city','date']).size()
extra=(idle/city_n).dropna().rename('idle_alloc')
c=c.merge(extra,left_on=['city','date'],right_index=True,how='left')
c['night_store_cost']+=np.where(c.hour_band.eq('Night')&c.since_launch.eq(1),c.idle_alloc.fillna(0),0)
c=c.drop(columns=['allocation','idle_alloc'])
residual=idle[~idle.index.isin(city_n.index)]
assert residual.empty, 'Separate unallocated city/day operating cost required'
assert np.isclose(c.night_store_cost.sum(),schedule.store_cost.sum())
c['margin']=c.variable_margin-c.night_store_cost
c['refund_adjusted_margin']=c.margin-cost['gross_margin_on_goods']*c.refund_amount
assert (c.created_at_ist<end).all()
audit={'raw_rows':len(raw),'exact_duplicate_rows':int(raw.duplicated().sum()),'duplicates':len(raw)-len(d),'after_dedup':len(d),'raw_utc':int(utc.sum()),'raw_city_fixes':int((raw.city!=o.city).sum()),'raw_test':int(raw.is_test.sum()),'test_after_dedup':int(d.is_test.sum()),'real_cancelled':int((~d.is_test&d.status.eq('CANCELLED')).sum()),'refunds':len(r),'refund_total':float(refund.sum()),'delivered':len(c),'missing_delivery_time_raw':int((raw.delivered_minutes=='').sum()),'blank_promo_raw':int((raw.promo_code=='').sum()),'empty_store_nights':int((schedule.n==0).sum()),'store_nights':len(schedule),'store_cost':float(schedule.store_cost.sum()),'unmatched_refunds':0,'missing_delivery_times_clean':int(c.delivered_minutes.isna().sum())}
(OUT/'audit.json').write_text(json.dumps(audit,indent=2))
# Compact data usable in Streamlit; flat CSV for Power BI (compressed separately in ZIP).
columns=['order_id','customer_id','store_id','city','created_at_ist','date','week','hour','hour_band','since_launch','experiment_group','gmv','discount','delivery_fee','refund_amount','net_gmv','promised_minutes','delivered_minutes','on_time','net_revenue','rider_cost_per_order','packaging_cost','night_store_cost','variable_margin','margin','refund_adjusted_margin']
c=c[columns]
c.to_parquet(DATA/'orders_clean.parquet',index=False)
c.to_csv(DATA/'orders_clean.csv.gz',index=False,compression='gzip')
assign.merge(customers,on='customer_id',validate='one_to_one').to_csv(DATA/'assigned_users.csv',index=False)
schedule.to_csv(DATA/'store_nights.csv',index=False)
post=c[c.since_launch==1].copy(); n=post[post.hour_band=='Night']
a=post.groupby(['hour_band','city']).agg(orders=('order_id','size'),gmv=('gmv','sum'),refunds=('refund_amount','sum'),net_gmv=('net_gmv','sum'),discount=('discount','sum'),delivery_fee=('delivery_fee','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost_per_order','sum'),packaging=('packaging_cost','sum'),store=('night_store_cost','sum'),margin=('margin','sum'),refund_adjusted_margin=('refund_adjusted_margin','sum'),on_time=('on_time','mean')).reset_index()
a['margin_per_order']=a.margin/a.orders; a['aov']=a.gmv/a.orders
a.to_csv(OUT/'unit_economics.csv',index=False)
conn=sqlite3.connect(':memory:')
c.to_sql('orders_clean',conn,index=False)
assign.to_sql('experiment_assignment',conn,index=False)
pd.DataFrame([audit]).to_sql('data_quality',conn,index=False)
sql=(ROOT/'business_questions.sql').read_text()
qs=[part.strip() for part in sql.split(';') if part.strip()]
answers=[]
for i,q in enumerate(qs,1):
 result=pd.read_sql_query(q,conn)
 answers.append({'question':i,'query':q,'result':result.to_dict(orient='records')})
 print(i,result.to_string(index=False))
(OUT/'answers.json').write_text(json.dumps(answers,indent=2,default=str))
pd.DataFrame([{'question':x['question'],'answer':json.dumps(x['result']),'query':x['query']} for x in answers]).to_csv(OUT/'answer_table.csv',index=False)
# Experiment: intent-to-treat user-level (including users with zero night orders).
base=c[c.since_launch==0].groupby('customer_id').agg(pre_orders=('order_id','size'),pre_gmv=('gmv','sum'))
users=assign.merge(customers[['customer_id','city']],on='customer_id',validate='one_to_one').merge(base,on='customer_id',how='left')
u=n.groupby('customer_id').agg(night_orders=('order_id','size'),night_gmv=('gmv','sum'),night_margin=('margin','sum'),variable_margin=('variable_margin','sum'))
users=users.merge(u,on='customer_id',how='left')
num=['pre_orders','pre_gmv','night_orders','night_gmv','night_margin','variable_margin']
users[num]=users[num].fillna(0)
users['conversion']=users.night_orders.gt(0).astype(int)
def diff(x,y):
 x=np.asarray(x,float); y=np.asarray(y,float); v1=x.var(ddof=1)/len(x); v2=y.var(ddof=1)/len(y); se=np.sqrt(v1+v2); df=(v1+v2)**2/(v1*v1/(len(x)-1)+v2*v2/(len(y)-1))
 delta=x.mean()-y.mean(); crit=stats.t.ppf(.975,df); p=2*stats.t.sf(abs(delta/se),df)
 return dict(free=float(x.mean()),control=float(y.mean()),difference=float(delta),lower=float(delta-crit*se),upper=float(delta+crit*se),p=float(p))
f=users[users.experiment_group=='free_delivery']; k=users[users.experiment_group=='control']
metrics={m:diff(f[m],k[m]) for m in ['conversion','night_orders','night_margin','variable_margin','pre_orders','pre_gmv']}
def ratio_metric(a,b,numerator,denominator):
 def get(g):
  den=g[denominator].mean(); ratio=g[numerator].mean()/den
  influence=(g[numerator]-ratio*g[denominator])/den
  return ratio,influence.var(ddof=1)/len(g)
 r1,v1=get(a); r2,v2=get(b); se=np.sqrt(v1+v2); delta=r1-r2
 return dict(free=float(r1),control=float(r2),difference=float(delta),lower=float(delta-1.96*se),upper=float(delta+1.96*se),p=float(2*stats.norm.sf(abs(delta/se))))
metrics['aov']=ratio_metric(f,k,'night_gmv','night_orders')
metrics['margin_per_order']=ratio_metric(f,k,'night_margin','night_orders')
# Relative lift delta-method with independent group means.
x,y=f.night_orders,k.night_orders; rel=x.mean()/y.mean()-1
se=np.sqrt(x.var(ddof=1)/len(x)/y.mean()**2+x.mean()**2*y.var(ddof=1)/len(y)/y.mean()**4)
weekly=[]
uw=n.groupby(['customer_id','week']).size().unstack(fill_value=0).reindex(index=users.customer_id,columns=range(9,17),fill_value=0)
for w in range(9,17):
 z=diff(uw.loc[f.customer_id,w],uw.loc[k.customer_id,w]); z['week']=w; z['lift_pct']=100*(z['free']/z['control']-1); weekly.append(z)
novelty=diff(uw.loc[f.customer_id,16].values-uw.loc[f.customer_id,9].values,uw.loc[k.customer_id,16].values-uw.loc[k.customer_id,9].values)
ct=pd.crosstab(users.city,users.experiment_group)
exp={'assigned_free':len(f),'assigned_control':len(k),'srm_p':float(stats.chisquare([len(f),len(k)]).pvalue),'city_balance_p':float(stats.chi2_contingency(ct).pvalue),'metrics':metrics,'relative_lift_pct':float(100*rel),'lift_ci_pct':[float(100*(rel-1.96*se)),float(100*(rel+1.96*se))],'novelty_week16_minus_week9':novelty,'city_counts':ct.to_dict(),'night_fee_by_group':n.groupby('experiment_group').delivery_fee.mean().to_dict()}
(OUT/'experiment.json').write_text(json.dumps(exp,indent=2))
pd.DataFrame(weekly).to_csv(OUT/'weekly_experiment.csv',index=False)
pd.DataFrame(metrics).T.to_csv(OUT/'experiment_metrics.csv')
# Observational bonus: pre/post day orders for night adopters vs nonadopters.
users['night_adopter']=users.night_orders.gt(0)
for period,flag in [('pre',0),('post',1)]:
 days=c[(c.since_launch==flag)&c.hour_band.eq('Day')].groupby('customer_id').size()
 users[period+'_day']=users.customer_id.map(days).fillna(0)
bonus=users.groupby('night_adopter').agg(users=('customer_id','size'),pre_day_orders=('pre_day','mean'),post_day_orders=('post_day','mean')).reset_index()
bonus.to_csv(OUT/'day_behavior.csv',index=False)
weekly_orders=n.groupby('week').size().reindex(range(9,17),fill_value=0)
forecast=float(weekly_orders.iloc[-4:].mean())
# Holdout test: forecast weeks 13–16 using average of preceding 4 weeks.
pred=float(weekly_orders.iloc[:4].mean()); mae=float(np.abs(weekly_orders.iloc[4:]-pred).mean())
pd.DataFrame({'week':list(range(9,21)),'actual':list(weekly_orders)+[np.nan]*4,'forecast':[np.nan]*8+[forecast]*4}).to_csv(OUT/'night_forecast.csv',index=False)
(OUT/'bonus.json').write_text(json.dumps({'forecast_per_week':forecast,'validation_mae':mae},indent=2))
print('AUDIT',audit,'EXPERIMENT',exp,'BONUS',bonus.to_string(index=False),forecast,mae)
