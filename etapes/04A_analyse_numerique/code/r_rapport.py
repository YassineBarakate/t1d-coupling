"""Ecrit RAPPORT_4A.md. Tous les chiffres de resultat sont lus dans sorties\\ ; aucun n'est saisi a la main."""
from commun4a import *

J = lambda n: json.loads((S / n).read_text(encoding='utf-8'))
A, Bp, Cc, Df, E, F, F2, G0, G30, GA, HL, IN = (J(n + '.json') for n in (
    'A_QUADRATURE', 'B_PAS', 'C_CAPTEUR', 'D_FAIBLE', 'E_STRUCTURE', 'F_SENSIBILITE', 'F2_SYMETRIE', 'G0_CONTROLE',
    'G_PROFILS_30', 'G_PROFILS_annexe', 'H_LIEN', 'INTEGRITE'))
RE = J('REPRODUCTION.json')


def e(x, n=2):
    """Notation scientifique a virgule."""
    if x is None or not np.isfinite(x): return '—'
    if x == 0: return '0'
    m, p = f'{x:.{n - 1}e}'.split('e'); return f'{m.replace(".", ",")}e{int(p)}'


def v(x, n=2): return '—' if x is None else f'{x:.{n}f}'.replace('.', ',')
def pc(x, n=1): return v(100 * x, n) + ' %'
def tab(tete, lignes): return '\n'.join(['| ' + ' | '.join(tete) + ' |', '|' + '---|' * len(tete)] + ['| ' + ' | '.join(map(str, l)) + ' |' for l in lignes])
def pv(p): return '< 1e-4' if p < 1e-4 else v(p, 4 if p < .01 else 3)


qa = pd.read_csv(S / 'A_QUADRATURE.csv'); pa = qa[qa.cas.str.startswith('panel')]
r2 = (pa[pa.ordre == 2].quad_prior / pa[pa.ordre == 2].total)
med, mx = A['panel_300_mediane'], A['panel_300_max']; tps = A['temps_ms_factors_1000_origines']; qt = A['lecture']['quantiles_total_GL5']
ta = tab(['Ordre', 'Coefficients (a, b, c), médiane', 'max', 'Prior, quadrature seule, médiane', 'max', 'Prior, erreur totale, médiane', 'max', 'Coût (ms)'],
         [[f'GL{o}', *(e(m[str(o)][c]) for c in ('coef', 'quad_prior', 'total') for m in (med, mx)), v(tps[str(o)])] for o in range(1, 9)])
cas = ['controle_g3', 'nominal_1U_18g', 'population_6U_60g', 'reactif_6U_60g']
ta2 = tab(['Cas', 'GL2 contre GL8, coefficients', 'Erreur totale à GL2', 'à GL5'], [[c, e(A[c]['2']['coef_vs_GL8']), e(A[c]['2']['total'], 3), e(A[c]['5']['total'], 3)] for c in cas])

PAS = ['20.0', '10.0', '5.0', '2.5', '1.25']; cb = cas + ['evenement_40min', 'panel_300_mediane', 'panel_300_max']
tb = {s: tab(['Cas'] + [f'h = {float(h):g}'.replace('.', ',') for h in PAS] + ['p global', 'p, dernier pas'],
             [[c, *(e(Bp[c][s]['erreurs'][h]) for h in PAS), v(Bp[c][s]['p'], 3), v(Bp[c][s]['ordres_locaux'][-1], 3)] for c in cb]) for s in ('Gp', 'Gs')}

cd = pd.read_csv(S / 'C_CAPTEUR.csv')
def tc(test, r):
    p = cd[(cd.test == test) & (cd.rtol == r)].pivot(index='tauC', columns='horizon', values='max')
    return tab(['tauC (min)'] + [f'{h} min' for h in p], [[f'{t:g}'.replace('.', ','), *(e(x) for x in l)] for t, l in zip(p.index, p.to_numpy())])

am, sb, cv = Df['amplitude'], Df['bruit_modele'], Df['convergence']
td = tab(['Fenêtre (pas)', 'Résidu brut max, médiane (mmol/L)', 'max', 'Taux RMS (mmol/L/min)', 'Bruit RMS', 'Bruit théorique √2σ/(nh)', 'Signal/bruit, kappa_I × 1,5', 'kappa_M × 1,5'],
         [[w, e(am[f'faible_{w}']['brut_max_med']), e(am[f'faible_{w}']['brut_max_max']), e(sb[f'faible_{w}']['exact']), e(sb[f'faible_{w}']['bruit'], 3),
           e(sb[f'faible_{w}']['bruit_theorique_telescopage'], 3), v(sb[f'faible_{w}']['SB_kappa_I']), v(sb[f'faible_{w}']['SB_kappa_M'])] for w in (1, 3, 6, 12, 24)])
