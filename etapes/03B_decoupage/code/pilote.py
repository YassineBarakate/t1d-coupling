"""Pilote : reglage du taux sur D (graine 149), puis 12 reseaux. Un seul entrainement GPU a la fois."""
from modeles3b import *
TAUX=(5e-4,1e-3,3e-3)
if __name__=='__main__':
    P_=verifier('PROTOCOLE_3B_LOCK')
    for n,h in P_['code_sha256'].items(): assert sha(O/'code'/n)==h,n
    J=Jeu('TRAIN',True); E=Jeu('DEV'); sc={}
    for lr in TAUX:
        rd=M/f'reglage_D/lr{lr:g}'
        if not (rd/'fini.json').exists(): entrainer(J,E,'D',149,lr,rd)
        r=lire(rd/'fini.json'); sc[lr]=r['DEV_long']; print('REGLAGE',lr,round(r['DEV_long'],4),'epoque',r['meilleure_epoque'],round(r['secondes']),flush=True)
    lr=min(sc,key=sc.get)
    if not (V/'TAUX_LOCK.json').exists(): verrou('TAUX_LOCK',dict(date=maintenant(),taux=lr,DEV_long_D={str(a):b for a,b in sc.items()},note='choisi sur D seulement : favorise plutot D'))
    assert verifier('TAUX_LOCK')['taux']==lr
    for s in SEEDS:
        for b in BRAS:
            rd=M/b/str(s)
            if (b,s)==('D',149) and not rd.exists(): import shutil; shutil.copytree(M/f'reglage_D/lr{lr:g}',rd)
            if not (rd/'fini.json').exists(): entrainer(J,E,b,s,lr,rd)
            r=lire(rd/'fini.json'); print('FINI',b,s,round(r['DEV_long'],4),'epoque',r['meilleure_epoque'],round(r['secondes']),flush=True)
    print('TERMINE',flush=True)
