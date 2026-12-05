"""Rule-based coding of the four disclosure criteria from the text of each reserve report.

Usage:  python code_reports_by_rule.py <folder with the report PDFs> [output.csv]
The PDFs must be named with the report ID in front (R01_..., R02_...; see report_list.csv for the IDs and source URLs).
Requires pdftotext (poppler-utils) and pandas.

The rules are explicit text patterns. They were written by the authors after the reports had been coded by hand, in order
to check that the four criteria were applied in the same way to every report. The script is not an independent coder.

  (1) Total        1 if the report states total reserves, or asserts that reserves at least equal a stated number of tokens.
  (2) Composition  1 if one page has amounts or shares for at least two asset classes.
  (3) Detail       1 if, given (2), the report shows CUSIPs, a table by rating or by maturity bucket, the names of custodian
                   banks, or the average maturity of the assets held. Statements of investment limits ("minimum rating",
                   "maximum maturity") do not count.
  (4) Scope        1 if, given (2), the composition table stands on a page of the examined report and not on a page that the
                   accountant's opinion excludes (notes, pages marked "no assurance provided").
"""
import re, os, sys, glob, subprocess
import pandas as pd

# ---------- text extraction ----------
COMMON = re.compile(r'\b(the|and|of|to|in|is|at|on|USDC|Reserve)\b')

def _shift(s, k=29):
    # in a few PDFs (R09 to R11) the font encoding of some pages is shifted by 29: '5HVHUYH' -> 'Reserve'
    return ''.join(chr(ord(c) + k) if 0x21 <= ord(c) <= 0x5D else c for c in s)

def fix_page(page):
    out = []
    for line in page.split('\n'):
        d = _shift(line)
        if len(COMMON.findall(d)) > len(COMMON.findall(line)) or re.search(r'5HVHUYH|86\'&', line):
            out.append(d)
        else:
            out.append(line)
    return '\n'.join(out)

def pdf_pages(path):
    txt = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True).stdout
    pages = txt.split('\f')
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    lig = {'ﬁ': 'fi', 'ﬀ': 'ff', 'ﬂ': 'fl', 'ﬃ': 'ffi'}
    pages = [''.join(lig.get(c, c) for c in p) for p in pages]
    return [fix_page(p) for p in pages]

# ---------- rules ----------
# (1) total reserves, or the assertion that reserves at least equal the tokens in circulation
TOTAL_PATS = [
    r'held in custody accounts\s*[:=]?\s*\$[0-9,]{6,}',
    r'(fair value of assets|total fair value)[^\n]*\$\s?[0-9,]{6,}',
    r'at least equal(?: to)?[^\n]*(USDC|tokens)',
    r'(US Dollars held in custody accounts|fair value of US dollar denominated assets)[^\n]*\n?[^\n]*at least equal',
    r'total assets amount to at least\s*US[D$]\s?\$?\s?[0-9,]{6,}',
    r'Reserves for Tether tokens in circulation amount to\s*US\$\s?[0-9,]{6,}',
    r'TOTAL USDC RESERVE ASSETS[^\n]*[0-9,]{6,}',
]

# (2) a line that names an asset class and ends with an amount or a share
CLASSES = {
    'cash':      r'cash\s*(&|and)\s*(cash equivalents|bank deposits)|cash held|cash deposits|cash in circle reserve|TOTAL CASH',
    'treasury':  r'treasur(y|ies)\s*(bills|securities)?|US Treasuries',
    'repo':      r'repurchase agreements|reverse repo',
    'cp_cd':     r'commercial paper|yankee cds|certificates of deposit',
    'corp':      r'corporate bonds',
    'mmf':       r'money market funds',
    'muni':      r'municipal',
    'loans':     r'secured loans',
    'metals':    r'precious metals',
    'btc':       r'^\s*\d?\.?\s*bitcoin',
    'other':     r'other investments',
}
AMOUNT_AT_END = re.compile(r'(\$?\s?[0-9][0-9,]{2,}(\.[0-9]+)?|\b[0-9]+(\.[0-9]+)?\s*%|\(\s?[0-9,]+\)|\s-\s*$|\b0%)\s*$')

# (3) rating, maturity, issuer, CUSIP, or custodian bank of the assets held
DETAIL_PATS = {
    'CUSIP':                r'^\s*[0-9]{3}[0-9A-Z]{5}[0-9]\s+[0-9]{2}/[0-9]{2}/[0-9]{2}',
    'table by rating':      r'^\s*A-1\+?\s+\$?[0-9,]{6,}',
    'table by maturity':    r'^\s*0\s*[–-]\s*90 days\s+\$?[0-9,]{6,}',
    'average maturity':     r'(residual )?average maturity of less than \d+ days',
    'repo maturity/rating': r'maturity of 1 day',
    'custodian bank':       r'Bank of New York Mellon|Citizens Trust Bank|Customers Bank|Cross River Bank',
}
AGGREGATE_ONLY = {'average maturity', 'repo maturity/rating'}
POLICY = re.compile(r'minimum s&p rating|maximum maturity', re.I)      # investment limits are not holdings detail

