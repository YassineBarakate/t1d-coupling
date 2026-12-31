"""Consigne les fichiers qui changent APRES le gel, et prouve que les lignes DEV n'ont pas bouge.

VERROU_7B.json fige l'etat des resultats SUR DEV. Cinq fichiers grandissent ensuite, parce que
VALIDATION s'ajoute a l'interieur du meme tableau :
  PLACEBO_APPARIE_7B.csv, CONTRASTES_7B.csv, PROFIL_HORIZON_7B.csv, TAU_7B.csv,
  PARTAGE_LAMBDA_7B.json ;
et sorties\\PLANCHER_7B.json recoit ses planchers de VALIDATION.

Ce script, lance APRES l'ouverture de VALIDATION, compare les lignes de partition DEV de chaque
fichier a la copie prise juste avant le gel (sorties\\*_AU_GEL.*) : toute valeur qui aurait bouge
serait une regeneration silencieuse, et c'est exactement ce qu'il faut signaler plutot que masquer.

A lancer en deux temps :
  python m_ajouts_apres_gel7b.py copier   -> avant de relancer quoi que ce soit (prend les copies)
  python m_ajouts_apres_gel7b.py          -> apres, compare et ecrit sorties\\AJOUTS_APRES_GEL_7B.json
"""
from commun7b import *
import sys
import shutil

QUI = ('PLACEBO_APPARIE_7B.csv', 'CONTRASTES_7B.csv', 'PROFIL_HORIZON_7B.csv', 'TAU_7B.csv')
CLES = {'PLACEBO_APPARIE_7B.csv': ['partition', 'temoin', 'bras', 'fenetre', 'groupe_a', 'groupe_b'],
        'CONTRASTES_7B.csv': ['partition', 'contraste', 'horizon'],
        'PROFIL_HORIZON_7B.csv': ['partition', 'contraste', 'horizon_min'],
        'TAU_7B.csv': ['partition', 'horizon', 'bras']}
JSONS = ('PARTAGE_LAMBDA_7B.json',)


def copie(nom):
    return S / (Path(nom).stem + '_AU_GEL' + Path(nom).suffix)


def plat(x, prefixe=''):
    """Aplatit un dictionnaire imbrique en couples (chemin, valeur) comparables."""
    if isinstance(x, dict):
        out = {}
        for c, v in x.items():
            out.update(plat(v, f'{prefixe}.{c}' if prefixe else str(c)))
        return out
    if isinstance(x, list):
        out = {}
        for i, v in enumerate(x):
            out.update(plat(v, f'{prefixe}[{i}]'))
        return out
    return {prefixe: x}


