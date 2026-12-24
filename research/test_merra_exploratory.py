import unittest
import numpy as np
import pandas as pd
from scipy.stats import pearsonr,linregress
from merra_exploratory import read_hourly,paired,monthly,summarize,block_ci,holdout
from tempfile import TemporaryDirectory
from pathlib import Path
class Tests(unittest.TestCase):
    def test_ols_and_pearson(self):
        p=pd.DataFrame({'merra':np.arange(1,101),'ground':2*np.arange(1,101)+3},index=pd.date_range('2022-01-01',periods=100));r=summarize(p)
        self.assertAlmostEqual(r['pearson_r'],pearsonr(p.merra,p.ground).statistic)
        self.assertAlmostEqual(r['ols_slope'],linregress(p.merra,p.ground).slope)
        self.assertAlmostEqual(r['ols_intercept'],3)
        self.assertAlmostEqual(r['ols_r2'],1)
    def test_hourly_midpoints(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'x.csv';f.write_text('\n'.join(['Title:,test']*7+['time, MERRA2_CNN_Surface_PM25']+[f'{t:%Y-%m-%d %H:%M:%S},1' for t in pd.date_range('2023-01-01 00:30',periods=48,freq='h')]+['2023-01-03 00:30']))
            a,prov=read_hourly(f);self.assertEqual(prov['invalid_timestamps'],1);self.assertEqual(a.loc['2023-01-02','count'],24);self.assertEqual(a.loc['2023-01-03','count'],6)
    def test_pair_no_missing(self):
        idx=pd.date_range('2023-01-01',periods=4);a=pd.Series([1,np.nan,3,4],index=idx);b=pd.DataFrame({'mean':[1,2,3,4],'count':[24,24,17,18]},index=idx)
        self.assertEqual(len(paired(a,b)),2);self.assertEqual(len(paired(a,b,24)),1)
    def test_monthly_threshold(self):
        p=pd.DataFrame({'merra':1.,'ground':2.},index=pd.date_range('2023-01-01',periods=23));self.assertEqual(len(monthly(p)),0)
        p.loc[pd.Timestamp('2023-01-24')]=[1.,2.];self.assertEqual(len(monthly(p)),1)
    def test_block_correl_and_slope(self):
        x=np.arange(365.);p=pd.DataFrame({'merra':x,'ground':2*x+1},index=pd.date_range('2022-01-01',periods=365));a=block_ci(p);self.assertAlmostEqual(a['r_low'],1);self.assertAlmostEqual(a['slope_high'],2)
    def test_holdout_unseen(self):
        x=np.arange(550.)%30+1;p=pd.DataFrame({'merra':x,'ground':2*x+1},index=pd.date_range('2022-01-01',periods=550));a=holdout(p);self.assertLess(a['calibrated_rmse'],1e-9);self.assertEqual(a['train_n'],365)
if __name__=='__main__':unittest.main()
