import json
import unittest
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
class ResultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=json.loads((ROOT/"results/answers.json").read_text())
        cls.d=pd.read_csv(ROOT/"results/daily.csv")
        cls.audit=json.loads((ROOT/"results/audit.json").read_text())
    def q(self,n): return self.a[f"Q{n:02}"]["rows"]
    def test_cleaning(self):
        a=self.audit
        self.assertEqual(a["raw_rows"]-a["duplicate_rows"]-a["test_rows"],a["valid_delivered"]+a["valid_cancelled"]+a["valid_refunded"])
        self.assertEqual(self.q(1)[0]["delivered_orders"],a["valid_delivered"])
    def test_daily_reconciles(self):
        self.assertEqual(self.d.orders.sum(),self.q(3)[0]["total_orders"])
        self.assertAlmostEqual(self.d.net_gmv.sum(),sum(x["net_gmv"] for x in self.q(2)),places=1)
        for x in self.q(6):
            self.assertAlmostEqual(self.d[self.d.period.eq(x["period"])].total_cm.sum(),x["total_cm"],places=3)
    def test_store_cost(self):
        self.assertEqual(self.d.store_nights.sum(),self.audit["night_enabled_stores"]*self.audit["launch_days"])
        self.assertEqual(self.d.fixed_cost.sum(),2300*self.d.store_nights.sum())
    def test_experiment(self):
        c,t=self.q(12)
        self.assertEqual(c["assigned_users"]+t["assigned_users"],42000)
        self.assertAlmostEqual(t["lift_vs_control_pct"],100*(t["orders_per_user"]/c["orders_per_user"]-1),places=7)
    def test_refunds_and_night_share(self):
        self.assertEqual(self.d[self.d.period.eq("Night")].orders.sum(),self.q(3)[0]["night_orders"])
        for row in self.q(9):
            sub=self.d[self.d.period.eq(row["period"])]
            self.assertAlmostEqual(100*sub.refund.sum()/sub.gmv.sum(),row["refund_rate_pct"],places=8)
if __name__=="__main__": unittest.main()
