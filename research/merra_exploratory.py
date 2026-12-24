"""Exploratory DOE comparison to existing one-cell all-QFLAG Giovanni series.
Usage: python research/merra_exploratory.py --ground research/results/daily_private.csv --hourly <Giovanni CSV> --out research/merra_results
"""
from pathlib import Path
import argparse, json, hashlib, platform
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEED=2026
def read_hourly(path):
    raw=pd.read_csv(path,skiprows=7,skipinitialspace=True)
    assert raw.columns[0].strip()=='time' and 'MERRA2_CNN_Surface_PM25' in raw.columns[1]
    t=pd.to_datetime(raw.iloc[:,0],format='%Y-%m-%d %H:%M:%S',errors='coerce',utc=True)
    x=pd.to_numeric(raw.iloc[:,1],errors='coerce')
    valid_time=t.notna()
    s=pd.Series(x[valid_time].to_numpy(),index=pd.DatetimeIndex(t[valid_time]),name='merra').sort_index()
    assert s.index.is_unique, 'duplicate hourly times'
    assert (s.index.minute==30).all(), 'unexpected time centers'
    # Leave negative/fill and non-finite values missing, never clip.
    valid=s.where(s.ge(0)&np.isfinite(s))
    loc=valid.copy();loc.index=loc.index.tz_convert('Asia/Kathmandu').tz_localize(None)
    day=loc.resample('D').agg(['mean','count'])
    day.index.name='date'
    return day,dict(raw_rows=len(raw),invalid_timestamps=int((~valid_time).sum()),valid_hourly=int(valid.count()),missing_or_negative_valid_timestamp=int(valid.isna().sum()),first_utc=str(s.index.min()),last_utc=str(s.index.max()))

def summarize(p):
    x=p.merra.to_numpy();y=p.ground.to_numpy();n=len(p)
    if n<3 or np.std(x)==0 or np.std(y)==0: return {}
    r=float(np.corrcoef(x,y)[0,1]);slope,intercept=np.polyfit(x,y,1)
    err=x-y
    return dict(n=n,first_date=str(p.index.min().date()),last_date=str(p.index.max().date()),
        pearson_r=r,spearman_r=float(spearmanr(x,y).statistic),ols_slope=float(slope),
        ols_intercept=float(intercept),ols_r2=r*r,raw_predictive_r2=1-float(np.sum(err**2)/np.sum((y-y.mean())**2)),
        bias_model_minus_ground=float(err.mean()),mae=float(np.abs(err).mean()),rmse=float(np.sqrt(np.mean(err**2))),
        ground_mean=float(y.mean()),model_mean=float(x.mean()))

def block_ci(p,block_days=30,reps=1999):
    """Nonoverlapping calendar blocks; resample occupied blocks and their paired observations jointly."""
    x=p.merra.to_numpy();y=p.ground.to_numpy();date=pd.DatetimeIndex(p.index)
    key=(date-date.min()).days//block_days
    block=pd.DataFrame({'block':key,'n':1.,'x':x,'y':y,'xx':x*x,'yy':y*y,'xy':x*y,'err':x-y}).groupby('block').sum().to_numpy()
    if len(block)<8: return {'blocks':len(block),'r_low':np.nan,'r_high':np.nan,'slope_low':np.nan,'slope_high':np.nan,'bias_low':np.nan,'bias_high':np.nan}
    rng=np.random.default_rng(SEED);draws=block[rng.integers(0,len(block),size=(reps,len(block)))].sum(axis=1)
    n,sx,sy,sxx,syy,sxy,se=draws.T
    vx=sxx-sx*sx/n;vy=syy-sy*sy/n;cov=sxy-sx*sy/n
    with np.errstate(invalid='ignore',divide='ignore'):
        r=cov/np.sqrt(vx*vy);slope=cov/vx
    q=np.nanpercentile(np.column_stack([r,slope,se/n]),[2.5,97.5],axis=0)
    return dict(blocks=len(block),r_low=q[0,0],r_high=q[1,0],slope_low=q[0,1],slope_high=q[1,1],bias_low=q[0,2],bias_high=q[1,2])

