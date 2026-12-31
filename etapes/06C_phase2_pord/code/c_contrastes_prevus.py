"""Declare les contrastes et les lectures, AVANT tout entrainement. python c_contrastes_prevus.py

Ecrit CONTRASTES_PREVUS_6C.json. Refuse d'ecraser.
"""
from commun6c import *
from math import comb

if __name__ == '__main__':
    f = O / 'CONTRASTES_PREVUS_6C.json'
    assert not f.exists(), 'CONTRASTES_PREVUS_6C.json existe deja'
    gr = lire(O / 'GRAINES_6C.json')
    assert sha(O / 'GRAINES_6C.json') == (V / 'GRAINES_6C.sha256').read_text().strip()
    n = len(gr['toutes'])
    coupes = comb(n, n // 2) // 2        # coupes 6 contre 6 non ordonnees

    j = dict(
        date=maintenant(), etape='6C',
        ecrit_avant='tout entrainement de l etape 6C',
        graines=gr['toutes'], graines_sha256=sha(O / 'GRAINES_6C.json'),
        regime=dict(nt=NT, w=W, lot=LOT, patch=12, jetons=24,
                    source='regime retenu de l etape 5, inchange'),
        fenetre_longue=dict(horizons=[60, 90, 120], indices='LONG = slice(4, 7)',
                            agregation='moyenne des MARD par sujet aux trois horizons'),

        contrastes=[
            dict(rang='principal', bras='Pord', reference='Pcal', fenetre='60-90-120',
                 question='la contrainte d ordre ameliore-t-elle l utilite du prior ?'),
            dict(rang='secondaire', bras='Pord', reference='D', fenetre='60-90-120',
                 question='la physique cesse-t-elle de nuire ?'),
            dict(rang='profil', bras=['Pord', 'Pord'], reference=['Pcal', 'D'],
                 fenetre=list(H),
                 question='ou se situe la bascule, que l etape 5 placait entre 15 et 30 minutes ?')],

        lectures=[
            dict(condition='Pord > Pcal ET (Pord >= D)',
                 conclusion='la contrainte resout la perte longue ; resultat principal de l article'),
            dict(condition='Pord > Pcal ET Pord < D',
                 conclusion='la contrainte ameliore le prior sans suffire ; resultat partiel, '
                            'publiable, diagnostic par les analyses 5a et 5b'),
            dict(condition='Pord ~ Pcal',
                 conclusion='un prior physiologiquement juste n aide pas plus qu un prior inerte ; '
                            'dissocie la justesse physiologique de l utilite predictive et renvoie '
                            'la cause au couplage'),
            dict(condition='Pord < Pcal',
                 conclusion='la contrainte degrade ; a rapporter tel quel')],

        criteres=[
            dict(rang=1, nom='plancher de placebo apparie, 6 contre 6',
                 statut='critere preenregistre de l etape 5 ; VERDICT OFFICIEL',
                 regle='l effet est declare mesurable si sa valeur absolue depasse la MOITIE du '
                       'plancher ; sinon NON MESURABLE et rien n est conclu',
                 coupes_a_parcourir=coupes,
                 coupes_motif=f'C({n},{n // 2})/2 = {coupes} coupes non ordonnees, toutes parcourues'),
            dict(rang=2, nom='test t apparie par graine',
                 statut='rapporte a cote, jamais substitue au precedent',
                 gain='(MARD_reference - MARD_bras) / MARD_reference, par graine',
                 n=n, correction='Holm sur les sept horizons', ic='95 %',
                 rapporte=['moyenne', 'ecart-type', 'IC 95 %', 'p brut', 'p corrige Holm',
                           'comptes de signes'])],
        divergence=('si les deux criteres divergent, l expliquer par ce qui les separe — un maximum '
                    'd ordre sur 462 coupes contre une erreur type sur 12 graines — et non en '
                    'preferant le plus favorable'),

        hypothese_declaree=dict(
            enonce='si la perte aux horizons longs persiste avec Pord, la reponse insulinique '
                   'sous-cliniquee en est la premiere cause',
            appui=dict(reponse_1U_120min_Pord=-0.818111, attente_clinique='-2 a -3 mmol/L',
                       sensibilite_mediane_Pord=0.866465, plancher_de_plausibilite=0.5,
                       correlation_kappa_I_etape5=dict(DEV=-0.830, VALIDATION=-0.837,
                                                       source='COMPLEMENTS_5.md, complement 3')),
            analyses=[
                dict(nom='5a', objet='correlation PAR SUJET entre la sensibilite a l insuline '
                                     'estimee en 6B et le gain de Pord contre D',
                     horizons=[60, 90, 120],
                     attendu_si_l_hypothese_tient='les sujets de sensibilite plus forte s en tirent '
                                                  'mieux, donc correlation positive'),
                dict(nom='5b', objet='reprise du complement 3 de l etape 5 avec Pord : correlation '
                                     'entre les parts de sensibilite de 4A et le gain',
                     parametres=['tauC', 'kappa_I', 'SG', 'kappa_M'], horizons=list(H),
                     attendu_si_liberer_kappa_I_a_change_quelque_chose='la correlation de -0,83 '
                                                                       'doit faiblir')],
            rapportees='quel que soit le verdict principal, y compris s il est favorable'),

        validation=dict(
            regle='ouverture unique, apres gel des empreintes SHA-256 de TOUS les reseaux et de TOUS '
                  'les fichiers de resultats sur DEV, consigne dans VERROU_6C.json',
            garde='commun6c.garde_validation_6c refuse toute lecture des tableaux de VALIDATION tant '
                  'que VERROU_6C.json n existe pas',
            rappel='VALIDATION a deja ete ouverte en 3B, en 3C et a l etape 5, et mesuree sans '
                   'verdict en 6B ; ce n est pas un test independant. Une confirmation propre '
                   'exigera test.parquet, qui reste scelle.'),
        reentrainement_avant_validation=(
            'aucun, comme a l etape 5 : les poids ne dependent que de TRAIN et l epoque est choisie '
            'sur DEV ; voir OUVERTURE_VALIDATION_5.json, champ "reentrainement"'))
    ecrire(f, j)
    (V / 'CONTRASTES_PREVUS_6C.sha256').write_text(sha(f))
    print(json.dumps(j, ensure_ascii=False, indent=1))
