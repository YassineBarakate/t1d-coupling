"""Consignation de l'ecart a la lettre du verrou sur l'axe R. python ec_correction8.py

Le mandant, le 2026-12-28, apres avoir vu que le point retenu touchait deux bords :

  1. n'etends jamais R sous 2.5676e-04, plancher de quantification du capteur ;
  2. avant toute extension, rapporte le MARD_long aux deux niveaux de R au couple retenu ;
  3. si l'ecart est < 0.08 point, R est immateriel et ne s'etend pas ;
  4. s'il est >= 0.08 point, etends R UNE fois, au plancher, et pas plus bas ;
  5. dans les deux cas, etends sigma_z a 0.16 ;
  6. consigne l'ecart a la lettre du verrou, avec le code avant et apres, et la raison.

Sa raison, mot pour mot : la regle de bord a ete ecrite pour les axes continus balayes en log,
sigma_G et sigma_z. R porte deux estimateurs egalement fondes, donc tout point retenu y est
structurellement a un bord ; ce bord ne signale pas une grille trop etroite.

Sortie : CORRECTIONS_APRES_VERROU_8.json
"""
from commun8 import *
import hashlib

AVANT = """        if 'R bas' in b: r = [min(r) / 8] + r
        if 'R haut' in b: r = r + [max(r) * 8]"""

APRES = """        if 'R haut' in b: r = r + [max(r) * 8]
        if 'R bas' in b:
            # la correction : R est-il materiel, et jusqu'ou peut-il descendre
            niveaux, ecart = mard_par_R(j['grille_initiale']['courbe'],
                                        reg['sigma_G'], reg['sigma_z'])
            materiel = ecart >= SEUIL_R
            ...
            if materiel:
                assert R_PLANCHER > min(r) / 8, 'le plancher doit tronquer le pas de la regle'
                r = [R_PLANCHER] + r"""


