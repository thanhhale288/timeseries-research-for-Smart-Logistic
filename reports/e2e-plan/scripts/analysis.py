
import json, sys, time, numpy as np, pandas as pd
out = {}
df = pd.read_csv('../data/DeliveryPlan.csv', header=None, low_memory=False)
df = df.rename(columns={0:'date',2:'cust_code',3:'cust',5:'item',10:'qty',11:'price',12:'amount',17:'area'})
df['date'] = pd.to_datetime(df['date'])
SNAP = pd.Timestamp('2026-12-08')
LAST_WEEK = pd.Timestamp('2026-11-30')  # tuần đầy đủ cuối cùng (W-MON)
df['week'] = df['date'] - pd.to_timedelta(df['date'].dt.dayofweek, unit='D')

# 1) theo tháng
m = df.groupby(df['date'].dt.to_period('M'))['qty'].sum()
out['monthly'] = {'labels':[str(p) for p in m.index], 'qty':[round(v/1e6,3) for v in m.values]}
# 2) theo tuần (tổng công ty) đến LAST_WEEK + phần KHGH tương lai
w = df.groupby('week')['qty'].sum()
hist = w[w.index <= LAST_WEEK]; fut = w[w.index > LAST_WEEK]
avg26 = hist[hist.index >= '2026-01-01'].mean()
out['weekly_hist'] = {'labels':[d.strftime('%Y-%m-%d') for d in hist.index], 'qty':[round(v/1e6,3) for v in hist.values]}
out['visibility'] = {'labels':[d.strftime('%Y-%m-%d') for d in fut.index], 'qty':[round(v/1e6,3) for v in fut.values], 'avg2026':round(avg26/1e6,3),
  'pct':[round(v/avg26*100,1) for v in fut.values]}
# 3) thứ trong tuần
out['dow'] = df['date'].dt.dayofweek.value_counts().sort_index().tolist()
# 4) Pareto mã hàng
iq = df[df.date<=SNAP].groupby('item')['qty'].sum().sort_values(ascending=False)
cum = (iq.cumsum()/iq.sum()).values
pts = [10,25,50,100,200,300,500,1000,1500,len(iq)]
out['pareto'] = {'n':[p for p in pts], 'share':[round(cum[min(p,len(cum))-1]*100,1) for p in pts], 'items':int(len(iq))}
days = df.groupby('item')['date'].nunique()
bins = [0,1,3,10,52,200,10000]; lab = ['1','2–3','4–10','11–52','53–200','>200']
out['days_hist'] = {'labels':lab, 'n':pd.cut(days,bins=bins,labels=lab).value_counts().reindex(lab).tolist()}
# 5) khách hàng
cs = df.groupby('cust')['amount'].sum().sort_values(ascending=False); tot = cs.sum()
names = {'CÔNG TY HONDA VIỆT NAM':'Honda VN','Công ty TNHH TECHNO ASSOCIE Việt Nam':'Techno Associe','Công ty hữu hạn công nghiệp Geo-Gear Vĩnh Phúc':'Geo-Gear','Công ty TNHH YAMAHA MOTOR Việt Nam':'Yamaha Motor','Công ty TNHH BROTHERS TECHNO':'Brothers Techno','Công ty Cổ phần Sản xuất và Kinh doanh VinFast':'VinFast'}
top = cs.head(6)
out['customers'] = {'labels':[names.get(k,k[:20]) for k in top.index]+['303 khách còn lại'], 'share':[round(v/tot*100,1) for v in top.values]+[round((tot-top.sum())/tot*100,1)]}
# 6) phân nhóm ADI/CV2 trên chuỗi tuần theo mã (2024-01-01..LAST_WEEK)
H = df[df.week<=LAST_WEEK]
piv = H.groupby(['item','week'])['qty'].sum().unstack(fill_value=0)
allw = pd.date_range('2024-01-01', LAST_WEEK, freq='W-MON'); piv = piv.reindex(columns=allw, fill_value=0)
seg = {}
for it, row in piv.iterrows():
    y = row.values
    # chỉ xét từ tuần phát sinh đầu tiên
    nz = np.flatnonzero(y>0)
    if len(nz)==0: continue
    y = y[nz[0]:]; nzv = y[y>0]
    n_hist = len(y)
    adi = len(y)/len(nzv); cv2 = (nzv.std()/nzv.mean())**2 if len(nzv)>1 else 0
    if n_hist < 13 or len(nzv) < 3: c='short'
    elif adi < 1.32: c = 'smooth' if cv2 < 0.49 else 'erratic'
    else: c = 'intermittent' if cv2 < 0.49 else 'lumpy'
    seg[it] = (c, row.sum())
sg = pd.DataFrame.from_dict(seg, orient='index', columns=['cls','qty'])
order = ['smooth','erratic','intermittent','lumpy','short']
out['segments'] = {'cls':order, 'n':[int((sg.cls==c).sum()) for c in order], 'qty_share':[round(sg.qty[sg.cls==c].sum()/sg.qty.sum()*100,1) for c in order]}
# 7) Tết
tet = {'2025':'2025-01-29','2026':'2026-02-17'}
tw = {}
for y,d in tet.items():
    d = pd.Timestamp(d); wk = d - pd.Timedelta(days=d.dayofweek)
    rng = [wk + pd.Timedelta(weeks=k) for k in range(-4,5)]
    base = hist[(hist.index>=wk-pd.Timedelta(weeks=12))&(hist.index<wk-pd.Timedelta(weeks=4))].median()
    tw[y] = [round(hist.get(r,0)/base*100,1) for r in rng]
out['tet'] = {'labels':[f'{k:+d}' for k in range(-4,5)], **tw}
# 8) ví dụ chuỗi: mã lớn nhất
top_item = iq.index[0]
s = piv.loc[top_item]
out['example'] = {'item':str(top_item), 'labels':[d.strftime('%Y-%m-%d') for d in s.index], 'qty':[round(v/1e3,1) for v in s.values]}
out['top_item_name'] = str(df.loc[df.item==top_item, 6].iloc[0])
# cột 17
out['area'] = df['area'].fillna('(trống)').value_counts().to_dict()
out['n_rows']=len(df); out['n_items']=int(df.item.nunique()); out['n_cust']=int(df.cust.nunique())
out['date_min']=str(df.date.min().date()); out['date_max']=str(df.date.max().date())
out['rows_future']=int((df.date>SNAP).sum())
core = days[days>=52].index
out['core'] = {'n':int(len(core)), 'qty_share':round(iq[iq.index.isin(core)].sum()/iq.sum()*100,1)}
piv.loc[piv.index.isin(core)].to_pickle(sys.argv[1]+'/core_weekly.pkl')
hist.to_pickle(sys.argv[1]+'/total_weekly.pkl')
json.dump(out, open(sys.argv[1]+'/eda.json','w'), ensure_ascii=False)
print('ok', {k:out[k] for k in ['segments','core','pareto','visibility']})
