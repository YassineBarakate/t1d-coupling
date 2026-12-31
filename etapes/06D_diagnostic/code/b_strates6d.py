"""Test 1 : la degradation vient-elle des repas mal declares ? python b_strates6d.py [DEV|VALIDATION]

EXPLORATOIRE. Aucun seuil n'est preenregistre et rien n'est conclu ici.

UNE CORRECTION A LA FORMULATION DU MANDAT, qu'il faut lire avant les chiffres.

Le mandat demande de stratifier sur les glucides saisis dans [t ; t + h], c'est-a-dire dans le FUTUR de
l'origine. Or le prior ne voit aucun evenement futur. `c_series.variables` (etape 5) ne lui passe que
`u = bk[k-1]/5`, le basal du pas precedant l'origine, et `v5.quadrature_components(state, basal, kin)`
le tient CONSTANT sur les 24 pas ; les seuls repas qui entrent dans le prior sont ceux deja en absorption
a l'origine, portes par l'etat de cascade `z` (compartiments Q1, Q2). Un repas pris apres l'origine est
invisible de `Pord` comme de `Pcal`.

L'hypothese « Pord repond fidelement a des repas mal declares » porte donc sur les repas PASSES, pas sur
les repas futurs. Les deux stratifications sont calculees :

  * FUTUR  — celle demandee par le mandat : glucides dans (t ; t + h]. Elle mesure la difficulte de la
             fenetre, pas ce que le prior voit.
  * PASSE  — glucides dans (t - 120 min ; t], donc encore en absorption et presents dans `z`. C'est
             celle qui interroge l'hypothese.

Strates FUTUR, comme le mandat les definit :
  avec repas     : au moins une saisie de glucides dans (t ; t + h]
  sans repas     : aucune saisie dans (t - 60 min ; t + 120 min]
  intermediaire  : le reste, rapporte a part

Le gain relatif de chaque bras contre D est compare A L'INTERIEUR de chaque strate, jamais entre strates :
les fenetres avec repas sont plus difficiles pour tous les bras.

Les MARD sont agregees par sujet puis moyennees sur les sujets, comme en 6C, et moyennees sur trois
graines (149, 397, 101). Trois graines suffisent a un diagnostic ; si un ecart entre strates tombe sous
l'etendue entre graines, le script le signale.

Sorties : STRATES_REPAS_6D.csv, sorties\\STRATES_REPAS_6D.json
"""
from commun6d import *
from modeles6c import Jeu, creer, prevoir, DEV as CARTE
import torch, sys

FUT = ('avec repas', 'intermediaire', 'sans repas')
PAS = ('repas passe', 'sans repas passe')


def glucides_fenetres(part):
    """Par origine : glucides cumules dans (t ; t+h] pour chaque h, dans (t-60 ; t+120], (t-120 ; t]."""
    s = serie(part); k = index(part, 'k').astype(np.int64)
    c4 = np.asarray(s[:, 4], float)
    c = np.expm1(c4) * 20.                       # glucides du pas PRECEDENT, lus en canal[t]
    pos = np.r_[c[1:], 0.] > 0                   # ramenes sur leur propre pas : evenement du pas t
    cs = np.r_[0., np.cumsum(pos, dtype=float)]

    def entre(a, b):
        """Nombre de pas a saisie dans (a ; b], bornes en index absolus."""
        return cs[np.clip(b + 1, 0, len(cs) - 1)] - cs[np.clip(a + 1, 0, len(cs) - 1)]

    fut = {h: entre(k, k + hk) > 0 for h, hk in zip(H, HK)}
    large = entre(k - 12, k + 24) > 0            # (t-60 ; t+120]
    passe = entre(k - 24, k) > 0                 # (t-120 ; t]
    return fut, large, passe


def strates(part):
    """Etiquette de strate par origine : un tableau d'entiers par horizon (futur) et un pour le passe."""
    fut, large, passe = glucides_fenetres(part)
    S = {}
    for h in H:
        e = np.full(len(large), 1, np.int8)      # 1 = intermediaire
        e[fut[h]] = 0                            # 0 = avec repas
        e[~large] = 2                            # 2 = sans repas (aucune saisie dans la fenetre large)
        S[h] = e
    return S, np.where(passe, 0, 1).astype(np.int8)


