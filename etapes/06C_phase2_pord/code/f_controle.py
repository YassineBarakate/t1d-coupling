"""Controle avant d'engager les 24 entrainements. python f_controle.py

Trois choses, dans cet ordre :

  1. REPRODUCTION. Une epoque de Pcal a la graine 149 doit redonner, au bit pres, l'epoque 1 de
     l'etape 5 : meme empreinte d'initialisation, meme perte observee, meme perte physique, memes
     sept MARD sur la selection de DEV. C'est le controle qui prouve que modeles6c.py n'a rien change
     au regime. S'il echoue, la campagne n'a pas de sens et le script s'arrete.
  2. PRIOR DE Pord. Le prior contraint de 6B est charge et verifie : positif, fini, et different de
     celui de 3C. Capacite du reseau egale a celle de Pcal.
  3. COUT. Une epoque de Pord est chronometree, et le cout total des 24 entrainements extrapole.

Ecrit dans modeles\\_controle, jamais dans l'arborescence des reseaux retenus, et laisse donc la
campagne partir d'un etat vierge. Ecrit sorties\\CONTROLE_PORD.json.
"""
from commun6c import *
from modeles6c import *
import time

RD = M / '_controle'


def une_epoque(bras, seed, J, E):
    rd = RD / bras / str(seed)
    net, hist = entrainer(J, E, bras, NT, W, seed, taux(), rd, stop=1, batch=LOT)
    return hist[-1], net


if __name__ == '__main__':
    p = verifier('PROTOCOLE_6C')
    print('verrou PROTOCOLE_6C verifie')
    lr = taux()
    j = dict(date=maintenant(), etape='6C', regime=dict(nt=NT, w=W, lot=LOT, taux=lr))

    # ------------------------------------------------------------------ 1. reproduction de Pcal
    ref = lire(E5 / 'modeles' / 'Pcal' / f'{NT}_{W}' / '149' / 'fini.json')
    J = Jeu('TRAIN', NT, avec_q=True, bras='Pcal')
    E = Jeu('DEV', NT, avec_q=True, sel=selection_dev(), bras='Pcal')
    print(f'TRAIN {J.n} origines, DEV selection {E.n}, carte '
          f'{torch.cuda.memory_allocated() / 2**20:.0f} Mio', flush=True)
    t0 = time.perf_counter()
    h, net = une_epoque('Pcal', 149, J, E)
    t_pcal = time.perf_counter() - t0
    r = ref['hist'][0]
    ecarts = dict(obs=abs(h['obs'] - r['obs']), phys=abs(h['phys'] - r['phys']),
                  DEV=max(abs(a - b) for a, b in zip(h['DEV'], r['DEV'])),
                  DEV_long=abs(h['DEV_long'] - r['DEV_long']))
    ide = torch.load(RD / 'Pcal' / '149' / 'reprise.pt', map_location='cpu',
                     weights_only=False)['ide']
    reproduit = max(ecarts.values()) == 0.0 and ide['init'] == ref['init']
    j['reproduction_Pcal_graine_149'] = dict(
        epoque=1, etape_5=dict(obs=r['obs'], phys=r['phys'], DEV=r['DEV'], DEV_long=r['DEV_long'],
                               init=ref['init']),
        etape_6C=dict(obs=h['obs'], phys=h['phys'], DEV=h['DEV'], DEV_long=h['DEV_long'],
                      init=ide['init']),
        ecarts={k: float(v) for k, v in ecarts.items()},
        initialisation_identique=bool(ide['init'] == ref['init']),
        verdict='IDENTIQUE AU BIT' if reproduit else 'ECART')
    print('reproduction Pcal/149 :', j['reproduction_Pcal_graine_149']['verdict'],
          '| ecarts', {k: float(v) for k, v in ecarts.items()}, flush=True)
    prior_pcal = J.prior.detach().clone()
    del J, E, net
    torch.cuda.empty_cache()
    assert reproduit, 'modeles6c.py ne reproduit pas l etape 5 : arret avant la campagne'

    # ------------------------------------------------------------------ 2. prior de Pord
    J = Jeu('TRAIN', NT, avec_q=True, bras='Pord')
    E = Jeu('DEV', NT, avec_q=True, sel=selection_dev(), bras='Pord')
    d = (J.prior - prior_pcal).abs()
    j['prior_Pord'] = dict(
        source=str(theta('Pord', 'TRAIN')),
        positif=bool((J.prior > 0).all()), fini=bool(torch.isfinite(J.prior).all()),
        q_fini=bool(torch.isfinite(J.q).all()),
        prior_min=float(J.prior.min()), prior_median=float(J.prior.median()),
        prior_max=float(J.prior.max()),
        ecart_au_prior_de_3C=dict(median=float(d.median()), max=float(d.max()),
                                  part_non_nuls=float((d > 1e-6).double().mean())),
        parametres=nb_parametres('Pord', NT, W),
        parametres_Pcal=nb_parametres('Pcal', NT, W),
        parametres_D=nb_parametres('D', NT, W))
    del prior_pcal
    assert j['prior_Pord']['positif'] and j['prior_Pord']['fini'] and j['prior_Pord']['q_fini']
    assert j['prior_Pord']['parametres'] == j['prior_Pord']['parametres_Pcal'], \
        'Pord n a pas la capacite de Pcal'
    print('prior Pord :', json.dumps(j['prior_Pord'], ensure_ascii=False), flush=True)

    # ------------------------------------------------------------------ 3. cout
    t0 = time.perf_counter()
    h, net = une_epoque('Pord', 149, J, E)
    t_pord = time.perf_counter() - t0
    del J, E, net
    torch.cuda.empty_cache()
    rp = lire(S / 'REPRISE_ETAPE_5.json')
    par_epoque = h['sec']
    total = 24 * 25 * par_epoque
    j['cout'] = dict(
        epoque_1_Pord=dict(obs=h['obs'], phys=h['phys'], DEV=h['DEV'], DEV_long=h['DEV_long'],
                           secondes=round(par_epoque, 1)),
        secondes_par_epoque=round(par_epoque, 1),
        secondes_par_reseau_25_epoques=round(25 * par_epoque, 1),
        entrainements_neufs=24,
        total_estime_secondes=round(total, 1), total_estime_heures=round(total / 3600, 2),
        mandat_annonce_heures=11,
        etape_5_mediane_par_reseau=rp['secondes_mediane'],
        etape_5_extrapole_heures=round(24 * rp['secondes_mediane'] / 3600, 2),
        ecart_au_mandat='le mandat annonce 11 h ; la mesure donne '
                        f'{round(total / 3600, 1)} h, et l etape 5 extrapole a '
                        f'{round(24 * rp["secondes_mediane"] / 3600, 1)} h')
    ecrire(S / 'CONTROLE_PORD.json', j)
    print()
    print(json.dumps(j['cout'], ensure_ascii=False, indent=1))
