"""Extended-period robustness (Table S4): routine disclosures from July 2019 to October 2026 (Circle attestations before April 2021,
Tether reports of March 2021 and of May 2025 to October 2026 added to the main sample), same method as the main analysis
(BTC market model, estimation window -250..-11, at least 50 observations, 21-day rule).
Run: python extend.py <folder with events_v11_base.csv and master_daily.csv> <this folder>"""
import sys, numpy as np, pandas as pd, statsmodels.api as sm
from scipy import stats
REPO, EXT = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
m = pd.read_csv(EXT + 'master_daily_2017_2026.csv', parse_dates=['date'])
for k in ['usdt', 'usdc', 'btc']: m[f'r_{k}'] = np.log(m[f'p_{k}']).diff()
m = m.reset_index(drop=True); idx = {d: i for i, d in enumerate(m['date'])}; n = len(m)
T0 = lambda d: idx.get(pd.Timestamp(d))
first = {k: m.index[m[f'p_{k}'].notna()][0] for k in ['usdt', 'usdc']}

# --- data consistency with the paper's snapshot
snap = pd.read_csv(REPO + 'master_daily.csv', parse_dates=['date'])[['date', 'p_usdt', 'p_usdc']].merge(m[['date', 'p_usdt', 'p_usdc']], on='date', suffixes=('_s', '_y'))
for k in ['usdt', 'usdc']:
    d = (snap[f'p_{k}_s'] - snap[f'p_{k}_y']).abs() * 1e4
    print(f'{k}: snapshot vs fresh Yahoo, overlap {len(snap)} days, max |diff| {d.max():.2f} bp, days >1bp {(d > 1).sum()}')

base = pd.read_csv(REPO + 'events_v11_base.csv', parse_dates=['event_date'])
base = base[['event_date', 'coin', 'routine']].assign(src='main')
new_rep = [('USDT', '2021-03-30'), ('USDT', '2025-05-01'), ('USDT', '2025-07-31'), ('USDT', '2025-10-31'), ('USDT', '2026-01-30'),
           ('USDT', '2026-05-01'), ('USDT', '2026-07-31'), ('USDT', '2026-10-30')]
c = pd.read_csv(EXT + 'circle_attestation_dates_2018_2021.csv', dtype=str)
for _, r in c.iterrows():
    d = r['sign_date']
    if d < '2021-04-27': new_rep.append(('USDC', d))    # Circle attestations before the main sample
new = pd.DataFrame(new_rep, columns=['coin', 'event_date']); new['event_date'] = pd.to_datetime(new['event_date']); new['routine'] = 1; new['src'] = 'added'
STRESS_NEW = [('USDT', '2019-04-25'), ('ALL', '2020-03-12'), ('ALL', '2025-10-10')]
STRESS_ALL = ['2019-04-25', '2020-03-12', '2021-10-15', '2022-05-09', '2022-05-12', '2022-11-08', '2022-11-11', '2023-03-10', '2025-10-10']

# 21-day rule for new events against every other event/stress of the same coin (stress wins; else the earlier one)
log = []
keep = []
for _, r in new.sort_values('event_date').iterrows():
    t = r['event_date']; coin = r['coin']
    conflicts = [s for cc, s in STRESS_NEW if cc in (coin, 'ALL') and abs((pd.Timestamp(s) - t).days) < 21]
    conflicts += [str(d.date()) for d in base.loc[base['coin'] == coin, 'event_date'] if abs((d - t).days) < 21]
    conflicts += [str(d.date()) for d in pd.to_datetime([k[1] for k in keep if k[0] == coin]) if abs((d - t).days) < 21]
    t0 = T0(t)
    if t0 is None: log.append((coin, t.date(), 'no price data')); continue
    if t0 - 250 < first[coin.lower()]: log.append((coin, t.date(), 'estimation window before price data')); continue
    if t0 + 10 >= n: log.append((coin, t.date(), 'event window beyond data')); continue
    if conflicts: log.append((coin, t.date(), f'21-day rule: {conflicts}')); continue
    keep.append((coin, str(t.date())))
print('\nnew events excluded:'); [print('  ', *x) for x in log]
newk = pd.DataFrame(keep, columns=['coin', 'event_date']); newk['event_date'] = pd.to_datetime(newk['event_date']); newk['routine'] = 1; newk['src'] = 'added'
ev = pd.concat([base, newk], ignore_index=True)
print('new events kept:', newk.groupby('coin').size().to_dict())

def car(coin, t0, lo, hi):
    y = f'r_{coin.lower()}'; est = m.iloc[t0 - 250:t0 - 10].dropna(subset=[y, 'r_btc'])
    if len(est) < 50: return np.nan
    b = sm.OLS(est[y], sm.add_constant(est['r_btc'])).fit().params; w = m.iloc[t0 + lo:t0 + hi + 1]
    return float((w[y] - b['const'] - b['r_btc'] * w['r_btc']).sum()) * 1e4
def tost(x, mg): return max(stats.ttest_1samp(x, -mg, alternative='greater').pvalue, stats.ttest_1samp(x, mg, alternative='less').pvalue)
def power_t(delta, sd, k):
    df = k - 1; ncp = delta / (sd / np.sqrt(k)); cc = stats.t.ppf(.975, df)
    return 1 - stats.nct.cdf(cc, df, ncp) + stats.nct.cdf(-cc, df, ncp)
def mde(sd, k):
    lo, hi = 1e-9, 50 * sd
    for _ in range(100):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if power_t(mid, sd, k) < .8 else (lo, mid)
    return hi
