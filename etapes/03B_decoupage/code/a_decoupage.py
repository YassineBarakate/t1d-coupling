"""Decoupage 3B : TRAIN sans HUPA-UCM, DEV isole, VALIDATION de 3A. Verrou SHA-256."""
from commun import *
J=lire(A3/'DECOUPAGE_PROPOSE.json'); assert J['statut']=='NON VERROUILLE'
tr={s:l for s,l in J['TRAIN'].items() if s!='HUPA-UCM'}; va=J['VALIDATION']; cm={s:set(l) for s,l in J['patients_TRAIN_communs_avec_test'].items()}
rng=np.random.default_rng(G); dev={}
for s in sorted(tr):
    lib=sorted(set(tr[s])-cm.get(s,set())); dev[s]=sorted(rng.permutation(lib)[:round(.10*len(tr[s]))].tolist())
fit={s:sorted(set(l)-set(dev[s])) for s,l in tr.items()}; n=lambda x:sum(map(len,x.values()))
k=lambda x:{(s,i) for s,l in x.items() for i in l}
T=pd.read_pickle(A3/'sorties/passe1_test.pkl'); te=set(zip(T.s,T.i))
assert n(tr)==773 and n(va)==137 and not k(dev)&te and not k(va)&te and not k(dev)&k(fit) and not k(va)&(k(fit)|k(dev))
h=verrou('DECOUPAGE_3B_LOCK',dict(statut='VERROUILLE',date=maintenant(),avertissement='Identifiants pseudonymes : ne pas diffuser.',graine=G,source_sha256=sha(A3/'DECOUPAGE_PROPOSE.json'),effectifs={a:{s:len(l) for s,l in x.items()} for a,x in (('TRAIN',fit),('DEV',dev),('VALIDATION',va))},regle_DEV='10 % des patients de TRAIN par etude, absents de test.parquet',regle_communs='dernieres 24 h retirees',communs={s:sorted(v&set(tr.get(s,[]))) for s,v in cm.items() if s in tr},TRAIN=fit,DEV=dev,VALIDATION=va))
print({a:(n(x),{s:len(l) for s,l in x.items()}) for a,x in (('TRAIN hors DEV',fit),('DEV',dev),('VALIDATION',va))},'communs',sum(len(v&set(fit.get(s,[]))) for s,v in cm.items()),h)
