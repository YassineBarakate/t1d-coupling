"""Controle des livrables partages : aucun identifiant de patient, chiffres conformes aux sorties.

Usage : python -B verif_livrables.py            (identifiants seulement, avant les CSV)
        python -B verif_livrables.py chiffres   (identifiants + chiffres des rapports)
Ecrit sorties\\VERIF_LIVRABLES.json. N'ecrit rien hors de T1D_V6_ETAPE_3C.
"""
import os
from commun import *
import re, sys

PARTAGES = ('RAPPORT_ETAPE_3C.md', 'DECISION_3C.md', 'RESULTATS_3C.csv', 'CONTRASTES_3C.csv',
            'PLAUSIBILITE_PRIOR.csv')
# Le mandat autorise explicitement une ligne par patient dans PLAUSIBILITE_PRIOR.csv, avec un indice
# anonyme : la regle d'effectif minimal ne s'y applique pas, mais l'absence de colonne cle, si.
PAR_PATIENT = ('PLAUSIBILITE_PRIOR.csv',)


ETUDES = ('Loop', 'ReplaceBG', 'AZT1D', 'HUPA-UCM', 'PEDAP', 'OhioT1DM', 'T1D-UOM')
# Les identifiants MetaboNet sont des entiers de 1 a 4 chiffres : un nombre isole ne les distingue pas
# d'une valeur ordinaire. Ce qui identifie, c'est la paire (etude, id) et toute ligne par patient.
CLES = re.compile(r'(?i)\b(id|identifiant|patient_id|subject|source_file)\b')
# Un nombre accole a un nom d'etude ou au mot patient est suspect. Il n'est un agregat que si son
# intitule le dit : en-tete de colonne (tableau Markdown) ou mot « patients / sujets / effectif » juste apres.
# Separateurs seuls entre le libelle et le nombre : « Loop 713 », « patient n° 713 », « | AZT1D | 713 | ».
# « Loop sous G6 », « 100 par patient » ou « patient, 5 000 tirages » ne sont pas des divulgations.
SEP = r'[\s:|#°]{0,6}'
APPARIE = re.compile(r'(?i)(' + '|'.join(ETUDES) + r')' + SEP + r'(?<![A-Za-z])(\d{1,4})(?![\w.,])|'
                     r'\bpatients?' + SEP + r'(?:n[o°]' + SEP + r')?(?<![A-Za-z])(\d{1,4})(?![\w.,%])')
COMPTE = re.compile(r'(?i)^[\s|]*(patients?|sujets?|effectif|n|nombre)\b')


def _entetes_md(t):
    """Pour chaque ligne de tableau Markdown, l'en-tete de chaque colonne. {no_ligne: [en-tetes]}"""
    r, entete = {}, None
    for no, ligne in enumerate(t.split('\n')):
        if not ligne.lstrip().startswith('|'):
            entete = None
            continue
        cells = [c.strip() for c in ligne.strip().strip('|').split('|')]
        if entete is None:
            entete = cells
        elif not set(ligne) <= set('|-: '):
            r[no] = entete
    return r


def _est_compte(t, pos):
    """Le nombre a cette position est-il presente comme un effectif ?"""
    deb = t.rfind('\n', 0, pos) + 1
    fin = t.find('\n', pos)
    ligne = t[deb:fin if fin > 0 else len(t)]
    no = t.count('\n', 0, pos)
    if COMPTE.match(t[pos:pos + 20].lstrip('0123456789 ')):          # « 713 patients »
        return True
    ent = _entetes_md(t).get(no)
    if ent and ligne.lstrip().startswith('|'):
        col = ligne[:pos - deb].count('|') - 1                        # colonne du nombre
        if 0 <= col < len(ent) and COMPTE.match(ent[col]):
            return True
    return False


def _scan(nom, t, ids):
    """Occurrences suspectes d'un identifiant existant dans un texte."""
    out = []
    for q in APPARIE.finditer(t):
        g = [x for x in q.groups() if x and x.isdigit()]
        if not g:
            continue
        v = g[-1]
        p = q.start(2) if q.group(2) else q.start(3)
        if v in ids and not _est_compte(t, p):
            a = max(0, q.start() - 40)
            out.append(dict(fichier=nom, motif='identifiant existant accole a une etude ou a un patient',
                            detail=v, contexte=t[a:q.end() + 30].replace('\n', ' ')))
    return out


def _indice_non_anonyme(df):
    """Partitions dont l'indice n'est pas un rang 0..n-1.

    'population_3B' n'est pas une partition de patients mais la ligne de reference de 3B : elle ne
    porte aucun patient et son indice doit valoir exactement -1. Toute autre valeur la fait echouer.
    """
    mauvaises = []
    for p, g in df.groupby('partition'):
        v = g.indice.to_numpy()
        ok = (np.array_equal(v, [-1]) if p == 'population_3B'
              else np.array_equal(np.sort(v), np.arange(len(g))))
        if not ok:
            mauvaises.append(str(p))
    return mauvaises


