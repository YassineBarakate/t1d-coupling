"""Rejoue tous les calculs et compare les sorties CSV/JSON octet par octet. Seuls les temps de calcul peuvent differer.
Les scripts d'un meme groupe tournent ensemble ; h depend de g."""
from commun4a import *
import hashlib, re, subprocess, time
GROUPES = [['a_quadrature.py', 'e_structure.py', 'g0_controle.py'], ['b_pas.py', 'c_capteur.py'], ['d_faible.py', 'f2_symetrie.py'],
           ['f_sensibilite.py'], ['g_profils.py 30'], ['g_profils.py annexe'], ['h_lien.py'], ['z_assemble.py']]


def empreintes():
    out = {}
    for p in [*S.glob('*.csv'), *S.glob('*.json'), *O.glob('*.csv')]:
        if p.name in ('INTEGRITE.json', 'REPRODUCTION.json'): continue
        t = p.read_text(encoding='utf-8')
        if p.name.startswith('G_PROFILS'): t = re.sub(r'"secondes": [\d.]+', '', t)
        if p.name == 'A_QUADRATURE.json': t = re.sub(r'"temps_ms_factors_1000_origines": \{.*?\}', '', t, flags=re.S)
        out[p.name] = hashlib.sha256(t.encode()).hexdigest()
    return out


if __name__ == '__main__':
    a = empreintes(); codes = {}; t0 = time.time()
    for g in GROUPES:
        P = {s: subprocess.Popen([sys.executable, '-B', *s.split()], cwd=C, stdout=subprocess.DEVNULL) for s in g}
        codes.update({s: p.wait() for s, p in P.items()})
    b = empreintes(); diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    ecrire('REPRODUCTION.json', dict(fichiers=len(b), identiques=len(b) - len(diff), differents=diff, codes_retour=codes))
    print(len(b), 'fichiers, differents :', diff, codes, round(time.time() - t0), 's')
