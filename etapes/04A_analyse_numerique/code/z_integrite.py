"""Copies identiques aux originales, sources intactes, livrables sans identifiant ni glycemie mesuree."""
import os
from commun4a import *
import hashlib
SRC = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2')); T3C = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C'))
INTERDIT = {'id', 'pid', 'etude', 'source_file', 'y', 'g0', 'gp0', 'gs0', 'cgm', 'x', 'c', 'z', 'u', 'tdd', 'date'}

if __name__ == '__main__':
    h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    ok = {n: h(C / 'copies' / n) == h(SRC / r) for n, r in (('v3_core.py', 'v3_core.py'), ('v5_final.py', 'v5_final.py'), ('physics_g3.py', 'sources/g3/physics_g3.py'))}
    debut = (C / 'copies').stat().st_ctime
    mod = [str(p) for r in (SRC, T3C) for p in r.rglob('*') if p.is_file() and p.stat().st_mtime > debut]
    csv = [p for p in O.rglob('*.csv')]; faute = {}
    for p in csv:
        col = {c.lower() for c in pd.read_csv(p, nrows=2).columns}
        # CONVERGENCE.csv : x = abscisse de convergence, pas une donnee de sujet
        f = (col & INTERDIT) - ({'x'} if p.name == 'CONVERGENCE.csv' else set())
        if f: faute[p.name] = sorted(f)
    out = dict(copies=ok, copies_identiques=sum(ok.values()), fichiers_sources_modifies=len(mod), liste_modifies=mod, csv_examines=len(csv),
               colonnes_interdites=sum(map(len, faute.values())), detail=faute, pycache=len(list(O.rglob('__pycache__'))),
               npy=len(list(O.rglob('*.np*'))), taille_Mo=round(sum(p.stat().st_size for p in O.rglob('*') if p.is_file()) / 1e6, 2))
    ecrire('INTEGRITE.json', out); print(json.dumps(out, indent=1))
