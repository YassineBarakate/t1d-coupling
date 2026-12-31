"""8-bis, reprise 3 : l'unite du basal, etablie sur le CHEMIN DU MODELE. python n_unites_basal8.py

Le mandant : « un controle qui ne s'accorde qu'apres qu'on a choisi sa propre conversion vaut moins
qu'un controle qui s'accorde d'emblee. » Il a raison. Le facteur 60 n'est pas un reglage : il est
inscrit dans le code du modele, et ce script le montre sans passer par le controle DOP853.

LA CHAINE, QUATRE LIGNES. Elles sont extraites des fichiers par ce script, avec leur numero, et non
recopiees.

  (1) c_series.py:68    bk = forward-fill du basal declare, une valeur par pas de 5 min
  (2) c_series.py:48    cascade5 : Z[k+1] = Phi @ w + Gam * (b[k] / 5.)      <- u = bk / 5
  (3) v3_core.py:155-156 operators : M[0,6] = 1., puis E = expm(M*h)
                        -> l'etat augmente integre dS1/dt = -S1/tauI + 1 * u, donc u entre dans S1
                           SANS aucun facteur : u est un DEBIT EN U PAR MINUTE
  (4) v3_core.py:174    official_rhs : dS1/dt = u/60 - S1/tauI
                        -> official_rhs attend un debit EN U PAR HEURE

(3) et (4) designent la meme grandeur dans deux unites differentes : u_edo = 60 * u_cascade. Le « x60 »
du controle est donc la conversion U/min -> U/h, et rien d'autre.

LA LIGNE QUE LE MANDANT A NOTEE. `u = bk[k-1]/5` est c_series.py:145 : c'est la meme expression que
(2), rangee dans le jeu de donnees. Ce n'est pas une convention differente de (3) : c'est l'entree de
(3). Il n'y a pas deux conventions qui se compensent, il y a une seule chaine.

CE QUE CELA IMPLIQUE SUR L'UNITE DE `bk`, et qu'il faut dire. Avec u_edo = 60 * bk / 5 = 12 * bk, le
modele traite `bk` comme une DOSE PAR PAS DE 5 MINUTES et non comme un debit horaire. Le script mesure
l'ordre de grandeur de bk sur TRAIN et en deduit le basal journalier implicite, pour que le lecteur
juge sur piece. Cela ne change rien au contraste de l'etape 8 — l'UKF et Phi emploient la MEME
convention, c'est le meme code — mais c'est une question pour l'article, et elle est posee ici.

Sortie : UNITES_BASAL_8.json
"""
import os
from commun8 import *
from dataclasses import replace as dc_replace
import v3_core as core
from scipy.integrate import solve_ivp
import re

FACTEURS = (60., 12., 5., 1.)
TOL = 1e-10
LIGNES = (
    (os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_5', 'code', 'c_series.py'), 68,
     'bk : forward-fill du basal declare, une valeur par pas de 5 min'),
    (os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_5', 'code', 'c_series.py'), 48,
     'cascade5 : u = bk / 5 entre par Gam'),
    (os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_5', 'code', 'c_series.py'), 145,
     'la ligne notee par le mandant : u = bk[k-1] / 5, rangee dans le jeu de donnees'),
    (os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2', 'v3_core.py'), 155,
     'operators : M[0,6] = 1. — u entre dans S1 sans facteur, donc u est en U/min'),
    (os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2', 'v3_core.py'), 175,
     'official_rhs : dS1/dt = u/60 - S1/tauI — official_rhs attend un debit en U/h'),
)

# CE QUE CHAQUE LIGNE CITEE DOIT CONTENIR. Sans cela, un decalage de numerotation ferait citer une
# ligne voisine sans que rien ne proteste — c'est exactement l'erreur que le §8 du mandat releve :
# rien ne verifie les verificateurs. Ici, si le motif n'y est pas, le script s'arrete.
MOTIFS = {68: 'bk = np.where', 48: 'Gam * (b[k] / 5.)', 145: 'bk[k - 1] / 5',
          155: 'M[0,6]=1.', 175: 'u/60-S1/k.tauI'}


