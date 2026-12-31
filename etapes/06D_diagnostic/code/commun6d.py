"""Chemins et outils de l'etape 6D. L'etape 6D N'ECRIT QUE sous T1D_V6_ETAPE_6D.

Tout le reste est ouvert en LECTURE SEULE :
  * l'etape 5   : les series preparees (donnees_privees) et les metadonnees par sujet ;
  * l'etape 6C  : les 36 reseaux geles, les normes, les MARD par sujet, les contrastes ;
  * l'etape 6B  : les parametres du prior contraint ;
  * 3A, 3B, 3C  : decoupage, parametres de population, calibrations de 3C.

`commun6c` est importe tel quel pour que les chemins de lecture et la garde de VALIDATION soient
exactement ceux de 6C ; seules les racines d'ECRITURE sont redefinies ci-dessous. `modeles6c` peut donc
etre importe sans danger : il ne fait que lire (reseaux sous 6C\\modeles, normes sous 6C\\sorties).

VALIDATION a ete ouverte en 6C. Elle est relue ici SANS VERDICT : DEV porte le diagnostic.

Rien de cette etape n'est preenregistre : les trois tests sont EXPLORATOIRES et ne concluent pas.
"""
import os
from commun6c import *                      # chemins de lecture, verrous, H, HK, LONG, BRAS, NT, W...
from commun6c import O as O6C, S as S6C, M as M6C, P as P6C

O6 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6D'))
S6 = O6 / 'sorties'
for _d in (O6, S6):
    _d.mkdir(parents=True, exist_ok=True)

GRAINES_DIAG = (149, 397, 101)             # trois graines par bras : une de l'etape 5, deux neuves
BORNE = 1.2                                 # Gp = Gp_prior * exp(1.2 * tanh z)


def mard_6c(part):
    """MARD par sujet et par graine, relue dans les npz de 6C (lecture seule)."""
    det = {}
    for b in (*BRAS, 'persistance'):
        f = P6C / part / f'mard_sujets_{b}.npz'
        if not f.exists():
            continue
        Z = np.load(f)
        for cle in Z.files:
            bras, nt, w, s = cle.split('|')
            det.setdefault(bras, {})[int(s)] = Z[cle]
    return det


def patients(part):
    """Metadonnees par sujet, dans l'ordre fige du decoupage : l'indice de ligne EST l'index `pat`."""
    return pd.read_pickle(D / part / 'patients.pkl')


def serie(part):
    """La serie complete 6 canaux, en lecture seule (mmap). Canaux : 0 glucose, 1 masque, 2 inutilise,
    3 log1p(bolus[t-1]/2), 4 log1p(glucides[t-1]/20), 5 basal[t-1]*12."""
    return np.load(D / part / 'serie.npy', mmap_mode='r')


def bornes(part):
    """Bornes des series par sujet dans serie.npy : le sujet p occupe [bornes[p] ; bornes[p+1])."""
    return np.load(D / part / 'bornes.npy')


def evenements(s):
    """Glucides (g) et basal (U/h) par pas, reconstruits des canaux. ATTENTION au decalage : le canal
    porte la valeur du pas PRECEDENT, donc l'evenement du pas t se lit en serie[t+1]."""
    return np.expm1(np.asarray(s[:, 4], float)) * 20., np.asarray(s[:, 5], float) / 12.


def index(part, q):
    """Un tableau d'origines, restreint aux origines RETENUES (masque retenu.npy), comme en 6C."""
    a = np.load(D / part / f'{q}.npy', mmap_mode='r')
    return np.array(a[np.load(D / part / 'retenu.npy')])


def ecrire_csv(T, nom):
    f = O6 / nom
    T.to_csv(f, index=False, encoding='utf-8-sig')
    return f
