"""Panneau c : la courbe de compromis admissibilite / erreur, pour chaque prior contraint.
python compromis_phi.py

CE QUI EXISTE, ET CE QUI MANQUE. Les theta des six configurations contraintes ont bien ete conserves,
mais PAS sur toutes les partitions. Le protocole 6B l'avait annonce : « les trois poids sont calibres
sur TRAIN d abord ; seul le poids principal est ensuite etendu a DEV et VALIDATION ».

  SG libre (etape 6, theta_ORDRE.npy)   : r=1 TRAIN | r=10 TRAIN | r=100 TRAIN, DEV, VALIDATION
  SG fixe  (etape 6B, theta_SGFIXE.npy) : r=1 TRAIN | r=10 TRAIN | r=100 TRAIN, DEV, VALIDATION

Donc sur DEV on ne peut placer que TROIS points (3C, SG libre r=100, SG fixe r=100) ; sur TRAIN on
peut en placer SEPT. Et sur TRAIN les DEUX AXES vivent sur la meme partition, puisque la plausibilite
de PLAUSIBILITE_SG_FIXE_6B.csv y est mesuree elle aussi. C'est donc la courbe sur TRAIN qui est
coherente, et celle sur DEV qui est partielle. Les deux sont produites, etiquetees.

Phi est DETERMINISTE et son etat de depart est deja precalcule dans l'etape 5 (gp0, z, g0, u) : il n'y
a ni cascade a refaire, ni reseau, ni graine. Seul theta change d'une configuration a l'autre.

VALIDATION N'EST PAS TOUCHEE.

Sortie : COMPROMIS_PHI.csv, COMPROMIS_PHI.json
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_8', 'code'))
from commun8 import *                      # noqa: E402  (charge numba/MKL avant numpy)
from e_grille8 import predire              # noqa: E402
import time, json                          # noqa: E402

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_FIGURES_4_5'))
E6 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6'))
E6B = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6B'))
LOT = 200_000

# (etiquette, racine, sous-dossier de poids, nom du fichier theta, famille, r)
CONFIGS = [
    ('3C, sans contrainte', C3, None, 'theta_PCAL', 'aucune', 0),
    ('contraint, SG libre, r=1', E6, 'r1', 'theta_ORDRE', 'SG libre', 1),
    ('contraint, SG libre, r=10', E6, 'r10', 'theta_ORDRE', 'SG libre', 10),
    ('contraint, SG libre, r=100', E6, 'r100', 'theta_ORDRE', 'SG libre', 100),
    ('contraint, SG fixe, r=1', E6B, 'r1', 'theta_SGFIXE', 'SG fixe', 1),
    ('contraint, SG fixe, r=10', E6B, 'r10', 'theta_SGFIXE', 'SG fixe', 10),
    ('contraint, SG fixe, r=100', E6B, 'r100', 'theta_SGFIXE', 'SG fixe', 100),
]


def chemin(racine, poids, nom, part):
    base = racine / 'donnees_privees'
    return (base / (part + '_CAL') / f'{nom}.npy') if poids is None else \
        (base / poids / (part + '_CAL') / f'{nom}.npy')


def origines(part):
    """Les origines d'EVALUATION de l'etape 5, et l'etat de Phi deja precalcule."""
    d = D / part
    ret = np.load(d / 'retenu.npy')
    pat = np.array(np.load(d / 'pat.npy', mmap_mode='r')[ret]).astype(int)
    gp0 = np.array(np.load(d / 'gp0.npy', mmap_mode='r')[ret]).astype(float)
    z = np.array(np.load(d / 'z.npy', mmap_mode='r')[ret]).astype(float)
    g0 = np.array(np.load(d / 'g0.npy', mmap_mode='r')[ret]).astype(float)
    u = np.array(np.load(d / 'u.npy', mmap_mode='r')[ret]).astype(float)
    y = np.array(np.load(d / 'y.npy', mmap_mode='r')[ret]).astype(float)
    etat = np.column_stack((gp0, z, g0))
    return etat, u, y, pat


def mard(etat, u, y, pat, th, n_sujets):
    """MARD par horizon : moyennee DANS chaque sujet, puis ENTRE sujets. Convention du projet."""
    som = np.zeros((n_sujets, 7)); cpt = np.zeros(n_sujets)
    for d0 in range(0, len(u), LOT):
        sl = slice(d0, min(d0 + LOT, len(u)))
        pr = predire(etat[sl], u[sl], th[pat[sl]])
        e = np.abs(pr - y[sl]) / y[sl] * 100
        np.add.at(som, pat[sl], e)
        np.add.at(cpt, pat[sl], 1)
    vus = cpt > 0
    par_sujet = som[vus] / cpt[vus, None]
    return par_sujet.mean(0), int(vus.sum()), par_sujet


