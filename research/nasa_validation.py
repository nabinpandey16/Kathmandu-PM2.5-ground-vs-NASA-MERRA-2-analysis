"""Real run requires NASA hourly NetCDF files with QFLAG and confirmed ground day definition."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.linear_model import LinearRegression
from analyze import ROOT, DAYS

def local_daily(hourly, min_hours=18):
    """UTC midpoint timestamps assigned to local midpoint day (sensitivity to interval boundaries needed)."""
    h=hourly.sort_index()
    assert h.index.is_unique
    h.index=pd.DatetimeIndex(h.index).tz_localize('UTC').tz_convert('Asia/Kathmandu').tz_localize(None)
    a=h.resample('D').agg(['mean','count'])
    return a['mean'].where(a['count']>=min_hours)

def metrics(y,x):
    return dict(n=len(y),bias=float((x-y).mean()),MAE=mean_absolute_error(y,x),RMSE=np.sqrt(mean_squared_error(y,x)),pearson=y.corr(x),predictive_R2=r2_score(y,x))

def evaluate(obs, model, cutoff='2023-01-01'):
    p=pd.concat([obs.rename('obs'),model.rename('model')],axis=1).dropna()
    train=p.loc[p.index<pd.Timestamp(cutoff)]; test=p.loc[p.index>=pd.Timestamp(cutoff)]
    if min(len(train),len(test))<60 or train.model.nunique()<2: return None,None
    lr=LinearRegression().fit(train[['model']],train.obs)
    pred=pd.Series(np.maximum(0,lr.predict(test[['model']])),index=test.index)
    baseline=pd.Series(train.obs.mean(),index=test.index)
    scores=pd.DataFrame([dict(method='raw',**metrics(test.obs,test.model)),dict(method='training_mean',**metrics(test.obs,baseline)),dict(method='linear',**metrics(test.obs,pred))])
    scores['train_n']=len(train); scores['cutoff']=cutoff; scores['slope']=lr.coef_[0]; scores['intercept']=lr.intercept_
    # Reconstruction only post-cutoff, model availability, no observed value overwritten
    full=pd.concat([obs.rename('observed'),model.rename('model_raw')],axis=1)
    elig=full.observed.isna() & full.model_raw.notna() & (full.index>=pd.Timestamp(cutoff))
    full['reconstructed']=np.nan
    if elig.any(): full.loc[elig,'reconstructed']=np.maximum(0,lr.predict(full.loc[elig,['model_raw']].rename(columns={'model_raw':'model'})))
    full['is_reconstructed']=elig
    return scores,full

def extract(files,metadata):
    import xarray as xr
    chunks=[]
    for f in sorted(files):
        with xr.open_dataset(f) as ds:
            v=ds['MERRA2_CNN_Surface_PM25']; q=ds['QFLAG']
            assert {'time','lat','lon'}<=set(v.dims)
            assert v.attrs.get('units','').lower().replace(' ','') in ['ugm-3','ug/m3','µg/m³','μg/m³','ugm**-3','ugm^-3'], v.attrs
            v=v.where(q.isin([3,4]) & (v>=0) & np.isfinite(v))
            rows={}
            for r in metadata.dropna(subset=['latitude','longitude']).itertuples():
                z=v.sel(lat=r.latitude,lon=r.longitude,method='nearest')
                assert abs(float(z.lat)-r.latitude)<=.25001 and abs(float(z.lon)-r.longitude)<=.31251
                rows[r.station]=z.to_series()
            chunks.append(pd.DataFrame(rows))
    if not chunks: raise FileNotFoundError('No actual QFLAG-containing NetCDF inputs')
    h=pd.concat(chunks).sort_index(); assert h.index.is_unique
    return h.apply(local_daily)

def run(nc_dir, ground_csv, out):
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    obs=pd.read_csv(ground_csv,index_col='date',parse_dates=True)
    # training on audited years only, post-2022 held-out; 2025 only if real product coverage exists
    mdl=extract(Path(nc_dir).rglob('*.nc*'),pd.read_csv(ROOT/'station_metadata.csv')).reindex(DAYS)
    scores=[]
    for st in mdl:
        s,full=evaluate(obs[st].loc['2021':],mdl[st].loc['2021':])
        if s is not None:
            s['station']=st;scores.append(s);full.to_csv(out/f'{st}_reconstruction_private.csv')
    if not scores: raise ValueError('No stations have 60 train and 60 test pairs')
    pd.concat(scores).to_csv(out/'heldout_metrics.csv',index=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--nc-dir',required=True);p.add_argument('--ground',required=True);p.add_argument('--out',required=True);p.add_argument('--confirm-local-day',action='store_true');a=p.parse_args()
    if not a.confirm_local_day: p.error('Confirm DOE day definition before real validation')
    run(a.nc_dir,a.ground,a.out)