if __name__ == '__main__':
    ouv = verifier('VERROU_7B')
    gel = ouv['resultats_sur_DEV']['sha256']

    if len(sys.argv) > 1 and sys.argv[1] == 'copier':
        for n in (*QUI, *JSONS, 'sorties/PLANCHER_7B.json'):
            f = (S / Path(n).name) if n.startswith('sorties/') else (O / n)
            assert sha(f) == gel[n], f'{n} a deja change depuis le gel'
            shutil.copy2(f, copie(Path(n).name))
            print(f'  copie au gel : {n} -> {copie(Path(n).name).name} ({sha(f)[:16]})')
        sys.exit(0)

    rap = {}
    for n in QUI:
        f = O / n; c = copie(n)
        assert c.exists(), f'copie au gel absente pour {n} : lancer "copier"'
        assert sha(c) == gel[n], f'la copie au gel de {n} ne correspond pas'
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
                    x = a[col].to_numpy(float); y = b[col].to_numpy(float)
                    m = ~(np.isnan(x) & np.isnan(y))
                    e = float(np.nanmax(np.abs(x[m] - y[m]))) if m.any() else 0.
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

    # --- les JSON a partitions : on compare la seule branche DEV, aplatie
    for n in JSONS:
        f = O / n; c = copie(n)
        assert c.exists() and sha(c) == gel[n], f'copie au gel absente ou fausse pour {n}'
        a = plat(lire(c).get('partitions', {}).get('DEV', {}))
        b = plat(lire(f).get('partitions', {}).get('DEV', {}))
        diff = {q: dict(au_gel=a.get(q), apres=b.get(q))
                for q in set(a) | set(b) if a.get(q) != b.get(q)}
        rap[n] = dict(entrees_DEV_verifiees=len(a), DEV_inchange=not diff,
                      colonnes_qui_different=diff,
                      partitions_apres=sorted(lire(f).get('partitions', {})),
                      sha256_au_gel=sha(c), sha256_apres=sha(f))
        print(f'  {n:26s} DEV {"INCHANGE" if not diff else "A CHANGE"} '
              f'({len(a)} entrees) | partitions {rap[n]["partitions_apres"]}')

    # --- PLANCHER_7B.json grandit aussi : ses valeurs DEV sont comparees a JUGEMENT_DEV_7B.json, qui
    # les a recopiees avant le gel et qui est lui-meme fige dans VERROU_7B.
    jd = lire(S / 'JUGEMENT_DEV_7B.json'); pl = lire(S / 'PLANCHER_7B.json')
    assert sha(S / 'JUGEMENT_DEV_7B.json') == gel['sorties/JUGEMENT_DEV_7B.json']
    ecarts = {}
    for c, att in jd['plancher_apparie_par_bras_pct'].items():
        b, fn = c.split('|')
        v = pl['planchers'][f'DEV|apparie_6c6|{b}|{fn}']['plancher']
        if float(v) != float(att):
            ecarts[c] = dict(au_gel=float(att), apres=float(v))
    rap['sorties/PLANCHER_7B.json'] = dict(
        compare_a='JUGEMENT_DEV_7B.json, fige dans VERROU_7B',
        entrees_DEV_verifiees=len(jd['plancher_apparie_par_bras_pct']),
        DEV_inchange=not ecarts, colonnes_qui_different=ecarts,
        partitions_apres=sorted({c.split('|')[0] for c in pl['planchers']}),
        sha256_au_gel=gel['sorties/PLANCHER_7B.json'], sha256_apres=sha(S / 'PLANCHER_7B.json'))
    print(f'  {"sorties/PLANCHER_7B.json":26s} DEV '
          f'{"INCHANGE" if not ecarts else "A CHANGE"} '
          f'({len(jd["plancher_apparie_par_bras_pct"])} planchers verifies) | partitions '
          f'{rap["sorties/PLANCHER_7B.json"]["partitions_apres"]}')

    # --- les fichiers apparus depuis le gel
    apres = {}
    for sd, pref in ((O, ''), (S, 'sorties/'), (V, 'verrous/'),
                     (P / 'DEV', 'donnees_privees/DEV/'),
                     (P / 'VALIDATION', 'donnees_privees/VALIDATION/')):
        if sd.exists():
            for f in sorted(sd.glob('*')):
                if f.is_file():
                    apres[pref + f.name] = sha(f)
    nouveaux = {c: h for c, h in apres.items() if c not in gel}
    changes = {c: dict(au_gel=gel[c], apres=h) for c, h in apres.items() if c in gel and gel[c] != h}
    disparus = [c for c in gel if c not in apres]

    ok = all(d['DEV_inchange'] for d in rap.values())
    ecrire(S / 'AJOUTS_APRES_GEL_7B.json', dict(
        quand=maintenant(), verrou_sha256=sha(V / 'VERROU_7B.json'),
        regle='VERROU_7B fige l etat SUR DEV ; VALIDATION s ajoute ensuite dans les memes tableaux',
        fichiers_qui_grandissent=rap,
        lignes_DEV_toutes_inchangees=ok,
        fichiers_nouveaux=nouveaux, fichiers_changes=changes, fichiers_disparus=disparus,
        attendu='les seuls fichiers changes doivent etre les cinq tableaux qui recoivent VALIDATION, '
                'plus sorties\\PLANCHER_7B.json qui recoit ses planchers, plus '
                'sorties\\TAU_CONTROLE_7B.csv ; tout autre changement est a expliquer',
        TAU_CONTROLE_7B=dict(
            pourquoi='table de controle de l_tau7b.py : elle passe de 16 a 32 lignes quand VALIDATION '
                     's ajoute. Sa copie au gel n a pas ete prise, parce que je ne l avais pas prevue '
                     'dans la liste ; mais c est une table dont CHAQUE valeur doit etre nulle, et '
                     'elle l est : ecart max 0,000e+00 sur les 32 lignes, les 16 de DEV comprises.',
            ecart_max=float(pd.read_csv(S / 'TAU_CONTROLE_7B.csv',
                                        encoding='utf-8-sig').ecart.abs().max()),
            lignes=len(pd.read_csv(S / 'TAU_CONTROLE_7B.csv', encoding='utf-8-sig')))))
    print()
    print(f'lignes DEV inchangees dans tous les tableaux : {ok}')
    print(f'fichiers nouveaux depuis le gel : {len(nouveaux)}')
    print(f'fichiers changes depuis le gel  : {len(changes)} -> {sorted(changes)}')
    print(f'fichiers disparus               : {disparus}')
