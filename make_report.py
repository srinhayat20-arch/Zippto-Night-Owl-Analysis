from pathlib import Path
import json, textwrap
import pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, Preformatted
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parent; R=ROOT/'results'
a=json.loads((R/'audit.json').read_text()); e=json.loads((R/'experiment.json').read_text()); answers=json.loads((R/'answers.json').read_text()); b=json.loads((R/'bonus.json').read_text()); u=pd.read_csv(R/'unit_economics.csv'); w=pd.read_csv(R/'weekly_experiment.csv')
navy=colors.HexColor('#142b42'); teal=colors.HexColor('#087f85'); pale=colors.HexColor('#edf5f4'); gray=colors.HexColor('#536579')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='H1x',fontName='Helvetica-Bold',fontSize=25,leading=29,textColor=navy,spaceAfter=13))
styles.add(ParagraphStyle(name='H2x',fontName='Helvetica-Bold',fontSize=14,leading=18,textColor=teal,spaceBefore=14,spaceAfter=6))
styles.add(ParagraphStyle(name='Bx',fontName='Helvetica',fontSize=10,leading=14,textColor=navy,spaceAfter=7))
styles.add(ParagraphStyle(name='Sx',fontName='Helvetica',fontSize=8.5,leading=11,textColor=gray,spaceAfter=5))
styles.add(ParagraphStyle(name='Cx',fontName='Courier',fontSize=7.8,leading=10,textColor=navy,spaceAfter=7,backColor=colors.HexColor('#f1f4f7'),borderPadding=5))
styles.add(ParagraphStyle(name='Cell',fontName='Helvetica',fontSize=8.5,leading=11,textColor=navy))
styles.add(ParagraphStyle(name='CellH',fontName='Helvetica-Bold',fontSize=8.5,leading=11,textColor=colors.white))
story=[]
def p(t): story.append(Paragraph(t,styles['Bx']))
def small(t): story.append(Paragraph(t,styles['Sx']))
def h(t): story.append(Paragraph(t,styles['H2x']))
def title(t): story.append(Paragraph(t,styles['H1x']))
def table(rows,widths=None):
 cells=[[Paragraph(escape(str(v)),styles['CellH' if i==0 else 'Cell']) for v in row] for i,row in enumerate(rows)]
 t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,pale]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,-1),(-1,-1),.6,gray)])); story.append(t); story.append(Spacer(1,8))
def page(): story.append(PageBreak())
def money(x): return f'{x:,.2f}'
def footer(canvas,doc):
 canvas.setStrokeColor(teal); canvas.setLineWidth(2); canvas.line(39,805,556,805)
 canvas.setFont('Helvetica-Bold',9); canvas.setFillColor(teal); canvas.drawString(39,816,'ZIPPTO  /  NIGHT OWL')
 canvas.setFont('Helvetica',8); canvas.setFillColor(gray); canvas.drawString(39,26,'India AI Open | Dataset v1.1 | All monetary figures INR')
 canvas.drawRightString(556,26,f'{doc.page}')