def paired(obs,day,min_hours=18):
    p=pd.concat([obs.rename('ground'),day['mean'].where(day['count']>=min_hours).rename('merra')],axis=1).dropna()
    return p[(p.ground>=0)&np.isfinite(p.ground)&np.isfinite(p.merra)]

def monthly(p):
    m=p.resample('MS').agg(['mean','count']);valid=m[('ground','count')]/m.index.days_in_month>=.75
    return m.loc[valid,[( 'ground','mean'),('merra','mean')]].droplevel(1,axis=1)

def holdout(p):
    tr=p.loc[p.index<'2023-01-01'];te=p.loc[p.index>='2023-01-01']
    row=dict(train_n=len(tr),test_n=len(te))
    if min(len(tr),len(te))<60 or tr.merra.nunique()<2:return row
    a,b=np.polyfit(tr.merra,tr.ground,1);pred=np.maximum(0,a*te.merra+b);y=te.ground
    for label,estimate in [('raw',te.merra),('calibrated',pred),('train_mean',np.repeat(tr.ground.mean(),len(te)))]:
        e=estimate-y;row[label+'_rmse']=np.sqrt(np.mean(e**2));row[label+'_mae']=np.abs(e).mean();row[label+'_bias']=e.mean()
    row.update(train_slope=a,train_intercept=b)
    return row

def panel(ax,p,st,limit=None):
    m=summarize(p)
    if not m: ax.text(.5,.5,'Insufficient paired records',ha='center',transform=ax.transAxes);return
    lim=limit or max(p.max().max()*1.04,1)
    ax.scatter(p.merra,p.ground,s=10,c='#246783',alpha=.35,edgecolors='none',rasterized=True)
    ax.plot([0,lim],[0,lim],color='#777',ls='--',lw=1.3,label='1:1')
    xx=np.array([p.merra.min(),p.merra.max()]);ax.plot(xx,m['ols_intercept']+m['ols_slope']*xx,color='#c35a2c',lw=1.8,label='OLS (within x range)')
    ax.set(xlim=(0,lim),ylim=(0,lim),title=st,aspect='equal')
    ax.text(.04,.96,f"n={m['n']:,}\nr={m['pearson_r']:.3f}\ny={m['ols_slope']:.2f}x{m['ols_intercept']:+.1f}",transform=ax.transAxes,va='top',fontsize=9,bbox=dict(facecolor='white',alpha=.85,edgecolor='none'))
    ax.grid(alpha=.18)

