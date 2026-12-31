"""TEST B, premisse : quelle part du mouvement du prior est attribuable a l'insuline ?
python d_premisse6e.py [DEV|VALIDATION]

LE MANDAT EXIGE CE CONTROLE AVANT TOUTE STRATIFICATION : « Le mandat precedent a ete ecrit sur un
mecanisme impossible, faute d'avoir verifie ce que le prior voit. Avant toute stratification, etablis
et rapporte quelle part du mouvement du prior est attribuable a l'insuline : recalcule le prior nu
avec les etats d'insuline de z mis a zero, et compare au prior complet. Si la contribution
insulinique est marginale, l'hypothese tombe et le test B s'arrete la, ce qui est un resultat a
rapporter. »

Quatre recalculs du prior nu, sur les memes origines et les memes theta :
  complet   : tel quel
  sans_I    : z[:, 0:4] = 0, soit (S1, S2, I, X) annules — l'insuline RESIDUELLE a l'origine
  sans_I_u  : en plus u = 0 — le basal, que `quadrature_components` tient constant sur 24 pas et qui
              realimente S1 pendant tout l'horizon. Separe le residuel de l'apport continu.
  derive    : z = 0 et u = 0 — il ne reste que le rappel de SG vers Gref depuis gp0.
Ce ne sont PAS les termes d'une decomposition additive : l'equation de Gp est bilineaire (-X*Gp),
donc les contributions ne s'additionnent pas. Ce sont quatre recalculs a composante retiree, et le
script ne les presente pas autrement.

ATTENTION A L'ORDRE DES ETATS : z = (S1, S2, I, X, Q1, Q2), pas (X, I, S1, S2, Q1, Q2). Voir
l'en-tete de commun6e.py : c'est l'ordre de `v3_core.cascade_matrix`, et `v5.quadrature_components`
lit l'action insulinique en ligne 3. « L'etat X de z » du mandat est donc z[:, 3].

EXPLORATOIRE. Aucun seuil n'est preenregistre : le script rapporte les parts, il ne tranche pas sur
un seuil qu'il aurait choisi.

Sorties : PREMISSE_INSULINE_6E.csv, sorties\\PREMISSE_INSULINE_6E_<partition>.json,
          sorties\\STRATES_INSULINE_<partition>.npz (labels par origine, pour e_insuline6e.py)
"""
from commun6e import *
from modeles6c import physique
import v5_final as v5, v3_core as core, sys

VARIANTES = ('complet', 'sans_I', 'sans_I_u', 'derive')


