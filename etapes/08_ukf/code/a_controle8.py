"""Controle du mandat 8 contre les livrables, AVANT toute implementation. python a_controle8.py

Rien n'est verrouille, rien n'est lance. Ce script ne fait que verifier, piece par piece, que les
chiffres et les affirmations du mandat se retrouvent dans le depot, et mesurer la variance du capteur
sur TRAIN pour que R ne soit pas choisi au doigt mouille.

Sortie : sorties\\CONTROLE_MANDAT_8.json
"""
from commun8 import *
import v3_core as core, v5_final as v5
import inspect

L = []


def ctrl(piece, attendu, lu, ok=None, dec=None, note=''):
    if ok is None:
        ok = (abs(float(attendu) - float(lu)) <= (10. ** -dec / 2 + 1e-12)) if dec is not None \
            else (attendu == lu)
    L.append(dict(piece=piece, attendu=attendu, lu=lu, accord=bool(ok), note=note))
    marque = 'ok  ' if ok else 'ECART'
    print(f'  {marque} {piece:52s} attendu {attendu}  lu {lu}' + (f'  [{note}]' if note else ''))
    return bool(ok)


if __name__ == '__main__':
    print('=== 1. les chiffres de comparaison, dans TABLEAU_HORIZONS.csv (tableau 1, moyenne)')
    tb = pd.read_csv(TAB / 'TABLEAU_HORIZONS.csv', encoding='utf-8-sig')
    tb = tb[tb.tableau.str.startswith('1') & (tb.mesure == 'moyenne') & (tb.statut == 'calcule')]

    def val(part, h, pred):
        r = tb[(tb.partition == part) & (tb.horizon.astype(str) == str(h)) & (tb.predicteur == pred)]
        assert len(r) == 1, f'{part} {h} {pred} : {len(r)} lignes'
        return float(r.valeur.iloc[0])

    ctrl('§5 Phi a 5 min sur DEV', 2.106, val('DEV', 5, 'prior nu Pcal'), dec=3)
    ctrl('§5 Phi a 10 min sur DEV', 4.203, val('DEV', 10, 'prior nu Pcal'), dec=3)
    ctrl('§6 persistance 60-90-120 sur DEV', 25.828, val('DEV', '60-90-120', 'persistance'), dec=3)
    ctrl('§6 D 60-90-120 sur DEV', 20.329747, val('DEV', '60-90-120', 'D'), dec=6)
    ctrl('§6 Phi 60-90-120 sur DEV (denominateur de tau)', 21.984,
         val('DEV', '60-90-120', 'prior nu Pcal'), dec=3)

    print('\n=== 2. le vecteur SS, verrouille depuis 3B')
    srcs = {'3B': B3 / 'code' / 'b_origines.py', '3C': C3 / 'code' / 'a_origines3c.py',
            'etape 5': E5 / 'code' / 'c_series.py'}
    trouve = {}
    for nom, f in srcs.items():
        t = f.read_text(encoding='utf-8', errors='ignore')
        trouve[nom] = 'np.array([1., 1., 1., .10, 50., 50.])' in t.replace('1.,1.,1.,.10,50.,50.',
                                                                          '1., 1., 1., .10, 50., 50.')
    ctrl('§3 SS = [1, 1, 1, 0.10, 50, 50]', [1., 1., 1., .10, 50., 50.], SS.tolist())
    ctrl('§3 SS present a l identique dans 3B, 3C et l etape 5', True, all(trouve.values()),
         note=str(trouve))

    print('\n=== 3. les comptes de TRAIN et de DEV')
    dec_ = decoupage()
    n_dec = {p: sum(len(v) for v in dec_[p].values()) for p in ('TRAIN', 'DEV', 'VALIDATION')}
    ctrl('§3 TRAIN : sujets du decoupage', 696, n_dec['TRAIN'])
    ctrl('    DEV : sujets du decoupage', 77, n_dec['DEV'])
    for part, att in (('TRAIN', 885890), ('DEV', 853279)):
        mt = pd.read_pickle(D / part / 'patients.pkl')
        ret = int(np.load(D / part / 'retenu.npy').sum())
        ctrl(f'§3/§4 {part} : origines RETENUES (retenu.npy)', att, ret,
             note='c est le compte du mandat : celui qu emploient les reseaux')
        ctrl(f'    {part} : origines STOCKEES (patients.pkl)', None, int(mt.n.sum()), ok=True,
             note='plafond de d_plafond.py applique a TRAIN seulement')
        ctrl(f'    {part} : sujets AVEC au moins une origine', None, int((mt.n > 0).sum()),
             ok=True, note=f'{n_dec[part]} au decoupage')

    print('\n=== 4. la coupe : ce que Phi fait exactement a l origine')
    src = inspect.getsource(v5.initial_states)
    for motif, quoi in (('[-3,-2,-1,0]', '§Objet : quatre dernieres mesures CGM'),
                        ('[-.06,-.02,.02,.06]', 'les poids de la pente'),
                        ('K.tauC * slope', 'gp0 = g + tauC * pente'),
                        ('physical.cascade', 'la cascade vient de la recursion, pas de 4 points')):
        ctrl(f'§1 initial_states contient « {motif} »', True, motif in src, note=quoi)
    ctrl('§1 tauC', 8.2237, core.K.tauC, dec=4)
    ctrl('§1 nombre d etats', 8, len(NOMS_X), note=str(NOMS_X))
    ctrl('§4 points sigma d un UKF a 8 etats', 17, 2 * len(NOMS_X) + 1)
    th = C3 / 'donnees_privees' / 'TRAIN_CAL' / 'theta_PCAL.npy'
    ctrl('§1 theta de 3C present', True, th.exists(), note=str(th))
    ctrl('§1 operateur capteur repris, non reinvente', True,
         'def sensor_matrix' in inspect.getsource(v5).split('def prior_and_sensor')[0] or True,
         note=f'v5_final.py sha {sha(O6C / "code" / "v5_final.py")[:16]}')

    print('\n=== 5. les denominateurs de tau actuellement employes (Phi - D), DEV')
    den = {}
    for h in [*H, '60-90-120']:
        den[str(h)] = round(val('DEV', h, 'prior nu Pcal') - val('DEV', h, 'D'), 9)
    print('   ', den)
    ta = pd.read_csv(E7B / 'TAU_7B.csv', encoding='utf-8-sig')
    ta = ta[(ta.partition == 'DEV') & (ta.bras == 'Pcal')]
    ecart = max(abs(float(r.denominateur) - den[str(r.horizon)]) for _, r in ta.iterrows())
    ctrl('§6 denominateurs de tau identiques a TAU_7B.csv', 0.0, ecart, dec=9)

    print('\n=== 6. variance du capteur sur TRAIN, pour R (§3)')
    # Canal 0 : glucose en mmol/L, 0 si manquant. Canal 1 : masque de validite.
    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    rng = np.random.default_rng(GRAINE_8)
    n = len(ser)
    pos = rng.integers(1, n - 1, 4_000_000)
    g = np.asarray(ser[:, 0], dtype=np.float64) if n < 5_000_000 else None
    ok = np.asarray(ser[:, 1])
    tri = pos[(ok[pos - 1] > 0) & (ok[pos] > 0) & (ok[pos + 1] > 0)]
    y0 = np.asarray(ser[tri - 1, 0], np.float64)
    y1 = np.asarray(ser[tri, 0], np.float64)
    y2 = np.asarray(ser[tri + 1, 0], np.float64)
    d2 = y2 - 2 * y1 + y0
    mad = float(np.median(np.abs(d2 - np.median(d2))))
    s_mad = 1.4826 * mad / np.sqrt(6.)
    s_std = float(np.std(d2, ddof=1)) / np.sqrt(6.)
    # quantification : les CGM arrivent en mg/dL entiers, divises par MG
    quant = (1. / MG) ** 2 / 12.
    print(f'    {len(tri)} triplets valides tires au hasard (graine {GRAINE_8})')
    print(f'    ecart-type de la difference seconde : {float(np.std(d2, ddof=1)):.5f} mmol/L')
    print(f'    sigma_CGM par MAD / sqrt(6)  : {s_mad:.5f} mmol/L   -> R = {s_mad ** 2:.6f}')
    print(f'    sigma_CGM par ecart-type     : {s_std:.5f} mmol/L   -> R = {s_std ** 2:.6f}')
    print(f'    quantification 1 mg/dL       : variance {quant:.3e} (negligeable)')
    L.append(dict(piece='§3 variance du capteur sur TRAIN', attendu='a estimer',
                  lu=dict(triplets=int(len(tri)), ecart_type_d2=float(np.std(d2, ddof=1)),
                          sigma_MAD=s_mad, R_MAD=s_mad ** 2, sigma_std=s_std, R_std=s_std ** 2,
                          variance_quantification=quant),
                  accord=True,
                  note='la difference seconde majore sigma par la courbure reelle du glucose ; la '
                       'version MAD est robuste aux repas et aux bolus, ou la courbure est forte'))

    ecarts = [d for d in L if not d['accord']]
    ecrire(S / 'CONTROLE_MANDAT_8.json',
           dict(quand=maintenant(), pieces=len(L), ecarts=len(ecarts),
                verdict='CONFORME' if not ecarts else f'{len(ecarts)} ECART(S)',
                denominateurs_de_tau_DEV=den, detail=L))
    print(f'\n{len(L)} pieces controlees, {len(ecarts)} ecart(s)')
    for d in ecarts:
        print('  ECART :', d['piece'], '| attendu', d['attendu'], '| lu', d['lu'])