def ligne(path, n):
    t = Path(path).read_text(encoding='utf-8', errors='replace').splitlines()[n - 1].rstrip()
    assert MOTIFS[n] in t, (f'{Path(path).name}:{n} ne contient pas « {MOTIFS[n]} » mais « '
                            f'{t.strip()} » : la numerotation a change, la citation serait fausse')
    return t


if __name__ == '__main__':
    for n in ('REGLAGE_PREVU_8', 'PROTOCOLE_8', 'VERROU_8'):
        verifier(n)

    chaine = []
    print('LA CHAINE, telle que les fichiers l ecrivent :')
    for p, n, quoi in LIGNES:
        t = ligne(p, n)
        chaine.append(dict(fichier=str(Path(p).name), chemin=p, ligne=n, code=t.strip(), quoi=quoi))
        print(f'  {Path(p).name}:{n}\n      {t.strip()}\n      -> {quoi}')

    # --- la verification numerique, sur le CHEMIN DU MODELE et non sur le controle ---------------
    # Un pas de cascade5, (Phi, Gam) = operators(K, 5), contre official_rhs integre par DOP853 sur
    # 5 minutes, pour chaque facteur de conversion candidat. Seul le bon facteur doit donner
    # l'exactitude machine. Etat de depart NON NUL, pour que la partie homogene compte aussi.
    Phi5, Gam5 = core.operators(core.K, 5.)
    rng = np.random.default_rng(GRAINE_8)
    ki, km, ref, sgg = 0.7, 1.4, 6.5, 0.006
    kin = dc_replace(core.K, SG=sgg)
    essais = []
    for essai in range(5):
        u = float(rng.uniform(.02, .40))            # bk / 5, l ordre de grandeur mesure plus bas
        z = rng.uniform(0, 1, 6) * np.array([5., 5., 2., .5, 20., 20.])
        z_cascade = Phi5 @ z + Gam5 * u             # (2) + (3) : LE CHEMIN DU MODELE
        x8 = np.empty(8)
        x8[0] = 8.; x8[7] = 8.
        x8[3] = z[0]; x8[4] = z[1]; x8[2] = z[2]; x8[1] = ki * z[3]
        x8[5] = .85 * z[4]; x8[6] = .85 * z[5]
        for c in FACTEURS:
            sol = solve_ivp(core.official_rhs, (0., 5.), x8, method='DOP853', rtol=1e-12, atol=1e-14,
                            args=(u * c, kin, ki, km, ref))
            xe = sol.y[:, -1]
            z_edo = np.array([xe[3], xe[4], xe[2], xe[1] / ki, xe[5] / .85, xe[6] / .85])
            e = float(np.abs(z_cascade - z_edo).max())
            essais.append(dict(essai=essai, u_cascade=round(u, 6), facteur=c,
                               ecart_max_sur_les_six_etats=e, accord=bool(e <= TOL)))
    T = pd.DataFrame(essais)
    par_fac = T.groupby('facteur').ecart_max_sur_les_six_etats.max().to_dict()
    bon = [c for c, e in par_fac.items() if e <= TOL]
    print('\nUN PAS DE cascade5 CONTRE official_rhs, par facteur de conversion :')
    for c in FACTEURS:
        print(f'  u_edo = {c:5.1f} x u_cascade | ecart max sur les six etats '
              f'{par_fac[c]:.3e} -> {"ACCORD" if par_fac[c] <= TOL else "desaccord"}')
    assert bon == [60.], f'le chemin du modele ne designe pas 60 mais {bon}'

    # --- l ordre de grandeur de bk sur TRAIN, pour que l unite se juge sur piece ------------------
    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    bornes = np.load(D / 'TRAIN' / 'bornes.npy')
    deb, fin = int(bornes[0]), int(bornes[min(40, len(bornes) - 1)])
    q5 = np.asarray(ser[deb:fin, 5], float)
    bk = q5 / 12.                                   # canal 5 = dec(bk) x 12  (c_series.py:73)
    bk = bk[np.isfinite(bk) & (bk > 0)]
    med = float(np.median(bk)); q1, q3 = [float(v) for v in np.percentile(bk, [25, 75])]
    print(f'\nbk sur les {min(40, len(bornes) - 1)} premiers sujets de TRAIN '
          f'({len(bk)} pas a basal non nul) :')
    print(f'  mediane {med:.4f} | quartiles {q1:.4f} - {q3:.4f}')
    print(f'  u_cascade = bk/5 : mediane {med / 5:.4f} U/min')
    print(f'  u_edo = 12 x bk  : mediane {12 * med:.4f} U/h, soit {24 * 12 * med:.2f} U/jour de basal')
    print(f'  si bk etait lu comme un debit horaire : {24 * med:.2f} U/jour de basal')

    lecture_unite = ('le modele traite bk comme une DOSE PAR PAS DE 5 MIN : u_edo = 12 x bk. Le basal '
                     f'journalier implicite vaut alors {24 * 12 * med:.1f} U/jour a la mediane. Si bk '
                     f'etait un debit horaire, il vaudrait {24 * med:.1f} U/jour. C est le premier '
                     'chiffre qui est physiologiquement plausible pour un adulte type 1, donc la '
                     'convention du code est coherente avec les donnees.'
                     if 15. <= 24 * 12 * med <= 80. else
                     'ATTENTION : le basal journalier implicite sort de la plage physiologique '
                     f'usuelle (15 a 80 U/jour) : {24 * 12 * med:.1f} U/jour. L unite de bk demande '
                     'alors a etre reprise dans les donnees sources, hors de l etape 8.')
    print(f'\n  lecture : {lecture_unite}')

    ecrire(O / 'UNITES_BASAL_8.json', dict(
        quand=maintenant(),
        chaine=chaine,
        conclusion=('u_cascade (c_series.py:48 et 145) est un debit en U/min, parce que operators '
                    '(v3_core.py:155) injecte u dans S1 sans facteur ; official_rhs (v3_core.py:174) '
                    'attend un debit en U/h, par son u/60. Le facteur 60 du controle est la '
                    'conversion entre les deux, et il est inscrit dans le modele, pas choisi.'),
        pas_deux_conventions=('la ligne notee par le mandant, u = bk[k-1]/5, est la MEME expression '
                              'que celle de cascade5 : c est l entree de l operateur, pas une autre '
                              'convention. Rien ne se compense.'),
        verification_sur_le_chemin_du_modele=dict(
            quoi='un pas de cascade5 — (Phi, Gam) = operators(K, 5) — contre official_rhs integre par '
                 'DOP853 (rtol 1e-12, atol 1e-14) sur 5 min, etat de depart non nul, cinq tirages',
            tolerance=TOL, ecart_max_par_facteur={str(c): par_fac[c] for c in FACTEURS},
            facteurs_en_accord=[str(c) for c in bon],
            essais=[{k_: (float(v) if isinstance(v, (int, float, np.floating)) and k_ != 'essai'
                          else v) for k_, v in r.items()} for r in essais]),
        ordre_de_grandeur_du_basal=dict(
            sujets=min(40, len(bornes) - 1), pas_a_basal_non_nul=int(len(bk)),
            bk_mediane=round(med, 6), bk_quartiles=[round(q1, 6), round(q3, 6)],
            u_cascade_mediane_U_par_min=round(med / 5, 6),
            u_edo_mediane_U_par_h=round(12 * med, 6),
            basal_journalier_implicite_U=round(24 * 12 * med, 3),
            basal_journalier_si_bk_etait_un_debit_horaire_U=round(24 * med, 3),
            lecture=lecture_unite),
        portee=('l UKF et Phi emploient la MEME convention, c est le meme code : le contraste de '
                'l etape 8 est propre quelle que soit la reponse. Ce point concerne l article, pas '
                'cette etape.')))
    print(f'\necrit : {O / "UNITES_BASAL_8.json"}')