for w, (lo, hi) in {'CAR_-1_1': (-1, 1), 'CAR_-3_3': (-3, 3), 'CAR_-5_5': (-5, 5), 'CAR_-10_10': (-10, 10)}.items():
    ev[w] = [car(cn, T0(d), lo, hi) for cn, d in zip(ev['coin'], ev['event_date'])]

# peg deviation (from pre-event level) and supply change percentiles vs local non-event days
for k in ['usdt', 'usdc']: m[f'sd_{k}'] = m[f'p_{k}'] - 1
def peg(coin, t0):
    k = coin.lower(); d = m[f'sd_{k}'].iloc[t0 - 5:t0 + 6] * 1e4; pre = m[f'sd_{k}'].iloc[t0 - 60:t0 - 10].median() * 1e4
    return (d - pre).abs().max()
def sup(coin, t0):
    s = np.log(m[f'supply_{coin.lower()}']); return (s.iloc[t0 + 10] - s.iloc[t0 - 1]) * 100
def pct(ref, v):
    ref = np.asarray(ref, float); ref = ref[np.isfinite(ref)]
    if not np.isfinite(v) or len(ref) == 0: return np.nan
    return ((ref < v).mean() + .5 * (ref == v).mean()) * 100
def placebo(coin):
    ex = set()
    for d in list(ev.loc[ev['coin'] == coin, 'event_date']) + list(pd.to_datetime(STRESS_ALL)):
        t = T0(d)
        if t is not None: ex.update(range(t - 10, t + 11))
    return [i for i in range(first[coin.lower()] + 250, n - 11) if i not in ex]

R = ev[ev['routine'] == 1]
rows = []; nonev = []
for coin in ['USDT', 'USDC']:
    pl = placebo(coin)
    plpeg = {i: peg(coin, i) for i in pl[::2]}; plsup = {i: sup(coin, i) for i in pl[::2]}; plcar = {i: car(coin, i, -5, 5) for i in pl[::2]}
    for lab, days in [('before Apr 2021', [i for i in plcar if m['date'][i] < pd.Timestamp('2021-04-01')]), ('from Apr 2021', [i for i in plcar if m['date'][i] >= pd.Timestamp('2021-04-01')])]:
        v = np.array([plcar[i] for i in days]); v = v[np.isfinite(v)]
        if len(v): nonev.append(dict(coin=coin, period=lab, days=len(v), mean=round(v.mean(), 2), median=round(np.median(v), 2), sd=round(v.std(ddof=1), 1)))
    seen = []
    for label, sel in [('Main sample (Apr 2021 to Mar 2025)', R['src'] == 'main'), ('Extended sample', R['src'].notna()),
                       ('Before Apr 2021', R['event_date'] < '2021-04-01'), ('From Apr 2021 (main sample and later events)', R['event_date'] >= '2021-04-01'),
                       ('After Mar 2025', R['event_date'] > '2025-03-31'), ('Added events only', R['src'] == 'added')]:
        s = R[(R['coin'] == coin) & sel]
        x = s['CAR_-5_5'].dropna().values
        key = tuple(s['event_date'])
        if len(x) < 3 or key in seen: continue        # too few events, or the same events as a row above
        seen.append(key)
        pp = np.array([pct([v for i, v in plpeg.items() if abs(i - T0(d)) <= 250], peg(coin, T0(d))) for d in s['event_date']])
        ps = np.array([pct([v for i, v in plsup.items() if abs(i - T0(d)) <= 250], sup(coin, T0(d))) for d in s['event_date']])
        ps = ps[np.isfinite(ps)]
        pc = np.array([pct([v for i, v in plcar.items() if abs(i - T0(d)) <= 250], c) for d, c in zip(s['event_date'], s['CAR_-5_5'])]); pc = pc[np.isfinite(pc)]
        rows.append(dict(coin=coin, sample=label, N=len(x), mean=round(x.mean(), 2), p=round(stats.ttest_1samp(x, 0).pvalue, 3),
                         ci=f'[{stats.t.interval(.95, len(x)-1, x.mean(), x.std(ddof=1)/np.sqrt(len(x)))[0]:.2f}, {stats.t.interval(.95, len(x)-1, x.mean(), x.std(ddof=1)/np.sqrt(len(x)))[1]:.2f}]',
                         MDE=round(mde(x.std(ddof=1), len(x)), 1), TOST5=f'{tost(x, 5):.3g}', TOST10=f'{tost(x, 10):.3g}',
                         car_pct=round(np.median(pc), 0), car_pct_p=round(stats.wilcoxon(pc - 50).pvalue, 3),
                         peg_pct=round(np.median(pp), 0), peg_p=round(stats.wilcoxon(pp - 50).pvalue, 3),
                         sup_pct=round(np.median(ps), 0) if len(ps) >= 3 else np.nan, sup_p=round(stats.wilcoxon(ps - 50).pvalue, 3) if len(ps) >= 5 else np.nan))
out = pd.DataFrame(rows)
pd.set_option('display.width', 300); print('\nCAR(-5,+5), equivalence, and local percentiles of the CAR, the peg deviation and the supply change (routine disclosures)'); print(out.to_string(index=False))
nonev = pd.DataFrame(nonev); print('\nCAR(-5,+5) on non-event days (bp):'); print(nonev.to_string(index=False))
print('\nother windows, extended sample:')
for coin in ['USDT', 'USDC']:
    s = R[R['coin'] == coin]
    print(coin, {w: (round(s[w].mean(), 2), round(stats.ttest_1samp(s[w].dropna(), 0).pvalue, 3)) for w in ['CAR_-1_1', 'CAR_-3_3', 'CAR_-10_10']})
ev.to_csv(EXT + 'events_extended.csv', index=False); out.to_csv(EXT + 'extended_results.csv', index=False); nonev.to_csv(EXT + 'extended_nonevent_days.csv', index=False)
