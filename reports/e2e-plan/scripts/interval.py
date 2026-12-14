
import json, sys, pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import AutoTheta
def main():
    d=sys.argv[1]
    s = pd.read_pickle(d+'/total_weekly.pkl')
    s = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq='W-MON'), fill_value=0)
    df = pd.DataFrame({'unique_id':'TONG','ds':s.index,'y':s.values})
    cut = pd.Timestamp('2026-08-31')
    train = df[df.ds<=cut]; test = df[(df.ds>cut)].head(13)
    sf = StatsForecast(models=[AutoTheta(season_length=52)], freq='W-MON', n_jobs=1)
    fc = sf.forecast(df=train, h=13, level=[80])
    hist = train.tail(26)
    out = {'hist_ds':[str(x.date()) for x in hist.ds], 'hist_y':[round(v/1e6,3) for v in hist.y],
      'ds':[str(x.date()) for x in fc.ds], 'p50':[round(v/1e6,3) for v in fc['AutoTheta']],
      'lo':[round(v/1e6,3) for v in fc['AutoTheta-lo-80']], 'hi':[round(v/1e6,3) for v in fc['AutoTheta-hi-80']],
      'y':[round(v/1e6,3) for v in test.y]}
    inside = sum(1 for a,l,h in zip(out['y'],out['lo'],out['hi']) if l<=a<=h)
    out['coverage']=inside
    json.dump(out, open(d+'/interval.json','w'))
    print('coverage', inside, '/13')
if __name__=='__main__': main()
