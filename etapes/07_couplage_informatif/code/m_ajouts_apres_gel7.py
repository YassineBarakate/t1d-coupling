"""Consigne les fichiers qui changent APRES le gel, et prouve que les lignes DEV n'ont pas bouge.

VERROU_7.json fige l'etat des resultats SUR DEV. Trois fichiers grandissent ensuite, parce que
VALIDATION s'ajoute a l'interieur du meme tableau :
  PLACEBO_APPARIE_7.csv, CONTRASTES_7.csv, PROFIL_HORIZON_7.csv.

Ce script, lance APRES l'ouverture de VALIDATION, compare les lignes de partition DEV de chaque
fichier a la copie prise juste avant le gel (sorties\\*_AU_GEL.csv) : toute valeur qui aurait bouge
serait une regeneration silencieuse, et c'est exactement ce qu'il faut signaler plutot que masquer.
Les fichiers nouveaux et les empreintes d'apres sont consignes en regard.

A lancer en deux temps :
  python m_ajouts_apres_gel7.py copier   -> avant de relancer quoi que ce soit (prend les copies)
  python m_ajouts_apres_gel7.py          -> apres, compare et ecrit sorties\\AJOUTS_APRES_GEL_7.json
"""
from commun7 import *
import sys
import shutil

QUI = ('PLACEBO_APPARIE_7.csv', 'CONTRASTES_7.csv', 'PROFIL_HORIZON_7.csv')
CLES = {'PLACEBO_APPARIE_7.csv': ['partition', 'temoin', 'bras', 'fenetre', 'groupe_a', 'groupe_b'],
        'CONTRASTES_7.csv': ['partition', 'contraste', 'horizon'],
        'PROFIL_HORIZON_7.csv': ['partition', 'contraste', 'horizon_min']}


def copie(nom):
    return S / nom.replace('.csv', '_AU_GEL.csv')


