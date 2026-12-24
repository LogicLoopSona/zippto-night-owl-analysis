"""Rebuild public aggregate results from the official, privately held v1.1 dataset."""
import argparse
import json
import re
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
LAUNCH = pd.Timestamp("2026-09-28")
END = pd.Timestamp("2026-11-22")
CITY = {"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru",
        "mumbai":"Mumbai","bombay":"Mumbai","gurugram":"Gurugram","gurgaon":"Gurugram",
        "hyderabad":"Hyderabad","hyd":"Hyderabad"}

def canonical_city(series):
    result = series.str.strip().str.casefold().map(CITY)
    if result.isna().any():
        raise ValueError("Unknown city spelling")
    return result

def parse_ist(series):
    utc = series.str.endswith("Z")
    # Parse both encodings as UTC, then move explicitly UTC-tagged records to IST.
    parsed = pd.to_datetime(series, format="mixed", utc=True).dt.tz_localize(None)
    return parsed + pd.to_timedelta(utc.astype(int)*330, unit="m")

def load(raw):
    raw = Path(raw)
    o = pd.read_csv(raw/"orders.csv")
    counts = {"raw_rows":len(o),"raw_utc_rows":int(o.created_at.str.endswith("Z").sum()),
              "duplicate_rows":int(o.duplicated("order_id").sum())}
    o["city"] = canonical_city(o.city)
    o["created_ist"] = parse_ist(o.created_at)
    cols = [c for c in o.columns if c not in ("created_at","source_system")]
    assert not o.drop_duplicates(cols).duplicated("order_id").any(), "Conflicting order-id duplicate"
    o = o.drop_duplicates("order_id")
    counts["deduplicated_rows"] = len(o)
    counts["test_rows"] = int(o.is_test.sum())
    o = o[~o.is_test].copy()
    counts.update({f"valid_{k.lower()}":int(v) for k,v in o.status.value_counts().items()})
    d = o[o.status=="DELIVERED"].copy()
    refunds = o[o.status=="REFUNDED"].copy()
    assert refunds.gmv.le(0).all()
    refunds["order_id"] = refunds.order_id.str.replace(r"-R$","",regex=True)
    assert refunds.order_id.isin(d.order_id).all(), "Orphan refund"
    d = d.merge((-refunds.groupby("order_id").gmv.sum()).rename("refund"),on="order_id",how="left")
    d["refund"] = d.refund.fillna(0)
    d["day"] = d.created_ist.dt.strftime("%Y-%m-%d")
    d["hour"] = d.created_ist.dt.hour
    d["period"] = d.hour.lt(4).map({True:"Night",False:"Day"})
    d["on_time"] = (d.delivered_minutes<=d.promised_minutes).astype(int)
    assert d.delivered_minutes.notna().all() and d.promised_minutes.notna().all()
    cost = json.loads((raw/"cost_sheet.json").read_text())
    rider = pd.read_csv(raw/"cost_rider_by_hour.csv")
    d = d.merge(rider,on="hour",validate="many_to_one").rename(columns={"rider_cost_per_order":"rider_cost"})
    d["packaging"] = cost["packaging_cost_per_order"]
    d["revenue"] = cost["gross_margin_on_goods"]*(d.gmv-d.discount)+d.delivery_fee
    d["base_cm"] = d.revenue-d.rider_cost-d.packaging
    stores = pd.read_csv(raw/"stores.csv")
    stores["city"] = canonical_city(stores.city)
    assert d.city.eq(d.store_id.map(stores.set_index("store_id").city)).all()
    eligible = stores[stores.night_enabled][["store_id","city"]]
    nights = pd.DataFrame({"day":pd.date_range(LAUNCH,END).strftime("%Y-%m-%d")}).merge(eligible,how="cross")
    nights["fixed_cost"] = cost["night_store_cost_per_store_per_night_inr"]
    n = d[(d.day>=str(LAUNCH.date())) & (d.day<=str(END.date())) & (d.period=="Night")]
    assert n.store_id.isin(eligible.store_id).all()
    nights = nights.merge(n.groupby(["store_id","day"]).size().rename("orders"),on=["store_id","day"],how="left")
    nights["orders"] = nights.orders.fillna(0).astype(int)
    counts.update({"clean_delivered":len(d),"linked_refund_rows":len(refunds),"night_enabled_stores":len(eligible),
                   "launch_days":int((END-LAUNCH).days+1),"store_nights":len(nights),
                   "zero_order_store_nights":int(nights.orders.eq(0).sum())})
    assignment = pd.read_csv(raw/"experiment_assignment.csv")
    assert assignment.customer_id.is_unique
    assert pd.to_datetime(assignment.assigned_at).eq(LAUNCH).all()
    assert set(assignment.experiment_group)=={"control","free_delivery"}
    return d,nights,assignment,counts

