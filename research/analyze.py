"""Daily DOE station analysis, no imputation. Run from any directory."""
from pathlib import Path
import argparse, hashlib, re, zipfile, itertools, json, platform
import numpy as np
import pandas as pd
import scipy
from scipy.stats import kendalltau, theilslopes, spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
ROOT = Path(__file__).resolve().parent
STATIONS = pd.read_csv(ROOT/'station_metadata.csv').station.tolist()
ALIASES = {s.lower():s for s in STATIONS} | {'bhaisipati':'Bhaisepati','tu':'Kirtipur'}
DAYS = pd.date_range('2016-01-01','2025-12-31',name='date')
SEASONS = {1:'Winter',2:'Winter',12:'Winter',3:'Pre-monsoon',4:'Pre-monsoon',5:'Pre-monsoon',6:'Monsoon',7:'Monsoon',8:'Monsoon',9:'Monsoon',10:'Post-monsoon',11:'Post-monsoon'}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load_data(inputs, old_csv=None):
    frames=[]; inventory=[]
    for f in sorted(Path(inputs).rglob('*.xlsx')):
        years=re.findall(r'20\d{2}',f.name)
        year=int(years[0])
        if year==2016: # older layout explicitly requires a separate audited parser
            inventory.append(dict(file=f.name,sha256=sha(f),sheet='',status='older layout not parsed')); continue
        x=pd.ExcelFile(f)
        for sheet in x.sheet_names:
            station=ALIASES.get(sheet.strip().lower())
            if not station: continue
            a=pd.read_excel(x,sheet); a.columns=a.columns.str.strip().str.lower()
            assert {'date','pm2.5'} <= set(a.columns), (f,sheet,a.columns)
            d=pd.DataFrame({'station':station,'date':pd.to_datetime(a.date,errors='coerce'),'raw':pd.to_numeric(a['pm2.5'],errors='coerce'),'source_sheet':sheet,'source_file':f.name,'source':'workbook'})
            inventory.append(dict(file=f.name,sha256=sha(f),sheet=sheet,rows=len(d),numeric=d.raw.notna().sum(),bad_dates=d.date.isna().sum(),nonnumeric=(a['pm2.5'].notna() & d.raw.isna()).sum(),out_of_year=(d.date.dt.year.ne(year)&d.date.notna()).sum(),status='parsed'))
            frames.append(d[d.date.dt.year.eq(year)])
    if old_csv:
        if str(old_csv).endswith('.zip'):
            with zipfile.ZipFile(old_csv) as z: old=pd.read_csv(z.open('data/doe_kathmandu_valley_pm25_daily_2016_2025.csv'))
        else: old=pd.read_csv(old_csv)
        old=old[old.source_period.astype(str).eq('2016-2020')].copy()
        old['date']=pd.to_datetime(old.date); old['raw']=old.pm25_ugm3
        old['source_file']=Path(old_csv).name; old['source']='legacy extraction (not independently verified)'
        frames.append(old[['station','date','raw','source_sheet','source_file','source']])
        inventory.append(dict(file=Path(old_csv).name,sha256=sha(Path(old_csv)),sheet='2016-2020 only',rows=len(old),numeric=old.raw.notna().sum(),status='provisional legacy'))
    raw=pd.concat(frames,ignore_index=True)
    raw=raw[raw.date.between(DAYS.min(),DAYS.max()) & raw.station.isin(STATIONS)].copy()
    raw['negative']=raw.raw.lt(0); raw['low_flag']=raw.raw.le(1)&raw.raw.ge(0); raw['high_flag']=raw.raw.gt(500)
    raw['pm25']=raw.raw.where(raw.raw.ge(0)&np.isfinite(raw.raw))
    # identical duplicate values collapse; conflicting valid readings become missing, never average blindly
    raw['duplicate']=raw.duplicated(['station','date'],keep=False)
    g=raw.groupby(['station','date'])
    clean=g.pm25.first().where(g.pm25.nunique()<=1).rename('pm25').reset_index()
    raw['conflict']=g.pm25.transform('nunique').gt(1)
    return raw,clean,pd.DataFrame(inventory)
def summarize(v):
    n=v.count()
    if not n:
        return pd.Series(dict(n=0, expected=len(v), coverage=0., mean=np.nan, median=np.nan, sd=np.nan, p05=np.nan, p95=np.nan, maximum=np.nan, who15_days=0, nepal40_days=0, who15_pct=np.nan, nepal40_pct=np.nan))
    return pd.Series(dict(n=n,expected=len(v),coverage=n/len(v),mean=v.mean(),median=v.median(),sd=v.std(),p05=v.quantile(.05),p95=v.quantile(.95),maximum=v.max(),who15_days=v.gt(15).sum(),nepal40_days=v.gt(40).sum(),who15_pct=100*v.gt(15).sum()/n if n else np.nan,nepal40_pct=100*v.gt(40).sum()/n if n else np.nan))
