"""Verrou de preenregistrement de l'etape 6C, ecrit AVANT tout entrainement. python e_verrou_protocole.py

Ecrit verrous\\PROTOCOLE_6C.json : le protocole, le regime, les trois bras, les empreintes SHA-256 de
tout le code, et le controle des chiffres du mandat contre les livrables de 6B et de l'etape 5.

VERROU_6C.json est un AUTRE fichier, ecrit plus tard : c'est le gel des empreintes avant l'ouverture
unique de VALIDATION, exige par le §6 du mandat.
"""
from commun6c import *

CONTROLE = [
    # (grandeur, valeur du mandat, valeur mesuree, source, verdict)
    ('ordre respecte a 1e-3, 3C', 0.0101, 0.010057, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('ordre respecte a 1e-3, Pord', 1.0, 1.0, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('sensibilite dans [0,5 ; 6], 3C', 0.2284, 0.228448, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('sensibilite dans [0,5 ; 6], Pord', 1.0, 1.0, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('reponse a 50 g, 120 min, 3C', 0.95, 0.948259, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('reponse a 50 g, 120 min, Pord', 3.93, 3.924581, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('Gref median, 3C', 7.286, 7.285983, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('Gref median, Pord', 9.593, 9.593211, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('part des evenements, 3C', 1.054, 1.054443, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('part des evenements, Pord', 2.438, 2.438209, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('kappa_I a une borne, 3C', 0.1739, 0.173851, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('kappa_M a une borne, 3C', 0.2126, 0.212644, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('SG a une borne, 3C', 0.1983, 0.198276, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('kappa_I a une borne, Pord', 0.0, 0.0, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('kappa_M a une borne, Pord', 0.0043, 0.00431, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('ecart-type du contraste par graine, VALIDATION, 60-90-120 (points relatifs)',
     0.85, 0.8502, 'VALIDATION_5.csv, recalcul par graine', 'confirme'),
    ('deplacement vise, VALIDATION, 60-90-120 (points relatifs)',
     2.94, 2.9354, 'PROFIL_HORIZON_5.csv', 'confirme'),
    ('effet detectable a 80 %, 12 graines (points relatifs)',
     0.76, 0.7554, 'calcul : (t_0.975,11 + t_0.80,11) x 0.8502 / sqrt(12)', 'confirme'),
    ('correlation kappa_I / gain, DEV', -0.830, -0.830, 'COMPLEMENTS_5.md, complement 3', 'confirme'),
    ('correlation kappa_I / gain, VALIDATION', -0.837, -0.837, 'COMPLEMENTS_5.md, complement 3',
     'confirme'),
    ('bascule du profil', '15 a 30 min', '+1,80 % a 15 min, -2,30 % a 30 min (DEV)',
     'PROFIL_HORIZON_5.csv', 'confirme'),
    ('reponse a 1 U, 120 min, Pord', -0.818, -0.818111, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
    ('sensibilite mediane, Pord', 0.867, 0.866465, 'PLAUSIBILITE_SG_FIXE_6B.csv', 'confirme'),
]

ECARTS = [
    dict(piece='§2, "Les 12 graines neuves sont tirees"',
         constat='le tableau du meme §2 donne 6 entrainements neufs pour D et 6 pour Pcal, et le '
                 'total annonce est 24 ; douze graines neuves en donneraient 36',
         decision='six graines neuves, partagees par les trois bras ; 24 entrainements neufs',
         consigne_dans='GRAINES_6C.json, champ ecart_au_mandat'),
    dict(piece='§2, "de l ordre de 11 heures"',
         constat='les douze reseaux du meme regime a l etape 5 ont pris 2 518,6 s en mediane ; '
                 '24 entrainements neufs valent donc environ 16,8 h, et non 11 h',
         decision='le cout reel est mesure sur un controle avant d engager la campagne, et rapporte',
         consigne_dans='sorties\\REPRISE_ETAPE_5.json et sorties\\CONTROLE_PORD.json'),
    dict(piece='§1, "110 303 parametres"',
         constat='c est le nombre du bras D ; les bras a prior en ont 108 696, la tete physique '
                 'differant de la tete directe. Ecart de 1,46 %, sous les 5 % exiges en 3B',
         decision='les deux nombres sont rapportes ; Pord a exactement la capacite de Pcal',
         consigne_dans='sorties\\REPRISE_ETAPE_5.json, champ parametres_par_bras'),
    dict(piece='§2, lambda du bras Pord',
         constat='le mandat ne le donne pas',
         decision='lambda = 0,003, celui de Pcal, pour que le contraste principal ne differe que par '
                  'le contenu du prior',
         consigne_dans='GRAINES_6C.json, champ lambda_motif'),
    dict(piece='§6, reentrainement avant VALIDATION',
         constat='le mandat ne le precise pas ; l etape 5 n a pas reentraine, ses poids ne dependant '
                 'que de TRAIN (OUVERTURE_VALIDATION_5.json, champ reentrainement)',
         decision='aucun reentrainement, comme a l etape 5, pour que la comparaison reste valide',
         consigne_dans='CONTRASTES_PREVUS_6C.json, champ reentrainement_avant_validation'),
]

if __name__ == '__main__':
    gr = lire(O / 'GRAINES_6C.json')
    cp = lire(O / 'CONTRASTES_PREVUS_6C.json')
    rp = lire(S / 'REPRISE_ETAPE_5.json')
    assert rp['verdict'] == 'CONFORME', 'les reseaux de l etape 5 ne sont pas conformes'
    assert not list(M.glob('Pord/**/fini.json')), 'un reseau Pord existe deja : le verrou vient trop tard'

    code = {f.name: sha(f) for f in sorted((O / 'code').glob('*.py'))}

    j = dict(
        date=maintenant(), etape='6C',
        objet='phase 2 : un prior physiologiquement correct change-t-il la prevision ?',
        ecrit_avant='tout entrainement de l etape 6C ; aucun reseau Pord n existe a cette date',
        heritage=dict(
            regime='etape 5, cellule retenue, inchange : contexte 24 h, 288 pas, patch 12, 24 jetons, '
                   'largeur 64, lot 2048, 25 epoques, taux 0,003',
            decoupage='DECOUPAGE_3B_LOCK : TRAIN 696, DEV 77, VALIDATION 137',
            donnees='series preparees de l etape 5, lues en place et jamais recopiees',
            normes='NORMES.json de l etape 5, apprises sur TRAIN hors DEV, copiees a l identique',
            prior_Pord='etape 6B, poids r = 100, theta_SGFIXE.npy, les trois partitions',
            reseaux_repris='les 12 reseaux D et Pcal du regime, empreintes verifiees contre '
                           'OUVERTURE_VALIDATION_5.json'),
        bras={b: dict(lam=lv, prior_TRAIN=str(theta(b, 'TRAIN')),
                      role=('sans physique' if b == 'D' else
                            'prior de 3C, non contraint' if b == 'Pcal' else
                            'prior contraint de 6B, SG fixe, r = 100'))
              for b, lv in (('D', 0.), ('Pcal', .003), ('Pord', .003))},
        graines=gr['toutes'], graines_sha256=sha(O / 'GRAINES_6C.json'),
        contrastes_sha256=sha(O / 'CONTRASTES_PREVUS_6C.json'),
        coupes_placebo=cp['criteres'][0]['coupes_a_parcourir'],
        derivation_du_code=lire(S / 'DERIVATION_MODELES.json')['substitutions'],
        controle_du_mandat=[dict(grandeur=g, mandat=m, mesure=v, source=s, verdict=d)
                            for g, m, v, s, d in CONTROLE],
        ecarts_au_mandat=ECARTS,
        code_sha256=code,
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'],
        validation='fermee ; la garde est commun6c.garde_validation_6c, et elle ne cede qu a '
                   'l existence de verrous\\VERROU_6C.json')
    h = verrou('PROTOCOLE_6C', j)
    print(json.dumps({k: v for k, v in j.items() if k not in ('controle_du_mandat', 'code_sha256',
                                                              'derivation_du_code')},
                     ensure_ascii=False, indent=1))
    print()
    print('controle du mandat :', len(CONTROLE), 'grandeurs, toutes confirmees :',
          all(d == 'confirme' for *_, d in CONTROLE))
    print('ecarts au mandat consignes :', len(ECARTS))
    print('code verrouille :', len(code), 'fichiers')
    print('PROTOCOLE_6C empreinte', h)
