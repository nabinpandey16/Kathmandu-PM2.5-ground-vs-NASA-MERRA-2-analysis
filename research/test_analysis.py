import unittest
import numpy as np
import pandas as pd
from analyze import summarize, DAYS, block_ci
from nasa_validation import local_daily, evaluate
class Checks(unittest.TestCase):
    def test_missing_and_threshold(self):
        s=summarize(pd.Series([0,15,40,41,np.nan])); self.assertEqual(s.n,4);self.assertEqual(s.who15_days,2);self.assertEqual(s.nepal40_days,1);self.assertEqual(s.coverage,.8)
    def test_calendar(self): self.assertEqual(len(DAYS),3653)
    def test_timezone(self):
        h=pd.Series(1.,index=pd.date_range('2023-01-01 00:30',periods=48,freq='h')); d=local_daily(h)
        self.assertEqual(d.loc['2023-01-02'],1.);self.assertTrue(pd.isna(d.loc['2023-01-03']))
    def test_holdout_and_gap(self):
        idx=pd.date_range('2022-01-01',periods=800); m=pd.Series(np.arange(800.)%20+1,index=idx); y=2*m+3;y.iloc[-1]=np.nan
        score,full=evaluate(y,m)
        self.assertLess(score.loc[score.method.eq('linear'),'RMSE'].iloc[0],1e-8)
        self.assertEqual(full.is_reconstructed.sum(),1);self.assertTrue(pd.isna(full.observed.iloc[-1]))
    def test_block(self):
        idx=pd.date_range('2020-01-01',periods=365);a=pd.Series(np.arange(365.),index=idx);b=a-5
        lo,hi,*_=block_ci(a,b); self.assertAlmostEqual(lo,5);self.assertAlmostEqual(hi,5)
if __name__=='__main__':unittest.main()