if __name__ == '__main__':
    t00 = time.time()
    L, info = [], {}
    for part in ('TRAIN', 'DEV'):
        garde_validation_8(part)
        etat, u, y, pat = origines(part)
        n_suj = int(pat.max()) + 1
        print(f'\n{part} : {len(u)} origines retenues, {len(np.unique(pat))} sujets')
        for etiq, rac, poids, nom, fam, r in CONFIGS:
            f = chemin(rac, poids, nom, part)
            if not f.exists():
                L.append(dict(partition=part, configuration=etiq, famille=fam, r=r,
                              theta=str(f), disponible=False,
                              **{f'MARD_{h}': None for h in H}, MARD_60_90_120=None,
                              sujets=None, origines=None))
                print(f'  {etiq:28s} : theta ABSENT sur {part}')
                continue
            th = np.asarray(np.load(f), float)
            assert th.shape[1] == 4, f'{f} : theta a {th.shape[1]} colonnes'
            t0 = time.time()
            m, ns, _ = mard(etat, u, y, pat, th, n_sujets=max(n_suj, len(th)))
            lg = float(m[4:7].mean())
            L.append(dict(partition=part, configuration=etiq, famille=fam, r=r,
                          theta=str(f), disponible=True,
                          **{f'MARD_{h}': round(float(v), 6) for h, v in zip(H, m)},
                          MARD_60_90_120=round(lg, 6), sujets=ns, origines=int(len(u))))
            print(f'  {etiq:28s} : MARD_5 {m[0]:7.4f} | MARD_30 {m[3]:8.4f} | '
                  f'60-90-120 {lg:8.4f} | {time.time() - t0:.1f} s')
        del etat, u, y, pat

    T = pd.DataFrame(L)
    T.to_csv(O / 'COMPROMIS_PHI.csv', index=False, encoding='utf-8-sig')

    # --- CONTROLE A REPONSE CONNUE (regle adoptee apres 8-bis) -------------------------------------
    # Deux des points calcules ici existent deja, mesures par d'autres etapes et par d'autres chemins :
    # le prior nu de 3C et celui de 6B r=100 sur DEV. S'ils ne se retrouvent pas, le chemin de calcul
    # est faux et la courbe ne vaut rien.
    TAB = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_TABLEAU_HORIZONS')) / 'sorties' / 'TABLEAU_MARD.csv'
    tab = pd.read_csv(TAB, encoding='utf-8-sig')
    attendus = {'3C, sans contrainte': 'prior nu Pcal', 'contraint, SG fixe, r=100': 'prior nu Pord'}
    ctrl = []
    for etiq, pred in attendus.items():
        lu = float(tab[(tab.partition == 'DEV') & (tab.horizon == '60-90-120')
                       & (tab.predicteur == pred)].moyenne.iloc[0])
        obt = float(T[(T.partition == 'DEV') & (T.configuration == etiq)].MARD_60_90_120.iloc[0])
        e = abs(lu - obt)
        ctrl.append(dict(configuration=etiq, publie_sous=pred, publie=lu, recalcule=obt,
                         ecart=round(e, 9), tolerance=5e-4,
                         source=str(tab[(tab.partition == 'DEV') & (tab.horizon == '60-90-120')
                                        & (tab.predicteur == pred)].source.iloc[0]),
                         accord=bool(e <= 5e-4)))
        print(f'  controle : {etiq:28s} {obt:.6f} contre {lu:.6f} publie ({pred}) -> '
              f'{"accord" if e <= 5e-4 else "ECART"}')
    assert all(c['accord'] for c in ctrl), 'le chemin de calcul de Phi ne reproduit pas les chiffres ' \
                                           'deja publies : la courbe de compromis est invalide'

    # --- la plausibilite deja publiee, rangee en regard, pour que la figure lise les deux axes
    p6b = pd.read_csv(E6B / 'PLAUSIBILITE_SG_FIXE_6B.csv', encoding='utf-8-sig').set_index('grandeur')
    axes = {}
    for etiq, *_ in [(c[0],) for c in CONFIGS]:
        if etiq in p6b.columns:
            axes[etiq] = dict(
                part_sensibilite_0p5_6=float(p6b.loc['Part de sensibilite dans [0,5 ; 6] mmol/L/U',
                                                     etiq]),
                part_ordre_1e_3=float(p6b.loc["Part respectant l ordre, tolerance 1e-3", etiq]),
                part_Gref_dans_4_16=float(p6b.loc['Gref : part dans [4 ; 16]', etiq]),
                sensibilite_1U_mediane=float(p6b.loc['Sensibilite a 1 U : mediane', etiq]),
                reponse_50g_120min=float(p6b.loc['Reponse a 50 g, 120 min', etiq]),
                source='PLAUSIBILITE_SG_FIXE_6B.csv, TRAIN (696 sujets)')
    (O / 'COMPROMIS_PHI.json').write_text(json.dumps(dict(
        quand=pd.Timestamp.now().isoformat(timespec='seconds'),
        quoi='MARD de Phi SEUL, par configuration de prior, sur les origines d evaluation de '
             'l etape 5. Phi est deterministe : aucune graine, aucun entrainement.',
        convention_MARD='moyennee dans chaque sujet, puis entre sujets',
        partitions=dict(TRAIN='885 890 origines retenues', DEV='853 279 origines',
                        VALIDATION='NON TOUCHEE'),
        theta_manquants=[r['configuration'] + ' sur ' + r['partition']
                         for r in L if not r['disponible']],
        pourquoi_il_en_manque='le protocole 6B n a etendu a DEV et VALIDATION que le poids principal '
                              '(r = 100) ; r = 1 et r = 10 n existent que sur TRAIN',
        quelle_courbe_lire='celle de TRAIN : ses deux axes vivent sur la meme partition, puisque la '
                           'plausibilite de PLAUSIBILITE_SG_FIXE_6B.csv y est mesuree aussi. La '
                           'courbe DEV n a que trois points.',
        plausibilite_en_regard=axes,
        controle_a_reponse_connue=ctrl,
        erreur=[{k: v for k, v in r.items() if k != 'theta'} for r in L],
    ), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\necrit : {O / "COMPROMIS_PHI.csv"} et {O / "COMPROMIS_PHI.json"} '
          f'| {(time.time() - t00) / 60:.1f} min')
