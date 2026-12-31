"""Acces aux donnees. SEUL point d'ouverture des parquet.
test.parquet est scelle : seules les colonnes de LISTE_BLANCHE_TEST sont lisibles,
et les statistiques internes du pied de fichier ne sont jamais renvoyees."""
import os, sys
import pyarrow as pa, pyarrow.parquet as pq
import pied
SRC = os.environ['T1D_DONNEES']
TRAIN = os.path.join(SRC, 'train.parquet')
TEST = os.path.join(SRC, 'test.parquet')
OUT = os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A', 'sorties')
# rempli apres lecture du schema : identifiant patient, etude, date uniquement
LISTE_BLANCHE_TEST = frozenset({'id', 'source_file', 'date'})

def _ouvre(chemin, retirer):
    cache=os.path.join(OUT,'pied_%s.bin'%os.path.basename(chemin))
    if not os.path.exists(cache):
        raise FileNotFoundError('pied nettoye de 3A absent (lecture seule)')
    b=open(cache,'rb').read()
    return pq.ParquetFile(pa.PythonFile(pied.Vue(chemin,int.from_bytes(b[:8],'little'),b[8:]),mode='r'))

class TestScelle(PermissionError):
    pass

def schema(quel):
    s = pq.read_schema({'train': TRAIN, 'test': TEST}[quel])
    return [(f.name, str(f.type)) for f in s]

def forme(quel):
    m = pq.ParquetFile({'train': TRAIN, 'test': TEST}[quel]).metadata
    return dict(lignes=m.num_rows, colonnes=m.num_columns, groupes=m.num_row_groups)

def lire_test(colonnes):
    c = set(colonnes)
    if not c or not c <= LISTE_BLANCHE_TEST:
        raise TestScelle('colonnes interdites sur TEST : %s' % sorted(c - LISTE_BLANCHE_TEST))
    return _ouvre(TEST,(12,16)).read(columns=list(colonnes))

def fichier_train():
    return _ouvre(TRAIN,(16,))


def stats_test_absentes():
    m = _ouvre(TEST,(12,16)).metadata
    return all(m.row_group(g).column(c).statistics is None for g in range(m.num_row_groups) for c in range(m.num_columns))

RESERVEES = ('PEDAP','OhioT1DM')      # fixe avant toute lecture de mesure (voir sorties)
EXCLUES = ('T1D-UOM',)
MESURES = ['CGM','basal','bolus','insulin','carbs']
class EtudeFermee(PermissionError):
    pass

def patient(etude, pid, passe1, colonnes=MESURES, f=None):
    """Serie d'un patient de TRAIN. Refuse les etudes reservees et exclues."""
    if etude in RESERVEES+EXCLUES: raise EtudeFermee(etude)
    garde_validation(etude,pid)
    l = passe1[(passe1.s==etude)&(passe1.i==pid)].iloc[0]
    f = f or fichier_train()
    t = f.read_row_groups(list(range(int(l.g_min),int(l.g_max)+1)),columns=['source_file','id','date']+list(colonnes))
    import pyarrow.compute as pc
    t = t.filter(pc.and_(pc.equal(t['source_file'],etude),pc.equal(t['id'],pid)))
    assert t.num_rows==l.n
    return t.select(['date']+list(colonnes)).to_pandas().sort_values('date',kind='stable').reset_index(drop=True)

VERROUS = os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3B', 'verrous')
_val = None
class ValidationFermee(PermissionError):
    pass
def garde_validation(etude, pid):
    """VALIDATION reste illisible tant que verrous\\OUVERTURE_VALIDATION.json n'existe pas."""
    global _val
    if _val is None:
        import json
        f=os.path.join(VERROUS,'DECOUPAGE_3B_LOCK.json')
        if not os.path.exists(f): raise ValidationFermee('decoupage 3B non verrouille')
        _val={(s,i) for s,l in json.load(open(f,encoding='utf-8'))['VALIDATION'].items() for i in l}
    if (etude,pid) in _val and not os.path.exists(os.path.join(VERROUS,'OUVERTURE_VALIDATION.json')): raise ValidationFermee(etude)
