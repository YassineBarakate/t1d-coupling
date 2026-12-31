import os
import sys
from pathlib import Path
C=Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2'))
f=C/'bras.py'; s=f.read_text(encoding='utf-8-sig')
old="        s=s[(s.patient==pid)&(s.fold==fold)"
new='''        verifier_pplus(pid,per,fold)
        s=s[(s.patient==pid)&(s.fold==fold)'''
assert s.count(old)==1; s=s.replace(old,new)
old="def fiabilite(p,t):"
new='''def verifier_pplus(pid,per,fold):
    """Aucune cible d'ajustement ou de choix de P+ dans la validation du pli."""
    c=pd.read_csv(P5/'CHRONOLOGY_PROVENANCE.csv',dtype={'patient':str}); c=c[(c.patient==pid)&(c.fold==fold)&(c.panel=='C')]; assert len(c)==1; c=c.iloc[0]
    s=dict(np.load(I/f'train/{pid}_support.npz')); deb=int(s['t'][networks.design_rows(s,per)[1]].min())
    fit,choix=int(c.fit_end_min),int(c.internal_last)+120
    assert fit<deb and choix<deb,f'FUITE P+ {pid} {per}'
    return dict(patient=pid,pli=per,derniere_cible_ajustement=fit,derniere_cible_choix=choix,premiere_origine_validation=deb,marge_min=deb-max(fit,choix))
def fiabilite(p,t):'''
s=s.replace(old,new).replace("import networks,v5_final as v5,v3_core as core","import networks,design,v5_final as v5,v3_core as core").replace("networks.design_rows","design.rows")
f.write_text(s,encoding='utf-8')
f=C/'tests_etape2.py'; s=f.read_text(encoding='utf-8-sig')
s=s.replace("# 1. rejeu","for pid in P:\n    for per,fo in (('P1',2),('P2',3)):\n        r=verifier_pplus(pid,per,fo); ok(f'P+ sans fuite {pid} {per}',r['marge_min']>0,**r)\n# 1. rejeu",1); f.write_text(s,encoding='utf-8')
