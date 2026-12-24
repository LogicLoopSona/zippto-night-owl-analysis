"""Generate the report from committed aggregate SQL outputs (requires reportlab)."""
import json
from pathlib import Path
from html import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted, KeepTogether
ROOT=Path(__file__).resolve().parents[1]
A=json.loads((ROOT/"results/answers.json").read_text())
def rows(n):return A[f"Q{n:02}"]["rows"]
def inr(x):return f"INR {x:,.2f}"
def pct(x):return f"{x:.2f}%"
def count(x):return f"{x:,}"
q={
1:("Clean delivered orders (16 weeks)",f"{count(rows(1)[0]['delivered_orders'])} delivered orders."),
2:("Ranked city net GMV since launch","; ".join(f"{r['rank']}. {r['city']}: {inr(r['net_gmv'])}" for r in rows(2))),
3:("Night share since launch",f"{pct(rows(3)[0]['night_share_pct'])} ({count(rows(3)[0]['night_orders'])} of {count(rows(3)[0]['total_orders'])} delivered orders)."),
4:("Average order value", " · ".join(f"{r['period']}: {inr(r['aov'])}" for r in rows(4))),
5:("On-time delivery", " · ".join(f"{r['period']}: {pct(r['on_time_pct'])} ({count(r['on_time_orders'])}/{count(r['orders'])})" for r in rows(5))),
6:("Contribution margin per order", " · ".join(f"{r['period']}: {inr(r['cm_per_order'])}; total {inr(r['total_cm'])}" for r in rows(6))),
7:("Worst city for night contribution",f"{rows(7)[0]['city']}: {inr(rows(7)[0]['cm_per_order'])}/order. Other cities: "+"; ".join(f"{r['city']} {inr(r['cm_per_order'])}" for r in rows(7)[1:])),
8:("Night repeat rate",f"{pct(rows(8)[0]['repeat_rate_pct'])} ({count(rows(8)[0]['repeat_customers'])}/{count(rows(8)[0]['night_customers'])} customers)."),
9:("Refund rate", " · ".join(f"{r['period']}: {pct(r['refund_rate_pct'])} ({inr(r['refunded_gmv'])} refunded)" for r in rows(9))),
10:("Duplicate order rows removed",f"{count(rows(10)[0]['duplicate_rows_removed'])} rows."),
11:("Raw UTC timestamp rows",f"{count(rows(11)[0]['raw_utc_rows'])} rows."),
12:("Free-delivery experiment",f"Control: {rows(12)[0]['orders_per_user']:.4f} night orders/assigned user ({count(rows(12)[0]['night_orders'])}/{count(rows(12)[0]['assigned_users'])}); free delivery: {rows(12)[1]['orders_per_user']:.4f} ({count(rows(12)[1]['night_orders'])}/{count(rows(12)[1]['assigned_users'])}); relative lift {pct(rows(12)[1]['lift_vs_control_pct'])}.")
}
navy=colors.HexColor("#142945"); teal=colors.HexColor("#087f78"); gray=colors.HexColor("#42536a"); pale=colors.HexColor("#eaf4f2")
style=getSampleStyleSheet()
style.add(ParagraphStyle(name="TitleX",fontName="Helvetica-Bold",fontSize=30,leading=34,textColor=navy,spaceAfter=15))
style.add(ParagraphStyle(name="H1X",fontName="Helvetica-Bold",fontSize=22,leading=26,textColor=navy,spaceAfter=14))
style.add(ParagraphStyle(name="H2X",fontName="Helvetica-Bold",fontSize=13,leading=17,textColor=teal,spaceBefore=10,spaceAfter=6))
style.add(ParagraphStyle(name="BodyX",fontName="Helvetica",fontSize=10.5,leading=15,textColor=gray,spaceAfter=8))
style.add(ParagraphStyle(name="SmallX",fontName="Helvetica",fontSize=9,leading=12,textColor=gray,spaceAfter=6))
style.add(ParagraphStyle(name="CodeX",fontName="Courier",fontSize=9.2,leading=12,textColor=navy,spaceAfter=8))
style.add(ParagraphStyle(name="TabX",fontName="Helvetica",fontSize=9,leading=12,textColor=navy))
S=[]
def P(t,sty="BodyX"): S.append(Paragraph(escape(t),style[sty]))
def H(t):P(t,"H2X")
def page(title):S.append(PageBreak());P(title,"H1X")
def table(headers,data,widths):
    def para(x,head=False):return Paragraph(('<b>'+escape(str(x))+'</b>') if head else escape(str(x)),style["TabX"])
    t=Table([[para(h,True) for h in headers]]+[[para(x) for x in r] for r in data],colWidths=widths,repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#cfe7e3")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,pale]),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),8),("RIGHTPADDING",(0,0),(-1,-1),8),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    S.append(t);S.append(Spacer(1,10))
def footer(c,doc):
    w,h=A4;c.setFillColor(teal);c.rect(0,h-8,w,8,fill=1,stroke=0);c.setStrokeColor(colors.HexColor("#cbd9de"));c.line(42,42,w-42,42)
    c.setFillColor(gray);c.setFont("Helvetica",8);c.drawString(42,28,"ZIP P TO  /  NIGHT OWL   |   OFFICIAL CHALLENGE v1.1".replace("ZIP P TO","ZIPPTO"));c.drawRightString(w-42,28,str(doc.page))
P("ZIPPTO / NIGHT OWL","H2X")
P("Should Zippto scale night delivery?","TitleX")
P("Data Analyst · Build level  |  India AI Open  |  Decision report")
P("Official v1.1 dataset • 3 Aug–22 Nov 2026 • launch cohort 28 Sep–22 Nov 2026 (IST)")
H("Executive decision")
P("Do not expand night delivery across all cities yet. Demand exists, but the current footprint is uneconomic: the launch period generated INR 631,513 in negative night contribution despite strong customer repeat and better on-time performance.")
table(["Night demand","Night contribution","Night repeat"],[["29,343 orders · 16.89% share","−INR 21.52/order","85.72%"]],[170,170,170])
H("Why this matters")
P("The night variable contribution is INR 48.71/order, but fixed store-night allocation is INR 70.23/order. Observed 32.75 orders per store-night is below the break-even 47.22. At the observed unit economics, volume would need to increase by 44.18% without expanding fixed cost.")
H("The strategic opportunity")
P("Bengaluru is closest to break-even (−INR 1.77/order). Test a smaller, concentrated pilot there; pause expansion in Hyderabad and Gurugram pending a store-level review. Free delivery has 14.85% higher orders/assigned user, but incremental profit is not established.")
H("Scope and integrity")
P("This report is generated from the provided competition dataset; it is not current company operating data. SQL, Python cleaning, aggregate outputs and tests are included in the public repository. No customer-level records are published. AI assisted the implementation and report; the participant must independently reproduce and explain the analysis.")
page("01 / Data preparation & definitions")
table(["Audit stage","Rows"],[["Raw rows","340,249"],["Duplicate order IDs removed","3,702"],["After deduplication","336,547"],["Test rows removed","900"],["Valid cancelled rows","8,661"],["Valid refund rows","10,005"],["Clean delivered orders","316,981"],["Raw UTC-stamped rows","102,224"]],[350,160])
H("Cleaning methodology")
P("Normalize city spelling, trim whitespace, parse UTC strings ending Z and add 5h30m; treat untagged app timestamps as IST. Deduplicate by order_id before filtering test orders and delivered status, checking normalized business fields agree. Link negative refund rows by stripping the -R suffix; use original delivered order city, period and launch cohort. All 10,005 valid refund rows matched.")
H("Time and cost conventions")
P("Night = 00:00–03:59:59 IST; day = all other times. Since launch = 28 Sep–22 Nov 2026, inclusive. Rider cost is joined by IST hour. Contribution = 22% × (GMV − discount) + delivery fee − rider cost − packaging (INR 7) − fixed night store cost (INR 2,300 per eligible store per night). Complete 16 × 56 = 896 store-night grid includes all zero-order nights (none observed).")
P("Refunds reduce net GMV for Q2/Q9; Q6 follows the explicit supplied cost sheet without a further refund adjustment. As a sensitivity, subtracting 22% of the refunded GMV would make night CM approximately −INR 24.36/order. No causal or forecast claim is implied.","SmallX")
page("02 / Operating economics")
table(["City","Net GMV (INR)","Night CM/order (INR)","Actual vs B/E orders per store-night"],[[r["city"],f"{r['net_gmv']:,.2f}",f"{next(x for x in rows(7) if x['city']==r['city'])['cm_per_order']:,.2f}",f"{next(x for x in rows(7) if x['city']==r['city'])['orders']/224:.1f} / {2300/(next(x for x in rows(7) if x['city']==r['city'])['base_cm']/next(x for x in rows(7) if x['city']==r['city'])['orders']):.1f}"] for r in rows(2)],[94,132,120,164])
H("Day versus night")
table(["Metric","Day","Night"],[[label,*vals] for label,vals in [
("Orders",[f"{r['orders']:,}" for r in rows(6)]),("Average order value",[inr(r["aov"]) for r in rows(4)]),("On-time",[pct(r["on_time_pct"]) for r in rows(5)]),("Refund rate",[pct(r["refund_rate_pct"]) for r in rows(9)]),("Store cost",[inr(r["fixed_cost"]) for r in rows(6)]),("Total contribution",[inr(r["total_cm"]) for r in rows(6)]),("Contribution/order",[inr(r["cm_per_order"]) for r in rows(6)])]],[170,170,170])
H("Interpretation")
P("All four cities have negative night contribution per order. Hyderabad is the worst per order, while Gurugram has the largest aggregate night loss. Bengaluru has the smallest per-order deficit and needs roughly 1.6 additional orders per store-night to break even if unit economics remain stable. Night on-time delivery exceeds day by 13.73 percentage points, but refunded GMV is 0.91 points higher.")
page("03 / CFO memo — one page")
P("TO: Chief Financial Officer | SUBJECT: Night Owl rollout decision | PERIOD: 28 Sep–22 Nov 2026","SmallX")
H("Recommendation")
P("Hold national expansion and authorize a time-boxed, controlled Bengaluru pilot. Continue service only where incremental economics support it; evaluate consolidation in Mumbai, Hyderabad and Gurugram with store-level demand and capacity checks. Do not claim cost savings until actual store closure and shift costs are measured.")
H("Decision evidence")
P("29,343 night orders (16.89% share); repeat rate 85.72%; night on-time 80.31% versus day 66.58%. Yet night contributes −INR 631,513 total (−INR 21.52/order) against positive day INR 97.17/order. Night variable contribution of INR 48.71 is insufficient to absorb INR 2.061m fixed cost over 896 store-nights. Break-even 47.22 orders/store-night versus 32.75 observed.")
H("Test plan and financial gate")
P("Run a four-week pilot with matched store/time blocks. Target Bengaluru first: 44.96 orders/store-night vs 46.57 break-even. Measure net contribution after all incremental costs, refund rate, delivery SLA, demand displacement and rider availability. Advance only after positive contribution across multiple weeks and stable service; otherwise reduce operating nights or footprint. Do not treat a city-level average as proof of specific store profitability.")
H("Free delivery experiment")
P("The free-delivery group achieved 0.7467 night orders/assigned user vs 0.6501 control (+14.85%). Keep the offer controlled: order lift alone does not demonstrate incremental contribution or statistical certainty. Calculate arm-level contribution and uncertainty before committing subsidies.")
H("Accountability")
P("Finance owns cost validation and margin gate; operations owns staffing, coverage and service; analytics owns experimentation and data reconciliation. Review after four weeks with pre-registered criteria, transparent uncertainty and updated contribution sensitivity.")
P("Limitations: historical challenge data, cost assumptions supplied by the organizer, no counterfactual on day-order cannibalization or store shutdown, no confidence interval for the experiment in this submission.","SmallX")
for start,end in [(1,3),(4,6),(7,9),(10,12)]:
    page(f"04 / SQL answer table · Q{start:02}–Q{end:02}")
    for i in range(start,end+1):
        H(f"Q{i:02}  {q[i][0]}")
        P(q[i][1])
        S.append(Preformatted(A[f"Q{i:02}"]["sql"],style["CodeX"],maxLineLength=91))
    P("SQL runs against cleaned orders, launch_orders, store_nights, assignment and audit tables created by analysis.py.","SmallX")
doc=SimpleDocTemplate(str(ROOT/"report/Zippto_Night_Owl_Report.pdf"),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=54)
doc.build(S,onFirstPage=footer,onLaterPages=footer)
memo = """## CFO memo (one-page equivalent)

**To:** Chief Financial Officer · **Subject:** Night Owl rollout decision · **Period:** 28 Sep–22 Nov 2026

**Recommendation:** Hold national expansion. Run a four-week matched-store/time-block Bengaluru pilot; investigate consolidating night coverage elsewhere, but validate actual costs and capacity first.

**Evidence:** 29,343 night orders (16.89% share); 85.72% repeat; 80.31% on-time versus 66.58% by day. Night total CM is −INR 631,513 (−INR 21.52/order), versus +INR 97.17/order by day. Variable CM INR 48.71/order does not absorb INR 2.061m fixed cost across 896 store-nights. Break-even 47.22 orders/store-night versus 32.75 actual, a 44.18% volume gap at unchanged economics. Bengaluru is closest (44.96 vs 46.57).

**Experiment:** +14.85% night orders per assigned user for free delivery; profitability and uncertainty are not established. Keep offer in controlled experiment.

**Gates:** positive contribution across multiple weeks, stable SLA, no unacceptable refund-rate increase; measure day-order displacement and incremental costs. Finance validates costs, operations owns staffing, analytics owns causal evaluation. Do not infer national forecasts or store-specific profitability from city averages.
"""
md="# Zippto Night Owl | decision report\n\nOfficial v1.1 challenge data. Launch 28 Sep–22 Nov 2026 IST.\n\n"+memo+"\n## Official answers and executable SQL\n"
for i in range(1,13):
    md+=f"\n### Q{i:02} · {q[i][0]}\n\n{q[i][1]}\n\n```sql\n{A[f'Q{i:02}']['sql']}\n```\n"
md+="\n## Methodology\n\nDeduplicate order_id after normalized city and timestamp fields; remove tests, cancelled and refund event rows from delivered counts. Convert explicit UTC to IST; link negative refunds to originals using -R suffix. Night 00:00–04:00 IST (end exclusive). Full 896 store-night calendar includes zero-order nights. Q6 uses stated cost sheet: 22% of (GMV − discount) + delivery fee less rider, packaging and fixed cost. Refunds treated separately. Experiment denominator includes all assigned users. AI-assisted implementation; participant independent reproduction required. Raw data not in public repo.\n"
(ROOT/"report/REPORT.md").write_text(md)
