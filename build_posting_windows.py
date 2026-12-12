"""Build circle_posting_windows.csv from archived captures of Circle's and Centre's transparency pages.
listing_captures.csv and listing_pdf_links.csv were collected with collect_listing_pages.py (Internet Archive CDX API and
captures in id_ mode, 2021-2025). Run in the folder of File S1: python build_posting_windows.py
"""
import pandas as pd, re, numpy as np
M={m:i for i,m in enumerate(['january','february','march','april','may','june','july','august','september','october','november','december'],1)}
M.update({'jan':1,'feb':2,'mar':3,'apr':4,'jun':6,'jul':7,'aug':8,'sep':9,'sept':9,'oct':10,'nov':11,'dec':12})
c=pd.read_csv('circle_attestation_dates_v11.csv')
c['ym']=c.as_of.str[:7]
sign2ym={pd.Timestamp(s):ym for s,ym in zip(c.sign_date,c.ym)}
def ym_of(url):
    f=url.split('/')[-1].lower().replace('%20',' ')
    if 'eur' in f.split('_')[0] or 'euro' in url.lower(): return None
    m=re.search(r'(january|february|march|april|may|june|july|august|september|sept|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)[ \-_]*(20\d\d|\d\d)?\b',f)
    yr=re.search(r'(20\d\d)',f)
    if m and ('report' in f or 'attestation' in f):
        mon=M[m.group(1)]; y=m.group(2)
        if y: y=int(y) if len(y)==4 else 2000+int(y)
        else:
            folder=re.search(r'/(20\d\d)/',url); y=int(folder.group(1)) if folder else (int(yr.group(1)) if yr else None)
        return f'{y}-{mon:02d}' if y else None
    d=re.search(r'reserves_?(\d{8})',f)
    if d:
        s=d.group(1)
        for fmt in ('%Y%m%d','%m%d%Y'):
            try:
                t=pd.Timestamp(pd.to_datetime(s,format=fmt))
                for k in range(-3,4):
                    if t+pd.Timedelta(days=k) in sign2ym: return sign2ym[t+pd.Timedelta(days=k)]
                if t.strftime('%Y-%m') in set(c.ym) and t.is_month_end: return t.strftime('%Y-%m')
                if s=='08242021': return '2021-06'
            except Exception: pass
        return 'unmapped:'+f
    return None
L=pd.read_csv('listing_pdf_links.csv',dtype=str)
L['ym']=L.pdf.map(ym_of)
um=L[L.ym.fillna('').str.startswith('unmapped')].drop_duplicates('pdf')
print('unmapped:',um.pdf.str.split('/').str[-1].tolist())
L=L[L.ym.notna()&~L.ym.str.startswith('unmapped')]
L['t']=pd.to_datetime(L.ts,format='%Y%m%d%H%M%S')
caps=pd.read_csv('listing_captures.csv',dtype=str); caps['t']=pd.to_datetime(caps.ts,format='%Y%m%d%H%M%S')
shown=L.groupby(['page','ts'])['ym'].apply(set).to_dict()
rows=[]
yms=sorted(c.ym)
for _,r in c.iterrows():
    ym=r.ym; prev=(pd.Period(ym,'M')-1).strftime('%Y-%m')
    hit=L[L.ym==ym]
    U=hit.t.min() if len(hit) else pd.NaT
    # lower bound: latest capture before U on a page that lists the previous month's report but not this one
    lb=pd.NaT
    if pd.notna(U):
        for _,cp in caps[caps.t<U].iterrows():
            s=shown.get((cp.page,cp.ts),set())
            if prev in s and ym not in s and (pd.isna(lb) or cp.t>lb): lb=cp.t
    rows.append(dict(as_of=r.as_of,sign_date=r.sign_date,first_listed=U,first_page=hit.loc[hit.t.idxmin(),'page'] if len(hit) else '',
                     last_listing_without=lb,pdf_first_capture=r.wayback_first_capture))
R=pd.DataFrame(rows)
R['sign']=pd.to_datetime(R.sign_date)
R['upper_days']=(R.first_listed.dt.normalize()-R.sign).dt.days
R['lower_days']=(R.last_listing_without.dt.normalize()-R.sign).dt.days

pd.set_option('display.width',250)
print(R[['as_of','sign_date','last_listing_without','first_listed','first_page','lower_days','upper_days']].to_string(index=False))

out=pd.DataFrame(dict(as_of=R.as_of,sign_date=R.sign_date,
  last_listing_without_utc=R.last_listing_without.dt.strftime('%Y-%m-%d %H:%M'),
  first_listed_utc=R.first_listed.dt.strftime('%Y-%m-%d %H:%M'),first_listed_page=R.first_page,
  delay_min_days=R.lower_days.clip(lower=0).astype(int),delay_max_days=R.upper_days.astype(int)))
out.to_csv('circle_posting_windows.csv',index=False)
