"""Controle descriptif des donnees d'insuline, TRAIN seulement. Agregats uniquement."""
import os
import sys; sys.path.insert(0,os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code'))
from donnees import *
PUMP={'PAT1':'Tandem t:slim X2','PAT2':'Tandem t:slim X2','PAT3':'MiniMed 780G','PAT4':'MiniMed 780G'}; R1=[];D1=[]
for pid in P:
    p,s=load(pid,'train'); sh=round(float(p['start_hour'])*60); n=p['n']; j=(np.arange(n)+sh)//1440; ju,c=np.unique(j,return_counts=True); full=ju[c==1440]
    q=lambda x:np.array([x[j==d].sum() for d in full]); u,B,D=p['u'],p['B'],p['D']; bas,bol,ca=q(u),q(B),q(D); nb=q((B>0)*1.); tot=bas+bol
    ib=np.flatnonzero(B>0); cs=np.r_[0,np.cumsum(D>0)]; near=lambda w:np.array([cs[min(n,i+w+1)]-cs[max(0,i-w)]>0 for i in ib])
    f=raw(pid,float(p['start_hour']))['u']; f=f[(f.i>=0)&(f.i<n)].sort_values('i'); gap=np.diff(np.r_[f.i.unique(),n]); lon=gap>360
    zero=u==0; z=np.diff(np.r_[0,zero.astype(int),0]); lz=np.flatnonzero(z==-1)-np.flatnonzero(z==1)
    g=np.repeat(p['y'],5)[:n]; g=np.r_[g,np.full(n-len(g),np.nan)]; hz=np.array([np.arange(24)]); prof=np.array([[u[(j==d)&(((np.arange(n)+sh)%1440)//60==h)].mean()*60 for h in range(24)] for d in full])
    R1.append(dict(patient=pid,pompe_publiee=PUMP[pid],jours_complets=len(full),insuline_U_j_mediane=np.median(tot),insuline_U_j_q1=np.quantile(tot,.25),insuline_U_j_q3=np.quantile(tot,.75),basal_U_j_med=np.median(bas),bolus_U_j_med=np.median(bol),part_basale_pct=100*bas.sum()/tot.sum(),bolus_par_jour_med=np.median(nb),jours_insuline_nulle=int((tot==0).sum()),jours_basal_nul=int((bas==0).sum()),jours_sans_bolus=int((nb==0).sum()),
      bolus_sans_repas_30min_pct=100*(1-near(30).mean()),bolus_sans_repas_60min_pct=100*(1-near(60).mean()),bolus_total_n=len(ib),dose_bolus_med_U=np.median(B[ib]),CGM_med_bolus_sans_repas=np.nanmedian(g[ib[~near(30)]]),glucides_g_j_med=np.median(ca),jours_sans_repas_note=int((ca==0).sum()),
      lignes_basal_par_jour=len(f)/(n/1440),basal_valeurs_distinctes=len(np.unique(np.round(u*60,3))),trous_basal_sup_6h=int(lon.sum()),plus_long_maintien_h=gap.max()/60,maintien_total_sup_6h_pct=100*gap[lon].sum()/n,basal_nul_pct_temps=100*zero.mean(),arret_basal_max_h=(lz.max()/60 if len(lz) else 0),correlation_profil_entre_jours=float(np.nanmean([np.corrcoef(prof[a],prof[a+1])[0,1] for a in range(len(prof)-1) if prof[a].std()>0 and prof[a+1].std()>0])),
      jours_profil_identique_veille_pct=100*np.mean([np.allclose(prof[a],prof[a+1]) for a in range(len(prof)-1)]),poids_kg=None))
r=pd.DataFrame(R1).drop(columns='poids_kg')
with zipfile.ZipFile(Z) as z: dm=pd.read_csv(io.BytesIO(z.read(ROOT+'Demographics/UoMBMI.csv')))
print(list(dm.columns)); dm['patient']=dm.participant_id.astype(str).str.extract(r'(\d{4})')[0]; r=r.merge(dm[['patient','weight_kg']],on='patient'); r['insuline_U_kg_j_med']=r.insuline_U_j_mediane/r.weight_kg; r=r.drop(columns='weight_kg')
r.round(3).to_csv(O/'controle_insuline/CONTROLE_INSULINE_TRAIN.csv',index=False); print(r.set_index('patient').T.to_string(float_format=lambda v:f'{v:.2f}'))
