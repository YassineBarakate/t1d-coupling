import os
import sys; sys.path.insert(0,os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code'))
from donnees import *
with zipfile.ZipFile(Z) as z:
    n=[x for x in z.namelist() if re.search(r'(readme|\.md$|\.txt$|\.pdf$|demog|partic|pump|device|info)',x,re.I)] if (re:=__import__('re')) else 0
    print(n[:30])
    for x in n:
        if x.lower().endswith(('.md','.txt')):
            t=z.read(x).decode('utf8','replace'); print(x,len(t)); print('\n'.join(l for l in t.splitlines() if re.search(r'pump|insulin|basal|bolus|tandem|minimed|780|closed|loop|PAT1|PAT2|PAT3|PAT4',l,re.I))[:3500])
    for q in P:
        for k in ('Basal','Bolus'):
            d=pd.read_csv(io.BytesIO(z.read(ROOT+f'Insulin Data/{k} Data/UoM{k}{q}.csv'))); print(q,k,list(d.columns),len(d),{c:d[c].nunique() for c in d.columns if c.lower().endswith(('kind','type','unit'))})
import inspect; print(''.join(inspect.getsource(core)[:9000]))
