"""Les 12 entrainements neufs du bras Pcal0. python f_campagne7b.py

Repris de `f_campagne7.py`, sans rien changer a la boucle : meme ordre, meme reprise par epoque,
meme journal. Seules differences, qui tiennent au mandat :
  * un seul bras est entraine, Pcal0. D et Pcal sont REPRIS de 6C, non reentraines, et le script le
    verifie en comparant leurs 24 empreintes a VERROU_6C.json avant de commencer.
  * le jeu de Pcal0 est construit sans q (`avec_q=False`), comme celui de D, parce que lambda = 0 :
    perte() renvoie obs, zeros(()) des lam == 0 sans toucher J.q, et entrainer() ne lit J.q nulle
    part ailleurs, donc v5.integral_defect n est jamais appelee. Le contexte reste a 23 colonnes —
    Pcal0 n ajoute AUCUNE entree, contrairement a Pin.

Reprise par epoque : relancer le script reprend ou il s'est arrete. Un reseau dont fini.json existe
n'est jamais reentraine.

Sortie : modeles\\Pcal0\\288_64\\<graine>\\{meilleur.pt, fini.json}, sorties\\CAMPAGNE_7B.json
"""
from commun7b import *
from modeles7b import *
import time

if __name__ == '__main__':
    verrous_bien_places()
    p = verifier('PROTOCOLE_7B')
    gr = verifier('GRAINES_7B')
    assert sha(V / 'GRAINES_7B.json') == p['graines_sha256'], 'les graines ont change'
    assert tuple(gr['graines']) == GRAINES
    verifier('CONTRASTES_PREVUS_7B'); cap = verifier('CAPACITE_7B')
    assert sha(V / 'CONTRASTES_PREVUS_7B.json') == p['contrastes_sha256'], 'les contrastes ont change'
    assert sha(V / 'CAPACITE_7B.json') == p['capacite_sha256'], 'la capacite a change'
    assert lire(S / 'REPRISE_6C_SOUS_7B.json')['verdict'] == 'REGIME INCHANGE', \
        'le controle 2.1 a echoue : ne pas entrainer (mandat 7B, §2.1)'
    assert sha(O / 'code' / 'modeles7b.py') == p['derivation_du_code'], 'modeles7b.py a change'
    assert LAM['Pcal0'] == 0. and LAM['Pcal'] == .003, 'lambda n est pas celui du protocole'

    # --- les 24 reseaux repris de 6C doivent etre intacts -------------------------------------
    v6c = verifier('VERROU_6C', O6C / 'verrous')
    n_ok = 0
    for cle, s in v6c['reseaux']['sha256'].items():
        b, nt, w, g = cle.split('|')
        if b not in ('D', 'Pcal'):
            continue
        f = O6C / 'modeles' / b / f'{nt}_{w}' / g / 'meilleur.pt'
        assert sha(f) == s, f'reseau {cle} modifie depuis le gel de 6C'
        n_ok += 1
    assert n_ok == 24, f'{n_ok} reseaux de D et Pcal verifies, 24 attendus'
    print(f'verrous verifies dans {V} | {n_ok} reseaux de 6C intacts | regime {NT} {W} {LOT} | '
          f'taux {taux()} | LAM[Pcal0] = {LAM["Pcal0"]}', flush=True)

    lr = taux(); t0 = time.time(); faits = 0; journal = []
    bras = 'Pcal0'
    reste = [s for s in GRAINES if not (M / bras / f'{NT}_{W}' / str(s) / 'fini.json').exists()]
    print(f'--- bras {bras} : {len(reste)} a entrainer sur {len(GRAINES)} '
          f'({len(GRAINES) - len(reste)} deja presents)', flush=True)
    if reste:
        J = Jeu('TRAIN', NT, avec_q=False, bras=bras)
        E = Jeu('DEV', NT, avec_q=False, sel=selection_dev(), bras=bras)
        assert J.c.shape[1] == dim_contexte(), (
            f'contexte de Pcal0 a {J.c.shape[1]} colonnes, {dim_contexte()} attendues : '
            f'Pcal0 n ajoute aucune entree')
        assert J.q is None and E.q is None, 'q materialise alors que lambda vaut 0'
        print(f'    TRAIN {J.n} origines, DEV selection {E.n}, contexte {J.c.shape[1]} colonnes, '
              f'carte {torch.cuda.memory_allocated() / 2**20:.0f} Mio, prior '
              f'[{float(J.prior.min()):.4f} ; {float(J.prior.max()):.4f}]', flush=True)
        for seed in reste:
            rd = M / bras / f'{NT}_{W}' / str(seed)
            a = time.time()
            entrainer(J, E, bras, NT, W, seed, lr, rd, batch=LOT)
            f = lire(rd / 'fini.json')
            assert f['parametres'] == cap['parametres']['Pcal0'] == cap['parametres']['Pcal'], \
                'le compte de parametres ne suit pas le verrou de capacite'
            phys_max = max(abs(h['phys']) for h in f['hist'])
            assert phys_max == 0., f'graine {seed} : max |phys| = {phys_max}, attendu 0.0 (lambda = 0)'
            faits += 1
            journal.append(dict(bras=bras, graine=seed, meilleure_epoque=f['meilleure_epoque'],
                                DEV_long=f['DEV_long'], secondes=f['secondes'],
                                parametres=f['parametres'], phys_max=phys_max,
                                sha_meilleur=f['sha_meilleur']))
            print(f"    {bras:5s} graine={seed:4d} epoque={f['meilleure_epoque']:2d} "
                  f"DEV_long={f['DEV_long']:.4f} {time.time() - a:.0f} s phys_max={phys_max} "
                  f"| {faits} faits, {(time.time() - t0) / 3600:.2f} h ecoulees", flush=True)
        del J, E
        torch.cuda.empty_cache()
    print('total', round(time.time() - t0), 's,', faits, 'entrainements neufs', flush=True)

    anc = lire(S / 'CAMPAGNE_7B.json') if (S / 'CAMPAGNE_7B.json').exists() else {'journal': []}
    tout = anc['journal'] + journal
    ecrire(S / 'CAMPAGNE_7B.json',
           dict(quand=maintenant(), entrainements_neufs=faits,
                secondes=round(time.time() - t0), reseaux_de_6C_intacts=n_ok,
                controle_2_2=dict(
                    regle='mandat 7B, §2.2 : max |phys| sur toutes les epoques des 12 reseaux doit '
                          'valoir exactement 0,0',
                    reseaux=len(tout), epoques=25 * len(tout),
                    max_phys=max([j['phys_max'] for j in tout], default=None)),
                journal=tout))
