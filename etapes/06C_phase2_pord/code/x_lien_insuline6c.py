"""Analyses 5a et 5b, declarees dans CONTRASTES_PREVUS_6C.json AVANT tout entrainement, et rapportees
quel que soit le verdict principal. python x_lien_insuline6c.py

Hypothese declaree : si la perte aux horizons longs persiste avec Pord, la reponse insulinique
sous-cliniquee en est la premiere cause.

5a — correlation PAR SUJET entre la sensibilite a l insuline estimee en 6B (reponse de Gp a 1 U, en
     mmol/L, poids r = 100) et le gain de Pord contre D, a 60, 90 et 120 minutes. Si l hypothese tient,
     les sujets de sensibilite plus forte doivent mieux s en tirer : correlation POSITIVE attendue.
     Les sensibilites sont relues en lecture seule dans 6B\\donnees_privees\\MESURES_sg_fixe_r100*.csv ;
     l alignement avec l index `pat` des series est verifie contre theta_SGFIXE.npy, ligne a ligne.

5b — reprise du complement 3 de l etape 5 avec Pord : correlation, sur les sept horizons, entre la part
     de sensibilite de chaque parametre (4A, lecture seule) et le gain. Si liberer kappa_I a change
     quelque chose, sa correlation de -0,830 (DEV) et -0,837 (VALIDATION) doit faiblir.

Sortie : LIEN_INSULINE_6C.csv, sorties\\LIEN_INSULINE_6C.json
"""
import os
from commun6c import *
from stat6c import verifier_identite
from t_placebo6c import mard
from scipy import stats

A4 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_4A'))          # lecture seule
PAR = ('kappa_I', 'kappa_M', 'Gref', 'SG', 'ke', 'p2', 'tauI', 'tauG', 'tauC')
SEUIL_FAIBLE = 0.10                                            # meme seuil qu au complement 3
PAIRES = (('Pord', 'D'), ('Pord', 'Pcal'), ('Pcal', 'D'))


def mesures_6b(part):
    """Les mesures par sujet de 6B, poids r = 100, pour la partition, alignees sur l index `pat`."""
    f = E6B / 'donnees_privees' / ('MESURES_sg_fixe_r100_DEV.csv' if part == 'DEV'
                                   else 'MESURES_sg_fixe_r100.csv')
    T = pd.read_csv(f, encoding='utf-8-sig')
    T = T[T.partition == part].sort_values('indice').reset_index(drop=True)
    assert len(T) and list(T.indice) == list(range(len(T))), f'indices non contigus pour {part}'
    th = np.load(E6B / 'donnees_privees' / POIDS_ORDRE / f'{part}_CAL' / 'theta_SGFIXE.npy')
    assert len(th) == len(T), f'{len(th)} lignes de theta pour {len(T)} sujets'
    e = np.abs(th - T[['kappa_I', 'kappa_M', 'Gref', 'SG']].to_numpy(float)).max()
    assert e < 1e-9, f'alignement rompu entre MESURES et theta_SGFIXE : ecart {e:.3e}'
    return T, float(e)


def rho(u, v):
    """Pearson et Spearman, sans dependance a scipy pour le rang."""
    u = np.asarray(u, float); v = np.asarray(v, float)
    m = np.isfinite(u) & np.isfinite(v)
    if m.sum() < 3:
        return float('nan'), float('nan'), int(m.sum()), float('nan')
    p = float(np.corrcoef(u[m], v[m])[0, 1])
    ru = pd.Series(u[m]).rank().to_numpy(); rv = pd.Series(v[m]).rank().to_numpy()
    s = float(np.corrcoef(ru, rv)[0, 1])
    n = int(m.sum())
    t = p * np.sqrt((n - 2) / max(1e-300, 1 - p * p))
    return p, s, n, float(2 * stats.t.sf(abs(t), n - 2))