if __name__ == '__main__':
    pro = verifier('PROTOCOLE_8')
    reg = lire(O / 'REGLAGE_Q_8.json')
    ini = reg['retenu_grille_initiale']
    ctrl = lire(O / 'sorties' / 'CONTROLE_MANDAT_8.json')

    def trouver(obj, clef):
        """La valeur de clef ou qu'elle soit dans CONTROLE_MANDAT_8.json, qui est une liste de pieces."""
        if isinstance(obj, dict):
            if clef in obj:
                return obj[clef]
            for v in obj.values():
                t = trouver(v, clef)
                if t is not None:
                    return t
        elif isinstance(obj, list):
            for v in obj:
                t = trouver(v, clef)
                if t is not None:
                    return t
        return None

    quant = float(trouver(ctrl, 'variance_quantification'))
    assert abs(quant - 2.5676e-04) < 1e-8, quant

    # (a) la condition du mandant, mesuree AVANT toute extension
    par_R = {p['R']: p['MARD_long'] for p in reg['grille_initiale']['courbe']
             if p['sigma_G'] == ini['sigma_G'] and p['sigma_z'] == ini['sigma_z']}
    ecart = round(abs(par_R[max(par_R)] - par_R[min(par_R)]), 6)

    # (b) les fichiers dont le hash est au verrou doivent etre INTACTS
    hs = {}
    for nom, att in pro['code_sha256'].items():
        h = hashlib.sha256((O / 'code' / nom).read_bytes()).hexdigest()
        hs[nom] = dict(verrou=att, actuel=h, intact=bool(h == att))
    intacts = all(v['intact'] for v in hs.values())
    print('fichiers du verrou intacts :', intacts)
    for nom, v in hs.items():
        if not v['intact']:
            print(f'  CHANGE : {nom}')

    # (c) la regle de bord, etage par etage, jusqu'a son epuisement
    from e_grille8 import nom_etage, etages_ecrits, R_PLANCHER
    etapes_de_la_regle = []
    for i in etages_ecrits(reg):
        n = nom_etage(i); g = reg[n]; rt = reg[f'retenu_{n}']
        phys = [b for b in rt['bords']
                if b == 'R bas' and abs(min(g['R']) - R_PLANCHER) < 1e-12]
        etapes_de_la_regle.append(dict(
            etage=i, nom=n, points=g['points'],
            points_calcules=g.get('points_calcules', g['points']),
            sigma_G=g['sigma_G'], sigma_z=g['sigma_z'], R=g['R'],
            retenu={k: rt[k] for k in ('sigma_G', 'sigma_z', 'R', 'MARD_long')},
            bords=rt['bords'], bords_physiques=phys,
            bords_de_grille=[b for b in rt['bords'] if b not in phys],
            controle_de_reprise=g.get('controle_de_reprise')))
    reste = etapes_de_la_regle[-1]['bords_de_grille']
    sz_final = reg[f'retenu_{nom_etage(etages_ecrits(reg)[-1])}']['sigma_z']
    courbe_f = reg[nom_etage(etages_ecrits(reg)[-1])]['courbe']
    retour = {}
    for Rv in sorted({p['R'] for p in courbe_f}):
        s = sorted((p for p in courbe_f
                    if p['sigma_G'] == ini['sigma_G'] and p['R'] == Rv),
                   key=lambda p: p['sigma_z'])
        d = {p['sigma_z']: p['MARD_long'] for p in s}
        if max(d) > sz_final:
            retour[f'{Rv:.6e}'] = round(d[max(d)] - d[sz_final], 6)
    etapes_de_la_regle = dict(
        etages=etapes_de_la_regle,
        bords_de_grille_restants=reste,
        epuisee=bool(not reste),
        retournement_de_sigma_z=dict(
            au_dela_de=sz_final, degradation_par_R=retour,
            lecture=('MARD_long remonte a chacun des trois niveaux de R au-dela de '
                     f'sigma_z = {sz_final} : l optimum est INTERIEUR sur cet axe, et le bord '
                     'n est plus touche.')),
        verdict=('regle de bord EPUISEE : le point retenu n est plus a aucun bord de grille ; '
                 'le seul bord restant est la borne physique de R.' if not reste else
                 f'regle NON epuisee : bords de grille restants {reste}'))

    out = dict(
        quand=maintenant(), etape='8',
        corrections=[dict(
            piece="ajout 2 du mandant, regle d'extension de l'axe R",
            lettre_du_verrou=("R bas -> r = [min(r) / 8] + r, soit "
                              f"{min(par_R) / 8:.6e}"),
            applique=f"R bas -> r = [{quant:.6e}] + r, le plancher de quantification",
            code_avant=AVANT, code_apres=APRES,
            fichier='code/e_grille8.py',
            fichier_du_verrou_touche=False,
            pourquoi_ce_fichier=('e_grille8.py ne figure pas dans code_sha256 du verrou ; '
                                 'bord_de_grille de commun8.py n est PAS modifiee, et '
                                 'bords_sur_axes la reproduit a l identique sur les axes du '
                                 'verrou — assertion en tete du balayage.'),
            raison_du_mandant=('la regle de bord a ete ecrite pour les axes continus balayes en '
                               'log, sigma_G et sigma_z. R porte deux estimateurs egalement '
                               'fondes, donc tout point retenu y est structurellement a un bord ; '
                               'ce bord ne signale pas une grille trop etroite.'),
            raison_physique=(f'min(R)/8 = {min(par_R) / 8:.6e} est sous la variance de '
                             f'quantification {quant:.6e} = (1 mg/dL)^2 / 12 avec '
                             '1 mmol/L = 18,0156 mg/dL. R y affirmerait que la mesure est plus '
                             'precise que le nombre que le capteur ecrit : une specification '
                             'impossible, pas un reglage genereux.'),
            condition_posee_avant_de_voir=dict(
                regle=('si l ecart de MARD_long entre les deux niveaux de R au couple retenu est '
                       '< 0.08 point, R est immateriel et ne s etend pas ; sinon il s etend une '
                       'fois, au plancher'),
                seuil_pourquoi=('0.165 point deplace f de 0.10, la demi-bande de la lecture C du '
                                'verrou ; 0.08 garde une marge pour le passage de TRAIN a DEV'),
                MARD_long_par_R={f'{k:.6e}': v for k, v in sorted(par_R.items())},
                ecart_points=ecart, seuil=.08, materiel=bool(ecart >= .08),
                branche=('4 : R materiel, extension UNE fois au plancher' if ecart >= .08
                         else '3 : R immateriel, pas d extension')),
            dernier_pas_tronque=dict(
                pas_de_la_regle=8., rapport_reel=round(min(par_R) / quant, 4),
                commentaire=('le plancher est a 4,40x sous la MAD, le pas de 8 de la regle saute '
                             'par-dessus : dernier pas tronque par une borne physique')),
            qui=('arbitre par le mandant le 2026-12-28, qui ecrit : « C est mon erreur de mandat, '
                 'pas la tienne. »')),
            dict(piece="ajout 2 du mandant, axe sigma_z",
                 lettre_du_verrou='sigma_z haut -> sz = sz + [max(sz) * 2], soit 0.16',
                 applique='identique, 0.16, puis 0.32 a l etage 3',
                 code_avant=None, code_apres=None, fichier=None,
                 fichier_du_verrou_touche=False,
                 raison_du_mandant=('la, le bord est un vrai bord de grille et la regle '
                                    's applique pleinement'),
                 suite=('le point retenu touchait encore sigma_z haut a l etage 2 : la regle a donc '
                        'ete appliquee une seconde fois, sans arbitrage, jusqu a 0.32. L axe s y '
                        'retourne et l optimum est interieur a 0.16. Voir epuisement_de_la_regle.')),
            dict(piece="ajout 2 du mandant, axe R a l etage 3",
                 lettre_du_verrou=f'R bas -> r = [min(r) / 8] + r, soit {quant / 8:.6e}',
                 applique='AUCUNE extension',
                 code_avant=None, code_apres=None, fichier='code/e_grille8.py',
                 fichier_du_verrou_touche=False,
                 raison_du_mandant=('« etends R UNE fois, au plancher 2.5676e-04, et pas plus '
                                    'bas. » R etant deja au plancher a l etage 3, ce bord est une '
                                    'borne PHYSIQUE et non un bord de grille : il ne demande pas '
                                    'un etage de plus.'),
                 consequence=('f_ukf_dev8.py refuse DEV si le point retenu touche un bord qui ne '
                              'soit pas cette borne : le seul bord restant est « R bas », donc il '
                              'passe. Aucun autre bord n a ete declare immateriel.'))],
        epuisement_de_la_regle=etapes_de_la_regle,
        grille_initiale_retenue=ini,
        hashes_du_verrou=hs, fichiers_du_verrou_intacts=bool(intacts))
    ecrire(O / 'CORRECTIONS_APRES_VERROU_8.json', out)
    print(f'ecart de MARD_long entre les deux niveaux de R : {ecart:.6f} point '
          f'-> {"MATERIEL" if ecart >= .08 else "IMMATERIEL"}')
    print(f'ecrit : {O / "CORRECTIONS_APRES_VERROU_8.json"}')