# (4) scope of the accountant's opinion
UNASSURED_PAGE = re.compile(r'no assurance provided|\(no assurance', re.I)
NOTES_HEAD = re.compile(r'^\s*(notes and definitions|notes to the|notes)\s*$', re.I | re.M)
NOTES_EXCLUDED_BY_OPINION = re.compile(r'notes to the.{0,200}?(not been subject|no assurance|do not express)', re.I | re.S)
IN_REPORT_PAGE = re.compile(r'USDC Reserve Report|Consolidated Reserves Report|Key Financ\w* Information Report|'
                            r'Consolidated Financ\w* Figures|Reserves report', re.I)


def code_report(path):
    pages = pdf_pages(path)
    full = '\n'.join(pages)
    ev = {}

    # (1)
    t1 = [i + 1 for i, p in enumerate(pages) if any(re.search(x, p, re.I) for x in TOTAL_PATS)]
    c1 = int(bool(t1))
    ev[1] = f"p.{','.join(map(str, t1[:3]))}" if t1 else 'no statement of the total'

    # pages outside the opinion (notes, pages marked as not assured)
    notes_excluded = bool(NOTES_EXCLUDED_BY_OPINION.search(full))
    unassured = set()
    for i, p in enumerate(pages):
        head = '\n'.join([l for l in p.split('\n') if re.search(r'[A-Za-z]{3}', l)][:4])
        if UNASSURED_PAGE.search(p) or (notes_excluded and NOTES_HEAD.search(head)):
            unassured.add(i + 1)

    # (2)
    comp_pages = {}
    for i, p in enumerate(pages):
        found = set()
        for line in p.split('\n'):
            if POLICY.search(line) or len(line.strip()) > 140:
                continue
            if not AMOUNT_AT_END.search(line):
                continue
            for k, pat in CLASSES.items():
                if re.search(pat, line, re.I):
                    found.add(k)
        if len(found) >= 2:
            comp_pages[i + 1] = found
    c2 = int(bool(comp_pages))
    ev[2] = (f"p.{','.join(map(str, comp_pages))} ({', '.join(sorted(set().union(*comp_pages.values())))})"
             if comp_pages else 'no amounts or shares by asset class')

    # (3) only if there is a breakdown
    hits = {}
    if c2:
        for i, p in enumerate(pages):
            for line in p.split('\n'):
                if POLICY.search(line):
                    continue
                for k, pat in DETAIL_PATS.items():
                    if re.search(pat, line, re.I):
                        hits.setdefault(k, set()).add(i + 1)
    c3 = int(bool(hits))
    ev[3] = ('; '.join(f"{k} p.{','.join(map(str, sorted(v)))}" for k, v in hits.items())
             if hits else ('investment limits only (minimum rating, maximum maturity)' if POLICY.search(full) else 'totals by class only'))

    # (4)
    if not c2:
        c4, ev[4] = 0, 'no breakdown'
    else:
        assured = [pg for pg in comp_pages if pg not in unassured and IN_REPORT_PAGE.search(pages[pg - 1])]
        if assured:
            c4 = 1
            ev[4] = f"breakdown on p.{','.join(map(str, assured))}, a page of the examined report"
        else:
            c4 = 0
            why = ('page excluded from the opinion' if any(pg in unassured for pg in comp_pages)
                   else 'separate page, outside the items the opinion examines')
            ev[4] = f"breakdown on p.{','.join(map(str, comp_pages))}: {why}"

    flags = []
    if c3 and set(hits) <= AGGREGATE_ONLY:
        flags.append('(3) coded 1 on average maturity or rating in a footnote, not on instrument-level detail')
    if c2 and not c3 and POLICY.search(full):
        flags.append('(3) coded 0 because only investment limits are stated')
    if c2 and not c4 and not any(pg in unassured for pg in comp_pages):
        flags.append('(4) breakdown on a separate page that is not marked as excluded either')
    evidence = ' | '.join(f'({k}) {v}' for k, v in ev.items())
    if unassured:
        evidence += f" | pages excluded from the opinion: p.{','.join(map(str, sorted(unassured)))}"
    return c1, c2, c3, c4, '; '.join(flags), evidence


def run(pdf_dir):
    rows = []
    for path in sorted(glob.glob(os.path.join(pdf_dir, '**', '*.pdf'), recursive=True)):
        m = re.search(r'(R\d{2})_', os.path.basename(path))
        if not m:
            continue
        c = code_report(path)
        rows.append({'ID': m.group(1), 'c1': c[0], 'c2': c[1], 'c3': c[2], 'c4': c[3], 'score': 1 + sum(c[:4]),
                     'borderline': c[4], 'evidence': c[5], 'file': os.path.basename(path)})
    return pd.DataFrame(rows).drop_duplicates('ID').sort_values('ID').reset_index(drop=True)


if __name__ == '__main__':
    df = run(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else 'quality_codes_rule_based.csv'
    df.to_csv(out, index=False)
    print(f'{len(df)} reports coded -> {out}')
    print(df[['c1', 'c2', 'c3', 'c4']].sum().to_string())