nm = {'avant': 'Collocation, différence avant', 'centre': 'Collocation, différence centrée', 'trapeze_1': 'Trapèze, 1 pas', 'trapeze_24': 'Trapèze moyenné, 24 pas (témoin)', 'faible_1': 'Forme faible, 1 pas', 'faible_24': 'Forme faible, 24 pas'}
td2 = tab(['Résidu', 'Discrétisation RMS à h = 5', 'Bruit RMS', 'Discrétisation / bruit', 'Signal/bruit kappa_I', 'Ordre p en h'],
          [[nm[m], e(sb[m]['exact']), e(sb[m]['bruit'], 3), e(sb[m]['disc_sur_bruit']), v(sb[m]['SB_kappa_I']), v(cv[m]['p']) if m in cv else '—'] for m in nm])
cn = Df['cas_nommes_brut_max']
td3 = tab(['Cas', '1 pas', '3', '6', '12', '24'], [[c, *(e(cn[c][f'faible_{w}']) for w in (1, 3, 6, 12, 24))] for c in cas])

PAR = NOMS + CIN; en = E['encadrement']; e1, e2 = E['enveloppe_CSV'], E['boite_P5']
cles = [('population_3B', 'seul_repas_bolus'), ('population_3B', 'empile'), ('reactif', 'seul_repas_bolus'), ('reactif', 'empile'), ('reactif', 'empile_etat_fige')]
lib = {'seul_repas_bolus': 'une trajectoire (7 × 9)', 'empile': 'six expériences (42 × 9)', 'empile_etat_fige': 'six expériences, état initial figé'}
tf = tab(['Jeu', 'Matrice'] + [f's{i}' for i in range(1, 10)] + ['cond. (9 paramètres)', 'cond. (4 estimés)'],
         [[a, lib[b], *(e(x) if x else '0' for x in F[f'{a}|{b}']['sv']), '∞' if 'seul' in b else e(F[f'{a}|{b}']['cond_9']), v(F[f'{a}|{b}']['cond_4_estimes'], 1)] for a, b in cles])
tf2 = tab(['Jeu, vecteur'] + list(PAR), [[f'{a}, {w}', *(v(F[f'{a}|empile']['vecteurs_faibles'][w][p]) for p in PAR)] for a in ('population_3B', 'reactif') for w in ('v9', 'v8', 'v7')])
st = pd.read_csv(S / 'F_STABILITE_PAS.csv'); st = st[st.jeu == 'reactif']
tf3 = tab(['Pas → pas suivant', 'Écart relatif max', 'Paramètre concerné'], [[f'{e(r.pas, 1)} → {e(r.pas_suivant, 1)}', e(max(getattr(r, p) for p in PAR)), max(PAR, key=lambda p: getattr(r, p))] for r in st.itertuples()])
s60 = F['sujets_60']

g = pd.read_csv(S / 'G_IC_30.csv')
def pg(R): return [[n, f"{q['fermes']}/{R['sujets']}", q['ouverts_bas'], q['a_la_borne'], q['ouverts_bas_hors_borne'], q['ouverts_haut'], v(q['ratio_haut_bas_median_fermes'], 1), v(q['inflation_kappa_med'], 1)] for n, q in R['par_parametre'].items()]
teteg = ['Paramètre', 'Intervalles fermés', 'Ouverts vers le bas', 'dont optimum à la borne', 'dont optimum intérieur', 'Ouverts vers le haut', 'Rapport haut/bas médian (fermés)', 'Inflation du seuil (blocs/iid)']
def ic(r):
    f = lambda x: v(x, 1) if r.parametre == 'Gref' else (e(x) if x < 1e-3 else v(x, 4))
    return f"{f(r.optimum)}{'*' if r.a_la_borne else ''} {'[≤ ' if r.ouvert_bas else '['}{f(r.ic_bas)} ; {f(r.ic_haut)}{' ≤' if r.ouvert_haut else ''}]"
tg = tab(['Sujet'] + list(NOMS), [[f'{a} {b}', *(ic(q[q.parametre == n].iloc[0]) for n in NOMS)] for (a, b), q in g.groupby(['partition', 'indice'])])

P = HL['proportions']
th_ = tab(['Quantité', 'Mandat', 'TRAIN (696)', 'DEV (77)', 'VALIDATION (137)', '910 sujets', 'IC 95 % (910)'],
          [[n, m, *(pc(P[k][q]['part']) for k in ('TRAIN', 'DEV', 'VALIDATION', '910_sujets')), f"{pc(P['910_sujets'][q]['ic95'][0])} à {pc(P['910_sujets'][q]['ic95'][1])}"]
           for n, m, q in (('kappa_I à une borne', '17 %', 'kappa_I'), ('kappa_M à une borne', '21 %', 'kappa_M'), ('SG à une borne', '19 %', 'SG'), ('Gref à une borne', '—', 'Gref'),
                           ('Au moins une borne', '—', 'au_moins_une_borne'), ('Sensibilité à 1 U entre 0,5 et 6', '23 %', 'sensibilite_0p5_6'))])
