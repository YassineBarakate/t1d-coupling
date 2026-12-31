"""Acces aux donnees pour l'etape 5. SEUL point d'ouverture des parquet.

Repris de 3C\\code\\acces.py, a une seule difference, declaree comme ecart : la garde de VALIDATION
exige le verrou d'ouverture PROPRE A L'ETAPE 5 (verrous\\OUVERTURE_VALIDATION_5.json). Ceux de 3B et 3C
existent deja et ne valent PAS ouverture ici : le mandat exige que VALIDATION reste fermee jusqu'a la
phase 3. Le decoupage est lu dans 3B sans etre modifie.
test.parquet reste scelle ; PEDAP, OhioT1DM et T1D-UOM restent fermees.
"""
# Chemins resolus par quatre variables d'environnement, voir CHEMINS.md :
#   T1D_DONNEES   dossier des parquet d'entree (train.parquet ; test.parquet reste scelle)
#   T1D_SORTIES   espace de travail ou les etapes lisent et ecrivent
#   T1D_DECOUPAGE chemin du decoupage verrouille (verrous/DECOUPAGE_PUBLIC.json)
#   T1D_OUVERTURE chemin du verrou d'ouverture de VALIDATION, propre a l'etape
import os
import pyarrow as pa, pyarrow.parquet as pq
import pied
SRC = os.environ['T1D_DONNEES']
TRAIN = os.path.join(SRC, 'train.parquet')
TEST = os.path.join(SRC, 'test.parquet')
OUT = os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A', 'sorties')
LISTE_BLANCHE_TEST = frozenset({'id', 'source_file', 'date'})


def _ouvre(chemin, retirer):
    cache = os.path.join(OUT, 'pied_%s.bin' % os.path.basename(chemin))
    if not os.path.exists(cache):
        raise FileNotFoundError('pied nettoye de 3A absent (lecture seule)')
    b = open(cache, 'rb').read()
    return pq.ParquetFile(pa.PythonFile(pied.Vue(chemin, int.from_bytes(b[:8], 'little'), b[8:]), mode='r'))


class TestScelle(PermissionError):
    pass


def lire_test(colonnes):
    c = set(colonnes)
    if not c or not c <= LISTE_BLANCHE_TEST:
        raise TestScelle('colonnes interdites sur TEST : %s' % sorted(c - LISTE_BLANCHE_TEST))
    return _ouvre(TEST, (12, 16)).read(columns=list(colonnes))


def fichier_train():
    return _ouvre(TRAIN, (16,))


RESERVEES = ('PEDAP', 'OhioT1DM')
EXCLUES = ('T1D-UOM',)
MESURES = ['CGM', 'basal', 'bolus', 'insulin', 'carbs']


class EtudeFermee(PermissionError):
    pass


def patient(etude, pid, passe1, colonnes=MESURES, f=None):
    """Serie d'un patient de TRAIN. Refuse les etudes reservees et exclues."""
    if etude in RESERVEES + EXCLUES:
        raise EtudeFermee(etude)
    garde_validation(etude, pid)
    l = passe1[(passe1.s == etude) & (passe1.i == pid)].iloc[0]
    f = f or fichier_train()
    t = f.read_row_groups(list(range(int(l.g_min), int(l.g_max) + 1)),
                          columns=['source_file', 'id', 'date'] + list(colonnes))
    import pyarrow.compute as pc
    t = t.filter(pc.and_(pc.equal(t['source_file'], etude), pc.equal(t['id'], pid)))
    assert t.num_rows == l.n
    return t.select(['date'] + list(colonnes)).to_pandas().sort_values('date', kind='stable').reset_index(drop=True)


DECOUPAGE = os.environ.get('T1D_DECOUPAGE', '')
OUVERTURE = os.environ.get('T1D_OUVERTURE', '')
_val = None


class ValidationFermee(PermissionError):
    pass


def garde_validation(etude, pid):
    """VALIDATION reste illisible tant que OUVERTURE_VALIDATION_5.json n'existe pas."""
    global _val
    if _val is None:
        import json
        if not os.path.exists(DECOUPAGE):
            raise ValidationFermee('decoupage 3B absent')
        _val = {(s, i) for s, l in json.load(open(DECOUPAGE, encoding='utf-8'))['VALIDATION'].items() for i in l}
    if (etude, pid) in _val and not os.path.exists(OUVERTURE):
        raise ValidationFermee(etude)