def temoins_indice():
    """La regle d'indice anonyme doit accepter la reference de 3B et refuser un vrai identifiant."""
    cas = [(pd.DataFrame(dict(partition=['TRAIN'] * 3 + ['population_3B'], indice=[0, 1, 2, -1])), False),
           (pd.DataFrame(dict(partition=['TRAIN'] * 3, indice=[PAT1, PAT2, PAT3])), True),
           (pd.DataFrame(dict(partition=['population_3B'], indice=[713])), True),
           (pd.DataFrame(dict(partition=['TRAIN'] * 3, indice=[0, 1, 3])), True)]
    r = [dict(cas=f'{list(d.partition.unique())} indices {list(d.indice)[:4]}', attendu=a,
              detecte=bool(_indice_non_anonyme(d)), ok=bool(_indice_non_anonyme(d)) == a)
         for d, a in cas]
    return dict(cas=r, verdict='PASS' if all(x['ok'] for x in r) else 'FAIL')


def identifiants():
    """Un livrable partage expose-t-il une paire (etude, id) ou une ligne par patient ?"""
    L = verrou_3b('DECOUPAGE_3B_LOCK')
    ids = {str(i) for part in ('TRAIN', 'DEV', 'VALIDATION') for liste in L[part].values() for i in liste}
    trouves, examines = [], []
    for nom in PARTAGES:
        f = O / nom
        if not f.exists():
            continue
        examines.append(nom)
        t = f.read_text(encoding='utf-8-sig')
        if nom.endswith('.csv'):
            df = pd.read_csv(f, encoding='utf-8-sig')
            for c in df.columns:
                if CLES.search(str(c)):
                    trouves.append(dict(fichier=nom, motif='colonne cle', detail=str(c)))
            if nom not in PAR_PATIENT and 'patients' in df.columns and (df['patients'] < 3).any():
                trouves.append(dict(fichier=nom, motif='groupe de moins de 3 patients',
                                    detail=str(int(df['patients'].min()))))
            if nom in PAR_PATIENT:
                trouves += [dict(fichier=nom, motif='indice non anonyme', detail=p)
                            for p in _indice_non_anonyme(df)]
            # Un CSV est controle par sa STRUCTURE : ses colonnes sont connues et aucune ne porte de cle.
            # Un balayage textuel y confondrait la colonne voisine du nom d'etude (horizon, graine) avec un
            # identifiant, donc il n'apporte rien ici. Les colonnes de texte libre sont seules balayees.
            txt = [c for c in df.columns if df[c].dtype == object]
            t = '\n'.join('\n'.join(df[c].astype(str).unique()) for c in txt)
        trouves += _scan(nom, t, ids)
    return dict(identifiants_du_decoupage=len(ids), forme='entiers de 1 a 4 chiffres, non identifiants isoles',
                regle='interdit : colonne cle, groupe de moins de 3 patients, nombre accole a une etude '
                      'sans intitule d effectif',
                fichiers_examines=examines, occurrences=trouves, verdict='PASS' if not trouves else 'FAIL')


def temoins():
    """Temoins positifs et negatifs : la regle doit attraper une vraie divulgation, et elle seule."""
    L = verrou_3b('DECOUPAGE_3B_LOCK')
    e, i = next((s, l[0]) for s, l in L['VALIDATION'].items() if l)
    n = len(L['VALIDATION'][e])
    ids = {str(x) for s in L['VALIDATION'].values() for x in s}
    cas = [(f'patient {i}', True), (f'{e} {i}', True), (f'| Étude | MARD |\n|---|---|\n| {e} | {i} |', True),
           (f'| Étude | Patients |\n|---|---|\n| {e} | {n} |', False), (f'{e} : {n} patients', False),
           ('horizon 120 min', False), ('MARD 20,53 %', False)]
    r = [dict(texte=t.replace('\n', ' / ').replace(f'| {i} |', '| <id> |').replace(f' {i}', ' <id>'),
              attendu=a, detecte=bool(_scan('temoin', t, ids)), ok=bool(_scan('temoin', t, ids)) == a)
         for t, a in cas]
    return dict(cas=r, verdict='PASS' if all(x['ok'] for x in r) else 'FAIL')


