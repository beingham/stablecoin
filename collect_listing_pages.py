# Collects the archived listing pages (Internet Archive) and the Bitstamp/Binance minute prices used in Sections 3.1, 4.2, 4.5.
# Run with Python 3 and requests (about 30-60 minutes). Output: folder external_data/ and external_data.zip.
import requests, time, re, csv, io, zipfile, os, json, datetime as dt
from urllib.parse import unquote
OUT = 'external_data'; os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers['User-Agent'] = 'academic-research-script'
def get(url, **kw):
    for k in range(5):
        try:
            r = S.get(url, timeout=60, **kw)
            if r.status_code in (429, 503): time.sleep(10 * (k + 1)); continue
            return r
        except Exception as e:
            time.sleep(5 * (k + 1))
    return None
log = open(f'{OUT}/log.txt', 'w')
# ---------------- B1 ----------------
LISTING = ['circle.com/en/transparency', 'www.circle.com/en/transparency', 'circle.com/en/usdc/transparency',
           'www.circle.com/en/usdc/transparency', 'circle.com/transparency', 'www.circle.com/transparency',
           'circle.com/en/usdc', 'www.circle.com/en/usdc', 'centre.io/usdc-transparency', 'www.centre.io/usdc-transparency',
           'circle.com/en/usdc/usdc-transparency', 'www.circle.com/en/usdc-transparency', 'circle.com/en/usdc-transparency']
caps = []
for u in LISTING:
    r = get('https://web.archive.org/cdx/search/cdx', params=dict(url=u, output='json', fl='timestamp,original,statuscode,digest',
                                                                   filter='statuscode:200', collapse='digest', **{'from': '2021', 'to': '2025'}))
    rows = r.json()[1:] if (r is not None and r.ok and r.text.strip()) else []
    print(u, len(rows), file=log, flush=True); print(u, len(rows))
    caps += [dict(page=u, ts=x[0], original=x[1]) for x in rows]
    time.sleep(1)
with open(f'{OUT}/listing_captures.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['page', 'ts', 'original']); w.writeheader(); w.writerows(caps)
PDF = re.compile(r'https?://[^"\'\s<>]*?(?:USDCAttestationReports|attestation|Attestation|examination|Examination)[^"\'\s<>]*?\.pdf', re.I)
seen = []   # (page, ts, pdf_url)
for i, c in enumerate(sorted(caps, key=lambda z: z['ts'])):
    r = get(f"https://web.archive.org/web/{c['ts']}id_/{c['original']}")
    if r is None or not r.ok: print('fail', c, file=log, flush=True); continue
    links = set(m.group(0).replace('\\/', '/') for m in PDF.finditer(r.text))
    for l in links: seen.append(dict(page=c['page'], ts=c['ts'], pdf=unquote(l)))
    if i % 20 == 0: print(f'{i}/{len(caps)} captures read', flush=True)
    time.sleep(1)
with open(f'{OUT}/listing_pdf_links.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['page', 'ts', 'pdf']); w.writeheader(); w.writerows(seen)
# first appearance of each PDF file name on any listing page, and the last capture of that page before it
allts = {}
for c in caps: allts.setdefault(c['page'], []).append(c['ts'])
first = {}
for s in sorted(seen, key=lambda z: z['ts']):
    k = s['pdf'].split('/')[-1].lower()
    if k not in first:
        prev = [t for t in sorted(allts[s['page']]) if t < s['ts']]
        first[k] = dict(pdf_file=k, page=s['page'], first_seen=s['ts'], prev_capture_without=prev[-1] if prev else '', pdf_url=s['pdf'])
with open(f'{OUT}/pdf_first_seen.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['pdf_file', 'page', 'first_seen', 'prev_capture_without', 'pdf_url']); w.writeheader(); w.writerows(first.values())
print('B1 done:', len(caps), 'captures,', len(first), 'distinct PDFs')
# ---------------- B2 ----------------
def bitstamp(pair, start, end, step=60):
    out, t = [], int(start.timestamp())
    while t < int(end.timestamp()):
        r = get(f'https://www.bitstamp.net/api/v2/ohlc/{pair}/', params=dict(step=step, limit=1000, start=t))
        d = r.json().get('data', {}).get('ohlc', []) if (r is not None and r.ok) else []
        if not d: break
        out += d; t = int(d[-1]['timestamp']) + step; time.sleep(0.5)
    return out
st, en = dt.datetime(2023, 3, 9, tzinfo=dt.timezone.utc), dt.datetime(2023, 3, 14, tzinfo=dt.timezone.utc)
b = bitstamp('usdcusd', st, en)
with open(f'{OUT}/bitstamp_usdcusd_1m_20230309_13.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    for x in b:
        if int(x['timestamp']) < int(en.timestamp()): w.writerow([x['timestamp'], x['open'], x['high'], x['low'], x['close'], x['volume']])
print('Bitstamp rows', len(b))
for day in ['2023-03-09', '2023-03-10', '2023-03-11', '2023-03-12', '2023-03-13']:
    r = get(f'https://data.binance.vision/data/spot/daily/klines/USDCUSDT/1m/USDCUSDT-1m-{day}.zip')
    if r is not None and r.ok: open(f'{OUT}/binance_USDCUSDT-1m-{day}.zip', 'wb').write(r.content)
    print('Binance', day, r.status_code if r is not None else 'fail')
log.close()
with zipfile.ZipFile('external_data.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for fn in os.listdir(OUT): z.write(f'{OUT}/{fn}', fn)
try:
    from google.colab import files; files.download('external_data.zip')
except Exception:
    print('external_data.zip saved in the current folder')
