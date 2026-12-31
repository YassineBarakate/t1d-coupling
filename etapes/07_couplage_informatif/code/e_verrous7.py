"""Verrous prealables de l'etape 7, ecrits AVANT tout entrainement. python e_verrous7.py

Ecrit, dans cet ordre : GRAINES_7.json, CONTRASTES_PREVUS_7.json, CAPACITE_7.json, puis
PROTOCOLE_7.json qui scelle les empreintes des trois precedents, celles du code derive, des normes de
Pin, du controle de reproduction et du controle des chiffres du mandat.

Aucun de ces fichiers ne peut etre reecrit : `verrou()` refuse d'ecraser.

Sortie : verrous\\GRAINES_7.json, verrous\\CONTRASTES_PREVUS_7.json, verrous\\CAPACITE_7.json,
         verrous\\PROTOCOLE_7.json  (+ les .sha256 correspondants)
"""
from commun7 import *
import modeles7 as M

if __name__ == '__main__':
    # ---------------------------------------------------------------------------- graines
    # GRAINES_6C.json est a la RACINE de 6C, pas sous ses verrous ; son empreinte est dans le
    # protocole de 6C, champ graines_sha256. C est par la qu on la verifie.
    p6c = verifier('PROTOCOLE_6C', O6C / 'verrous')
    f6c = O6C / 'GRAINES_6C.json'
    assert sha(f6c) == p6c['graines_sha256'], 'GRAINES_6C.json modifie depuis 6C'
    g6c = lire(f6c)
    assert tuple(p6c['graines']) == GRAINES, 'les graines de 6C ne sont pas celles de l etape 7'
    sha_gr = verrou('GRAINES_7', dict(
        date=maintenant(), etape=7,
        graines=list(GRAINES),
        origine='les douze graines de 6C, reprises telles quelles : aucun tirage neuf',
        pourquoi='les bras D et Pcal ne sont PAS reentraines, ils sont repris de 6C ; Pin doit donc '
                 'partager leurs graines une a une pour que le test t apparie par graine ait un sens',
        entrainements_neufs=dict(D=0, Pcal=0, Pin=12)))

    # ---------------------------------------------------------------------- contrastes prevus
    sha_co = verrou('CONTRASTES_PREVUS_7', dict(
        date=maintenant(), etape=7,
        ecrit_avant='tout entrainement du bras Pin',
        question='un couplage ou la physique n est qu une entree parmi d autres suffit-il a '
                 'supprimer la perte longue en gardant le gain court ?',
        contrastes=[
            dict(no=1, contraste='Pin contre D', fenetre='60-90-120', role='principal',
                 nature='NON-INFERIORITE',
                 question='la perte longue disparait-elle ?',
                 marge_pct=MARGE_NI,
                 regle=f'non-inferiorite ETABLIE si l IC 95 % du gain de Pin contre D, par le test t '
                       f'apparie par graine, exclut toute perte superieure a {MARGE_NI} %, '
                       f'c est-a-dire si sa borne basse est strictement superieure a -{MARGE_NI} ; '
                       f'NON ETABLIE sinon',
                 origine_de_la_marge='moitie EXACTE de la perte de Pcal contre D sur DEV a 12 '
                                     'graines, 2.27501 % (CONTRASTES_6C.csv, gain_relatif_pct). Le '
                                     'mandat ecrivait 1.15, moitie du chiffre arrondi a 2.30 ; le '
                                     'mandant a tranche le 2026-12-26 pour la moitie exacte, la '
                                     'plus severe des deux, pour ne pas choisir la marge apres coup'),
            dict(no=2, contraste='Pin contre D', fenetre='5', role='principal',
                 nature='SUPERIORITE',
                 question='le gain court est-il conserve ?',
                 seuil_pct=SEUIL_COURT,
                 regle=f'succes si le gain est positif, separable de zero par le test t apparie, et '
                       f'vaut au moins {SEUIL_COURT} %',
                 origine_du_seuil='moitie du gain de Pcal contre D a 5 min sur DEV. Le mandat ecrit '
                                  '11.17 % ; la valeur par bootstrap est 11.18548 (moitie 5.593) et '
                                  'celle du test t apparie 10.69603 (moitie 5.348). Le mandant a '
                                  'tranche le 2026-12-26 pour garder 5.6, le seuil le plus exigeant'),
            dict(no=3, contraste='Pin contre Pcal', fenetre='60-90-120', role='secondaire',
                 nature='comparaison',
                 question='le couplage informatif bat-il le contraint ?'),
            dict(no=4, contraste='profil', fenetre='les 7 horizons', role='secondaire',
                 nature='description',
                 question='ou se situe la bascule, si elle existe encore')],
        lectures_declarees={
            'A': 'Pin non-inferieur a long terme ET superieur a court terme -> le couplage etait la '
                 'cause ; l hybride devient meilleur que le reseau seul sur l ensemble des horizons. '
                 'C est le resultat vise.',
            'B': 'Non-inferieur a long terme, gain court perdu -> le couplage supprime la perte mais '
                 'aussi le gain : le reseau a simplement appris a ignorer la physique partout.',
            'C': 'Inferieur a long terme, comme A [le couplage contraint] -> le couplage n etait pas '
                 'la cause. Plus aucune piste ne reste dans cette famille.',
            'D': 'Superieur a long terme -> non prevu, et le meilleur cas. A rapporter avec prudence '
                 'et a confirmer.'},
        analyse=dict(
            ordre='les deux criteres dans cet ordre, sans en choisir un apres lecture',
            un='plancher de placebo apparie 6 contre 6, %d coupes, declare AVANT toute lecture des '
               'contrastes entre bras' % COUPES_PLACEBO,
            deux='test t apparie par graine sur les 12 gains, IC 95 %, correction de Holm sur les '
                 'sept horizons, comptes de signes. C est ce test qui porte le verdict de '
                 'non-inferiorite, puisqu un plancher ne sait pas etablir une absence de difference.',
            divergence='si les deux divergent, l expliquer par ce qui les separe — un maximum d ordre '
                       'contre une erreur type — et non en preferant le plus favorable'),
        cles_de_lecture=[
            'Le prior entre dans le contexte scalaire, donc il atteint la TETE et non l encodeur. Le '
            'contraste 2 tranche ce point : on sait que ce prior porte +11 % a 5 min sous le couplage '
            'contraint, donc si Pin perd le gain court, c est la tete qui ne sait pas l exploiter, et '
            'non le prior qui serait inutile.',
            'Pin utilise la tete de D a l identique, la ou Pcal a une tete differente (h = 128, 24 '
            'sorties, produit applique au prior). Le contraste Pin contre D isole donc le couplage, '
            'ce que le contraste Pcal contre D de 6C ne faisait pas.'],
        ambiguite_declaree='Pin differe de Pcal par DEUX choses, la facon dont le prior entre et '
                           'l absence du terme physique dans la perte ; le resultat ne pourra pas '
                           'etre attribue a l une plutot qu a l autre. Une etape ulterieure a '
                           'lambda = 0.003 les separerait. (mandat 7, §8)'))

    # ---------------------------------------------------------------------------- capacite
    nc = M.dim_contexte()
    cpt = dict(D=M.nb_parametres('D', NT, W, nc=nc),
               Pcal=M.nb_parametres('Pcal', NT, W, nc=nc),
               Pin=M.nb_parametres('Pin', NT, W, nc=nc + N_PIN))
    plafond = 1.05 * cpt['D']
    sha_ca = verrou('CAPACITE_7', dict(
        date=maintenant(), etape=7,
        mesure_avant='tout entrainement',
        contexte=dict(D=nc, Pcal=nc, Pin=nc + N_PIN),
        parametres=cpt,
        ecart_a_D_pct={k: round(100 * (v / cpt['D'] - 1), 3) for k, v in cpt.items()},
        plafond_5_pct=plafond, Pin_tient=bool(cpt['Pin'] <= plafond),
        detail='l encodeur est identique au bit pour les trois bras (94 336 parametres) ; l ecart de '
               'Pin vient entierement des 25 colonnes supplementaires de la premiere couche de la '
               'tete, soit 25 x 168 = 4 200 parametres',
        largeur_ajustee=False))
    assert cpt['Pin'] <= plafond, 'capacite hors plafond : ajuster la largeur avant de verrouiller'

    # ---------------------------------------------------------------------------- protocole
    code = {f.name: sha(f) for f in sorted((O / 'code').glob('*.py'))}
    sha_pr = verrou('PROTOCOLE_7', dict(
        date=maintenant(), etape=7,
        objet='couplage informatif (Pin) contre couplage contraint (Pcal) et reseau seul (D)',
        ecrit_avant='le premier entrainement du bras Pin',
        accord_du_mandant=dict(
            date='2026-12-26',
            marge_de_non_inferiorite=f'{MARGE_NI} % (et non 1.15) : moitie exacte de la perte '
                                     f'mesuree, le mandant ayant refuse de garder la marge la plus '
                                     f'indulgente apres avoir vu l ecart',
            seuil_du_gain_court=f'{SEUIL_COURT} %, conserve',
            etats_a_l_origine='gp0 - g0 seulement ; les six etats de cascade entrent deja pour les '
                              'trois bras depuis 3B'),
        heritage=dict(regime='etape 5 : contexte 288 pas, largeur 64, patch 12, 24 jetons',
                      decoupage='DECOUPAGE_3B_LOCK : TRAIN 696, DEV 77, VALIDATION 137',
                      epoque='choisie sur DEV, MARD 60/90/120 a poids egal par sujet',
                      normes=f'NORMES.json reprise de 6C, elle-meme reprise de l etape 5, '
                             f'empreinte {sha(S / "NORMES.json")}',
                      reseaux_repris='les 12 de D et les 12 de Pcal, geles en 6C, non reentraines'),
        bras={b: dict(lam=M.LAM[b], prior=str(theta(b, 'TRAIN')),
                      role={'D': 'sans physique',
                            'Pcal': 'couplage contraint, prior de 3C',
                            'Pin': 'couplage informatif, prior de 3C, tete de D, lambda = 0'}[b])
              for b in BRAS},
        graines_sha256=sha_gr, contrastes_sha256=sha_co, capacite_sha256=sha_ca,
        coupes_placebo=COUPES_PLACEBO,
        derivation_du_code=lire(S / 'DERIVATION_MODELES_7.json')['sha256_destination'],
        normes_pin_sha256=sha(S / 'NORMES_PIN.json'),
        reprise_6C=lire(S / 'REPRISE_6C_SOUS_7.json')['verdict'],
        controle_du_mandat=lire(S / 'CONTROLE_MANDAT_7.json')['verdict'],
        ecarts_au_mandat=[
            dict(piece='§Objet, « 2,9 % sur VALIDATION »',
                 constat='CONTRASTES_6C.csv donne -2.69843 % par bootstrap et -2.70561 % par le test '
                         't apparie pour Pcal contre D sur 60-90-120 ; aucune lecture ne vaut 2,9',
                 decision='le rapport ecrit 2,70 %',
                 consigne_dans='sorties\\CONTROLE_MANDAT_7.json'),
            dict(piece='§3.2, « A donnait +11,17 % »',
                 constat='le gain vaut 11.18548 % par bootstrap et 10.69603 % par le test t apparie',
                 decision='le seuil de 5,6 % est conserve tel quel, sur accord du mandant',
                 consigne_dans='verrous\\CONTRASTES_PREVUS_7.json, contraste 2'),
            dict(piece='§3.1, marge « moitie de la perte (-2,275 %) » annoncee a 1,15 %',
                 constat='la moitie de 2.27501 vaut 1.1375 ; 1,15 est la moitie du chiffre arrondi',
                 decision=f'marge fixee a {MARGE_NI} %, sur arbitrage du mandant',
                 consigne_dans='verrous\\CONTRASTES_PREVUS_7.json, contraste 1')],
        code_sha256=code,
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'],
        validation='fermee ; garde_validation_7 refuse toute lecture tant que VERROU_7.json '
                   'n existe pas'))

    print('GRAINES_7           ', sha_gr[:16])
    print('CONTRASTES_PREVUS_7 ', sha_co[:16])
    print('CAPACITE_7          ', sha_ca[:16])
    print('PROTOCOLE_7         ', sha_pr[:16])
    print()
    for k, v in cpt.items():
        print(f'  {k:5s} contexte {(nc + N_PIN) if k == "Pin" else nc:>3d} : {v:>7d} parametres, '
              f'ecart a D {100 * (v / cpt["D"] - 1):+7.3f} %')
    print(f'  plafond a 5 % : {plafond:.0f} -> Pin tient : {cpt["Pin"] <= plafond}')