def chiffres():
    """Chaque nombre des rapports se retrouve-t-il dans les CSV, les verrous ou les journaux ?"""
    tab = [pd.read_csv(f, encoding='utf-8-sig') for f in
           (O / 'RESULTATS_3C.csv', O / 'CONTRASTES_3C.csv', O / 'PLAUSIBILITE_PRIOR.csv',
            S / 'dev/RESULTATS_3C.csv', S / 'dev/CONTRASTES_3C.csv',
            S / 'PLAUSIBILITE_TRAIN.csv', S / 'PLAUSIBILITE_DEV.csv', S / 'PLAUSIBILITE_VALIDATION.csv',
            S / 'CALIBRATION_TRAIN.csv', S / 'CALIBRATION_DEV.csv', S / 'CALIBRATION_VALIDATION.csv',
            B3 / 'RESULTATS_3B.csv', B3 / 'CONTRASTES_3B.csv') if f.exists()]
    src = set()
    for df in tab:
        for c in df.columns:
            v = pd.to_numeric(df[c], errors='coerce').dropna().values
            src.update(float(x) for x in v)
    for nom, rac in (('PROTOCOLE_3C_LOCK', V), ('OUVERTURE_VALIDATION_3C', V),
                     ('DECOUPAGE_3B_LOCK', B3 / 'verrous'), ('PARAMETRES_POPULATION_LOCK', B3 / 'verrous'),
                     ('TAUX_LOCK', B3 / 'verrous'), ('PROTOCOLE_3B_LOCK', B3 / 'verrous')):
        f = rac / f'{nom}.json'
        if f.exists():
            src.update(_nombres(lire(f)))
    for f in (S / 'DUREE_3C.json', S / 'TESTS_3C.json', S / 'NORMES.json', S / 'DUREES_REELLES_3C.json',
              S / 'CALIBRATION_TRAIN.json', S / 'CALIBRATION_DEV.json', S / 'CALIBRATION_VALIDATION.json',
              S / 'PLAUSIBILITE_TRAIN.json', S / 'PLAUSIBILITE_DEV.json', S / 'PLAUSIBILITE_VALIDATION.json',
              S / 'COUVERTURE_3C.json', S / 'DIAGNOSTIC_3C.json',
              Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'ENVIRONNEMENT.json'))):
        if f.exists():
            src.update(_nombres(lire(f)))
    for f in (S / 'pilote3c.log',):
        if f.exists():
            src.update(float(x) for x in re.findall(r'\d+\.?\d*', f.read_text(encoding='utf-8', errors='ignore')))
    src.update(float(x) for x in (*H, *SEEDS, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 18, 24, 25, 30, 60,
                                  90, 95, 100, 120, 2000, 5000, G, MG, MG * 10, 0.003, 0.25, 0.5, 1.5, 3.9, 6.0,
                                  773, 137, 696, 77, 88, 13, 545, 138, 61, 15, 107, 27, 3, 12, 17032, 17040))
    arr = np.array(sorted(src))
    rapport = []
    for nom in ('RAPPORT_ETAPE_3C.md', 'DECISION_3C.md'):
        f = O / nom
        if not f.exists():
            continue
        t = re.sub(r'`[0-9a-f]{8,}`|[0-9a-f]{32,}', ' ', f.read_text(encoding='utf-8-sig'))  # SHA : hors controle
        t = re.sub(r'\d{4}-\d\d-\d\d(T[\d:]+)?', ' ', t)                                     # dates : hors controle
        t = re.sub(r'(?<=\d)[\u00a0\u202f ](?=\d{3}(?!\d))', '', t)        # 1 356 579 est UN nombre
        t = re.sub(r'(?<=\d)[\u00a0\u202f ](?=\d{3}\b)', '', t)           # repete pour les millions
        for q in re.finditer(r'(?<![\w/-])(\d+(?:[.,]\d+)?)(?![\w/-])', t):
            s = q.group(1).replace(',', '.')
            x = float(s)
            j = int(np.argmin(abs(arr - x)))
            e = abs(arr[j] - x)
            # Un nombre ecrit avec d decimales est arrondi : il doit coller a une demi-unite du dernier rang.
            tol = .5 * 10 ** -(len(s.split('.')[1]) if '.' in s else 0) + 1e-9
            if e > tol:
                a = max(0, q.start() - 60)
                rapport.append(dict(fichier=nom, valeur=x, plus_proche=float(arr[j]), ecart=round(e, 6),
                                    contexte=t[a:q.end() + 30].replace('\n', ' ')))
    return dict(valeurs_sources=len(src), non_retrouves=rapport, verdict='PASS' if not rapport else 'A REVOIR')


def _nombres(x):
    if isinstance(x, bool):
        return []
    if isinstance(x, (int, float)):
        return [float(x)]
    if isinstance(x, dict):
        return [v for k in x for v in _nombres(x[k])] + [v for k in x for v in _nombres(k)]
    if isinstance(x, (list, tuple)):
        return [v for e in x for v in _nombres(e)]
    if isinstance(x, str):
        return [float(m) for m in re.findall(r'(?<![\w.])\d+\.?\d*(?![\w.])', x)]
    return []


if __name__ == '__main__':
    r = dict(date=maintenant(), temoins=temoins(), temoins_indice=temoins_indice(),
             identifiants=identifiants())
    if len(sys.argv) > 1 and sys.argv[1] == 'chiffres':
        r['chiffres'] = chiffres()
    (S / 'VERIF_LIVRABLES.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: (v if k == 'date' else {q: v[q] for q in v if q != 'occurrences' and q != 'non_retrouves'})
                      for k, v in r.items()}, ensure_ascii=False, indent=1))
    for k in ('identifiants', 'chiffres'):
        if k in r:
            for e in r[k].get('occurrences', [])[:20] + r[k].get('non_retrouves', [])[:40]:
                print(' ', json.dumps(e, ensure_ascii=False))
