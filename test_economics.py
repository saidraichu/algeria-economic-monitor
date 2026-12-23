import io
import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import numpy as np
import pandas as pd
from economics import snapshot, wide, correlation, regression, fetch_series, merge_data

class TestEconomics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backup=snapshot(Path(__file__).with_name("algeria_economy.csv"))
        cls.data=wide(cls.backup)

    def test_snapshot(self):
        self.assertEqual(len(self.data),26)
        self.assertEqual(self.data.Oil_Rents.isna().sum(),4)
        self.assertAlmostEqual(self.data.loc[2025,"GDP_Billion_USD"],287.031225987736)
        self.assertEqual(self.data.loc[2022:2025,"Oil_Rents"].count(),0)

    def test_pairwise(self):
        columns=["GDP_Growth","Inflation","Unemployment","Oil_Rents"]
        m,n=correlation(self.data.loc[2022:2025],columns)
        self.assertEqual(n.loc["GDP_Growth","Inflation"],4)
        self.assertTrue(np.isfinite(m.loc["GDP_Growth","Inflation"]))
        self.assertTrue(np.isnan(m.loc["GDP_Growth","Oil_Rents"]))

    def test_regression(self):
        pairs,r=regression(self.data,"Oil_Rents","GDP_Growth")
        self.assertEqual(r["n"],22)
        self.assertAlmostEqual(r["r"],pairs.Oil_Rents.corr(pairs.GDP_Growth))
        _,s=regression(self.data.drop(index=2020),"Oil_Rents","GDP_Growth")
        self.assertEqual(s["n"],21)
        self.assertAlmostEqual(s["r"],0.16346915120252398)
        self.assertIsNone(regression(self.data.loc[2022:2025],"Oil_Rents","GDP_Growth")[1])

    def test_api_and_new_year_merge(self):
        def opener(request,timeout):
            page=int(parse_qs(urlsplit(request.full_url).query)["page"][0])
            records=([{"countryiso3code":"DZA","value":290e9,"date":"2026","obs_status":""},
                      {"countryiso3code":"DZA","value":300e9,"date":"2027","obs_status":"F"}] if page==1 else
                     [{"countryiso3code":"MAR","value":160e9,"date":"2026","obs_status":""},
                      {"countryiso3code":"DZA","value":None,"date":"2025","obs_status":""}])
            return io.BytesIO(json.dumps([{"pages":2},records]).encode())
        live=fetch_series(("DZA","MAR"),"GDP_Billion_USD",last=2027,opener=opener)
        self.assertEqual(len(live),2)
        joined=merge_data(self.backup,live)
        d=wide(joined)
        self.assertAlmostEqual(d.loc[2026,"GDP_Billion_USD"],290)
        self.assertAlmostEqual(d.loc[2025,"GDP_Billion_USD"],self.data.loc[2025,"GDP_Billion_USD"])
        self.assertTrue(pd.isna(d.loc[2026,"Oil_Rents"]))
        self.assertEqual(d.index.max(),2026)
        self.assertEqual(wide(joined,"MAR").loc[2026,"GDP_Billion_USD"],160)

    def test_empty_and_constant(self):
        self.assertTrue(wide(self.backup,"FRA",2000,2025).isna().all().all())
        constant=self.data.copy()
        constant["Oil_Rents"]=1
        self.assertIsNone(regression(constant,"Oil_Rents","GDP_Growth")[1])

if __name__=="__main__":
    unittest.main()
