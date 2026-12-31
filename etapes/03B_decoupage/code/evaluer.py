"""Evaluation. python evaluer.py ouvrir | VALIDATION | DEV_FICTIF (essai a blanc avant verrou)"""
from modeles3b import *; import sys,subprocess
PAIRES=[('P','D','principal'),('P','P0','residu physique'),('P0','S','prior'),('S','D','capteur'),('T','D','modele tabulaire')]; NB=5000; LONG=slice(4,7)
def metriques(pr,y,pat,k):
    """dict -> (patients,7) ; NaN si aucun cas."""
    e=(pr-y).astype(float); r={}; 
    def moy(v,m=None):
        a=np.stack([np.bincount(pat,(v[:,j] if m is None else np.where(m[:,j],v[:,j],0)),k) for j in range(7)],1); n=np.stack([np.bincount(pat,None if m is None else m[:,j].astype(float),k) for j in range(7)],1)
        with np.errstate(all='ignore'): return np.where(n>0,a/n,np.nan)
    r['MARD']=100*moy(abs(e)/y); r['MAE']=moy(abs(e)); r['RMSE']=np.sqrt(moy(e*e)); r['biais']=moy(e)
    for nom,m in (('hypo',y<3.9),('hyper',y>10)): r['MARD_'+nom]=100*moy(abs(e)/y,m); r['MAE_'+nom]=moy(abs(e),m); r['biais_'+nom]=moy(e,m)
    return r
def contraste(a,b,rng_idx):
    """gain relatif (%) de a contre b sur la moyenne des patients."""
    g=100*(1-a.mean()/b.mean()); t=100*(1-a[rng_idx].mean(1)/b[rng_idx].mean(1)); lo,hi=np.percentile(t,[2.5,97.5]); p=max(1/NB,2*min((t<=0).mean(),(t>=0).mean())); return g,lo,hi,min(1.,p)
def lecture(g,lo,hi):
    if lo>0 and g>=1: return 'BENEFICE'
    if lo>-1 and hi<1: return 'EQUIVALENCE'
    if hi<0 and g<=-1: return 'PERTE'
    return 'INDETERMINE'
def holm(p):
    p=np.asarray(p,float); o=np.argsort(p); q=np.empty(len(p)); m=0.
    for r,i in enumerate(o): m=max(m,min(1.,p[i]*(len(p)-r))); q[i]=m
    return q
def analyser(X,mt,sortie):
    """X[bras][graine][metrique]=(patients,7). Ecrit CSV agreges et contrastes."""
    ag=np.where(mt.age<18,'<18','>=18'); groupes={('etude','TOTAL'):np.ones(len(mt),bool)}; groupes.update({('etude',s):(mt.etude==s).values for s in sorted(mt.etude.unique())}); groupes.update({('age',a):ag==a for a in ('<18','>=18')})
    cap=np.where(mt.cgm_device=='?','non renseigne',mt.cgm_device); groupes.update({('capteur',c):cap==c for c in sorted(set(cap))}); groupes.update({('etude x capteur',f'{s} / {c}'):(mt.etude==s).values&(cap==c) for s,c in sorted(set(zip(mt.etude,cap)))}); L=[]
    for (t,n),m in groupes.items():
        if m.sum()<3: continue
        for b,gs in X.items():
            moy={q:np.nanmean([gs[s][q] for s in gs],0) for q in next(iter(gs.values()))}
            for s,d in [*gs.items(),('moyenne',moy)]:
                for j,h in [*enumerate(H),('long','60-90-120')]:
                    L.append(dict(bras=b,type_groupe=t,groupe=n,horizon=h,graine=s,patients=int(m.sum()),origines=int(mt.n[m].sum()),**{q:round(float(np.nanmean(v[m][:,LONG] if j=='long' else v[m][:,j])),5) for q,v in d.items()}))
    R=pd.DataFrame(L); R.to_csv(sortie/'RESULTATS_3B.csv',index=False,encoding='utf-8-sig'); Mo={b:np.mean([gs[s]['MARD'] for s in gs],0) for b,gs in X.items()}; C=[]
    for (t,n),m in groupes.items():
        k=int(m.sum())
        if k<10 or t not in ('etude','age'): continue
        ix=np.random.default_rng(G).integers(0,k,(NB,k)); T=[]
        for a,b,r in PAIRES:
            for nom,sel in [('60-90-120',LONG),*[(str(h),slice(j,j+1)) for j,h in enumerate(H)]]:
                u,v=Mo[a][m][:,sel].mean(1),Mo[b][m][:,sel].mean(1); g,lo,hi,p=contraste(u,v,ix); T.append(dict(type_groupe=t,groupe=n,patients=k,contraste=f'{a} contre {b}',role=r,horizon=nom,MARD_a=u.mean(),MARD_b=v.mean(),gain_relatif_pct=g,IC95_bas=lo,IC95_haut=hi,p_bootstrap=p,patients_ameliores_pct=100*(u<v).mean(),lecture=lecture(g,lo,hi)))
        i=[j for j,x in enumerate(T) if x['horizon']=='60-90-120' and x['role']!='principal']
        for j,q in zip(i,holm([T[j]['p_bootstrap'] for j in i])): T[j]['p_Holm']=q
        C+=T
    C=pd.DataFrame(C); C.round(5).to_csv(sortie/'CONTRASTES_3B.csv',index=False,encoding='utf-8-sig'); q=C[(C.role=='principal')&(C.horizon=='60-90-120')].set_index('groupe'); x=q.loc['TOTAL']
    J=dict(date=maintenant(),principal={c:(float(x[c]) if c!='lecture' else x[c]) for c in ('gain_relatif_pct','IC95_bas','IC95_haut','MARD_a','MARD_b','lecture')},par_etude={s:{c:(float(q.loc[s][c]) if c!='lecture' else q.loc[s][c]) for c in ('gain_relatif_pct','IC95_bas','IC95_haut','lecture')} for s in ('Loop','ReplaceBG')}); J['general']=bool(x.lecture=='BENEFICE' and all(np.sign(v['gain_relatif_pct'])==np.sign(x.gain_relatif_pct) for v in J['par_etude'].values()))
    (sortie/'JUGEMENT_3B.json').write_text(json.dumps(J,ensure_ascii=False,indent=1),encoding='utf-8'); return R,C,J
