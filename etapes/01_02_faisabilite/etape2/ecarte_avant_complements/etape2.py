"""Etape 2. python etape2.py verrou | plis | analyse | T | final"""
import sys,datetime as dt
from bras import *
sys.path.append(str(O/'code')); import donnees as dn
E=O/'etape2'; pd.set_option('display.width',230); COURT,LONG=(5,10,15),(60,90,120)
PROTO=dict(etape=2,bras={'B0':'A1 : Crossformer 60 min, prior HUBER','B1':'A1 + P+','B2':'C0 (MLP) memes entrees 60 min ancrees + P+','G':'B0 + Gp0 = Gp0_physique*exp(0,3*tanh(g)), g initialise a zero, propage dans le prior','F':'B0 + 3 indicateurs causaux de fiabilite, ajout lineaire initialise a zero dans le decodeur','T':'combinaison des correctifs passes'},
 tauC='Le tauC calibre archive vaut 8,2237 pour les 4 patients et tous les plis, identique au nominal : la premiere moitie du correctif G ne change rien, seule la correction apprise agit',
 pplus='P1 : P5 pli 2 ; P2 : P5 pli 3 (accord utilisateur) ; SELECT : reestimation dans TRAIN puis verrou',
 entrainement=dict(graines=SEEDS,epoques=EPOCHS,epoque_retenue='derniere (25), fixe : aucune selection sur la validation du pli',lot=BATCH,optimiseur='AdamW 1e-3, wd 1e-4, cosinus, ecretage 5',lambda_phys=LAM,normalisation='ajustement du pli'),
 mesure='MARD par patient, moyenne des graines, puis patients a poids egaux ; chaque pli separement',
 criteres={'G':'MARD 5/10/15 : gain relatif >= 1 % et MARD 60/90/120 : perte <= 0,5 % relatif','B1,B2,F,T':'MARD 60/90/120 : gain relatif >= 1 %','tous':'gain (bloc principal) sur >= 3 patients sur 4 et aucune perte macro > 0,25 point a 5, 10, 15 ou 30 min','passage':'toutes les conditions sur P1 ET sur P2'},
 T='si >= 2 correctifs passent : prior P+ si B1 ou B2 passe ; architecture C0 si B2 passe avec un gain long moyen superieur a B1 ; G et F ajoutes s ils passent. Un seul passe : T = ce bras. Aucun : T non execute',
 choix='parmi les bras passes (T compris), meilleur gain long moyen P1/P2 ; si aucun ne passe, SELECT n est pas ouvert pour l etape 2',
 statistique='bootstrap apparie par jours de 24 h, 2000 tirages, IC95, Holm sur les bras de chaque pli ; SELECT : meme signe et IC95 excluant 0 sur le bloc principal du bras',
 reserve='retrospectif, heures de reception inconnues (STOP_CAUSAL) ; validation de P2 deja consultee par P5, P6 et P6-bis')
FILES=('bras.py','etape2.py','networks.py','historical.py','design.py','v5_final.py','v3_core.py','protect.py','stage_inputs.py')
def verrou():
    f=E/'PROTOCOLE_ETAPE_2_LOCK.json'; assert not f.exists(); f.write_text(json.dumps(dict(PROTO,date=dt.datetime.now().isoformat(timespec='seconds'),code_sha256={n:sha(O/'code2'/n) for n in FILES},tests_sha256=sha(E/'TESTS_ETAPE_2.json')),ensure_ascii=False,indent=1),encoding='utf-8'); (E/'PROTOCOLE_ETAPE_2_LOCK.sha256').write_text(sha(f)); print(sha(f))
def verifier():
    f=E/'PROTOCOLE_ETAPE_2_LOCK.json'; assert sha(f)==(E/'PROTOCOLE_ETAPE_2_LOCK.sha256').read_text()
    for n,h in json.loads(f.read_text(encoding='utf-8'))['code_sha256'].items(): assert sha(O/'code2'/n)==h,n