def quatre_priors(V, th, A, rho):
    z, u, gp0, g0 = V['z'], V['u'], V['gp0'], V['g0'].astype(float)
    z0 = np.array(z, copy=True); z0[:, list(Z_INSULINE)] = 0          # sans insuline residuelle
    zz = np.zeros_like(z); u0 = np.zeros_like(u)
    return {'complet':  prior_nu(z, u, gp0, g0, th, A, rho, physique),
            'sans_I':   prior_nu(z0, u, gp0, g0, th, A, rho, physique),
            'sans_I_u': prior_nu(z0, u0, gp0, g0, th, A, rho, physique),
            'derive':   prior_nu(zz, u0, gp0, g0, th, A, rho, physique)}


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    V = variables(part)
    pat = V['pat'].astype(int); ns = int(len(patients(part)))
    y = V['y'].astype(float); g0 = V['g0'].astype(float)
    A, rho = v5.sensor_matrix(core.K.tauC)
    L = []; garde = {}
    for src in ('Pcal', 'Pord'):
        th = np.load(theta(src, part))[pat]
        P = quatre_priors(V, th, A, rho)
        print(f'  {src} : quatre priors calcules', flush=True)
        for j, h in enumerate(H):
            mc = P['complet'][:, j] - g0                 # mouvement du prior complet
            mr = y[:, j] - g0                            # mouvement reel
            ligne = dict(partition=part, bras=src, horizon=int(h), origines=len(g0))
            ligne['mouvement_complet_median'] = round(float(np.median(np.abs(mc))), 4)
            ligne['mouvement_reel_median'] = round(float(np.median(np.abs(mr))), 4)
            for v in VARIANTES[1:]:
                mv = P[v][:, j] - g0
                contrib = mc - mv                        # ce que retirer la composante enleve
                ligne[f'mouvement_{v}_median'] = round(float(np.median(np.abs(mv))), 4)
                ligne[f'contribution_{v}_median'] = round(float(np.median(np.abs(contrib))), 4)
                ligne[f'part_{v}_pct'] = round(
                    100 * float(np.median(np.abs(contrib)) / max(np.median(np.abs(mc)), 1e-12)), 2)
                ligne[f'signe_change_{v}_pct'] = round(
                    100 * float((np.sign(mc) != np.sign(mv)).mean()), 3)
                # le signe de la contribution : l'hypothese du mandat parle d'une CHUTE predite de
                # grande amplitude, donc il faut la mediane SIGNEE, pas seulement son amplitude
                ligne[f'contribution_{v}_mediane_signee'] = round(float(np.median(contrib)), 4)
                ligne[f'contribution_{v}_negative_pct'] = round(100 * float((contrib < 0).mean()), 2)
            for v in VARIANTES:
                ard = np.abs(P[v][:, j] - y[:, j]) / y[:, j]
                m, _ = mard_sujets(ard, pat, ns)
                ligne[f'MARD_{v}'] = round(float(np.nanmean(m)), 4)
            ard = np.abs(g0 - y[:, j]) / y[:, j]
            ligne['MARD_persistance'] = round(float(np.nanmean(mard_sujets(ard, pat, ns)[0])), 4)
            L.append(ligne)
        garde[src] = P['complet'] - P['sans_I']          # contribution insulinique par origine
        del P

    T = pd.DataFrame(L)
    f = O6 / 'PREMISSE_INSULINE_6E.csv'
    if f.exists():
        anc = pd.read_csv(f, encoding='utf-8-sig')
        T = pd.concat([anc[anc.partition != part], T], ignore_index=True)
    T.to_csv(f, index=False, encoding='utf-8-sig')

    # --- labels de strate pour e_insuline6e.py -------------------------------------------------
    # L'action insulinique a l'origine est X = kappa_I * z[:, 3] (voir commun6e.py). kappa_I varie
    # d'un sujet a l'autre, donc deux bases de terciles sont ecrites :
    #   par_sujet : terciles DANS chaque sujet. kappa_I y est constant, donc ce sont exactement les
    #               terciles de X, et chaque sujet est present dans les trois cellules : la
    #               comparaison porte sur des MOMENTS, pas sur des personnes. C'est la principale.
    #   global    : terciles sur toutes les origines, la lecture litterale du mandat. Conservee en
    #               second, avec sa reserve : elle trie en partie les sujets.
    X = np.asarray(V['z'][:, Z_X], float)
    bx = np.quantile(X, [1 / 3, 2 / 3])
    ter_glo = np.digitize(X, bx).astype(np.int8)            # 0 bas, 1 moyen, 2 haut
    ter_suj = np.empty(len(X), np.int8)
    for s in range(ns):
        i = np.flatnonzero(pat == s)
        if len(i) == 0:
            continue
        b = np.quantile(X[i], [1 / 3, 2 / 3])
        ter_suj[i] = np.digitize(X[i], b)
    # hausse observee, par horizon : y(t+h) - y(t) > 3 mmol/L, le seuil du mandat
    hausse = np.stack([(y[:, j] - g0) > HAUSSE for j in range(7)], 1).astype(np.int8)
    np.savez_compressed(S6 / f'STRATES_INSULINE_{part}.npz',
                        tercile_X=ter_glo, tercile_X_par_sujet=ter_suj, hausse=hausse,
                        bornes_X=bx, X=X.astype(np.float32),
                        contrib_Pord=garde['Pord'].astype(np.float32),
                        contrib_Pcal=garde['Pcal'].astype(np.float32))

    q = T[T.partition == part]
    print()
    print(f'--- {part} : part du mouvement du prior attribuable a chaque composante (medianes)')
    for src in ('Pcal', 'Pord'):
        print(f'  {src}')
        r = q[q.bras == src]
        print(f'    {"h":>4s} {"|m| complet":>11s} {"|m| sans_I":>10s} {"part I %":>8s} '
              f'{"signe chg %":>11s} {"part I+u %":>10s} {"|m| derive":>10s}')
        for _, x in r.iterrows():
            print(f'    {int(x.horizon):>4d} {x.mouvement_complet_median:11.4f} '
                  f'{x.mouvement_sans_I_median:10.4f} {x.part_sans_I_pct:8.2f} '
                  f'{x.signe_change_sans_I_pct:11.3f} {x.part_sans_I_u_pct:10.2f} '
                  f'{x.mouvement_derive_median:10.4f}')
    print()
    print(f'--- {part} : MARD par sujet de chaque recalcul')
    for src in ('Pcal', 'Pord'):
        r = q[q.bras == src]
        print(f'  {src} : ' + '  '.join(
            f'h{int(x.horizon)}={x.MARD_complet:.2f}/{x.MARD_sans_I:.2f}/{x.MARD_derive:.2f}'
            for _, x in r.iterrows()))
    print('  (complet / sans_I / derive)')

    ecrire(S6 / f'PREMISSE_INSULINE_6E_{part}.json', dict(
        quand=maintenant(), partition=part, statut='EXPLORATOIRE, aucun seuil preenregistre',
        ordre_des_etats='z = (S1, S2, I, X, Q1, Q2) ; etats d insuline = z[:, 0:4] ; X = z[:, 3]',
        variantes=dict(complet='prior nu tel quel',
                       sans_I='z[:, 0:4] = 0 (S1, S2, I, X)',
                       sans_I_u='en plus u = 0',
                       derive='z = 0 et u = 0 : seul le rappel de SG vers Gref subsiste'),
        avertissement='recalculs a composante retiree, PAS une decomposition additive : l equation '
                      'de Gp est bilineaire en X*Gp',
        bornes_tercile_X=[float(v) for v in bx],
        lignes=q.to_dict('records')))
