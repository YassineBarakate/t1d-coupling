"""Etape 2 (version completee). python etape2.py verrou | plis | analyse | T | final"""
import sys,datetime as dt
from bras import *
sys.path.append(str(O/'code')); import donnees as dn
E=O/'etape2'; pd.set_option('display.width',250); pd.set_option('display.max_columns',40); COURT,LONG=(5,10,15),(60,90,120); GR={'PAT1+PAT2':(0,1),'PAT3+PAT4':(2,3)}
PROTO=dict(etape=2,version='2 : complements de l utilisateur integres avant tout entrainement retenu',
 bras={'B0':'A1 : Crossformer 60 min, prior HUBER','B1':'A1 + P+','B2':'C0 (MLP) memes entrees 60 min ancrees + P+','G':'B0 + Gp0 = Gp0_physique*exp(0,3*tanh(g)), g initialise a zero, propage dans le prior','F':'B0 + 3 indicateurs causaux de fiabilite, ajout lineaire initialise a zero dans le decodeur','T':'combinaison des correctifs passes','E':'0,5 x B0 (moyenne des 3 graines) + 0,5 x C (etape 1), poids fixes, sans entrainement'},
 historique='49 ajustements lances sous un premier verrou, avant reception des complements, arretes et ecartes sans lecture des resultats (ecarte_avant_complements)',
 E='propose par l utilisateur apres lecture de C sur SELECT. Compare a B0 moyenne sur 3 graines, et a C. N entre pas dans T',
 tauC='Le tauC calibre archive vaut 8,2237 pour les 4 patients et tous les plis, identique au nominal : la premiere moitie du correctif G ne change rien, seule la correction apprise agit',
 pplus='P1 : P5 pli 2 ; P2 : P5 pli 3, avec assertion d absence de fuite ; SELECT : reestimation entiere dans TRAIN, meme regle, puis verrou',
 entrainement=dict(graines=SEEDS,epoques=EPOCHS,epoque_retenue='derniere (25), fixe : aucune selection sur la validation du pli',lot=BATCH,optimiseur='AdamW 1e-3, wd 1e-4, cosinus, ecretage 5',lambda_phys=LAM,normalisation='ajustement du pli',maximum=144),
 mesure='B0, B1, B2, G, F, T : erreur par graine puis moyenne des graines ; E : erreur de la prevision moyenne, contre B0 moyenne de la meme facon ; patients a poids egaux',
 criteres={'P1 (preuve principale)':'G : gain relatif >= 1 % sur 5/10/15 et perte <= 0,5 % sur 60/90/120 ; B1, B2, F, T, E : gain relatif >= 1 % sur 60/90/120 ; tous : gain sur >= 3 patients sur 4 et aucune perte macro > 0,25 point a 5, 10, 15 ou 30 min','P2 (ne pas perdre)':'gain relatif >= 0 sur le meme bloc, aucune perte macro > 0,25 point a 5, 10, 15 ou 30 min, et pour G perte <= 0,5 % sur 60/90/120','passage':'P1 ET P2'},
 T='si >= 2 correctifs GPU passent : prior P+ si B1 ou B2 passe ; architecture C0 si B2 passe avec un gain long P1 superieur a B1 ; G et F ajoutes s ils passent. Un seul passe : T = ce bras. Aucun : T non execute',
 choix='parmi les bras GPU passes (T compris), meilleur gain long sur P1',
 SELECT='ouvert une fois si un bras GPU ou E passe ; evalue B0, le bras GPU choisi, et E s il passe. Sinon ferme. Confirme si gain de meme signe et IC95 excluant 0 sur le bloc principal ; Holm rapporte',
 statistique='bootstrap apparie par jours de 24 h, 2000 tirages, IC95 ; Holm sur tous les bras juges d un pli ; rapporte par patient et par groupe {PAT1,PAT2}, {PAT3,PAT4} ; contrastes descriptifs B2-B1 et E-C',
 interpretation='kappa_I a sa borne pour 3 patients sur 4 : un gain de P+ n est pas attribue a l insuline ; O2 n est pas un plafond absolu',
 reserve='retrospectif, heures de reception inconnues (STOP_CAUSAL) ; P2 deja consulte par P5, P6 et P6-bis ; TEST et CAL fermes')