def block_ci(a,b,days=30,seed=2026):
    # resample non-overlapping calendar blocks, retaining missingness in joint dates
    key=(a.index-DAYS.min()).days//days
    blocks=[np.column_stack([a[key==k],b[key==k]]) for k in np.unique(key)]
    if len(blocks)<8: return [np.nan]*4
    rng=np.random.default_rng(seed); vals=[]
    for _ in range(999):
        x=np.concatenate([blocks[i] for i in rng.integers(len(blocks),size=len(blocks))])
        vals.append([np.mean(x[:,0]-x[:,1]),np.corrcoef(x.T)[0,1] if np.std(x[:,0])*np.std(x[:,1])>0 else np.nan])
    return np.nanpercentile(vals,[2.5,97.5],axis=0).T.ravel()
def run(inputs, old_csv, out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    raw,clean,inv=load_data(inputs,old_csv)
    inv.to_csv(out/'provenance.csv',index=False)
    raw.loc[raw[['negative','low_flag','high_flag','duplicate','conflict']].any(axis=1)].to_csv(out/'qc_flags_private.csv',index=False)
    wide=clean.pivot(index='date',columns='station',values='pm25').reindex(index=DAYS,columns=STATIONS)
    wide.to_csv(out/'daily_private.csv')
    q=raw.groupby(['station','source'])[['negative','low_flag','high_flag','duplicate','conflict']].sum().reset_index(); q.to_csv(out/'qc_summary.csv',index=False)
    def aggregate(kind,groups):
        records=[]
        for label, subset in groups:
            for st in STATIONS:
                records.append({kind:label,'station':st,**summarize(subset[st]).to_dict()})
        return pd.DataFrame(records)
    annual=aggregate('year',wide.groupby(wide.index.year)); annual['eligible75']=annual.coverage.ge(.75); annual['eligible90']=annual.coverage.ge(.90)
    annual.to_csv(out/'annual.csv',index=False)
    monthly=aggregate('month',wide.groupby(wide.index.to_period('M'))); monthly['eligible75']=monthly.coverage.ge(.75); monthly.to_csv(out/'monthly.csv',index=False)
    desc=aggregate('period',[('2016-2025 provisional',wide),('2021-2025 audited',wide.loc['2021':])]); desc.to_csv(out/'descriptive.csv',index=False)
    # complete eligible months, then equal month weighting within each seasonal cycle
    eligible=monthly[monthly.eligible75].copy(); eligible['calendar_month']=eligible.month.map(lambda x:x.month); eligible['season']=eligible.calendar_month.map(SEASONS)
    clim=eligible.groupby(['station','calendar_month'])['mean'].agg(['mean','count','std']).reset_index(); clim.to_csv(out/'monthly_climatology.csv',index=False)
    season=eligible.groupby(['station','season'])['mean'].agg(['mean','count','std']).reset_index(); season.to_csv(out/'seasonal.csv',index=False)
    trends=[]
    for st in STATIONS:
        for threshold in [.60,.75,.90]:
            for start in [2016,2021]:
                a=annual[(annual.station==st)&(annual.coverage>=threshold)&(annual.year>=start)]
                row=dict(station=st,coverage_threshold=threshold,start=start,n=len(a),years=';'.join(map(str,a.year)))
                if len(a)>=4:
                    sen=theilslopes(a['mean'],a.year); mk=kendalltau(a.year,a['mean'])
                    row.update(sen_ugm3_year=sen.slope,sen_low=sen.low_slope,sen_high=sen.high_slope,mk_tau=mk.statistic,mk_p_unadjusted=mk.pvalue)
                trends.append(row)
    pd.DataFrame(trends).to_csv(out/'trends_exploratory.csv',index=False)
    pairs=[]
    for start in [2016,2021]:
        for st1,st2 in itertools.combinations(STATIONS,2):
            p=wide.loc[str(start):,[st1,st2]].dropna()
            if len(p)<30: continue
            diff=p[st1]-p[st2]; lo,hi,rl,rh=block_ci(p[st1],p[st2]); lo14,hi14,_,_=block_ci(p[st1],p[st2],14)
            pairs.append(dict(start=start,station_a=st1,station_b=st2,n=len(p),mean_difference=diff.mean(),median_difference=diff.median(),pearson=p.corr().iloc[0,1],spearman=spearmanr(p[st1],p[st2]).statistic,ci30_low=lo,ci30_high=hi,r_ci30_low=rl,r_ci30_high=rh,ci14_low=lo14,ci14_high=hi14))
    pairs=pd.DataFrame(pairs); pairs.to_csv(out/'paired.csv',index=False)
    sens=[]
    for st in STATIONS:
        v=wide[st]
        for name, x in [('all_nonnegative',v),('exclude_flagged_le1_gt500',v.where(v.gt(1)&v.le(500)))]:
            sens.append(dict(station=st,scenario=name,**summarize(x).to_dict()))
    pd.DataFrame(sens).to_csv(out/'qc_sensitivity.csv',index=False)
    # gap runs by calendar, no reconstruction
    gaps=[]
    for st in STATIONS:
        missing=wide[st].isna(); runs=missing.ne(missing.shift()).cumsum()
        for _,v in missing.groupby(runs):
            if v.iloc[0]: gaps.append(dict(station=st,start=v.index[0],end=v.index[-1],days=len(v)))
    pd.DataFrame(gaps).to_csv(out/'gaps.csv',index=False)
    # official coordinates and analytical nearest nominal MERRA grid; validate against actual grid before use
    meta=pd.read_csv(ROOT/'station_metadata.csv'); meta['nominal_grid_lat']=(meta.latitude/.5).round()*.5; meta['nominal_grid_lon']=(meta.longitude/.625).round()*.625
    meta.to_csv(out/'grid_plan.csv',index=False)
    sns.set_theme(style='whitegrid',context='notebook')
    def save(name):
        plt.tight_layout(); plt.savefig(out/(name+'.png'),dpi=300,bbox_inches='tight'); plt.savefig(out/(name+'.pdf'),bbox_inches='tight'); plt.close()
    plt.figure(figsize=(11,5)); sns.heatmap(annual.pivot(index='station',columns='year',values='coverage')*100,vmin=0,vmax=100,cmap='viridis',annot=True,fmt='.0f',cbar_kws={'label':'Observed days (%)'}); plt.title('Calendar-day coverage (2016–2020 provisional)'); save('coverage')
    fig,axes=plt.subplots(4,2,figsize=(13,10),sharex=True)
    for st,ax in zip(STATIONS,axes.flat):
        ax.plot(wide.index,wide[st],lw=.5,color='#1b667c'); ax.axhline(40,color='#b55a30',ls='--',lw=.8); ax.set_title(st); ax.set_ylabel('µg/m³')
        ax.axvspan(DAYS.min(),pd.Timestamp('2021-01-01'),color='gray',alpha=.1)
    save('daily')
    plt.figure(figsize=(10,5))
    for st,a in annual.groupby('station'):
        plt.plot(a.year,a['mean'].where(a.eligible75),marker='o',label=st)
    plt.axvspan(2016,2020.5,color='gray',alpha=.1); plt.ylabel('Annual mean (µg/m³)'); plt.legend(ncol=2,fontsize=8); plt.title('Annual means: ≥75% calendar coverage'); save('annual')
    plt.figure(figsize=(10,5))
    for st,a in clim.groupby('station'): plt.plot(range(1,13),a.set_index('calendar_month')['mean'].reindex(range(1,13)),marker='o',label=st)
    plt.xticks(range(1,13)); plt.xlabel('Calendar month'); plt.ylabel('Mean of eligible monthly means (µg/m³)'); plt.legend(ncol=2,fontsize=8); save('climatology')
    plt.figure(figsize=(10,5)); sns.heatmap(annual.pivot(index='station',columns='year',values='nepal40_pct'),vmin=0,vmax=100,cmap='magma',annot=True,fmt='.0f',cbar_kws={'label':'Observed days >40 µg/m³ (%)'}); plt.title('Threshold frequency; see coverage separately'); save('exceedance')
    plt.figure(figsize=(8,6)); sns.heatmap(wide.corr(min_periods=30),vmin=-1,vmax=1,center=0,cmap='vlag',annot=True,fmt='.2f'); plt.title('Same-date Pearson correlations (≥30 paired days)'); save('correlation')
    plt.figure(figsize=(7,6)); plt.scatter(meta.longitude,meta.latitude,c='#146681');
    for _,r in meta.dropna(subset=['latitude']).iterrows(): plt.annotate(r.station,(r.longitude,r.latitude),xytext=(4,4),textcoords='offset points',fontsize=8)
    plt.xlabel('Longitude (°E)'); plt.ylabel('Latitude (°N)'); plt.title('DOE station coordinates (2024 report)'); save('stations')
    assert wide.index.is_unique and len(wide)==3653 and (wide.dropna(how='all').stack()>=0).all()
    assert annual.n.sum()==wide.count().sum() and (annual.n<=annual.expected).all()
    (out/'run.json').write_text(json.dumps(dict(python=platform.python_version(),pandas=pd.__version__,numpy=np.__version__,scipy=scipy.__version__,observed=int(wide.count().sum()),audited_2021_2025=int(wide.loc['2021':].count().sum()),seed=2026),indent=2))
    return wide
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--inputs',required=True); p.add_argument('--legacy'); p.add_argument('--out',default=str(ROOT/'results')); args=p.parse_args(); run(args.inputs,args.legacy,args.out)
