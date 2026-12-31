"""Verifie et reprend les douze reseaux D et Pcal de l'etape 5. python d_reprise5.py

Le mandat demande de verifier que les reseaux existants correspondent BIEN au regime avant de les
reutiliser, et de le dire. Ce script :
  1. verifie pour chacun que fini.json donne bras, nt, w, graine, taux, lot et budget attendus ;
  2. verifie que l'empreinte de meilleur.pt est celle figee dans OUVERTURE_VALIDATION_5.json, verrou
     d'ouverture de VALIDATION de l'etape 5 ;
  3. copie meilleur.pt et fini.json sous les modeles de 6C, et verifie la copie par empreinte.
Les points de reprise (reprise.pt) ne sont PAS copies : ils ne servent qu'a reprendre un entrainement
interrompu, et aucun de ces douze n'est a reprendre.

Ecrit sorties\\REPRISE_ETAPE_5.json.
"""
from commun6c import *
import shutil

ATTENDU = dict(nt=NT, w=W, batch=LOT, epochs=25)

if __name__ == '__main__':
    gr = lire(O / 'GRAINES_6C.json')
    ouv = verrou_5('OUVERTURE_VALIDATION_5')
    emp = ouv['modeles_sha256']
    taux = float(verrou_3b('TAUX_LOCK')['taux'])

    L = []
    for bras in ('D', 'Pcal'):
        for s in gr['graines_etape_5']:
            src = E5 / 'modeles' / bras / f'{NT}_{W}' / str(s)
            f = lire(src / 'fini.json')
            ecarts = {k: (f.get(k), v) for k, v in ATTENDU.items() if f.get(k) != v}
            if f.get('bras') != bras:
                ecarts['bras'] = (f.get('bras'), bras)
            if int(f.get('seed', -1)) != s:
                ecarts['seed'] = (f.get('seed'), s)
            if abs(float(f.get('lr', 0)) - taux) > 1e-12:
                ecarts['lr'] = (f.get('lr'), taux)

            cle = f'{bras}|{NT}|{W}|{s}'
            h = sha(src / 'meilleur.pt')
            fige = emp.get(cle)
            conforme = (not ecarts) and (fige == h)

            dst = M / bras / f'{NT}_{W}' / str(s)
            if conforme:
                dst.mkdir(parents=True, exist_ok=True)
                for n in ('meilleur.pt', 'fini.json'):
                    shutil.copy2(src / n, dst / n)
                assert sha(dst / 'meilleur.pt') == h, 'copie alteree'
                assert sha(dst / 'fini.json') == sha(src / 'fini.json'), 'copie alteree'

            L.append(dict(bras=bras, graine=s, nt=f.get('nt'), w=f.get('w'), lot=f.get('batch'),
                          epoques=f.get('epochs'), taux=f.get('lr'),
                          parametres=f.get('parametres'), meilleure_epoque=f.get('meilleure_epoque'),
                          DEV_long=round(float(f['DEV_long']), 6), secondes=round(float(f['secondes']), 1),
                          sha256_meilleur=h, sha256_fige_etape_5=fige,
                          empreinte_concorde=bool(fige == h),
                          ecarts_de_regime={k: list(v) for k, v in ecarts.items()},
                          conforme=conforme, copie=bool(conforme)))

    T = pd.DataFrame(L)
    tout = bool(T.conforme.all())
    j = dict(date=maintenant(), etape='6C', regime=dict(nt=NT, w=W, lot=LOT, taux=taux, epoques=25),
             source=str(E5 / 'modeles'), destination=str(M),
             verrou_lu='OUVERTURE_VALIDATION_5 (etape 5), empreintes figees avant son ouverture',
             reseaux=L, nombre=len(L), tous_conformes=tout,
             parametres_par_bras={b: sorted(set(int(x) for x in T[T.bras == b].parametres))
                                  for b in ('D', 'Pcal')},
             secondes_mediane=round(float(T.secondes.median()), 1),
             verdict='CONFORME' if tout else 'ECART')
    ecrire(S / 'REPRISE_ETAPE_5.json', j)
    print(T[['bras', 'graine', 'nt', 'w', 'lot', 'taux', 'parametres', 'meilleure_epoque',
             'DEV_long', 'secondes', 'empreinte_concorde', 'conforme']].to_string(index=False))
    print()
    print('verdict :', j['verdict'], '| parametres :', j['parametres_par_bras'],
          '| duree mediane', j['secondes_mediane'], 's')
