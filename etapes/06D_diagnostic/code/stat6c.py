"""Fonctions de mesure et de lecture REPRISES de l'etape 5, avec controle d'identite textuelle.

Les trois fonctions ci-dessous sont recopiees mot pour mot depuis les scripts de l'etape 5 :
  * metriques  <- code\\i_evaluer.py   (MARD, MAE, RMSE, biais, hypo, hyper, par sujet et par horizon)
  * contraste  <- code\\m_contrastes.py (bootstrap apparie par sujet, identique a 3B\\evaluer.py)
  * lecture    <- code\\m_contrastes.py (BENEFICE / EQUIVALENCE / PERTE / INDETERMINE, seuil de 1 %)

Les recopier plutot que les importer evite de charger commun5, dont la racine d'ecriture est l'etape 5 :
l'etape 6C n'ecrit que sous son propre dossier. Mais une recopie peut deriver, alors `verifier_identite()`
relit les fichiers de l'etape 5 et compare le texte de chaque fonction, caractere par caractere, apres la
seule normalisation des blancs de fin de ligne. Tout script de 6C qui s'en sert l'appelle au demarrage et
s'arrete si une seule ligne differe.
"""
from commun6c import *
import inspect, re
import numpy as np

NB = 5000


# --------------------------------------------------------------------- i_evaluer.py
def metriques(pr, y, pat, k):
    e = (pr - y).astype(float); r = {}

    def moy(v, m=None):
        a = np.stack([np.bincount(pat, (v[:, j] if m is None else np.where(m[:, j], v[:, j], 0)), k)
                      for j in range(7)], 1)
        n = np.stack([np.bincount(pat, None if m is None else m[:, j].astype(float), k) for j in range(7)], 1)
        with np.errstate(all='ignore'):
            return np.where(n > 0, a / n, np.nan)

    r['MARD'] = 100 * moy(abs(e) / y); r['MAE'] = moy(abs(e)); r['RMSE'] = np.sqrt(moy(e * e))
    r['biais'] = moy(e)
    for nom, m in (('hypo', y < 3.9), ('hyper', y > 10)):
        r['MARD_' + nom] = 100 * moy(abs(e) / y, m)
    return r


# --------------------------------------------------------------------- m_contrastes.py
def contraste(a, b, ix):
    """Gain relatif (%) de a contre b sur la moyenne des sujets. Identique a 3B."""
    g = 100 * (1 - a.mean() / b.mean())
    t = 100 * (1 - a[ix].mean(1) / b[ix].mean(1))
    lo, hi = np.percentile(t, [2.5, 97.5])
    p = max(1 / NB, 2 * min((t <= 0).mean(), (t >= 0).mean()))
    return g, lo, hi, min(1., p), t


def lecture(g, lo, hi):
    """Regles de 3B, sans modification."""
    if lo > 0 and g >= 1:
        return 'BENEFICE'
    if lo > -1 and hi < 1:
        return 'EQUIVALENCE'
    if hi < 0 and g <= -1:
        return 'PERTE'
    return 'INDETERMINE'


# --------------------------------------------------------------------- controle
SOURCES = {'metriques': 'i_evaluer.py', 'contraste': 'm_contrastes.py', 'lecture': 'm_contrastes.py'}


def _bloc(txt, nom):
    """Le texte de `def nom(...)` jusqu'au prochain def/if de premiere colonne."""
    m = re.search(rf'^def {nom}\(', txt, re.M)
    assert m, f'{nom} introuvable'
    s = txt[m.start():]
    f = re.search(r'^(def |if |@|class )', s[1:], re.M)
    return s[:f.start() + 1] if f else s


def _norme(t):
    return '\n'.join(l.rstrip() for l in t.strip().splitlines())


def verifier_identite(verbeux=False):
    """Compare chaque fonction a son original de l'etape 5. Leve si une ligne differe."""
    out = {}
    for nom, fichier in SOURCES.items():
        orig = _norme(_bloc((E5 / 'code' / fichier).read_text(encoding='utf-8'), nom))
        ici = _norme(inspect.getsource(globals()[nom]))
        if orig != ici:
            a, b = orig.splitlines(), ici.splitlines()
            for i in range(max(len(a), len(b))):
                x = a[i] if i < len(a) else '<absente>'
                z = b[i] if i < len(b) else '<absente>'
                if x != z:
                    raise AssertionError(f'{nom} differe de {fichier} ligne {i + 1}\n  etape 5 : {x!r}'
                                         f'\n  etape 6C: {z!r}')
        out[nom] = dict(source=f'etape 5, code/{fichier}', lignes=len(ici.splitlines()),
                        sha256_du_texte=hashlib.sha256(ici.encode()).hexdigest()[:16], identique=True)
    if verbeux:
        for n, d in out.items():
            print(f"  {n:10s} identique a {d['source']} ({d['lignes']} lignes)")
    return out


if __name__ == '__main__':
    print('controle d identite textuelle avec l etape 5 :')
    verifier_identite(verbeux=True)
    print('les trois fonctions sont identiques a leurs originales.')