FILES=('bras.py','etape2.py','pplus_full.py','networks.py','historical.py','design.py','v5_final.py','v3_core.py','protect.py','stage_inputs.py')
def verrou():
    f=E/'PROTOCOLE_ETAPE_2_LOCK.json'; assert not f.exists() and not (E/'runs').exists(); assert json.loads((E/'TESTS_ETAPE_2.json').read_text())['verdict']=='PASS'
    f.write_text(json.dumps(dict(PROTO,date=dt.datetime.now().isoformat(timespec='seconds'),code_sha256={n:sha(O/'code2'/n) for n in FILES},tests_sha256=sha(E/'TESTS_ETAPE_2.json'),predictions_C_sha256=sha(O/'etape1/PREDICTIONS_PLIS.csv.gz')),ensure_ascii=False,indent=1),encoding='utf-8'); (E/'PROTOCOLE_ETAPE_2_LOCK.sha256').write_text(sha(f)); print(sha(f))
def verifier():
    f=E/'PROTOCOLE_ETAPE_2_LOCK.json'; assert sha(f)==(E/'PROTOCOLE_ETAPE_2_LOCK.sha256').read_text()
    for n,h in json.loads(f.read_text(encoding='utf-8'))['code_sha256'].items(): assert sha(O/'code2'/n)==h,n
def ajuster(noms,pers,specs):
    k=0; N=len(noms)*len(pers)*len(P)*len(SEEDS)
    for per in pers:
        for pid in P:
            p,s=load(pid); ev=load(pid,True) if per=='FULL' else None
            for nom in noms:
                D=Donnees(p,s,per,specs[nom]); V=D if ev is None else Donnees(ev[0],ev[1],per,specs[nom],norm=D.norm)
                for seed in SEEDS:
                    f=E/f'runs/{nom}_{pid}_{per}_s{seed}'; k+=1
                    if (f/'fini.json').exists(): continue
                    net,info=entrainer(D,specs[nom],seed,f)
                    for role,Q,ix in (('ajustement',D,D.fit),('evaluation',V,V.val)):
                        y,g,dl=prevoir(Q,net,ix); np.savez_compressed(f/f'{role}.npz',t=Q.s['t'][ix],prediction=y.astype(np.float32),delta=dl,cible=Q.s['y'][ix][:,HI],masque=Q.s['mask'][ix][:,HI],ancre=Q.s['anchor'][ix])
                    (f/'fini.json').write_text(json.dumps(dict(bras=nom,patient=pid,pli=per,graine=seed,**info)))
                    print(f'{k}/{N} {nom} {pid} {per} {seed} {info["sec"]:.1f}s',flush=True)
_C={}
def predC(pid,per,t,y,m):
    f='SELECT' if per=='FULL' else 'PLIS'
    if f not in _C: _C[f]=pd.read_csv(O/f'etape1/PREDICTIONS_{f}.csv.gz',dtype={'patient':str})
    d=_C[f]; d=d[(d.patient==pid)&(d.partition==('SELECT' if per=='FULL' else per))]; pv=lambda c:d.pivot(index='t',columns='horizon',values=c).reindex(index=t,columns=H).to_numpy()
    c,yy=pv('C'),pv('cible'); assert np.array_equal(np.isfinite(c),m) and np.allclose(yy[m],y[m],atol=1e-4),'origines differentes'; return c
def previsions(nom,per,role='evaluation'):
    """pid -> (liste de previsions a evaluer separement, cible, masque, t, ancre)"""
    out={}
    for pid in P:
        src='B0' if nom in ('B0moy','E','C') else nom; z=[np.load(E/f'runs/{src}_{pid}_{per}_s{s}/{role}.npz') for s in SEEDS]; y=z[0]['cible'].astype(float); m=z[0]['masque']; t=z[0]['t']; pr=[q['prediction'].astype(float) for q in z]
        if nom in ('B0moy','E','C'):
            b=np.mean(pr,axis=0)
            if nom!='B0moy': c=predC(pid,per,t,y,m)
            pr=[b if nom=='B0moy' else c if nom=='C' else .5*b+.5*c]
        out[pid]=(pr,y,m,t,z[0]['ancre'].astype(float))
    return out