title('CFO memo | Modify, do not expand')
small('Decision brief  •  28 September–22 November 2026  •  Eight post-launch weeks')
p('<b>Recommendation:</b> end blanket free delivery, retain a tightly monitored paid-night pilot in Bengaluru and Mumbai, and reduce or pause loss-heavy Gurugram and Hyderabad store coverage unless demand and costs justify continuation.')
h('Evidence 1 | Nights are structurally loss-making')
p('29,343 night orders account for 16.89% of post-launch orders. Contribution is INR -21.52 per night order compared with +97.17 during the day. Night operations lose INR 631,513 over eight weeks at the stated cost-sheet convention. All four cities are negative; Bengaluru is closest to break-even (-1.77), while Hyderabad is worst (-52.14).')
h('Evidence 2 | The habit signal is real, but limited')
p('85.72% of night-ordering customers placed at least two night orders. Night on-time delivery (80.31%) exceeds day (66.58%). Yet repeat rate is conditional on having ordered at night and does not establish incremental demand or long-term retention.')
h('Evidence 3 | Free delivery buys frequency at a cost')
p('The randomized experiment raised night orders per assigned customer by 14.85% (95% CI 9.99% to 19.72%), but variable contribution per assigned customer fell by INR 12.48 (95% CI -14.16 to -10.80). The conversion difference was not statistically significant and the weekly lift faded from 36.57% to effectively zero by week 16.')
h('Risks and next action')
p('A store closure or fee change may alter demand, customer satisfaction and rider utilization. Eight weeks is short and the cost sheet excludes overhead outside the supplied components. Run a new city-stratified test of paid delivery, targeted credits and lower store coverage; monitor contribution per assigned user, repeat behavior, service quality and total day-plus-night economics.')
p('<b>Success gate:</b> require positive contribution after all scheduled store costs, credible incremental customer value, and sustained service levels before wider rollout.')
small('Decision basis: cost_sheet.json defines revenue as 22% of (gross GMV minus discount) + delivery fee. Refund-adjusted sensitivity is even more negative. See analysis and query appendix.')
page(); title('Data quality | Audit trail')
p('Source: Zippto Night Owl v1.1; 3 August to 22 November 2026, 16 weeks. Night is 00:00 inclusive to 04:00 exclusive IST. Post-launch starts 28 September at 00:00 IST.')
table([['Issue / step','Rows affected','Treatment / verification'],
 ['Raw rows','340,249','Unchanged source; retained for audit.'],
 ['City aliases','102,359','Trim/lower and canonicalize Bengaluru, Mumbai, Gurugram, Hyderabad.'],
 ['Mixed timestamp zones','102,224','Z / legacy_pos timestamps shifted +330 minutes; app rows already IST.'],
 ['Duplicates','3,702','1,133 exact raw duplicates plus 2,569 normalization-resolved duplicates. All normalized order IDs unique.'],
 ['After deduplication','336,547','One row per original unique ID (refund IDs distinct).'],
 ['Test rows','917 raw / 900 unique','Exclude test orders after deduplication: 335,647 real rows.'],
 ['Negative refunds','10,005','Strip -R suffix, aggregate absolute negative GMV, attach to original delivered order. Zero unmatched.'],
 ['Cancelled','8,661','Exclude non-test cancelled orders.'],
 ['Clean delivered','316,981','No duplicate order IDs; no missing delivery minutes.'],
 ['Missing values','18,921 raw delivery times; 280,899 blank promos','Delivery time absent for cancelled/refunded records; blank promo = no promo; neither imputed into delivered analysis.']],[135,100,280])
p('<b>Refund check:</b> total attached refunds across all 16 weeks = INR 3,374,553.45; net GMV is gross GMV minus refunds. Refund attribution uses the original delivered order time and city, not refund row time.')
small('Pipeline: analysis.py; audit.json and orders_clean.parquet contain the reproducible audit and cleaned data. SQL queries use the cleaned fact table. Counts checked against raw rows and unique normalized IDs.')
page(); title('Unit economics | Cost build-up')
p('Cost sheet convention: net revenue = 0.22 × (gross GMV − discount) + delivery fee. Contribution = net revenue − hourly rider cost − packaging (INR 7/order) − allocated night store cost. Night store cost = 16 enabled stores × 56 nights × INR 2,300 = INR 2,060,800. All 896 scheduled store-nights have orders; schedule explicitly retains zero-order nights and allocates their cost to active same-city/night orders if any exist.')
rows=[['Band','Orders','GMV / order','Net revenue / order','Rider / order','Pack / order','Store / order','Margin / order']]
for band,g in u.groupby('hour_band'):
 n=g.orders.sum(); rows.append([band,f'{n:,}',money(g.gmv.sum()/n),money(g.net_revenue.sum()/n),money(g.rider.sum()/n),money(g.packaging.sum()/n),money(g.store.sum()/n),money(g.margin.sum()/n)])