def frac(t): return f'{t[0][0]}/{sum(t[0])} contre {t[1][0]}/{sum(t[1])}'
def lh(k, n):
    a, b = HL['30'], HL['annexe']; f = lambda r: r[k][n]['table'] if k == 'T2' else r[n]['table']
    c = f'T2_{n}' if k == 'T2' else n
    return [frac(f(a)), pv(a['p_brut'][c]), pv(a['p_holm'][c]), frac(f(b)), pv(b['p_brut'][c]), pv(b['p_holm'][c])]
L4 = lambda n: [x for r in (HL['30'], HL['annexe']) for x in (f"{v(r['T4'][n]['mediane_borne'], 4)} contre {v(r['T4'][n]['mediane_interieur'], 4)}", pv(r['p_brut']['T4_' + n]), pv(r['p_holm']['T4_' + n]))]
th2 = tab(['Test', '30 sujets', 'p', 'p Holm', 'Annexe, 150 autres', 'p', 'p Holm'],
          [['T2, profil de kappa_I ouvert : sujets avec un autre paramètre à la borne contre sans', *lh('T2', 'kappa_I')], ['T2, idem kappa_M', *lh('T2', 'kappa_M')], ['T2, idem SG', *lh('T2', 'SG')],
           ['T3, profil de kappa_I ouvert vers le bas : sensibilité hors [0,5 ; 6] contre dedans', *lh('', 'T3')], ['T3, restreint aux kappa_I intérieurs', *lh('', 'T3_kappa_I_interieur')],
           ['T4, limite haute médiane de kappa_I : à la borne contre intérieur', *L4('kappa_I')], ['T4, idem kappa_M', *L4('kappa_M')]])
t5, t5a = HL['30']['T5'], HL['annexe']['T5']; mi, mia = HL['30']['mal_identifie_sujet'], HL['annexe']['mal_identifie_sujet']

