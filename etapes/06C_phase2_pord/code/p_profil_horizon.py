"""Complement 2 : profil du gain du prior par horizon, sur DEV et sur VALIDATION.

Le contraste de la phase 2 est fixe sur la moyenne 60/90/120. Ici le meme contraste est repris aux sept
horizons, avec IC a 95 % et part de sujets ameliores, pour les deux regimes et les deux partitions.

Deux precisions par rapport a la phase 2 :
 - le plancher de bruit est recalcule HORIZON PAR HORIZON. CONTRASTES_5.csv appliquait a tous les horizons
   le plancher mesure sur la fenetre 60/90/120 ; or le MARD est dix fois plus petit a 5 min qu a 120, et le
   bruit relatif n y est pas le meme.
 - le plancher est donne sous les deux temoins : paires de graines (phase 2) et coupes 3 contre 3
   (complement 1, apparie a la facon dont le contraste est calcule).

Les contrastes sur VALIDATION sont une ADDITION demandee apres la livraison du rapport ; la phase 3
n en comportait aucun. Ils ne servent a aucune decision et ne rouvrent aucune donnee : ils sont calcules
depuis les metriques par sujet deja ecrites par n_validation.py.

python p_profil_horizon.py   ->  PROFIL_HORIZON_5.csv et sorties\\PROFIL_HORIZON.json
"""
from commun5 import *
from m_contrastes import contraste, lecture, NB
from o_placebo_apparie import mard_dev, mard_validation, coupes
from itertools import combinations


def planchers(g, sel, ix):
    """Plancher de bruit d une cellule sur la tranche sel, sous les deux temoins."""
    pa = max(abs(contraste(g[a][:, sel].mean(1), g[b][:, sel].mean(1), ix)[0])
             for a, b in combinations(sorted(g), 2))
    ap = max(abs(contraste(np.mean([g[s] for s in A], 0)[:, sel].mean(1),
                           np.mean([g[s] for s in B], 0)[:, sel].mean(1), ix)[0])
             for A, B in coupes(g))
    return float(pa), float(ap)


if __name__ == '__main__':
    p = verifier('PROTOCOLE_5_PHASE2')
    reg = {r['role']: (int(r['nt']), int(r['w'])) for r in p['regimes']}
    c3c, cret = reg['configuration de 3C'], reg['cellule retenue en phase 1']
    TRANCHES = [(str(h), slice(j, j + 1)) for j, h in enumerate(H)] + [('60-90-120', slice(4, 7))]

    L = []
    for part, det in (('DEV', mard_dev()), ('VALIDATION', mard_validation())):
        if not det:
            print('absent, ignore :', part); continue
        k = len(det[('D', *cret)][SEEDS[0]])
        ix = np.random.default_rng(G).integers(0, k, (NB, k))
        for role, c in (('cellule retenue', cret), ('configuration de 3C', c3c)):
            for b in ('D', 'Pcal'):
                assert len(det[(b, *c)]) == len(SEEDS), f'{part} {b} {c} : graines manquantes'
            gD, gP = det[('D', *c)], det[('Pcal', *c)]
            MD = np.mean([gD[s] for s in sorted(gD)], 0)
            MP = np.mean([gP[s] for s in sorted(gP)], 0)
            for nom, sel in TRANCHES:
                u, v = MP[:, sel].mean(1), MD[:, sel].mean(1)
                g, lo, hi, pv, _ = contraste(u, v, ix)
                paD, apD = planchers(gD, sel, ix)
                paP, apP = planchers(gP, sel, ix)
                pa, ap = max(paD, paP), max(apD, apP)
                L.append(dict(
                    partition=part, regime=role, nt=c[0], largeur=c[1], horizon=nom, sujets=k, tirages=NB,
                    MARD_Pcal=round(float(u.mean()), 6), MARD_D=round(float(v.mean()), 6),
                    gain_relatif_pct=round(float(g), 5), IC95_bas=round(float(lo), 5),
                    IC95_haut=round(float(hi), 5), p_bootstrap=round(float(pv), 5),
                    sujets_ameliores_pct=round(100 * float((u < v).mean()), 2),
                    plancher_paires=round(pa, 5), plancher_apparie=round(ap, 5),
                    mesurable_paires='NON MESURABLE' if pa > abs(g) / 2 else 'mesurable',
                    mesurable_apparie='NON MESURABLE' if ap > abs(g) / 2 else 'mesurable',
                    lecture_paires='NON MESURABLE' if pa > abs(g) / 2 else lecture(g, lo, hi),
                    lecture_apparie='NON MESURABLE' if ap > abs(g) / 2 else lecture(g, lo, hi)))
                print(f'{part:10s} {role:20s} {nom:>9s} gain {g:+8.3f} %  IC [{lo:+7.3f} ; {hi:+7.3f}]  '
                      f'sujets {L[-1]["sujets_ameliores_pct"]:5.1f} %  planchers {pa:.3f} / {ap:.3f}',
                      flush=True)
    T = pd.DataFrame(L)
    T.to_csv(O / 'PROFIL_HORIZON_5.csv', index=False, encoding='utf-8-sig')

    # ---- ou le prior bascule-t-il ?
    res = {}
    for part in T.partition.unique():
        for role in T.regime.unique():
            q = T[(T.partition == part) & (T.regime == role) & (T.horizon != '60-90-120')].copy()
            q['h'] = q.horizon.astype(int); q = q.sort_values('h')
            pos = q[q.gain_relatif_pct > 0].h.tolist(); neg = q[q.gain_relatif_pct < 0].h.tolist()
            res[f'{part} | {role}'] = dict(
                horizons_ou_le_prior_gagne=pos, horizons_ou_il_perd=neg,
                bascule_entre=[max(pos), min(neg)] if pos and neg else None,
                benefice_lu=q[q.lecture_apparie == 'BENEFICE'].h.tolist(),
                perte_lue=q[q.lecture_apparie == 'PERTE'].h.tolist(),
                non_mesurable=q[q.lecture_apparie == 'NON MESURABLE'].h.tolist())
    res['note'] = ('plancher recalcule par horizon ; les lectures '
                   'donnees ici sous le temoin apparie ne remplacent pas le verdict preenregistre de '
                   'JUGEMENT_5.json, qui porte sur la seule moyenne 60/90/120 sous le temoin par paires')
    res['VALIDATION'] = ('contrastes ajoutes apres la livraison du rapport, a la demande de l utilisateur ; '
                         'calcules depuis les metriques par sujet deja ecrites, sans reouverture de donnees')
    ecrire(S / 'PROFIL_HORIZON.json', res)
    print()
    print(json.dumps(res, indent=1, ensure_ascii=False))