def run(ground,hourly,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    g=pd.read_csv(ground,index_col='date',parse_dates=True);assert g.index.is_unique
    day,prov=read_hourly(hourly)
    day.to_csv(out/'merra_daily_audit.csv');prov.update(sha256=hashlib.sha256(Path(hourly).read_bytes()).hexdigest(),python=platform.python_version(),day18=int(day['count'].ge(18).sum()),day24=int(day['count'].eq(24).sum()),seed=SEED)
    (out/'provenance.json').write_text(json.dumps(prov,indent=2))
    rows=[];sens=[];months=[];holds=[];anoms=[];allpairs={};matched=[]
    for st in g:
        p=paired(g[st],day);allpairs[st]=p
        if len(p)<3:continue
        matched.append(p.assign(station=st))
        s=summarize(p);ci=block_ci(p);ci14=block_ci(p,14)
        rows.append(dict(station=st,**s,**ci,**{f'block14_{k}':v for k,v in ci14.items()}))
        for name,q in [('24_hour',paired(g[st],day,24)),('audited_2021_onward',p.loc['2021':]),('exclude_flagged_ground',p[(p.ground>1)&(p.ground<=500)])]:
            sens.append(dict(station=st,scenario=name,**summarize(q)))
        m=monthly(p);months.append(dict(station=st,**summarize(m)))
        a=p-p.groupby(p.index.month).transform('mean');anoms.append(dict(station=st,**summarize(a),**block_ci(a)))
        holds.append(dict(station=st,**holdout(p)))
    metrics=pd.DataFrame(rows);metrics.to_csv(out/'daily_metrics.csv',index=False)
    for name,data in [('sensitivity',sens),('monthly_metrics',months),('deseasonalized_metrics',anoms),('holdout_metrics',holds)]:pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False)
    pd.concat(matched).to_csv(out/'paired_daily_private.csv',index_label='date')
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    lim=np.ceil(max(p.max().max() for p in allpairs.values())/25)*25
    def save(fig,name):
        fig.savefig(out/(name+'.png'),dpi=300,bbox_inches='tight');fig.savefig(out/(name+'.pdf'),bbox_inches='tight');plt.close(fig)
    fig,axes=plt.subplots(2,4,figsize=(15,9.5),sharex=True,sharey=True)
    for st,ax in zip(allpairs,axes.flat):panel(ax,allpairs[st],st,lim)
    fig.supxlabel('MERRA-2 CNN-HAQAST model PM₂.₅ (µg/m³)');fig.supylabel('DOE observed PM₂.₅ (µg/m³)')
    fig.suptitle('Single-cell exploratory comparison | all quality levels | ≥18 valid model hours per day')
    fig.legend(handles=axes.flat[0].get_legend_handles_labels()[0],labels=['1:1','OLS'],loc='lower center',bbox_to_anchor=(.5,.045),ncol=2,frameon=False)
    fig.subplots_adjust(left=.07,right=.99,top=.90,bottom=.14,wspace=.13,hspace=.30);save(fig,'scatter_all_stations')
    fig,axes=plt.subplots(2,4,figsize=(15,9.5),sharex=True,sharey=True)
    for st,ax in zip(allpairs,axes.flat):panel(ax,monthly(allpairs[st]),st,lim)
    fig.supxlabel('MERRA-2 matched monthly PM₂.₅ (µg/m³)');fig.supylabel('DOE matched monthly PM₂.₅ (µg/m³)')
    fig.suptitle('Monthly means of matched days | ≥75% calendar-day pair coverage')
    fig.legend(handles=axes.flat[0].get_legend_handles_labels()[0],labels=['1:1','OLS'],loc='lower center',bbox_to_anchor=(.5,.045),ncol=2,frameon=False)
    fig.subplots_adjust(left=.07,right=.99,top=.90,bottom=.14,wspace=.13,hspace=.30);save(fig,'scatter_monthly_all_stations')
    for st,p in allpairs.items():
        fig,ax=plt.subplots(figsize=(6,5.7));panel(ax,p,st);ax.set_xlabel('MERRA-2 model PM₂.₅ (µg/m³)');ax.set_ylabel('DOE observed PM₂.₅ (µg/m³)');ax.legend(loc='lower right',fontsize=8);fig.suptitle('Exploratory single-cell comparison (all QFLAG levels)',fontsize=10);save(fig,'scatter_'+st)
    fig,ax=plt.subplots(figsize=(8,5));d=metrics.sort_values('pearson_r');ax.errorbar(d.pearson_r,d.station,xerr=[d.pearson_r-d.r_low,d.r_high-d.pearson_r],fmt='o',color='#246783',capsize=3);ax.set(xlim=(-.1,1),xlabel='Pearson r (95% calendar-block bootstrap interval)',title='Same-date DOE vs. single-cell MERRA-2');ax.grid(axis='x',alpha=.25);fig.tight_layout();save(fig,'pearson_all_stations')
    assert metrics.n.sum()==sum(len(p) for p in allpairs.values())
    assert np.allclose(metrics.ols_r2,metrics.pearson_r**2)
    return metrics
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--ground',required=True);p.add_argument('--hourly',required=True);p.add_argument('--out',required=True);a=p.parse_args();print(run(a.ground,a.hourly,a.out).round(3).to_string(index=False))
