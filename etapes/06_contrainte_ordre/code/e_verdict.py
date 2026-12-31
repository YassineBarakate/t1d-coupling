"""Verrou GO / NO-GO de la phase 1. python e_verdict.py

Assemble PLAUSIBILITE_ORDRE_6.csv : les huit grandeurs du mandat, pour le prior SANS contrainte
(theta de 3C) et AVEC, mesurees par le meme chemin (b_mesures.py), plus la valeur annoncee dans le
mandat et l'ecart.

Applique ensuite les deux seuils preenregistres, sur TRAIN :
  GO  si part de sensibilite dans [0,5 ; 6] > 50 %  ET  part a une borne < 10 % pour kappa_I, kappa_M et SG
  NO-GO sinon.

Ecrit PLAUSIBILITE_ORDRE_6.csv et JUGEMENT_6.json.
"""
from commun6 import *
import sys

REF = 'TRAIN'

# Les huit lignes du tableau d'objet du mandat. 'source' dit ou la grandeur est lue.
LIGNES = [
    ('Reponse a 50 g de glucides, a 120 min (mmol/L, signee)', 'glucides_50g_a_120min', 'mediane',
     0.63, '+3,41 (parametres UOM)'),
    ('Reponse a 1 U d insuline, a 120 min (mmol/L, signee)', 'insuline_1U_a_120min', 'mediane',
     -0.17, '-2 a -3 (clinique)'),
    ('Part des sujets de sensibilite dans [0,5 ; 6] mmol/L/U', 'part_sensibilite_dans_0p5_6', 'part',
     0.2284, '-'),
    ('kappa_I a une borne', 'kappa_I', 'borne', 0.1739, '-'),
    ('kappa_M a une borne', 'kappa_M', 'borne', 0.2126, '-'),
    ('SG a une borne', 'SG', 'borne', 0.1940, '-'),
    ('Part des evenements (mediane)', 'part_evenements', 'mediane', 1.054, '-'),
    ('Repas 60 g + bolus 6 U contre derive vers Gref (mediane)', 'part_evenements', 'mediane',
     0.15, 'ligne du mandat : 15 % est la valeur du prior de POPULATION 3B, non du prior calibre'),
]


# Le critere `ordre_respecte` de b_mesures.py exige un defaut EXACTEMENT nul. Avec un terme a
# charniere l'optimiseur s'arrete sur la contrainte active, donc l'ecart vaut la marge a l'erreur
# d'integration pres et le defaut residuel est petit mais non nul : le critere strict compte alors
# comme « non respecte » un ordre respecte a 3e-4 mmol/L pres sur une marge de 0,30. La part est donc
# aussi rapportee a plusieurs tolerances, lues dans le CSV par sujet. Celui-ci arrondit
# `defaut_ordre`, ce qui deplace quelques sujets a la tolerance 0 (5 sur 696) mais aucun aux
# tolerances utiles, 1e-4 et au-dela.
TOLERANCES = (0.0, 1e-6, 1e-4, 1e-3, 1e-2)


def part_ordre_tolerances(etiquette, part=REF):
    f = D / f'MESURES_{etiquette}.csv'
    if not f.exists():
        return None
    t = pd.read_csv(f)
    t = t[t.partition == part]
    return {f'{x:g}': round(float((t.defaut_ordre <= x).mean()), 4) for x in TOLERANCES}


def valeur(j, cle, genre, part=REF):
    b = j['par_partition'][part]
    if genre == 'mediane':
        return float(b['distributions'][cle]['mediane'])
    if genre == 'part':
        return float(b[cle])
    if genre == 'borne':
        return float(b['part_a_la_borne'][cle])
    raise ValueError(genre)