def erreurs(nom,per,role='evaluation'):
    e,day={},{}
    for pid,(pr,y,m,t,_) in previsions(nom,per,role).items():
        e[pid]=np.mean([np.where(m,100*abs(q-y)/np.where(m,y,1),np.nan) for q in pr],axis=0); day[pid]=(t+round(float(np.load(I/f'train/{pid}_clinical.npz')['start_hour'])*60))//1440
    return e,day
def contraste(nom,ref,per):
    a,_=erreurs(nom,per); b,day=erreurs(ref,per); M,B=dn.boot({p:(a[p],b[p]) for p in P},day); r=[]
    S={'macro':M,**{k:B[list(i)].mean(0) for k,i in GR.items()},**{p:B[i] for i,p in enumerate(P)}}
    for sc,X in S.items():
        for bl,hs in (('5-10-15',COURT),('60-90-120',LONG),*((str(h),(h,)) for h in H)): r.append(dict(pli=per,bras=nom,reference=ref,portee=sc,bloc=bl,**dn.resume(X,hs)))
    return pd.DataFrame(r)
def juger(noms,per):
    J=[];K=[]
    for nom in noms:
        c=contraste(nom,'B0moy' if nom=='E' else 'B0',per); K.append(c); g=lambda sc,bl:c[(c.portee==sc)&(c.bloc==bl)].iloc[0]; bl='5-10-15' if nom=='G' else '60-90-120'; pr=g('macro',bl); lo=g('macro','60-90-120')
        gp=sum(g(p,bl).gain_rel>0 for p in P); perte=max(g('macro',str(h)).delta_pt for h in (5,10,15,30)); p1=per!='P2'
        k=dict(gain=pr.gain_rel>=(1 if p1 else 0),patients=gp>=3 or not p1,court=perte<=.25,long_G=nom!='G' or lo.gain_rel>=-.5)
        J.append(dict(pli=per,bras=nom,bloc=bl,gain=pr.gain_rel,lo=pr.gain_lo,hi=pr.gain_hi,p=pr.p,gain_long=lo.gain_rel,gain_court=g('macro','5-10-15').gain_rel,patients_gagnants=gp,pire_perte_5_30=perte,**{'c_'+a:bool(b) for a,b in k.items()},PASSE=bool(all(k.values()))))
    J=pd.DataFrame(J); J['p_holm']=dn.holm(J.p); return J,pd.concat(K)
def table(noms,pers,role='evaluation'):
    r=[]
    for per in pers:
        for nom in noms:
            for pid,(pr,y,m,_,an) in previsions(nom,per,role).items():
                for i,q in enumerate(pr):
                    for j,h in enumerate(H): k=m[:,j]; r.append(dict(bras=nom,patient=pid,partition=per,role=role,horizon=h,graine=SEEDS[i] if len(pr)>1 else 'moyenne',**dn.metrics(q[k,j]-y[k,j],y[k,j],abs(an[k]-y[k,j]))))
    return pd.DataFrame(r)
def specT(ok,J):
    if len(ok)<2: return None
    g=J[J.pli=='P1'].set_index('bras').gain_long; c0='B2' in ok and g['B2']>g['B1']
    return dict(famille='C0' if c0 else 'G2',prior='P+' if {'B1','B2'}&set(ok) else 'HUBER',G='G' in ok,F='F' in ok)