def tout(part,racine,sortie,avec_T=True):
    E=Jeu(part); mt=pd.read_pickle(D/part/'patients.pkl'); k=len(mt); y=E.y.cpu().numpy(); X={}
    for b in BRAS:
        X[b]={}
        for s in SEEDS:
            net=creer(b,s,E.c.shape[1]); net.load_state_dict(torch.load(racine/b/str(s)/'meilleur.pt',map_location=DEV,weights_only=True)); X[b][s]=metriques(prevoir(E,net).cpu().numpy(),y,E.pat,k)
    g=E.g0.cpu().numpy(); X['persistance']={0:metriques(np.repeat(g[:,None],7,1),y,E.pat,k)}
    if avec_T: import bras_t; X['T']={149:metriques(bras_t.predire(part).astype(np.float32),y,E.pat,k)}
    else: X['T']=X['persistance']
    X['prior seul']={0:metriques(((E.prior@torch.as_tensor(v5.sensor_matrix(K.tauC)[0],dtype=torch.float32,device=DEV)+E.g0[:,None]*torch.as_tensor(v5.sensor_matrix(K.tauC)[1],dtype=torch.float32,device=DEV))[:,HK-1]).cpu().numpy(),y,E.pat,k)}
    np.savez_compressed(D/part/('metriques_patients.npz' if part=='VALIDATION' else 'metriques_essai.npz'),**{f'{b}|{s}|{q}':v for b,gs in X.items() for s,d in gs.items() for q,v in d.items()}); return analyser(X,mt,sortie)
if __name__=='__main__':
    a=sys.argv[1]
    if a=='DEV_FICTIF':
        import tempfile,shutil; d=Path(tempfile.mkdtemp(dir=S))
        for b in BRAS:
            for s in SEEDS: (d/b/str(s)).mkdir(parents=True); torch.save(creer(b,s,np.load(D/'DEV/c.npy',mmap_mode='r').shape[1]+2).state_dict(),d/b/str(s)/'meilleur.pt')
        R,C,J=tout('DEV',d,d,False); print(R.shape,C.shape,J['principal']['lecture']); q=R[(R.bras=='persistance')&(R.groupe=='TOTAL')&(R.graine=='moyenne')]; print(q[['horizon','MARD','MAE','RMSE','biais','MARD_hypo','MARD_hyper']].to_string(index=False)); assert np.allclose(holm([.01,.04,.03,.005]),[.03,.06,.06,.02]); assert [lecture(*v) for v in ((2,.5,3),(.2,-.5,.9),(-2,-3,-.5),(.5,-2,3),(.8,.1,1.5))]==['BENEFICE','EQUIVALENCE','PERTE','INDETERMINE','INDETERMINE']; shutil.rmtree(d); (D/'DEV/metriques_essai.npz').unlink(); print('ESSAI PASS')
    elif a=='ouvrir':
        L=verifier('PROTOCOLE_3B_LOCK'); verifier('TAUX_LOCK')
        for n,h in L['code_sha256'].items(): assert sha(O/'code'/n)==h,'code modifie : '+n
        assert (M/'T/fini.json').exists(),'bras T absent'
        m={f'{b}/{s}':sha(M/b/str(s)/'meilleur.pt') for b in BRAS for s in SEEDS}|{f'T/h{h}':sha(M/f'T/h{h}.joblib') for h in H}
        print(verrou('OUVERTURE_VALIDATION',dict(date=maintenant(),modeles_sha256=m,regle='ouverture unique')))
    elif a=='VALIDATION':
        m=verifier('OUVERTURE_VALIDATION')['modeles_sha256']
        for k,h in m.items(): assert sha((M/k/'meilleur.pt') if not k.startswith('T/') else M/f'{k}.joblib')==h,'modele modifie : '+k
        R,C,J=tout('VALIDATION',M,O); print(json.dumps(J,ensure_ascii=False,indent=1))