if __name__ == '__main__':
    p = verifier('PROTOCOLE_6_PHASE1')
    rp = p['poids']['principal']
    tag = f'r{rp:g}'
    A = lire(S / 'MESURES_sans_contrainte.json')
    B = lire(S / f'MESURES_avec_contrainte_{tag}.json')
    autres = {}
    for r in p['poids']['rapports'][1:]:
        f = S / f'MESURES_avec_contrainte_r{r:g}.json'
        if f.exists():
            autres[f'r{r:g}'] = lire(f)

    L = []
    for nom, cle, genre, att, ref in LIGNES:
        a, b = valeur(A, cle, genre), valeur(B, cle, genre)
        ligne = dict(grandeur=nom, sans_contrainte=round(a, 4), avec_contrainte=round(b, 4),
                     variation=round(b - a, 4),
                     valeur_annoncee_mandat=att, ecart_mandat_sans_contrainte=round(a - att, 4),
                     reference_attendue=ref)
        for k, j in autres.items():
            ligne[f'avec_contrainte_{k}'] = round(valeur(j, cle, genre), 4)
        L.append(ligne)
    T = pd.DataFrame(L)
    T.to_csv(O / 'PLAUSIBILITE_ORDRE_6.csv', index=False, encoding='utf-8-sig')
    print(T.to_string(index=False))
    print()

    sens = valeur(B, 'part_sensibilite_dans_0p5_6', 'part')
    bornes = {n: valeur(B, n, 'borne') for n in ('kappa_I', 'kappa_M', 'SG')}
    s_sens = float(p['verrou_go_nogo']['seuil_sensibilite'])
    s_born = float(p['verrou_go_nogo']['seuil_borne'])
    c1 = sens > s_sens
    c2 = all(v < s_born for v in bornes.values())
    go = bool(c1 and c2)

    j = dict(
        date=maintenant(), etape='6', phase='1', partition_de_reference=REF,
        rapport_de_poids_principal=rp, marge=float(p['contrainte']['marge_mmol_par_L']),
        condition_1=dict(libelle='part de sensibilite dans [0,5 ; 6] mmol/L/U > 50 %',
                         seuil=s_sens, sans_contrainte=round(valeur(A, 'part_sensibilite_dans_0p5_6',
                                                                    'part'), 4),
                         avec_contrainte=round(sens, 4), remplie=bool(c1),
                         manque=round(max(0., s_sens - sens), 4)),
        condition_2=dict(libelle='part a une borne < 10 % pour kappa_I, kappa_M et SG',
                         seuil=s_born,
                         sans_contrainte={n: round(valeur(A, n, 'borne'), 4) for n in bornes},
                         avec_contrainte={n: round(v, 4) for n, v in bornes.items()},
                         remplie=bool(c2),
                         depassement={n: round(max(0., v - s_born), 4) for n, v in bornes.items()}),
        part_ordre_respecte=dict(
            sans_contrainte=round(float(A['par_partition'][REF]['part_ordre_respecte']), 4),
            avec_contrainte=round(float(B['par_partition'][REF]['part_ordre_respecte']), 4)),
        defaut_ordre_median=dict(
            sans_contrainte=round(float(A['par_partition'][REF]['distributions']['defaut_ordre']
                                        ['mediane']), 4),
            avec_contrainte=round(float(B['par_partition'][REF]['distributions']['defaut_ordre']
                                        ['mediane']), 4)),
        part_ordre_par_tolerance=dict(
            sans_contrainte=part_ordre_tolerances('sans_contrainte'),
            avec_contrainte=part_ordre_tolerances(f'avec_contrainte_{tag}')),
        defaut_ordre_maximal=dict(
            avec_contrainte=round(float(B['par_partition'][REF]['distributions']['defaut_ordre']
                                        ['max']), 6)),
        # Poids de sensibilite declares au verrou, rapportes quel que soit le verdict. Le verdict ne
        # porte QUE sur le poids principal, declare avant tout calcul ; ces colonnes ne le revisent pas.
        sensibilite_par_poids={k: round(valeur(v, 'part_sensibilite_dans_0p5_6', 'part'), 4)
                               for k, v in autres.items()},
        bornes_par_poids={k: {n: round(valeur(v, n, 'borne'), 4)
                              for n in ('kappa_I', 'kappa_M', 'SG')} for k, v in autres.items()},
        poids_manquants=[f'r{r:g}' for r in p['poids']['rapports'][1:]
                         if f'r{r:g}' not in autres],
        verdict='GO' if go else 'NO-GO',
        consequence=('phase 2 autorisee' if go else
                     'phase 2 NON lancee : DECISION_6.md, livraison de la phase 1, arret'),
        seuils_preenregistres=p['verrou_go_nogo'])
    ecrire(O / 'JUGEMENT_6.json', j)
    print(json.dumps(j, ensure_ascii=False, indent=1))
