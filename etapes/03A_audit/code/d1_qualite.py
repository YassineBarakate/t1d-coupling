"""D1 : indicateurs par patient (etudes ouvertes). Le detail reste dans sorties\\ ; les rapports ne contiennent que des agregats."""
import acces, sys, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
P=pd.read_pickle(acces.OUT+r'\passe1_train.pkl'); SEUIL=3*18.0156
def dec(a,k):  # valeur a t+k pas
    r=np.full(len(a),np.nan); r[:len(a)-k]=a[k:] if k else a; return r
def runs(m):   # longueurs des suites vraies
    x=np.diff(np.concatenate([[0],m.astype(np.int8),[0]])); return np.flatnonzero(x==-1)-np.flatnonzero(x==1)
def corr(a,b):
    k=np.isfinite(a)&np.isfinite(b)
    if k.sum()<2000 or a[k].std()<1e-9 or b[k].std()<1e-9: return np.nan
    return np.corrcoef(a[k],b[k])[0,1]
def un(k):
    s,i=k; d=acces.patient(s,i,P,acces.MESURES+['weight','age'])
    # grille complete de 5 min
    t=((d.date-d.date.iloc[0]).dt.total_seconds().to_numpy()/300).round().astype(int); n=t[-1]+1
    A={}
    for c in acces.MESURES: A[c]=np.full(n,np.nan); A[c][t]=d[c].to_numpy(float)
    g,b,B,I,C=(A[c] for c in acces.MESURES); ok=np.isfinite(g); r=dict(s=s,i=i,lignes=len(d),grille=n)
    m0=d.date.iloc[0]; slot=(m0.hour*12+m0.minute//5+np.arange(n)); jour=slot//288; slot=slot%288; J=jour[-1]+1
    dj=lambda m: np.bincount(jour[m],minlength=J)
    # CGM
    r['cgm_n']=ok.sum(); r['cgm_couv']=ok.mean()
    pos=np.flatnonzero(ok); e=np.diff(pos); r['pas_natif']=np.median(e)*5 if len(e) else np.nan
    base=max(1,int(np.median(e))) if len(e) else 1; r['trous15_j']=(e*5>max(15,base*5)).sum()/max(1,ok.sum()*base/288); r['trous_h_total']=e[e*5>15].sum()/12
    r['sat_bas']=(g[ok]<=40).mean(); r['sat_haut']=(g[ok]>=400).mean(); r['non_entier']=(np.abs(g[ok]-np.round(g[ok]))>1e-6).mean()
    d1=np.diff(g); d2=np.diff(d1); f=np.isfinite(d2)
    lin=(np.abs(d2)<1e-6)&(np.abs(d1[1:])>1e-6); ru=runs(lin); r['lin_part']=ru[ru>=4].sum()/max(1,f.sum())
    ru=runs(np.abs(d1)<1e-9); r['plat30']=ru[ru>=6].sum()/max(1,np.isfinite(d1).sum()); r['acf1_diff']=corr(d1[:-1],d1[1:])
    r['d2_sur_d1']=np.nanstd(d2)/np.nanstd(d1) if f.sum()>500 else np.nan
    # presence / zero
    for c in acces.MESURES[1:]:
        v=A[c]; r[c+'_nul']=np.isnan(v).mean(); r[c+'_zero']=(v==0).mean(); r[c+'_pos']=(v>0).mean(); r[c+'_nj_pos']=(dj(v>0)>0).sum(); r[c+'_neg']=int((v<0).sum())
    ins=np.isfinite(I); r['bolus_nul_si_ins']=np.isnan(B[ins]).mean() if ins.any() else np.nan; r['carbs_nul_si_ins']=np.isnan(C[ins]).mean() if ins.any() else np.nan
    # jours valides
    c_j=dj(ok*1>0)*base/288; i_j=dj(np.isfinite(I))/288; b_j=dj(np.isfinite(b))/288; Bp=dj(B>0)>0; Cp=dj(C>0)>0; Ip=dj(I>0)>0
    for q in (50,70,80): r[f'j_cgm{q}']=(c_j>=q/100).sum()
    v1=c_j>=.7; v2=v1&(b_j>=.8); v3=v2&Bp; v4=v3&Cp; r|=dict(j_calend=(dj(np.ones(n,bool))>0).sum(),j_b=v2.sum(),j_bB=v3.sum(),j_bBC=v4.sum(),j_ins=(v1&(i_j>=.8)&Ip).sum())
    # hausses sans glucides : fenetre [t-120, t+120] min
    y=dec(g,24); h=(y-g)>SEUIL; cs=np.concatenate([[0],np.cumsum(C>0)]); ix=np.arange(n); nb=cs[np.minimum(ix+25,n)]-cs[np.maximum(ix-24,0)]
    r['hausses']=h.sum(); r['hausses_sans_c']=(h&(nb==0)).sum(); r['paires120']=(np.isfinite(y)&ok).sum()
    jc=Cp[jour]; r['h_jc']=(h&jc).sum(); r['h_jc_sans']=(h&jc&(nb==0)).sum()
    # insuline
    w=np.nanmedian(d.weight) if d.weight.notna().any() else np.nan; r['poids']=w; r['age']=d.age.median() if d.age.notna().any() else np.nan
    tj=np.bincount(jour,weights=np.nan_to_num(I),minlength=J); bj=np.bincount(jour,weights=np.nan_to_num(b),minlength=J); k=(i_j>=.95)&(tj>0)
    r['tdd']=np.median(tj[k]) if k.sum()>=3 else np.nan; r['part_b']=np.median(bj[k]/tj[k]) if k.sum()>=3 and np.isfinite(b).any() else np.nan
    kb=k&np.isfinite(b).any(); nbol=dj(B>0); r['bol_j']=np.median(nbol[kb]) if kb.sum()>=3 else np.nan; r['bol_med']=np.median(B[B>0]) if (B>0).any() else np.nan
    r['bol_petit']=(B[B>0]<=.3).mean() if (B>0).any() else np.nan
    # basal
    fb=np.isfinite(b)
    if fb.sum()>2000:
        db=np.diff(b); fd=np.isfinite(db); r['chgt_j']=(np.abs(db[fd])>1e-6).sum()/(fd.sum()/288); r['debits']=len(np.unique(np.round(b[fb],5)))
        p=np.isfinite(b[288:])&np.isfinite(b[:-288]); r['repete24h']=(np.abs(b[288:]-b[:-288])[p]<1e-6).mean() if p.sum()>1000 else np.nan; r['b_zero']=(b[fb]==0).mean()
        hm=pd.Series(b).groupby(slot//12).transform('mean').to_numpy(); gm=pd.Series(g).groupby(slot//12).transform('mean').to_numpy()
        for q in (0,6,12,24): r[f'cor{q*5}']=corr(g,dec(b,q)); r[f'corh{q*5}']=corr(g-gm,dec(b-hm,q))
    # origines : 60 min d'historique complet, 7 cibles, insuline sur 60 min passes et 120 min futurs non exigee
    H=ok.copy() ; pas=base
    for q in range(1,13):
        if q%pas==0: H&=np.concatenate([np.zeros(q,bool),ok[:-q]])
    T=np.ones(n,bool)
    for q in (1,2,3,6,12,18,24):
        if q%pas==0: T&=np.isfinite(dec(g,q))
    r['origines']=(H&T).sum(); r['origines_4']=(H&T&v4[jour]).sum()
    # empreintes de contenu pour doublons : fenetres de 36 valeurs, sans plat ni saturation
    x=np.round(g[ok]).astype(np.uint64); E=np.empty(0,np.uint64)
    if len(x)>40:
        z=np.zeros(len(x)-35,np.uint64); mul=np.uint64(1099511628211)
        with np.errstate(over='ignore'):
            for q in range(36): z=z*mul+x[q:len(x)-35+q]+np.uint64(7)
            z^=z>>np.uint64(31); z*=np.uint64(0x9E3779B97F4A7C15); z^=z>>np.uint64(29)
        w_=np.lib.stride_tricks.sliding_window_view(x.astype(np.int32),36); sel=np.flatnonzero(z%np.uint64(64)==0); sel=sel[(np.ptp(w_[sel],axis=1)>20)]; E=np.unique(z[sel])
    return r,E
if __name__=='__main__':
    t0=time.time(); Q=P[~P.s.isin(acces.RESERVEES+acces.EXCLUES)].sort_values('n',ascending=False)[['s','i']].values.tolist()
    with ProcessPoolExecutor(10) as ex: R=list(ex.map(un,Q,chunksize=2))
    pd.DataFrame([a for a,_ in R]).to_pickle(acces.OUT+r'\d1_patients.pkl'); pd.to_pickle([e for _,e in R],acces.OUT+r'\d1_empreintes.pkl'); print('patients',len(R),'duree',round(time.time()-t0),'s')