def ajuster(noms,pers,specs):
    out=[]; k=0; N=len(noms)*len(pers)*len(P)*len(SEEDS)
    for per in pers:
        for pid in P:
            p,s=load(pid); ev=load(pid,True) if per=='FULL' else None
            for nom in noms:
                D=Donnees(p,s,per,specs[nom]); V=D if ev is None else Donnees(ev[0],ev[1],per,specs[nom],norm=D.norm)
                for seed in SEEDS:
                    f=E/f'runs/{nom}_{pid}_{per}_s{seed}'; k+=1
                    if (f/'fini.json').exists(): continue
                    net,info=entrainer(D,specs[nom],seed,f); 
                    for role,Q,ix in (('ajustement',D,D.fit),('evaluation',V,V.val)):
                        y,g,dl=prevoir(Q,net,ix); np.savez_compressed(f/f'{role}.npz',t=Q.s['t'][ix],prediction=y.astype(np.float32),delta=dl,cible=Q.s['y'][ix][:,HI],masque=Q.s['mask'][ix][:,HI],ancre=Q.s['anchor'][ix])
                    (f/'fini.json').write_text(json.dumps(dict(bras=nom,patient=pid,pli=per,graine=seed,**info)))
                    print(f'{k}/{N} {nom} {pid} {per} {seed} {info["sec"]:.1f}s',flush=True)
def erreurs(nom,per,role='evaluation'):
    e,day={},{}
    for pid in P:
        z=[np.load(E/f'runs/{nom}_{pid}_{per}_s{s}/{role}.npz') for s in SEEDS]; y=z[0]['cible'].astype(float); m=z[0]['masque']
        e[pid]=np.mean([np.where(m,100*abs(q['prediction']-y)/np.where(m,y,1),np.nan) for q in z],axis=0); off=round(float(np.load(I/f'train/{pid}_clinical.npz')['start_hour'])*60); day[pid]=(z[0]['t']+off)//1440
    return e,day
def juger(noms,per,role='evaluation'):
    b,day=erreurs('B0',per,role); out=[]
    for nom in noms:
        a,_=erreurs(nom,per,role); M,B=dn.boot({p:(a[p],b[p]) for p in P},day); co,lo=dn.resume(M,COURT),dn.resume(M,LONG); pr=co if nom=='G' else lo; j=[H.index(h) for h in (COURT if nom=='G' else LONG)]
        gp=int(sum(B[i][0][0][j].mean()<B[i][1][0][j].mean() for i in range(4))); perte=(M[0][0]-M[1][0])[:4]
        c=dict(gain=pr['gain_rel']>=1,long_G=nom!='G' or lo['gain_rel']>=-.5,patients=gp>=3,court=float(perte.max())<=.25)
        out.append(dict(pli=per,bras=nom,gain_long=lo['gain_rel'],long_lo=lo['gain_lo'],long_hi=lo['gain_hi'],p_long=lo['p'],gain_court=co['gain_rel'],court_lo=co['gain_lo'],court_hi=co['gain_hi'],p_court=co['p'],patients_gagnants=gp,pire_perte_5_30=float(perte.max()),**{'c_'+k:bool(v) for k,v in c.items()},PASSE=all(c.values())))
    r=pd.DataFrame(out); r['p_holm']=dn.holm([x.p_court if x.bras=='G' else x.p_long for x in r.itertuples()]); return r
def table(noms,pers,role='evaluation'):
    r=[]
    for per in pers:
        for nom in noms:
            for pid in P:
                for s in SEEDS:
                    z=np.load(E/f'runs/{nom}_{pid}_{per}_s{s}/{role}.npz')
                    for j,h in enumerate(H):
                        k=z['masque'][:,j]; y=z['cible'][k,j].astype(float); r.append(dict(bras=nom,patient=pid,partition=per,role=role,horizon=h,graine=s,**dn.metrics(z['prediction'][k,j].astype(float)-y,y,abs(z['ancre'][k].astype(float)-y))))
    return pd.DataFrame(r)
