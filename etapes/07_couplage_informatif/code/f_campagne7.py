"""Les 12 entrainements neufs du bras Pin. python f_campagne7.py

Repris de `g_phase2.py` de 6C, sans rien changer a la boucle : meme ordre, meme reprise par epoque,
meme journal. Seules differences, qui tiennent au mandat :
  * un seul bras est entraine, Pin. D et Pcal sont REPRIS de 6C, non reentraines, et le script le
    verifie en comparant leurs 24 empreintes a VERROU_6C.json avant de commencer.
  * le jeu de Pin est construit sans q (`avec_q=False`), comme celui de D, parce que lambda = 0 :
    aucun terme physique n entre dans sa perte, donc `v5.integral_defect` n est jamais appelee.

Reprise par epoque : relancer le script reprend ou il s'est arrete. Un reseau dont fini.json existe
n'est jamais reentraine.

Sortie : modeles\\Pin\\288_64\\<graine>\\{meilleur.pt, fini.json}, sorties\\CAMPAGNE_7.json
"""
from commun7 import *
from modeles7 import *
import time

if __name__ == '__main__':
    p = verifier('PROTOCOLE_7')
    gr = verifier('GRAINES_7')
    assert sha(V / 'GRAINES_7.json') == p['graines_sha256'], 'les graines ont change'
    assert tuple(gr['graines']) == GRAINES
    verifier('CONTRASTES_PREVUS_7'); verifier('CAPACITE_7')
    assert lire(S / 'REPRISE_6C_SOUS_7.json')['verdict'] == 'REGIME INCHANGE', \
        'le controle de reproduction de 6C a echoue : ne pas entrainer (mandat 7, §6)'
    assert sha(S / 'NORMES_PIN.json') == p['normes_pin_sha256'], 'NORMES_PIN.json modifie'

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
    print(f'verrous verifies | {n_ok} reseaux de 6C intacts | regime {NT} {W} {LOT} | taux {taux()}',
          flush=True)

    lr = taux(); t0 = time.time(); faits = 0; journal = []
    bras = 'Pin'
    reste = [s for s in GRAINES if not (M / bras / f'{NT}_{W}' / str(s) / 'fini.json').exists()]
    print(f'--- bras {bras} : {len(reste)} a entrainer sur {len(GRAINES)} '
          f'({len(GRAINES) - len(reste)} deja presents)', flush=True)
    if reste:
        J = Jeu('TRAIN', NT, avec_q=False, bras=bras)
        E = Jeu('DEV', NT, avec_q=False, sel=selection_dev(), bras=bras)
        assert J.c.shape[1] == dim_contexte() + N_PIN, \
            f'contexte de Pin a {J.c.shape[1]} colonnes, {dim_contexte() + N_PIN} attendues'
        print(f'    TRAIN {J.n} origines, DEV selection {E.n}, contexte {J.c.shape[1]} colonnes, '
              f'carte {torch.cuda.memory_allocated() / 2**20:.0f} Mio, prior '
              f'[{float(J.prior.min()):.4f} ; {float(J.prior.max()):.4f}]', flush=True)
        for seed in reste:
            rd = M / bras / f'{NT}_{W}' / str(seed)
            a = time.time()
            entrainer(J, E, bras, NT, W, seed, lr, rd, batch=LOT)
            f = lire(rd / 'fini.json')
            faits += 1
            journal.append(dict(bras=bras, graine=seed, meilleure_epoque=f['meilleure_epoque'],
                                DEV_long=f['DEV_long'], secondes=f['secondes'],
                                parametres=f['parametres'], sha_meilleur=f['sha_meilleur']))
            print(f"    {bras:5s} graine={seed:4d} epoque={f['meilleure_epoque']:2d} "
                  f"DEV_long={f['DEV_long']:.4f} {time.time() - a:.0f} s "
                  f"| {faits} faits, {(time.time() - t0) / 3600:.2f} h ecoulees", flush=True)
        del J, E
        torch.cuda.empty_cache()
    print('total', round(time.time() - t0), 's,', faits, 'entrainements neufs', flush=True)
    anc = lire(S / 'CAMPAGNE_7.json') if (S / 'CAMPAGNE_7.json').exists() else {'journal': []}
    ecrire(S / 'CAMPAGNE_7.json',
           dict(quand=maintenant(), entrainements_neufs=faits,
                secondes=round(time.time() - t0), reseaux_de_6C_intacts=n_ok,
                journal=anc['journal'] + journal))