table(rows,[46,55,65,84,66,58,66,75])
h('City economics | Contribution per fulfilled order')
rows=[['City','Day orders','Day margin','Night orders','Night margin','Night total margin']]
for city in sorted(u.city.unique()):
 day=u[(u.city==city)&(u.hour_band=='Day')].iloc[0]; night=u[(u.city==city)&(u.hour_band=='Night')].iloc[0]
 rows.append([city,f'{day.orders:,}',money(day.margin_per_order),f'{night.orders:,}',money(night.margin_per_order),money(night.margin)])
table(rows,[100,72,75,77,80,110])
p('Night operating margin before store costs is positive (INR 48.71/order); fixed cost averaging INR 70.23/order turns it negative. At current per-order variable contribution, required night orders are approximately 42,310 over 56 nights (44% more than actual), assuming demand mix and variable economics remain unchanged.')
h('Refund sensitivity')
g=u[u.hour_band=='Night']; gd=u[u.hour_band=='Day']
p(f'Following the literal cost sheet is the primary answer. If goods revenue is instead based on net GMV after refunds, margins become INR {money(g.refund_adjusted_margin.sum()/g.orders.sum())} night and INR {money(gd.refund_adjusted_margin.sum()/gd.orders.sum())} day. The decision is unchanged. This is not a full P&amp;L; additional overhead and taxes are not provided.')
page(); title('Experiment | Intent-to-treat')
p(f'Assignment: {e["assigned_free"]:,} free-delivery and {e["assigned_control"]:,} control. Sample-ratio chi-square p={e["srm_p"]:.3f}; city balance chi-square p={e["city_balance_p"]:.3f}; pre-launch orders/user p={e["metrics"]["pre_orders"]["p"]:.3f}; pre-launch GMV/user p={e["metrics"]["pre_gmv"]["p"]:.3f}. No detected imbalance; that is not proof of perfect randomization. Mean night delivery fees confirm exposure: INR 0 vs INR 25.')
rows=[['Metric','Free','Control','Difference (95% CI)','p-value']]
for key,label,scale in [('conversion','Conversion (%)',100),('night_orders','Orders / assigned user',1),('aov','Gross AOV (INR)',1),('variable_margin','Variable margin / assigned user',1),('night_margin','Allocated margin / assigned user',1),('margin_per_order','Margin / order',1)]:
 m=e['metrics'][key]; fmt=lambda x:f'{x*scale:.3f}' if key=='night_orders' else f'{x*scale:.2f}'
 rows.append([label,fmt(m['free']),fmt(m['control']),f'{fmt(m["difference"])} [{fmt(m["lower"])}, {fmt(m["upper"])}]',f'{m["p"]:.2g}'])