def main(raw, output=ROOT/"results"):
    output = Path(output); output.mkdir(parents=True,exist_ok=True)
    d,nights,assignment,counts = load(raw)
    con = sqlite3.connect(":memory:")
    d.to_sql("orders",con,index=False)
    nights.to_sql("store_nights",con,index=False)
    assignment.to_sql("assignment",con,index=False)
    pd.DataFrame(counts.items(),columns=["metric","value"]).to_sql("audit",con,index=False)
    con.execute(f"CREATE VIEW launch_orders AS SELECT * FROM orders WHERE day BETWEEN '{LAUNCH.date()}' AND '{END.date()}'")
    sql = (ROOT/"sql/queries.sql").read_text()
    parts = re.split(r"^-- (Q\d\d)\s*$",sql,flags=re.M)
    answers = {}
    for key,query in zip(parts[1::2],parts[2::2]):
        df = pd.read_sql_query(query.strip(),con)
        answers[key] = {"sql":query.strip(),"rows":json.loads(df.to_json(orient="records",double_precision=12))}
    # Daily city-period aggregate, with fixed cost attached to the complete city-day grid.
    daily = pd.read_sql_query("""
      WITH a AS (
        SELECT day,city,period,COUNT(*) AS orders,SUM(gmv) AS gmv,SUM(refund) AS refund,
               SUM(gmv-refund) AS net_gmv,SUM(on_time) AS on_time_orders,
               SUM(revenue) AS revenue,SUM(rider_cost) AS rider_cost,
               SUM(packaging) AS packaging,SUM(base_cm) AS base_cm
        FROM launch_orders GROUP BY day,city,period
      ), b AS (
        SELECT day,city,SUM(fixed_cost) AS fixed_cost,COUNT(*) AS store_nights,
               SUM(orders=0) AS zero_order_store_nights
        FROM store_nights GROUP BY day,city
      ), grid AS (
        SELECT b.*, 'Night' AS period FROM b UNION ALL
        SELECT day,city,0,0,0,'Day' FROM b
      )
      SELECT grid.day,grid.city,grid.period,COALESCE(a.orders,0) AS orders,
        COALESCE(gmv,0) AS gmv,COALESCE(refund,0) AS refund,COALESCE(net_gmv,0) AS net_gmv,
        COALESCE(on_time_orders,0) AS on_time_orders,COALESCE(revenue,0) AS revenue,
        COALESCE(rider_cost,0) AS rider_cost,COALESCE(packaging,0) AS packaging,
        grid.fixed_cost,COALESCE(base_cm,0)-grid.fixed_cost AS total_cm,
        grid.store_nights,grid.zero_order_store_nights
      FROM grid LEFT JOIN a ON grid.day=a.day AND grid.city=a.city AND grid.period=a.period
      ORDER BY grid.day,grid.city,grid.period
    """,con)
    assert daily.orders.sum()==answers["Q03"]["rows"][0]["total_orders"]
    assert abs(daily.net_gmv.sum()-sum(x["net_gmv"] for x in answers["Q02"]["rows"]))<.1
    for row in answers["Q06"]["rows"]:
        assert abs(daily.loc[daily.period.eq(row["period"]),"total_cm"].sum()-row["total_cm"])<.01
    daily.to_csv(output/"daily.csv",index=False,float_format="%.6f")
    (output/"answers.json").write_text(json.dumps(answers,indent=2)+"\n")
    (output/"audit.json").write_text(json.dumps(counts,indent=2)+"\n")
    print(json.dumps({k:v["rows"] for k,v in answers.items()},indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--data",required=True); p.add_argument("--output",default=str(ROOT/"results")); a=p.parse_args()
    main(a.data,a.output)