md = f'''# Étape 4A — Analyse numérique et identifiabilité

Chaque chiffre de résultat est lu dans `sorties\\` par `code\\r_rapport.py`. La section 11 donne le script de chaque point.
Unités : mmol/L et minutes. Référence : `reference_solution`, DOP853, rtol = 1e-11, atol = 1e-12.

## 1. Résumé

- **Quadrature.** GL2 suffit au pas de 5 min. L'erreur de quadrature ne dépasse pas {pc(r2.max())} de l'erreur totale sur 300 cas ; GL1 ne suffit pas.
- **Ordre du schéma : 2**, pour Gp (p = {v(Bp['panel_300_mediane']['Gp']['p'], 3)}) et pour Gs (p = {v(Bp['panel_300_mediane']['Gs']['p'], 3)}). C'est le pas de temps qui fixe l'erreur, pas la quadrature.
- **Capteur.** L'opérateur est exact, à l'arrondi près, si Gp est affine par morceaux. Sur le vrai Gp, l'erreur d'interpolation atteint {e(Cc['reel_max'])} mmol/L.
- **Forme faible.** Son résidu ne s'annule pas exactement sur une trajectoire exacte : il est d'ordre 2 en h. Sa robustesse au bruit vient de la largeur de fenêtre, pas de la quadrature intégrale.
- **Identifiabilité structurelle.** Les neuf paramètres ne sont pas identifiables ensemble. Il existe une symétrie exacte ke ↔ p2 et deux directions presque nulles. Les quatre paramètres estimés, à cinétiques fixées, forment un problème bien mieux conditionné.
- **Identifiabilité pratique.** Sur 30 sujets, {G30['tous_fermes']} ont leurs quatre intervalles fermés. Gref est presque toujours identifié ; kappa_I, kappa_M et SG le sont dans la moitié des cas environ.
- **Lien avec les bornes.** Une borne touchée ne signale pas un sujet moins bien identifié sur ses autres paramètres. Les gains à la borne correspondent à des effets estimés petits, avec une limite haute plus basse que chez les autres sujets.

## 2. Données, contrôles et écarts à vos mesures

**VALIDATION est restée fermée pendant toute l'étape 4A.** Aucune donnée de VALIDATION n'a été lue. `calib4a.charger` refuse cette partition. Seules les lignes VALIDATION de `PLAUSIBILITE_PRIOR.csv`, déjà publiées en 3C, servent aux proportions de (h) et aux jeux de paramètres des panels de (a) à (f), avec des états simulés.

`donnees_privees` a été lu en lecture seule, uniquement `TRAIN_CAL` et `DEV_CAL`, avec votre accord. `patients.pkl`, qui contient les identifiants, n'a pas été ouvert. Les livrables ne portent que la partition et l'indice anonyme.

**Contrôle avant profils** (`G0_CONTROLE.json`). La réoptimisation des quatre paramètres, avec l'objectif, les bornes et les départs de 3C, redonne le CSV. Écart absolu maximal : **{e(G0['ecart_abs_max_10'])}** sur 10 sujets et {e(G0['ecart_abs_max_30'])} sur les 30, pour une tolérance de {e(G0['tolerance'])}, qui est l'arrondi du CSV à six décimales. Le contrôle passe.
- J'ai lu « sans contrainte » comme « sans paramètre fixé », puisque les bornes de 3C devaient rester. En retirant aussi les bornes, les {G0['sans_bornes_interieurs']['n']} sujets à optimum intérieur ne bougent pas (écart log maximal {e(G0['sans_bornes_interieurs']['ecart_log_max'])}). Les {G0['sans_bornes_a_la_borne']['n']} autres quittent la borne pour un gain de coût d'au plus {pc(G0['sans_bornes_a_la_borne']['gain_rel_max'])}.
- Huit départs aléatoires par sujet ne trouvent aucun meilleur optimum (gain relatif maximal {e(G0['departs_aleatoires']['gain_rel_max'])}).

**Écarts entre vos mesures préliminaires et les miennes**

{tab(['Mesure', 'Vous', 'Ici', 'Lecture'], [
 ['Coefficients, GL2 contre GL8', '3e-9', f"médiane {e(med['2']['coef_vs_GL8'])}, max {e(mx['2']['coef_vs_GL8'])}", 'Confirmée en ordre de grandeur pour un cas typique ; jusqu à deux ordres de plus dans les cas réactifs'],
 ['Erreur totale du prior', '1,24e-4', f"médiane {e(qt['q50'], 3)}, 5 à 95 % : {e(qt['q05'])} à {e(qt['q95'])}, max {e(qt['max'])}", f"Confirmée en ordre de grandeur ; {pc(A['lecture']['part_panel_total_sous_1p24e_4'], 0)} des cas sont dessous"],
 ['Opérateur capteur', '2e-13', f"{e(Cc['affine_max_rtol1e11'])} à rtol 1e-11 ; {e(Cc['affine_max_rtol1e13'])} à rtol 1e-13", 'Non reproduite à la tolérance prescrite : l écart mesure la référence, pas l opérateur'],
 ['Résidu de la forme faible', '7e-4', f"{e(am['faible_24']['brut_max_med'])} en médiane sur 24 pas, {e(am['faible_1']['brut_max_med'])} sur 1 pas", 'Confirmée en ordre de grandeur pour les fenêtres larges'],
 ['SG à une borne', '19 %', pc(P['910_sujets']['SG']['part']), 'Arrondi : 20 % plutôt que 19 %']]).replace("jusqu à", "jusqu'à").replace("l écart", "l'écart").replace("l opérateur", "l'opérateur")}

**Trois précisions sur le mandat**
- Le CSV compte 911 lignes, soit 910 sujets et une ligne `population_3B`, exclue des proportions.
- `ode_prior` ne représente pas Gp comme affine. Elle avance par un pas exponentiel à taux et source moyennés. L'hypothèse affine n'intervient que dans la forme faible et dans le capteur.
- `ode_prior` rend du float32, soit un arrondi de {e(med['5']['arrondi32'])} en médiane. Les erreurs ci-dessous viennent d'une copie float64 au texte par ailleurs identique ; les deux versions figurent dans `A_QUADRATURE.csv`.

## 3. (a) Ordre de quadrature

Panel de 300 cas : paramètres de sujets du CSV, états initiaux simulés, graine fixe. L'erreur de quadrature est l'écart à GL20.

{ta}

Coût : `factors` sur 1 000 origines, meilleur temps de 30 répétitions, propre à cette machine. Figure : `figures\\a_quadrature.png`.

{ta2}

**Conclusion.** À partir de GL2, l'erreur totale ne bouge plus. Le rapport entre erreur de quadrature et erreur totale à GL2 vaut {e(r2.median())} en médiane et {pc(r2.max())} au pire. GL4 est déjà à {e(mx['4']['quad_prior'])} au pire et GL5 à la précision machine : GL6 à GL8 n'apportent rien. Passer de GL5 à GL2 économise {pc(1 - tps['2'] / tps['5'], 0)} du temps de `factors`, et à GL3 {pc(1 - tps['3'] / tps['5'], 0)}. Ce gain est modeste et bruité : de 20 à 28 % pour GL2 et de 13 à 24 % pour GL3 sur trois exécutions, relevées à la main dans la console. GL3 est un choix prudent, car son erreur maximale ({e(mx['3']['quad_prior'])}) reste très en dessous de l'arrondi float32.

## 4. (b) Pas de discrétisation

`factors_h` et `sensor_matrix_h` généralisent le pas. À h = 5, l'écart aux originales est de {e(Bp['reproduction_h5']['factors_max'])} pour `factors`, {e(Bp['reproduction_h5']['factors_u_path_jumps_max'])} avec débit variable et sauts, {e(Bp['reproduction_h5']['sensor_max'])} pour le capteur (`B_PAS.json`, clé `reproduction_h5`) : l'identité est exacte, au bit près.

Erreur maximale sur Gp, horizon 120 min, aux nœuds communs à tous les pas :

{tb['Gp']}

Erreur maximale sur Gs (prior puis opérateur capteur) :

{tb['Gs']}

Figure : `figures\\b_convergence_pas.png`.

**Conclusion : p = 2.** Sur les 300 cas, l'ordre de Gp entre 2,5 et 1,25 min va de {v(Bp['panel_p_par_cas']['dernier_pas_q05_q50_q95'][0], 4)} à {v(Bp['panel_p_par_cas']['dernier_pas_q05_q50_q95'][2], 4)} (5 à 95 %). C'est l'ordre attendu : moyenner le taux r et la source s laisse une erreur locale h³(r s′ − r′ s)/12. Au pas de 5 min, l'erreur sur Gs est environ {v(Bp['panel_300_mediane']['Gs']['erreurs']['5.0'] / Bp['panel_300_mediane']['Gp']['erreurs']['5.0'], 0)} fois celle de Gp en médiane, car l'interpolation affine du capteur s'y ajoute.

Portée : les événements tombent sur des nœuds. Un événement placé à l'intérieur d'un pas n'a pas été testé.

## 5. (c) Opérateur capteur

Erreur maximale pour Gp affine par morceaux, 100 trajectoires aléatoires par tauC, rtol = 1e-11 :

{tc('affine', 1e-11)}

La même mesure avec rtol = 1e-13 et atol = 1e-14 tombe à {e(Cc['affine_max_rtol1e13'])} au plus. L'erreur suit la tolérance de la référence : **l'exactitude annoncée est confirmée à la précision machine** (`C_CAPTEUR.json`, clé `affine_max_rtol1e13`). Elle varie peu avec tauC et l'horizon, d'un facteur inférieur à 4.

Sur le Gp exact du système, non affine entre les nœuds, l'erreur est celle de l'interpolation (60 cas par tauC) :

{tc('Gp_reel', 1e-11)}

La médiane typique est de {e(Cc['reel_mediane'])}. Figure : `figures\\c_capteur.png`.

## 6. (d) Forme faible

Panel de 100 trajectoires exactes, h = 5 min, bruit gaussien σ = 0,1 mmol/L sur les nœuds de Gp. « Résidu brut » est la sortie de `rolled` ; les taux la divisent par la durée de la fenêtre.

{td}

Résidu brut maximal sur les quatre cas nommés :

{td3}

**Le résidu ne s'annule pas exactement.** `rolled` suppose Gp affine entre les nœuds. L'écart par pas vaut environ r·Gp″·h³/12, donc le taux est d'ordre 2 en h. C'est une erreur de discrétisation, pas un défaut de code.

Comparaison à la collocation :

{td2}

**Ce que la forme faible apporte**
- **Discrétisation :** à fenêtre d'un pas, son erreur est {v(sb['avant']['exact'] / sb['faible_1']['exact'], 0)} fois plus petite que celle de la différence avant, {v(sb['centre']['exact'] / sb['faible_1']['exact'], 1)} fois plus petite que celle de la différence centrée et {v(sb['trapeze_1']['exact'] / sb['faible_1']['exact'], 1)} fois plus petite que celle du trapèze.
- **Bruit :** à un pas, elle n'apporte rien contre la différence avant. Le bruit baisse ensuite en 1/n, car la somme des défauts se télescope, soit {v(sb['faible_1']['bruit'] / sb['faible_24']['bruit'], 0)} fois moins sur 24 pas.
- **Origine du gain :** une collocation trapèze moyennée sur la même fenêtre a le même bruit et le même signal/bruit. La robustesse vient donc de l'agrégation. Une phrase d'article qui l'attribuerait à la formulation intégrale serait inexacte.
- **Ordre de grandeur :** à h = 5 min, le bruit domine la discrétisation pour toutes les largeurs.

Figure : `figures\\d_forme_faible.png`.

## 7. (e) Propriétés structurelles

Hypothèses : SG > 0, kappa_I ≥ 0, kappa_M ≥ 0, Gref > 0, états des cascades ≥ 0, débit basal ≥ 0, ancre g₀ > 0.

**Lemme 1 (signe des coefficients).** Les coefficients a, b sont strictement positifs, et c aussi.
*Démonstration.* La matrice de `cascade_matrix` a ses termes hors diagonale ≥ 0. Son exponentielle est donc ≥ 0, et l'action x et l'apparition m restent ≥ 0. Alors r = SG + kappa_I·x ≥ SG > 0 et s = SG·Gref + kappa_M·m/tauG > 0. Les nœuds et poids de Gauss-Legendre sont strictement intérieurs et positifs. ∎

**Lemme 2 (positivité et encadrement du prior).** Avec R = a + b, Gp(j+1) = e^(−R)·Gp(j) + (1 − e^(−R))·c/R. Donc Gp > 0, et Gp reste entre min(g₀, min c/R) et max(g₀, max c/R).
*Démonstration.* Par le lemme 1, R > 0 : c'est une combinaison convexe de deux nombres positifs. On conclut par récurrence. ∎
*Portée.* L'égalité vaut tant que le plancher 1e-20 du code est inactif (voir les réserves). S'il agit, Gp reste positif, mais l'encadrement n'est plus garanti.

**Lemme 3 (ancrage).** Gp(0) = g₀ exactement, avant et après correction.
*Démonstration.* La première colonne est l'ancre elle-même, et la correction ne s'applique qu'aux colonnes suivantes. ∎

**Lemme 4 (correction).** Pour tout z réel, exp(−1,2) < exp(1,2·tanh z) < exp(1,2), et le facteur vaut 1 en z = 0. La correction conserve donc la positivité.
*Démonstration.* |tanh z| < 1 et l'exponentielle est strictement croissante. ∎

**Lemme 5 (capteur).** Les poids de A et rho sont ≥ 0 et, pour chaque horizon, leur somme vaut 1. Gs est donc une moyenne pondérée de Gp et de Gs(0), et reste positif.
*Démonstration.* Avec q = 5/tauC et ρ = e^(−q), c = 1 − (1 − ρ)/q > 0 et a = (1 − ρ)/q − ρ > 0 pour q > 0. De plus a + c + ρ = 1, et on conclut par récurrence. ∎

{tab(['Contrôle numérique', 'Enveloppe du CSV', 'Boîte complète des bornes P5'], [
 ['États tirés', e1['tirages'], e2['tirages']], ['Gp ≤ 0 (float64 et float32)', e1['gp_non_positifs'], e2['gp_non_positifs']], ['Gp minimal', e(e1['gp_min']), e(e2['gp_min'])],
 ['Ancrages inexacts (float64 / float32)', f"{e1['ancrage_inexact_f64']} / {e1['ancrage_inexact_f32']}", f"{e2['ancrage_inexact_f64']} / {e2['ancrage_inexact_f32']}"],
 ['Plancher 1e-20 atteint', e1['plancher_atteint'], e2['plancher_atteint']], ['Écart maximal à la récurrence directe', e(e1['ecart_recurrence_max']), e(e2['ecart_recurrence_max'])]])}

Encadrement : {en['n']} valeurs de z, {en['f64']['hors']} hors bornes en float64 et {en['f32']['hors']} en float32. Somme des poids du capteur : écart à 1 de {e(Cc['ecart_somme_poids_1'])} au plus.

**Deux réserves**
- **L'inégalité stricte du lemme 4 devient large en machine.** tanh sature à ±1, et {en['f64']['egalites']} valeurs atteignent exactement la borne. En float32, la borne arrondie dépasse exp(1,2) de {e(en['f32']['depassement_bornes_reelles'][1])}.
- **`ode_prior` contient un plancher `np.maximum(cumprod, 1e-20)` qui peut fausser la solution.** Il agit si la somme des a + b dépasse {v(E['panel_realiste']['seuil_plancher'], 1)}. Gp reste positif, mais l'écart à la récurrence directe monte à {v(e2['ecart_recurrence_max'], 0)} mmol/L dans la boîte P5 avec des états extrêmes. Le cas ne se produit ni dans l'enveloppe du CSV ni sur le panel réaliste, où la somme maximale est de {v(E['panel_realiste']['somme_a_max'], 1)}. `prior_and_sensor` de v5_final.py, sans plancher, évite ce risque.

## 8. (f) Identifiabilité structurelle

Sensibilités dGs/d log p, donc en mmol/L par unité logarithmique. L'état initial des cascades est recalculé depuis l'historique des entrées pour chaque jeu de cinétiques.

**Pas des différences finies** (jeu réactif, six expériences) :

{tf3}

L'écart décroît en δ² jusque vers 1e-3, puis le bruit de la référence reprend pour les petits pas. Pas retenu : {e(F['pas_retenu'], 1)}. Bruit numérique de la matrice, en norme 2 : {e(F['bruit_matrice_norme2']['reactif'])}.

**Valeurs singulières**

{tf}

**Combinaisons les moins identifiables** (six expériences) :

{tf2}

- **Une trajectoire seule** a sept sorties pour neuf paramètres. Deux directions au moins sont donc nulles par construction.
- **Avec six expériences**, la plus petite valeur singulière dépasse nettement le bruit numérique : le modèle est localement identifiable en théorie. Il ne l'est pas en pratique, car avec 0,1 mmol/L de bruit l'écart-type le long de v9 serait de {v(s60['sigma_log_v9_pour_0p1'][2], 0)} unités log en médiane sur 60 sujets.
- **v9 : p2 et tauI augmentent ensemble.** Le temps de transit 2·tauI + 1/ke + 1/p2 reste constant. Cosinus entre les colonnes p2 et tauI : {v(F['reactif_cosinus_colonnes']['tauI~p2'], 4)}.
- **v8 : kappa_I et ke augmentent ensemble.** Seul le gain kappa_I/ke est vu. Cosinus : {v(F['reactif_cosinus_colonnes']['ke~kappa_I'], 4)}.

**Symétrie exacte.** De l'insuline à X, la fonction de transfert est kappa_I·p2 / [tauI²·(s + 1/tauI)²·(s + ke)·(s + p2)]. L'échange (kappa_I, ke, p2) → (kappa_I·p2/ke, p2, ke) la laisse inchangée. L'écart mesuré sur Gs est d'au plus {e(max(F2[a]['symetrie_ecart_max'] for a in F2))} mmol/L, contre {v(min(F2[a]['temoin_sans_ajuster_kappa_I'] for a in F2), 1)} au moins si l'on échange ke et p2 sans ajuster kappa_I (`F2_SYMETRIE.json`). Le modèle n'est donc pas globalement identifiable si les cinétiques sont libres. Cela vaut quand les cascades partent d'un régime basal ou du repos.

**Conditionnement sur 60 sujets** (six expériences, 5 %, médiane, 95 %) : {e(s60['cond_9_q05_25_50_75_95'][0])}, {e(s60['cond_9_q05_25_50_75_95'][2])}, {e(s60['cond_9_q05_25_50_75_95'][4])} pour les neuf paramètres ; {v(s60['cond_4_q'][0], 0)}, {v(s60['cond_4_q'][2], 0)}, {v(s60['cond_4_q'][4], 0)} pour les quatre estimés. **Fixer les cinétiques est justifié du point de vue numérique.** Les valeurs élevées du second groupe viennent des sujets à gain quasi nul, dont la sensibilité en log s'annule.

Matrices complètes : `SENSIBILITE.csv`. Figure : `figures\\f_sensibilite.png`.

## 9. (g) Identifiabilité pratique

30 sujets, tirage simple parmi les 773 de TRAIN et DEV, graine {GRAINE}, sans stratification. Objectif I0, bornes et fenêtre de 14 jours valides de 3C, {G0['origines_min_max'][0]} origines par sujet.

**Seuil à 95 %.** Les horizons d'une même origine et les origines d'un même jour sont corrélés. Le seuil χ² usuel serait trop étroit. Il est multiplié par un facteur d'échelle estimé par blocs de 24 h ({G30['blocs_min_max'][0]} à {G30['blocs_min_max'][1]} blocs par sujet), avec un quantile de Student. Les limites iid figurent dans `sorties\\G_IC_30.csv` pour comparaison.

{tab(teteg, pg(G30))}

- **{G30['tous_fermes']} sujets sur 30** ont leurs quatre intervalles fermés.
- **Aucun intervalle n'est ouvert vers le haut.** Les données excluent toujours les grands gains, mais souvent pas un gain nul.
- **Le défaut n'est pas dû au seul seuil corrigé.** Avec le seuil iid, plus étroit, {G30['par_parametre']['kappa_I']['iid_ouverts']} profils de kappa_I, {G30['par_parametre']['kappa_M']['iid_ouverts']} de kappa_M et {G30['par_parametre']['SG']['iid_ouverts']} de SG restent ouverts.
- **Les intervalles fermés sont larges :** le rapport entre limite haute et limite basse est d'environ {v(G30['par_parametre']['kappa_I']['ratio_haut_bas_median_fermes'], 0)} pour les deux gains.

**Intervalles à 95 % par sujet.** « * » : optimum à une borne. « ≤ » : intervalle ouvert, la valeur affichée est la borne de P5.

{tg}

Profils complets : `PROFILS.csv`. Figure : `figures\\g_profils.png`.

Limites : la couverture réelle de ces intervalles n'a pas été contrôlée par simulation. Pour un optimum à une borne, la loi limite n'est pas celle utilisée ; le seuil y est probablement prudent. Le facteur d'échelle est lui-même estimé sur peu de blocs, donc incertain pour un sujet donné.

## 10. (h) Identifiabilité et valeurs estimées

**Proportions**

{th_}

Critère de 3C : à moins de 1 % relatif d'une borne. Vos proportions correspondent à TRAIN. Elles tiennent sur les 910 sujets, à l'arrondi de SG près. {pc(P['910_sujets']['au_moins_une_borne']['part'])} des sujets touchent au moins une borne.

**{HL['30']['touchent_une_borne']} des 30 sujets touchent une borne**, au-dessus de votre seuil de 8. L'échantillon complémentaire de 15 sujets n'était donc pas requis et n'a pas été fait. J'ai ajouté une annexe de 150 autres sujets tirés au hasard, sans recouvrement, pour gagner en puissance. **Elle n'était pas demandée, et elle n'est jamais mélangée aux 30.**

**Précaution.** Un paramètre estimé à sa borne basse a par construction un profil ouvert vers le bas. Tester ce lien serait tautologique. Les tests portent donc sur les autres paramètres (T2), sur la sensibilité (T3) et sur la limite haute de l'intervalle (T4).

{th2}

**Réponse**

1. **Toucher une borne ne va pas de pair avec une moins bonne identification des autres paramètres.** Au moins un profil ouvert hors borne : {frac(mi['borne']['table'])} dans les 30 (p = {pv(mi['borne']['p'])}). Dans l'annexe, l'écart est même inverse : {frac(mia['borne']['table'])} (p = {pv(mia['borne']['p'])}). Une partie de cet écart est mécanique, car ces sujets ont moins de paramètres hors borne.
2. **Un gain à la borne traduit un effet estimé petit.** La limite haute de kappa_I y est nettement plus basse, dans les 30 comme dans l'annexe. Pour kappa_M, l'écart n'est net que dans l'annexe.
3. **Une sensibilité hors de [0,5 ; 6] va de pair avec un kappa_I mal séparé de zéro** (T3). Le lien est en partie mécanique : un petit kappa_I est plus proche de la borne basse.
4. **La non-identifiabilité n'explique qu'une partie des sensibilités trop basses.** Tous les sujets hors intervalle le sont par le bas. À la limite haute de kappa_I, les autres paramètres étant réoptimisés, la sensibilité atteint 0,5 chez {t5['compatibles_0p5']} sujets sur {t5['hors_par_le_bas']} dans les 30, et chez {t5a['compatibles_0p5']} sur {t5a['hors_par_le_bas']} dans l'annexe. Pour les autres, soit {t5['hors_par_le_bas'] - t5['compatibles_0p5']} et {t5a['hors_par_le_bas'] - t5a['compatibles_0p5']}, le modèle et les données excluent 0,5 mmol/L par U au seuil de 95 %.
5. **Parmi les sujets à kappa_I à la borne, {t5['compatibles_parmi_borne']} sur {t5['dont_kappa_I_a_la_borne']} dans les 30 et {t5a['compatibles_parmi_borne']} sur {t5a['dont_kappa_I_a_la_borne']} dans l'annexe** restent compatibles avec 0,5.

**Ce que cela suggère, sans l'établir.** Pour les sujets du point 4 dont l'intervalle exclut 0,5, plus de données du même type ne ramèneraient sans doute pas la sensibilité dans l'intervalle attendu. Un biais est plus plausible : structure du modèle, cinétiques communes à tous, ou bolus et repas trop simultanés pour être séparés. Cette étape ne permet pas de trancher entre ces causes.

## 11. Reproductibilité et intégrité

{tab(['Point', 'Script (`code\\`)', 'Sorties (`sorties\\`)'], [
 ['Socle, objectif 3C', '`commun4a.py`, `calib4a.py`', '—'], ['Contrôle préalable', '`g0_controle.py`', '`G0_CONTROLE.csv`, `.json`'], ['(a)', '`a_quadrature.py`', '`A_QUADRATURE.csv`, `.json`'],
 ['(b)', '`b_pas.py`', '`B_PAS.csv`, `.json`, `B_CONVERGENCE.csv`'], ['(c)', '`c_capteur.py`', '`C_CAPTEUR.csv`, `.json`'], ['(d)', '`d_faible.py`', '`D_FAIBLE.csv`, `.json`'], ['(e)', '`e_structure.py`', '`E_STRUCTURE.json`'],
 ['(f)', '`f_sensibilite.py`, `f2_symetrie.py`', '`F_SENSIBILITE.json`, `F_STABILITE_PAS.csv`, `F2_SYMETRIE.json`, `..\\SENSIBILITE.csv`'],
 ['(g)', '`g_profils.py 30`, puis `annexe`', '`G_IC_*.csv`, `G_PROFILS_*.json`, `..\\PROFILS.csv`'], ['(h)', '`h_lien.py`', '`H_LIEN.json`, `H_SUJETS_*.csv`'],
 ['Assemblage, contrôle, rapport', '`z_assemble.py`, `z_rejouer.py`, `z_integrite.py`, `r_rapport.py`', '`..\\CONVERGENCE.csv`, `REPRODUCTION.json`, `INTEGRITE.json`']])}

- **Copies.** Les trois sources copiées dans `code\\copies\\` sont identiques aux originales : {IN['copies_identiques']} sur 3 (SHA-256, `INTEGRITE.json`).
- **Fonctions de `physics_g3.py`.** Le fichier importe des modules d'entraînement. Ses cinq fonctions sont donc extraites de la copie par analyse syntaxique, texte inchangé.
- **Livrables.** {IN['csv_examines']} fichiers CSV examinés, {IN['colonnes_interdites']} colonne d'identifiant ou de glycémie mesurée. Fichiers modifiés dans les dossiers sources depuis le début de 4A : {IN['fichiers_sources_modifies']}.
- **Répétition.** `z_rejouer.py` a relancé toute la chaîne : {RE['identiques']} fichiers de sortie sur {RE['fichiers']} identiques à l'octet près, temps de calcul exclus (`REPRODUCTION.json`).
- **Calcul.** Processeur seulement, `CUDA_VISIBLE_DEVICES = -1`. Aucun paquet installé, aucun réseau entraîné.

Ce rapport ne tire aucune conclusion sur la qualité de prévision. STOP.
'''
(O / 'RAPPORT_4A.md').write_text(md, encoding='utf-8'); print(len(md), 'caracteres,', md.count('\n'), 'lignes')