def mard_par_strate(ard, pat, et, k, ns):
    """MARD (sujets, strates) pour un horizon. ard : erreur absolue relative par point."""
    cle = pat.astype(np.int64) * k + et.astype(np.int64)
    som = np.bincount(cle, ard, ns * k).reshape(ns, k)
    nb = np.bincount(cle, None, ns * k).reshape(ns, k)
    with np.errstate(all='ignore'):
        return np.where(nb > 0, 100 * som / np.maximum(nb, 1), np.nan), nb


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    m = patients(part); ns = len(m)
    SF, SP = strates(part)
    pat = index(part, 'pat').astype(int)
    print(f'{part} : {ns} sujets, {len(pat)} origines')
    for h in H:
        c = np.bincount(SF[h], minlength=3)
        print(f'  horizon {h:>3} : avec {c[0]:>7d}  intermediaire {c[1]:>7d}  sans {c[2]:>7d}')
    print(f'  passe      : repas {int((SP == 0).sum()):>7d}  sans {int((SP == 1).sum()):>7d}')

    # ---------------------------------------------------------------- inference, 3 graines par bras
    res = {}       # res[(bras, graine, 'futur'|'passe', horizon)] = (MARD sujets x strates, effectifs)
    jeu = None; src_en_cours = None
    for bras in BRAS:
        src = 'Pord' if bras == 'Pord' else 'Pcal'
        if src != src_en_cours:
            del jeu; jeu = None; torch.cuda.empty_cache()
            jeu = Jeu(part, NT, avec_q=False, bras=src); src_en_cours = src
            y = jeu.y.cpu().numpy().astype(float)
        for g in GRAINES_DIAG:
            rd = M6C / bras / f'{NT}_{W}' / str(g)
            net = creer(bras, NT, W, g, jeu.c.shape[1])
            net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=CARTE, weights_only=True))
            pr = prevoir(jeu, net).cpu().numpy().astype(float)
            del net
            for j, h in enumerate(H):
                ard = np.abs(pr[:, j] - y[:, j]) / y[:, j]
                res[(bras, g, 'futur', h)] = mard_par_strate(ard, pat, SF[h], 3, ns)
                res[(bras, g, 'passe', h)] = mard_par_strate(ard, pat, SP, 2, ns)
            print(f'  {bras:5s} graine {g:4d} fait', flush=True)
        torch.cuda.empty_cache()

    # ---------------------------------------------------------------- agregation
    L = []
    for typ, noms in (('futur', FUT), ('passe', PAS)):
        for h in H:
            moy = {}
            for bras in BRAS:
                A = np.stack([res[(bras, g, typ, h)][0] for g in GRAINES_DIAG])     # graines x sujets x str
                moy[bras] = A
            nb = res[('D', GRAINES_DIAG[0], typ, h)][1]
            for i, nom in enumerate(noms):
                col = {}
                for bras in BRAS:
                    par_graine = np.nanmean(moy[bras][:, :, i], axis=1)             # moyenne des sujets
                    col[bras] = par_graine
                ligne = dict(partition=part, stratification=typ, strate=nom, horizon=h,
                             sujets=int(np.isfinite(moy['D'][0, :, i]).sum()),
                             origines=int(nb[:, i].sum()), graines=len(GRAINES_DIAG))
                for bras in BRAS:
                    ligne[f'MARD_{bras}'] = round(float(np.mean(col[bras])), 4)
                    ligne[f'etendue_graines_{bras}'] = round(float(col[bras].max() - col[bras].min()), 4)
                for bras in ('Pcal', 'Pord'):
                    gm = 100 * (1 - np.mean(col[bras]) / np.mean(col['D']))
                    pg = 100 * (1 - col[bras] / col['D'])                           # gain par graine
                    ligne[f'gain_{bras}_pct'] = round(float(gm), 3)
                    ligne[f'gain_{bras}_etendue_graines'] = round(float(pg.max() - pg.min()), 3)
                L.append(ligne)
    T = pd.DataFrame(L)
    f = O6 / 'STRATES_REPAS_6D.csv'
    if f.exists():
        anc = pd.read_csv(f, encoding='utf-8-sig')
        T = pd.concat([anc[anc.partition != part], T], ignore_index=True)
    T.to_csv(f, index=False, encoding='utf-8-sig')

    # ---------------------------------------------------------------- lecture
    out = dict(quand=maintenant(), partition=part, statut='EXPLORATOIRE, rien n est preenregistre',
               correction_au_mandat='le prior ne voit aucun evenement futur : u est le basal du pas k-1, '
                                    'tenu constant sur 24 pas, et les seuls repas presents sont ceux deja '
                                    'en absorption dans l etat de cascade z. La stratification FUTUR '
                                    'mesure la difficulte de la fenetre ; la stratification PASSE '
                                    'interroge l hypothese.',
               graines=list(GRAINES_DIAG), lecture={})
    for typ, noms in (('futur', FUT), ('passe', PAS)):
        q = T[(T.partition == part) & (T.stratification == typ)]
        for bras in ('Pcal', 'Pord'):
            d = {}
            for h in H:
                r = q[q.horizon.astype(int) == int(h)].set_index('strate')
                d[str(h)] = {nom: dict(gain=float(r.loc[nom, f'gain_{bras}_pct']),
                                       etendue_graines=float(r.loc[nom, f'gain_{bras}_etendue_graines']),
                                       origines=int(r.loc[nom, 'origines'])) for nom in noms}
            out['lecture'][f'{typ}|{bras}'] = d
    ecrire(S6 / f'STRATES_REPAS_6D_{part}.json', out)

    for typ, noms in (('futur', FUT), ('passe', PAS)):
        print()
        print(f'--- stratification {typ.upper()} : gain contre D, en %, par strate')
        q = T[(T.partition == part) & (T.stratification == typ)]
        piv = q.pivot(index='horizon', columns='strate', values='gain_Pord_pct').reindex(list(H))
        piv2 = q.pivot(index='horizon', columns='strate', values='gain_Pcal_pct').reindex(list(H))
        print('  Pord :'); print(piv[list(noms)].to_string())
        print('  Pcal :'); print(piv2[list(noms)].to_string())
