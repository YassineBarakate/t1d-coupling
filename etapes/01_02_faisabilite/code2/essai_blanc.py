from etape2 import *
# essai a blanc sur TRAIN seulement : 1 epoque, dossier temporaire ; valide juger, E, contrastes et tables sur P1
import etape2,shutil
tmp=O/'etape2/essai'; shutil.rmtree(tmp,ignore_errors=True); tmp.mkdir(); etape2.E=tmp; etape2.entrainer=lambda D,sp,seed,f:entrainer(D,sp,seed,f,stop=1)
etape2.ajuster(['B0','G'],('P1',),SPEC); J,K=etape2.juger(['G','E'],'P1'); print(list(J.columns),len(J),len(K),K.isna().sum().sum()); print(len(etape2.contraste('E','C','P1')),len(etape2.table(['B0','B0moy','C','E'],('P1',))))
shutil.rmtree(tmp); print('chaine OK')
