"""Agreement between the authors' coding (Table S2) and the independent second coder.
Usage: python3 comp/kappa.py out/Second_Coder_Sheet_QualityIndex.xlsx"""
import sys, pandas as pd
from sklearn.metrics import cohen_kappa_score
a = pd.read_csv('comp/first_coder_codes.csv')
b = pd.read_excel(sys.argv[1], sheet_name='Coding').rename(columns={'(1) Total':'k1','(2) Composition':'k2','(3) Instrument detail':'k3','(4) Attested composition':'k4'})
m = a.merge(b[['ID','k1','k2','k3','k4']], on='ID')
assert m[['k1','k2','k3','k4']].notna().all().all(), 'second coder left blanks'
rows = []
for i in range(1, 5):
    x, y = m[f'c{i}'].astype(int), m[f'k{i}'].astype(int)
    rows.append(dict(criterion=i, agreement=(x == y).mean(), kappa=cohen_kappa_score(x, y) if x.nunique() > 1 or y.nunique() > 1 else float('nan'),
                     disagreements=', '.join(m.loc[x != y, 'ID'])))
m['score2'] = m[['k1','k2','k3','k4']].sum(axis=1) + 1
rows.append(dict(criterion='score', agreement=(m.score == m.score2).mean(), kappa=cohen_kappa_score(m.score, m.score2, weights='quadratic'), disagreements=', '.join(m.loc[m.score != m.score2, 'ID'])))
print(pd.DataFrame(rows).round(3).to_string(index=False))