def ecrire(f,d): assert not f.exists(),f; f.write_text(json.dumps(d,indent=1)); print(f.read_text())
def main(a):
    if a=='verrou': return verrou()
    verifier(); base=['B0','B1','B2','G','F']; now=lambda:dt.datetime.now().isoformat(timespec='seconds')
    if a=='plis': return ajuster(base,('P1','P2'),SPEC)
    if a=='analyse':
        z=[juger(base[1:]+['E'],q) for q in ('P1','P2')]; J=pd.concat([x[0] for x in z]); J.to_csv(E/'JUGEMENT_PLIS.csv',index=False); print(J.round(3).to_string())
        K=pd.concat([x[1] for x in z]+[contraste(x,y,q) for x,y in (('B2','B1'),('E','C')) for q in ('P1','P2')]); K.to_csv(E/'CONTRASTES_PLIS.csv',index=False)
        t=pd.concat([table(base+['B0moy','C','E'],('P1','P2')),table(base,('P1','P2'),'ajustement')]); t.to_csv(E/'METRIQUES_PLIS.csv',index=False); print(t.groupby(['role','partition','bras','horizon']).MARD.mean().unstack().round(3))
        k=K[K.bloc.isin(['5-10-15','60-90-120'])]; k=k.assign(v=k.apply(lambda r:f'{r.gain_rel:.2f} [{r.gain_lo:.2f};{r.gain_hi:.2f}]',axis=1)); print(k.pivot_table(index=['bloc','pli','bras','reference'],columns='portee',values='v',aggfunc='first').to_string())
        p=J.groupby('bras').PASSE.all(); ok=[b for b in base[1:] if p[b]]; ecrire(E/'PASSES.json',dict(passes=ok,E=bool(p['E']),T=specT(ok,J),juge_sha=sha(E/'JUGEMENT_PLIS.csv')))
    if a=='T':
        q=json.loads((E/'PASSES.json').read_text()); assert q['juge_sha']==sha(E/'JUGEMENT_PLIS.csv'); J=pd.read_csv(E/'JUGEMENT_PLIS.csv'); ok=q['passes']; sp=choix=None; pT=False
        if q['T']:
            ajuster(['T'],('P1','P2'),dict(SPEC,T=q['T'])); z=[juger(['T'],x) for x in ('P1','P2')]; K=pd.concat([x[0] for x in z]); K.to_csv(E/'JUGEMENT_T.csv',index=False); pd.concat([x[1] for x in z]).to_csv(E/'CONTRASTES_T.csv',index=False); print(K.round(3).to_string()); table(['T'],('P1','P2')).to_csv(E/'METRIQUES_T.csv',index=False); pT=bool(K.PASSE.all()); J=pd.concat([J,K])
        cand=ok+(['T'] if pT else [])
        if cand: choix=J[(J.pli=='P1')&J.bras.isin(cand)].set_index('bras').gain_long.idxmax(); sp=q['T'] if choix=='T' else SPEC[choix]
        ecrire(E/'CHOIX_ETAPE2_LOCK.json',dict(passes=ok,T_passe=pT,E_passe=q['E'],choix_GPU=choix,spec=sp,ouvrir_SELECT=bool(choix or q['E']),epoques=EPOCHS,date=now()))
    if a=='final':
        c=json.loads((E/'CHOIX_ETAPE2_LOCK.json').read_text()); assert c['ouvrir_SELECT'],'aucun bras retenu : SELECT reste ferme'; g=c['choix_GPU']; S=dict(SPEC)
        if g: S[g]=c['spec']
        ecrire(E/'OUVERTURE_SELECT.json',dict(verrou=sha(E/'CHOIX_ETAPE2_LOCK.json'),pplus=sha(E/'PPLUS_FULL_LOCK.json') if g and c['spec']['prior']=='P+' else None,date=now()))
        n=['B0']+([g] if g else []); ajuster(n,('FULL',),S); j=([g] if g else [])+(['E'] if c['E_passe'] else []); J,K=juger(j,'FULL'); J.to_csv(E/'JUGEMENT_SELECT.csv',index=False); print(J.round(3).to_string())
        if c['E_passe']: K=pd.concat([K,contraste('E','C','FULL')])
        K.to_csv(E/'CONTRASTES_SELECT.csv',index=False); t=pd.concat([table(n+(['B0moy','C','E'] if c['E_passe'] else []),('FULL',)),table(n,('FULL',),'ajustement')]); t.to_csv(E/'METRIQUES_SELECT.csv',index=False); print(t.groupby(['role','bras','horizon']).MARD.mean().unstack().round(3))
        k=K[K.bloc.isin(['5-10-15','60-90-120'])]; k=k.assign(v=k.apply(lambda r:f'{r.gain_rel:.2f} [{r.gain_lo:.2f};{r.gain_hi:.2f}]',axis=1)); print(k.pivot_table(index=['bloc','bras','reference'],columns='portee',values='v',aggfunc='first').to_string())
if __name__=='__main__': main(sys.argv[1])
