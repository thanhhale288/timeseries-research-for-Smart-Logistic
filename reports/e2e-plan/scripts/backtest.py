import json, sys, time, numpy as np, pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import Naive, SeasonalNaive, WindowAverage, AutoETS, AutoTheta, CrostonOptimized, ADIDA, IMAPA
import statsforecast
def main():
    d = sys.argv[1]
    piv = pd.read_pickle(d+'/core_weekly.pkl')
    long = piv.stack().rename('y').reset_index(); long.columns=['unique_id','ds','y']
    long['unique_id']=long['unique_id'].astype(str)
    # cắt bỏ phần trước tuần phát sinh đầu tiên của mỗi mã
    first = long[long.y>0].groupby('unique_id').ds.min()
    long = long[long.ds >= long.unique_id.map(first)]
    ln = long.groupby('unique_id').size(); keep = ln[ln >= 13+8*5+26].index
    res_drop = int((~ln.index.isin(keep)).sum()); long = long[long.unique_id.isin(keep)]
    tot = pd.read_pickle(d+'/total_weekly.pkl').rename('y').reset_index(); tot.columns=['ds','y']; tot['unique_id']='TONG'
    tot = tot.set_index('ds').reindex(pd.date_range(tot.ds.min(), tot.ds.max(), freq='W-MON'), fill_value=0).rename_axis('ds').reset_index(); tot['unique_id']='TONG'
    H, NW, STEP = 13, 6, 8
    def models():
        return [Naive(), SeasonalNaive(season_length=52), WindowAverage(window_size=4, alias='MA4'), WindowAverage(window_size=13, alias='MA13'),
                AutoETS(season_length=1, alias='AutoETS'), AutoTheta(season_length=52, alias='AutoTheta'),
                CrostonOptimized(), ADIDA(), IMAPA()]
    res = {'dropped_short': res_drop, 'versions':{'statsforecast':statsforecast.__version__,'pandas':pd.__version__}}
    for name, data in [('items', long), ('total', tot)]:
        t0=time.time()
        sf = StatsForecast(models=models(), freq='W-MON', n_jobs=1, fallback_model=Naive())
        cv = sf.cross_validation(df=data, h=H, n_windows=NW, step_size=STEP)
        cv = cv.reset_index() if 'unique_id' not in cv.columns else cv
        cols = [c for c in cv.columns if c not in ('unique_id','ds','cutoff','y')]
        nan_sn = int(cv['SeasonalNaive'].isna().sum()); cv['SeasonalNaive'] = cv['SeasonalNaive'].fillna(cv['Naive'])
        cv[cols] = cv[cols].fillna(0)
        cv['hstep'] = ((cv.ds - cv.cutoff).dt.days//7).astype(int)
        cv['bucket'] = pd.cut(cv.hstep, [0,4,9,13], labels=['1-4','5-9','10-13'])
        rows=[]
        for m in cols:
            e = cv[m].clip(lower=0) - cv.y
            r = {'model':m, 'WAPE':round(e.abs().sum()/cv.y.sum()*100,1), 'Bias':round(e.sum()/cv.y.sum()*100,1)}
            for b,g in cv.groupby('bucket', observed=True):
                eb = g[m].clip(lower=0)-g.y; r['WAPE_'+b]=round(eb.abs().sum()/g.y.sum()*100,1)
            rows.append(r)
        rows.sort(key=lambda r:r['WAPE'])
        res[name] = {'board':rows, 'cutoffs':[str(c.date()) for c in sorted(cv.cutoff.unique())], 'n_series':int(data.unique_id.nunique()), 'sec':round(time.time()-t0,1), 'nan_sn':nan_sn, 'n_rows':int(len(cv))}
        if name=='items':
            # mô hình tốt nhất theo từng mã
            per = {m:(cv.assign(ae=(cv[m].clip(lower=0)-cv.y).abs()).groupby('unique_id').ae.sum()) for m in cols}
            best = pd.DataFrame(per).idxmin(axis=1).value_counts()
            res[name]['wins'] = best.to_dict()
            # oracle chọn theo từng mã (tham khảo, lạc quan)
            bm = pd.DataFrame(per).min(axis=1).sum(); res[name]['oracle_WAPE']=round(bm/cv.y.sum()*100,1)
        else:
            last = cv[cv.cutoff==cv.cutoff.max()]
            res[name]['example'] = {'ds':[str(x.date()) for x in last.ds], 'y':[round(v/1e6,3) for v in last.y], 'SeasonalNaive':[round(v/1e6,3) for v in last['SeasonalNaive']], 'AutoETS':[round(v/1e6,3) for v in last['AutoETS']], 'AutoTheta':[round(v/1e6,3) for v in last['AutoTheta']], 'cutoff':str(last.cutoff.iloc[0].date())}
    json.dump(res, open(d+'/bt.json','w'), ensure_ascii=False)
    print(json.dumps({k:(v if k=='versions' else {kk:vv for kk,vv in v.items() if kk!='example'}) if isinstance(v,dict) else v for k,v in res.items()}, ensure_ascii=False)[:2300])

if __name__ == '__main__':
    main()