if __name__ == '__main__':
    ouv = verifier('VERROU_7')

    if len(sys.argv) > 1 and sys.argv[1] == 'copier':
        for n in QUI:
            f = O / n
            assert sha(f) == ouv['resultats_sur_DEV']['sha256'][n], f'{n} a deja change depuis le gel'
            shutil.copy2(f, copie(n))
            print(f'  copie au gel : {n} -> {copie(n).name} ({sha(f)[:16]})')
        sys.exit(0)

    rap = {}
    for n in QUI:
        f = O / n; c = copie(n)
        assert c.exists(), f'copie au gel absente pour {n} : lancer "python m_ajouts_apres_gel7.py copier"'
        assert sha(c) == ouv['resultats_sur_DEV']['sha256'][n], f'la copie au gel de {n} ne correspond pas'
        av = pd.read_csv(c, encoding='utf-8-sig'); ap = pd.read_csv(f, encoding='utf-8-sig')
        k = CLES[n]
        a = av[av.partition == 'DEV'].sort_values(k).reset_index(drop=True)
        b = ap[ap.partition == 'DEV'].sort_values(k).reset_index(drop=True)
        d = dict(lignes_DEV_au_gel=len(a), lignes_DEV_apres=len(b),
                 lignes_totales_apres=len(ap),
                 partitions_apres=sorted(ap.partition.unique().tolist()),
                 sha256_au_gel=sha(c), sha256_apres=sha(f))
        if len(a) != len(b) or list(a.columns) != list(b.columns):
            d['DEV_inchange'] = False
            d['motif'] = 'nombre de lignes ou de colonnes different'
        else:
            pires = {}
            for col in a.columns:
                if pd.api.types.is_numeric_dtype(a[col]):
                    e = float(np.nanmax(np.abs(a[col].to_numpy(float) - b[col].to_numpy(float)))) \
                        if len(a) else 0.
                else:
                    e = 0. if (a[col].astype(str) == b[col].astype(str)).all() else float('inf')
                if e:
                    pires[col] = e
            d['DEV_inchange'] = not pires
            d['colonnes_qui_different'] = pires
        rap[n] = d
        print(f'  {n:26s} DEV {"INCHANGE" if d["DEV_inchange"] else "A CHANGE"} '
              f'({d["lignes_DEV_au_gel"]} lignes) | total {d["lignes_totales_apres"]} lignes, '
              f'partitions {d["partitions_apres"]}')

    # --- PLANCHER_7.json grandit aussi : ses valeurs DEV sont comparees a JUGEMENT_DEV_7.json, qui
    # les a recopiees avant le gel et qui est lui-meme fige dans VERROU_7.
    jd = lire(S / 'JUGEMENT_DEV_7.json'); pl = lire(S / 'PLANCHER_7.json')
    assert sha(S / 'JUGEMENT_DEV_7.json') == ouv['resultats_sur_DEV']['sha256']['sorties/JUGEMENT_DEV_7.json']
    ecarts = {}
    for c, att in jd['plancher_apparie_par_bras_pct'].items():
        b, fn = c.split('|')
        v = pl['planchers'][f'DEV|apparie_6c6|{b}|{fn}']['plancher']
        if float(v) != float(att):
            ecarts[c] = dict(au_gel=float(att), apres=float(v))
    rap['sorties/PLANCHER_7.json'] = dict(
        compare_a='JUGEMENT_DEV_7.json, fige dans VERROU_7',
        entrees_DEV_verifiees=len(jd['plancher_apparie_par_bras_pct']),
        DEV_inchange=not ecarts, colonnes_qui_different=ecarts,
        partitions_apres=sorted({c.split('|')[0] for c in pl['planchers']}),
        sha256_au_gel=ouv['resultats_sur_DEV']['sha256']['sorties/PLANCHER_7.json'],
        sha256_apres=sha(S / 'PLANCHER_7.json'))
    print(f'  {"sorties/PLANCHER_7.json":26s} DEV '
          f'{"INCHANGE" if not ecarts else "A CHANGE"} '
          f'({len(jd["plancher_apparie_par_bras_pct"])} planchers verifies) | partitions '
          f'{rap["sorties/PLANCHER_7.json"]["partitions_apres"]}')

    # --- les fichiers apparus depuis le gel
    apres = {}
    for sd, pref in ((O, ''), (S, 'sorties/'), (V, 'verrous/'),
                     (P / 'DEV', 'donnees_privees/DEV/'), (P / 'VALIDATION', 'donnees_privees/VALIDATION/')):
        if sd.exists():
            for f in sorted(sd.glob('*')):
                if f.is_file():
                    apres[pref + f.name] = sha(f)
    gel = ouv['resultats_sur_DEV']['sha256']
    nouveaux = {c: h for c, h in apres.items() if c not in gel}
    changes = {c: dict(au_gel=gel[c], apres=h) for c, h in apres.items() if c in gel and gel[c] != h}
    disparus = [c for c in gel if c not in apres]

    ok = all(d['DEV_inchange'] for d in rap.values())
    ecrire(S / 'AJOUTS_APRES_GEL_7.json', dict(
        quand=maintenant(), verrou_sha256=sha(V / 'VERROU_7.json'),
        regle='VERROU_7 fige l etat SUR DEV ; VALIDATION s ajoute ensuite dans les memes tableaux',
        fichiers_qui_grandissent=rap,
        lignes_DEV_toutes_inchangees=ok,
        fichiers_nouveaux=nouveaux, fichiers_changes=changes, fichiers_disparus=disparus,
        attendu='les seuls fichiers changes doivent etre les trois tableaux qui recoivent VALIDATION, '
                'plus sorties\\PLANCHER_7.json qui recoit ses planchers ; tout autre changement est '
                'a expliquer'))
    print()
    print(f'lignes DEV inchangees dans les trois tableaux : {ok}')
    print(f'fichiers nouveaux depuis le gel : {len(nouveaux)}')
    print(f'fichiers changes depuis le gel  : {len(changes)} -> {sorted(changes)}')
    print(f'fichiers disparus               : {disparus}')