if __name__ == '__main__':
    verifier('PROTOCOLE_6C'); verifier_identite()
    prev = lire(O / 'CONTRASTES_PREVUS_6C.json')
    L = []; res = dict(hypothese=prev['hypothese_declaree']['enonce'], a_5=dict(), b_5=dict())

    # ------------------------------------------------------------------ 5a, par sujet
    for part in ('DEV', 'VALIDATION'):
        det = mard(part)
        if not det:
            continue
        Mo = {b: np.mean([g[s] for s in sorted(g)], 0) for b, g in det.items()}
        T, ecart = mesures_6b(part)
        assert len(T) == len(Mo['D']), f'{part} : {len(T)} sujets de 6B, {len(Mo["D"])} de 6C'
        res['a_5'][part] = dict(sujets=len(T), alignement_theta_ecart_max=ecart,
                                sensibilite_1U=dict(mediane=round(float(T.sensibilite_1U.median()), 6),
                                                    min=round(float(T.sensibilite_1U.min()), 6),
                                                    max=round(float(T.sensibilite_1U.max()), 6)),
                                correlations={})
        for a, b in PAIRES:
            for nom, sel in [('60-90-120', LONG), *[(str(h), slice(j, j + 1)) for j, h in enumerate(H)]]:
                ga = 100 * (Mo[b][:, sel].mean(1) - Mo[a][:, sel].mean(1)) / Mo[b][:, sel].mean(1)
                for var in ('sensibilite_1U', 'insuline_1U_a_120min', 'glucides_50g_a_120min',
                            'part_evenements', 'kappa_I', 'kappa_M', 'Gref'):
                    pe, sp, n, pv = rho(T[var].to_numpy(float), ga)
                    L.append(dict(analyse='5a', partition=part, contraste=f'{a} contre {b}',
                                  horizon=nom, variable=var, unite='par sujet', n=n,
                                  pearson=round(pe, 4), spearman=round(sp, 4),
                                  p_pearson=round(pv, 6),
                                  gain_moyen_pct=round(float(np.mean(ga)), 4),
                                  sujets_ameliores_pct=round(100 * float((ga > 0).mean()), 2)))
                    if (a, b) == ('Pord', 'D') and var == 'sensibilite_1U' and nom in ('60', '90', '120'):
                        res['a_5'][part]['correlations'][nom] = dict(pearson=round(pe, 4),
                                                                     spearman=round(sp, 4),
                                                                     p=round(pv, 6))
        print(f'5a {part} : {len(T)} sujets, alignement verifie a {ecart:.1e}')

    # ------------------------------------------------------------------ 5b, par horizon
    Jd = pd.read_csv(A4 / 'SENSIBILITE.csv', encoding='utf-8-sig').query("type=='jacobien'")
    fS = lire(A4 / 'sorties' / 'F_SENSIBILITE.json')
    v8, v9 = fS['sujets_60']['poids_v8_moyen'], fS['sujets_60']['poids_v9_moyen']
    faible = {p: float(v8[p]) + float(v9[p]) for p in PAR}
    bd = [p for p in PAR if faible[p] < SEUIL_FAIBLE]
    parts = {}
    for jeu, Gj in Jd.groupby('jeu'):
        piv = {}
        for h, Gh in Gj.groupby('rang'):
            s = {p: float(np.sqrt((Gh[p].to_numpy(float) ** 2).mean())) for p in PAR}
            tot = sum(s.values())
            piv[int(h)] = {p: 100 * s[p] / tot for p in PAR}
        parts[jeu] = piv
    res['b_5']['parametres_bien_determines'] = bd
    res['b_5']['seuil'] = SEUIL_FAIBLE
    res['b_5']['croisement'] = {}

    PH = O / 'PROFIL_HORIZON_6C.csv'
    assert PH.exists(), 'PROFIL_HORIZON_6C.csv manquant : lancer u_contrastes6c.py d abord'
    PR = pd.read_csv(PH, encoding='utf-8-sig')
    for jeu, piv in parts.items():
        hs = sorted(piv)
        for part in sorted(PR.partition.unique()):
            for contr in sorted(PR.contraste.unique()):
                q = PR[(PR.partition == part) & (PR.contraste == contr)].sort_values('horizon_min')
                if len(q) != 7:
                    continue
                g = q.gain_relatif_pct.to_numpy(float)
                hh = q.horizon_min.to_numpy(int)
                assert all(h in piv for h in hh), f'horizons de 4A absents : {set(hh) - set(hs)}'
                x = {'part_bien_determinee': np.array([sum(piv[h][p] for p in bd) for h in hh])}
                for p in ('tauC', 'kappa_I', 'SG', 'kappa_M'):
                    x[f'part_{p}'] = np.array([piv[h][p] for h in hh])
                for var, v in x.items():
                    pe, sp, n, pv = rho(v, g)
                    L.append(dict(analyse='5b', partition=part, contraste=contr, horizon='7 horizons',
                                  variable=f'{jeu} | {var}', unite='par horizon', n=n,
                                  pearson=round(pe, 4), spearman=round(sp, 4), p_pearson=round(pv, 6),
                                  gain_moyen_pct=round(float(np.mean(g)), 4),
                                  sujets_ameliores_pct=float('nan')))
                    res['b_5']['croisement'].setdefault(f'{jeu} | {part} | {contr}', {})[var] = dict(
                        pearson=round(pe, 4), spearman=round(sp, 4))

    T2 = pd.DataFrame(L)
    T2.to_csv(O / 'LIEN_INSULINE_6C.csv', index=False, encoding='utf-8-sig')
    res['reference_etape5'] = prev['hypothese_declaree']['appui']['correlation_kappa_I_etape5']
    res['lecture_5a'] = prev['hypothese_declaree']['analyses'][0]['attendu_si_l_hypothese_tient']
    res['lecture_5b'] = prev['hypothese_declaree']['analyses'][1][
        'attendu_si_liberer_kappa_I_a_change_quelque_chose']
    ecrire(S / 'LIEN_INSULINE_6C.json', res)

    print()
    print('--- 5a : correlation par sujet, sensibilite a 1 U contre gain de Pord sur D')
    print(T2.query("analyse=='5a' and contraste=='Pord contre D' and variable=='sensibilite_1U'")[
        ['partition', 'horizon', 'n', 'pearson', 'spearman', 'p_pearson', 'gain_moyen_pct',
         'sujets_ameliores_pct']].to_string(index=False))
    print()
    print('--- 5b : correlation sur 7 horizons entre part de sensibilite et gain')
    print(T2.query("analyse=='5b'")[
        ['partition', 'contraste', 'variable', 'pearson', 'spearman']].to_string(index=False))