def specT(passes,J):
    if not passes: return None
    if len(passes)==1: return dict(SPEC[passes[0]]),passes[0]
    g=J.groupby('bras').gain_long.mean(); c0='B2' in passes and g['B2']>g['B1']
    return dict(famille='C0' if c0 else 'G2',prior='P+' if {'B1','B2'}&set(passes) else 'HUBER',G='G' in passes,F='F' in passes),None
def main(a):
    if a=='verrou': return verrou()
    verifier(); base=['B0','B1','B2','G','F']
    if a=='plis': return ajuster(base,('P1','P2'),SPEC)
    if a=='analyse':
        J=pd.concat([juger(base[1:],q) for q in ('P1','P2')]); J.to_csv(E/'JUGEMENT_PLIS.csv',index=False); print(J.round(3).to_string())
        t=pd.concat([table(base,('P1','P2'),r) for r in ('evaluation','ajustement')]); t.to_csv(E/'METRIQUES_PLIS.csv',index=False); print(t.groupby(['role','partition','bras','horizon']).MARD.mean().unstack().round(3))
        ok=[b for b in base[1:] if J[J.bras==b].PASSE.all()]; T=specT(ok,J); (E/'PASSES.json').write_text(json.dumps(dict(passes=ok,T=T,juge_sha=sha(E/'JUGEMENT_PLIS.csv')))); print('PASSES',ok,'T',T)
    if a=='T':
        q=json.loads((E/'PASSES.json').read_text()); assert q['juge_sha']==sha(E/'JUGEMENT_PLIS.csv'); J=pd.read_csv(E/'JUGEMENT_PLIS.csv'); ok=q['passes']; choix=None; sp=None; pT=False
        if len(ok)>=2:
            ST=dict(SPEC,T=q['T'][0]); ajuster(['T'],('P1','P2'),ST); K=pd.concat([juger(['T'],x) for x in ('P1','P2')]); K.to_csv(E/'JUGEMENT_T.csv',index=False); print(K.round(3).to_string())
            table(['T'],('P1','P2')).to_csv(E/'METRIQUES_T.csv',index=False); pT=bool(K.PASSE.all()); J=pd.concat([J,K])
        cand=ok+(['T'] if pT else [])
        if cand: choix=J[J.bras.isin(cand)].groupby('bras').gain_long.mean().idxmax(); sp=q['T'][0] if choix=='T' else SPEC[choix]
        f=E/'CHOIX_ETAPE2_LOCK.json'; assert not f.exists(); f.write_text(json.dumps(dict(passes=ok,T_passe=pT,choix=choix,spec=sp,epoques=EPOCHS,date=dt.datetime.now().isoformat(timespec='seconds')),indent=1)); print(f.read_text())
    if a=='final':
        c=json.loads((E/'CHOIX_ETAPE2_LOCK.json').read_text()); assert c['choix'],'aucun bras retenu : SELECT reste ferme'
        f=E/'OUVERTURE_SELECT.json'; assert not f.exists(),'SELECT deja ouvert'; f.write_text(json.dumps(dict(choix=c['choix'],verrou=sha(E/'CHOIX_ETAPE2_LOCK.json'),pplus=sha(E/'PPLUS_FULL_LOCK.json') if c['spec']['prior']=='P+' else None,date=dt.datetime.now().isoformat(timespec='seconds'))))
        S=dict(SPEC); S[c['choix']]=c['spec']; ajuster(['B0',c['choix']],('FULL',),S); J=juger([c['choix']],'FULL'); J.to_csv(E/'JUGEMENT_SELECT.csv',index=False); print(J.round(3).to_string())
        t=pd.concat([table(['B0',c['choix']],('FULL',),r) for r in ('evaluation','ajustement')]); t.to_csv(E/'METRIQUES_SELECT.csv',index=False); print(t.groupby(['role','bras','horizon']).MARD.mean().unstack().round(3))
if __name__=='__main__': main(sys.argv[1])