table(rows,[153,70,70,155,67])
small('All 42,000 assigned users included, including zero-order customers. Welch mean-difference tests and t-based confidence intervals at customer level; AOV and margin/order use customer-clustered ratio delta method. Conversion difference is in percentage points. No multiplicity correction; secondary metrics exploratory. Relative frequency lift uses delta-method 95% CI.')
h('Novelty effect | Weekly lift decays')
rows=[['Week']+[str(int(x)) for x in w.week],['Lift %']+[f'{x:.1f}' for x in w.lift_pct],['Diff / user']+[f'{x:.3f}' for x in w.difference]]
table(rows,[90]+[53]*8)
p('Week 16 minus week 9 treatment-control difference = -0.0291 orders/user (95% CI -0.0371 to -0.0210; p=1.69e-12), calculated on paired weekly user counts. Consistent with novelty fade, not conclusive proof of why it faded.')
p('Causal unit: assignment, not individual order. AOV and margin/order are ratios of aggregate outcomes; changes in composition may affect them. Allocated fixed costs are shared accounting costs, so variable margin/user is the cleaner incremental profitability signal.')
page()
labels=['Delivered orders after cleaning (all 16 weeks)','Ranked net GMV by city since launch','Night share of orders','Night and day gross AOV','Night and day on-time rate','Contribution margin per order','Worst night contribution city','Night repeat rate','Refunded GMV as % of GMV','Duplicate rows removed','Raw UTC timestamp rows','Night orders per assigned user and lift']
for start,stop in [(0,4),(4,8),(8,12)]:
 title('Answer table | Questions '+str(start+1)+'–'+str(stop))
 small('Each answer is paired with the exact SQL used by analysis.py. Cleaned tables are loaded into an in-memory SQLite database; SQL is compatible in substance with MySQL 8.')
 for i in range(start,stop):
  item=answers[i]; h(f'Q{i+1}. {labels[i]}')
  parts=[]
  for row in item['result']:
   parts.append(', '.join(f'{k}: {v:,.4f}'.rstrip('0').rstrip('.') if isinstance(v,float) else f'{k}: {v:,}' if isinstance(v,int) else f'{k}: {v}' for k,v in row.items()))
  p('<b>Answer:</b> '+escape(' | '.join(parts)))
  q='\n'.join(l for l in item['query'].splitlines() if not l.startswith('--'))
  q='\n'.join('\n'.join(textwrap.wrap(l,100,replace_whitespace=False,break_long_words=False)) or '' for l in q.splitlines())
  story.append(Preformatted(q,styles['Cx']))
 page()
title('Bonus insights & AI judgment')
h('Do night users also order more by day?')
t=pd.read_csv(R/'day_behavior.csv')
rows=[['Cohort','Users','Pre-launch day orders/user','Post-launch day orders/user']]
for it in t.itertuples():
 rows.append(['Night adopters' if it.night_adopter else 'Nonadopters',f'{it.users:,}',f'{it.pre_day_orders:.3f}',f'{it.post_day_orders:.3f}'])
table(rows,[130,65,160,160])
p('Night adopters had slightly higher day ordering before launch, but their average day orders declined from 3.454 to 3.439; nonadopters increased from 3.399 to 3.437. The post-launch day-order gap is near zero. This is a descriptive, post-treatment-selected cohort comparison, not causal evidence of cannibalization.')
h('Four-week demand forecast')
p(f'Forecast using the latest four-week moving average: {b["forecast_per_week"]:,.0f} night orders per week for weeks 17–20 (14,280 total). A fixed four-week pre-holdout mean predicted weeks 13–16 with MAE {b["validation_mae"]:.0f} orders/week. Short history, no seasonal/holiday adjustment, no reliable prediction interval; a planning baseline only.')
h('AI judgment | Specific contribution and correction')
p('AI assisted with generating cleaning code, SQL, statistical calculations, report structure and the dashboard. Checks included raw row reconciliation, unique normalized order IDs, UTC marker/source agreement, full refund joins, no missing delivery time in delivered orders, assignment denominator reconciliation and exact matching of store-cost total.')
p('One initial approach, removing exact duplicate raw rows using SELECT DISTINCT *, was insufficient: it removed only 1,133 rows rather than 3,702, because repeated IDs could have equivalent UTC/IST timestamps or different city aliases. Inspecting repeated IDs showed no remaining disagreements after normalization; deduplication was corrected before computing any final metric.')
p('Analyst validation required: reproduce analysis.py against the original files, inspect the query outputs, review the cost-sheet interpretation, and confirm the recommendation. AI-produced content should be disclosed rather than presented as entirely unaided work.')
h('Deliverables and limitations')
p('The repository package contains the SQL answer table, executable Python pipeline, dashboard app, cleaned data, experiment results and this report. Power BI import guidance and Streamlit deployment steps are included. A public GitHub repository and public dashboard URL must be created using an authorized account and verified without login before submission.')
doc=SimpleDocTemplate(str(ROOT/'Zippto_Final_Report.pdf'),pagesize=A4,leftMargin=40,rightMargin=40,topMargin=52,bottomMargin=42)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
