import os
import pandas as pd, json
from pathlib import Path
O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6D'))
A = []
QJ = pd.read_csv(O/"QUALITE_JOURNAUX_6D.csv", encoding="utf-8-sig")
j = json.loads((O/"sorties"/"QUALITE_JOURNAUX_6D.json").read_text(encoding="utf-8"))
for part, att in (("DEV",48.241),("TRAIN",48.201),("VALIDATION",46.535)):
    A.append((f"part globale sans repas, {part}, tous", att, j["par_partition"][f"{part}|tous"]["part_globale_pct"], 3))
A.append(("min par sujet, DEV, tous", 9.24, j["par_partition"]["DEV|tous"]["par_sujet"]["min"], 2))
A.append(("mediane par sujet, DEV, tous", 46.67, j["par_partition"]["DEV|tous"]["par_sujet"]["mediane"], 2))
ST = pd.read_csv(O/"STRATES_REPAS_6D.csv", encoding="utf-8-sig")
def st(part,typ,strate,h,col): 
    q = ST[(ST.partition==part)&(ST.stratification==typ)&(ST.strate==strate)&(ST.horizon.astype(int)==h)]
    return float(q.iloc[0][col])
A.append(("Pord sans repas 30 DEV", -27.894, st("DEV","futur","sans repas",30,"gain_Pord_pct"), 3))
A.append(("Pord avec repas 30 DEV", -14.089, st("DEV","futur","avec repas",30,"gain_Pord_pct"), 3))
A.append(("Pord sans repas 30 VAL", -27.987, st("VALIDATION","futur","sans repas",30,"gain_Pord_pct"), 3))
A.append(("MARD D sans repas 30 DEV", 9.0101, st("DEV","futur","sans repas",30,"MARD_D"), 4))
A.append(("MARD D avec repas 30 DEV", 12.7191, st("DEV","futur","avec repas",30,"MARD_D"), 4))
A.append(("etendue graines 5 min sans repas DEV", 23.711, st("DEV","futur","sans repas",5,"gain_Pord_etendue_graines"), 3))
SA = pd.read_csv(O/"SATURATION_6D.csv", encoding="utf-8-sig")
def sa(part,bras,h,col):
    q = SA[(SA.partition==part)&(SA.bras==bras)&(SA.horizon.astype(int)==h)]
    return float(q.iloc[0][col])
for h,att in ((30,0.0633),(60,0.4934),(120,0.9574)):
    A.append((f"hors atteinte Pord {h} DEV", att, sa("DEV","Pord",h,"hors_atteinte_pct"), 4))
A.append(("tanh median Pord 60 DEV", 0.12254, sa("DEV","Pord",60,"tanh_median"), 5))
A.append(("part tanh>0.9 Pord 60 DEV", 0.0, sa("DEV","Pord",60,"part_tanh_sup_0_9_pct"), 4))
OR = pd.read_csv(O/"ORIGINES_6D.csv", encoding="utf-8-sig")
def og(part,grp,h,col="gain_pct"):
    q = OR[(OR.partition==part)&(OR.groupe==grp)&(OR.bras=="Pord")&(OR.horizon.astype(str)==str(h))]
    return float(q.iloc[0][col])
A.append(("Loop long DEV", -15.738, og("DEV","etude Loop","long"), 3))
A.append(("ReplaceBG long DEV", -14.351, og("DEV","etude ReplaceBG","long"), 3))
A.append(("Loop long VAL", -14.867, og("VALIDATION","etude Loop","long"), 3))
A.append(("ReplaceBG long VAL", -16.049, og("VALIDATION","etude ReplaceBG","long"), 3))
AM = pd.read_csv(O/"AMPLITUDE_PRIOR_6D.csv", encoding="utf-8-sig")
def am(part,bras,h,col):
    q = AM[(AM.partition==part)&(AM.bras==bras)&(AM.horizon.astype(int)==h)]
    return float(q.iloc[0][col])
A.append(("rapport Pord 30 DEV", 1.4491, am("DEV","Pord",30,"rapport_median"), 4))
A.append(("rapport Pcal 30 DEV", 0.5204, am("DEV","Pcal",30,"rapport_median"), 4))
A.append(("mauvais sens Pord 30 DEV", 40.008, am("DEV","Pord",30,"mauvais_sens_pct"), 3))
A.append(("MARD prior nu Pord 30 DEV", 18.1646, am("DEV","Pord",30,"MARD_prior_nu"), 4))
A.append(("MARD persistance 30 DEV", 13.0124, am("DEV","Pord",30,"MARD_persistance"), 4))
A.append(("MARD prior nu Pcal 60 DEV", 18.6656, am("DEV","Pcal",60,"MARD_prior_nu"), 4))
A.append(("plates 60 DEV pct", 26.091, am("DEV","Pord",60,"plates_pct"), 3))
A.append(("MARD prior nu Pord plates 60", 22.8038, am("DEV","Pord",60,"MARD_prior_nu_sur_plates"), 4))
A.append(("MARD persistance plates 60", 3.918, am("DEV","Pord",60,"MARD_persistance_sur_plates"), 4))
A.append(("mouvement prior Pord plates 60", 1.2108, am("DEV","Pord",60,"mouvement_prior_median_sur_plates"), 4))
B = pd.read_csv(O/"BASAL_SUJETS_6D.csv", encoding="utf-8-sig")
A.append(("basal median Loop DEV", 98.45, float(B[(B.partition=="DEV")&(B.etude=="Loop")].changements_basal_par_jour.median()), 2))
A.append(("basal median ReplaceBG DEV", 5.45, float(B[(B.partition=="DEV")&(B.etude=="ReplaceBG")].changements_basal_par_jour.median()), 2))
ec = []
for nom, att, lu, dec in A:
    t = 5*10.0**-(dec+1)
    ok = abs(att-lu) <= t
    if not ok: ec.append(nom)
    print(f'  {"OK " if ok else "ECART"} {nom:38s} rapport {att:>10} | fichier {round(lu,dec)}')
print()
print("VERDICT", "TOUS CONFORMES" if not ec else f"ECARTS : {ec}")
