"""Imprime, un par un, TOUS les chiffres cites par RAPPORT_6B.md, avec le fichier d'ou ils viennent.

python h_chiffres6b.py

Ecrit hors verrou, apres le preenregistrement : ne calcule rien, ne fait que relire les sorties des
scripts verrouilles et les mettre en regard. Chaque ligne imprimee porte sa source, de sorte que
chaque chiffre du rapport soit reproductible sans relancer un calcul.
"""
import os
from commun6b import *

COUT_3C = 0.010715          # cout de donnees median du prior de 3C, cite par RAPPORT_PHASE_1_6.md


def mes(etiq):
    f = S / f'MESURES_{etiq}.json'
    return lire(f) if f.exists() else None


def cal(part, r):
    f = S / f'CALIBRATION_SGFIXE_{part}_r{r:g}.json'
    return lire(f) if f.exists() else None


def rec(etiq):
    f = S / f'RECALCUL_{etiq}.json'
    return lire(f) if f.exists() else None


def titre(t):
    print()
    print('=' * 100)
    print(t)
    print('=' * 100)


def dire(libelle, valeur, source, fmt='%.6f'):
    v = '-' if valeur is None else (fmt % valeur if isinstance(valeur, float) else str(valeur))
    print('  %-52s %18s   %s' % (libelle, v, source))


if __name__ == '__main__':
    p = verifier_6b('PROTOCOLE_6B')
    print('verrou PROTOCOLE_6B verifie, empreinte', (V / 'PROTOCOLE_6B.sha256').read_text().strip())

    # ---------------------------------------------------------------- 1. conduite du recalibrage
    titre('1. CONDUITE DU RECALIBRAGE  (sorties/CALIBRATION_SGFIXE_*.json)')
    print('  %-12s %7s %9s %7s %7s %7s %9s %11s' %
          ('partition', 'sujets', 'secondes', 'replis', 'nfev50', 'nfev90', 'au budget', 'cout donnees'))
    for part in PARTS:
        for r in (1., 10., 100.):
            c = cal(part, r)
            if c is None:
                continue
            print('  %-12s %7d %9.1f %7d %7d %7d %9d %11.8f   r=%g' %
                  (part, c['sujets'], c['secondes'], c['replis'], c['nfev_median'],
                   c['nfev_q90'], c['nfev_au_budget'], c['cout_donnees_median'], r))

    # ---------------------------------------------------------------- 2. regle de choix du poids
    titre('2. REGLE DE CHOIX DU POIDS  (condition 1 sur TRAIN, seuil 0,95)')
    print('  enonce :', p['regle_du_poids']['enonce'])
    principal = None
    for r in p['regle_du_poids']['ordre_d_examen']:
        m = mes(f'sg_fixe_r{r:g}')
        if m is None:
            dire(f'r = {r:g}', None, 'MESURE ABSENTE')
            continue
        v = m['par_partition'][REF]['part_ordre_respecte_tol']
        ok = v >= p['conditions']['1']['seuil']
        if ok and principal is None:
            principal = r
        dire(f'r = {r:g} : part respectant l ordre a 1e-3', v,
             ('SATISFAIT' if ok else 'echoue') + f'   MESURES_sg_fixe_r{r:g}.json')
    print('  -> poids principal designe par la regle :', principal)

    # phase 1, pour comparaison : la prediction du mandat etait qu un poids plus faible suffirait
    titre('2 bis. MEME CONDITION, PHASE 1 (SG libre), pour confronter la prediction du mandat')
    for r in (1., 10., 100.):
        m = mes(f'sg_libre_r{r:g}')
        if m:
            dire(f'r = {r:g}, SG libre', m['par_partition'][REF]['part_ordre_respecte_tol'],
                 f'MESURES_sg_libre_r{r:g}.json')

    if principal is None:
        print('\naucun poids principal : le rapport conclut NO-GO sur la condition 1.')
        raise SystemExit(0)

    tag = f'sg_fixe_r{principal:g}'

    # ---------------------------------------------------------------- 3. les cinq conditions
    titre(f'3. LES CINQ CONDITIONS, poids principal r = {principal:g}  ({tag})')
    j = lire(O / 'JUGEMENT_6B.json') if (O / 'JUGEMENT_6B.json').exists() else None
    for part in PARTS:
        m = mes(tag)
        b = m['par_partition'].get(part) if m else None
        if b is None:
            print(f'  -- {part} : non mesuree')
            continue
        d = b['distributions']
        print(f'  -- {part} ({b["sujets"]} sujets)')
        dire('1  ordre a 1e-3, seuil >= 0,95', b['part_ordre_respecte_tol'], f'MESURES_{tag}.json')
        dire('2  sensibilite dans [0,5 ; 6], seuil >= 0,90',
             b['part_sensibilite_dans_0p5_6'], f'MESURES_{tag}.json')
        dire('3  kappa_I a une borne, seuil < 0,10', b['part_a_la_borne']['kappa_I'], '')
        dire('3  kappa_M a une borne, seuil < 0,10', b['part_a_la_borne']['kappa_M'], '')
        dire('4  Gref a une borne, seuil < 0,10', b['part_a_la_borne']['Gref'], '')
        dire('4bis Gref median, dans [5 ; 12]', b['Gref']['mediane'], '')
        dire('4bis part de Gref dans [4 ; 16], seuil >= 0,90', b['Gref']['part_dans_4_16'], '')
        dire('4bis part au-dessus de 16', b['Gref']['part_au_dessus_16'], '')
        dire('5  reponse mediane a 50 g, 120 min, dans [1,7 ; 6,8]',
             d['glucides_50g_a_120min']['mediane'], '')
    if j:
        print('  verdict de e_verdict6b.py :', j['verdict'],
              '| conditions en echec :', j.get('conditions_en_echec'), '  JUGEMENT_6B.json')

    # ---------------------------------------------------------------- 4. tableau comparatif
    titre('4. LES SEPT COLONNES, sur TRAIN  (PLAUSIBILITE_SG_FIXE_6B.csv)')
    COLS = ('sans_contrainte', 'sg_libre_r1', 'sg_libre_r10', 'sg_libre_r100',
            'sg_fixe_r1', 'sg_fixe_r10', 'sg_fixe_r100')
    print('  %-16s %9s %9s %9s %8s %8s %8s %9s %8s %9s %9s' %
          ('colonne', 'ordre1e-3', 'sens_part', 'sens_med', 'kI_b', 'kM_b', 'SG_b',
           'Gref_med', 'G_4_16', '50g_120', '1U_120'))
    for e in COLS:
        m = mes(e)
        if m is None or REF not in m['par_partition']:
            print('  %-16s ABSENTE' % e)
            continue
        b = m['par_partition'][REF]
        d = b['distributions']
        print('  %-16s %9.4f %9.4f %9.4f %8.4f %8.4f %8.4f %9.4f %8.4f %9.4f %9.4f' %
              (e, b['part_ordre_respecte_tol'], b['part_sensibilite_dans_0p5_6'],
               d['sensibilite_1U']['mediane'], b['part_a_la_borne']['kappa_I'],
               b['part_a_la_borne']['kappa_M'], b['part_a_la_borne']['SG'],
               b['Gref']['mediane'], b['Gref']['part_dans_4_16'],
               d['glucides_50g_a_120min']['mediane'], d['insuline_1U_a_120min']['mediane']))

    titre('4 bis. REPONSES SIGNEES AUX TROIS INSTANTS, sur TRAIN')
    for e in COLS:
        m = mes(e)
        if m is None or REF not in m['par_partition']:
            continue
        d = m['par_partition'][REF]['distributions']
        print('  %-16s 50 g : %7.4f %7.4f %7.4f   |  1 U : %8.4f %8.4f %8.4f' %
              (e, d['glucides_50g_a_60min']['mediane'], d['glucides_50g_a_90min']['mediane'],
               d['glucides_50g_a_120min']['mediane'], d['insuline_1U_a_60min']['mediane'],
               d['insuline_1U_a_90min']['mediane'], d['insuline_1U_a_120min']['mediane']))

    titre('4 ter. DEFAUT D ORDRE ET DISPERSION DE Gref, sur TRAIN')
    for e in COLS:
        m = mes(e)
        if m is None or REF not in m['par_partition']:
            continue
        b = m['par_partition'][REF]
        d = b['distributions']
        print('  %-16s defaut median %9.3e  max %9.3e  |  Gref q1 %7.4f  med %7.4f  q3 %7.4f'
              '  max %8.4f  |  part even. %8.4f' %
              (e, d['defaut_ordre']['mediane'], d['defaut_ordre']['max'], d['Gref']['q1'],
               d['Gref']['mediane'], d['Gref']['q3'], d['Gref']['max'],
               b['mediane_part_evenements']))

    titre('4 quater. SENSIBILITE A 1 U : etendue, sur TRAIN')
    for e in COLS:
        m = mes(e)
        if m is None or REF not in m['par_partition']:
            continue
        s = m['par_partition'][REF]['distributions']['sensibilite_1U']
        print('  %-16s min %8.4f  q1 %8.4f  med %8.4f  q3 %8.4f  max %8.4f' %
              (e, s['min'], s['q1'], s['mediane'], s['q3'], s['max']))

    # ---------------------------------------------------------------- 5. cout d ajustement
    titre('5. COUT D AJUSTEMENT AUX DONNEES, en facteur du prior de 3C (rapporte, sans seuil)')
    dire('3C, cout de donnees median', COUT_3C, 'RAPPORT_PHASE_1_6.md')
    for r in (1., 10., 100.):
        c = cal('TRAIN', r)
        if c:
            dire(f'SG fixe, r = {r:g}', c['cout_donnees_median'],
                 'facteur x%.2f   CALIBRATION_SGFIXE_TRAIN_r%g.json'
                 % (c['cout_donnees_median'] / COUT_3C, r))
    print('  pour memoire, phase 1 (SG libre, r = 100) : 0,050249, facteur x4,69'
          '   RAPPORT_PHASE_1_6.md')

    # ---------------------------------------------------------------- 6. recalculs independants
    titre('6. RECALCULS INDEPENDANTS  (sorties/RECALCUL_*.json)')
    for e in ('sans_contrainte', 'sg_fixe_r1', 'sg_fixe_r10', 'sg_fixe_r100'):
        k = rec(e)
        if k is None:
            print('  %-16s ABSENT' % e)
            continue
        ps = k['ecart_par_sujet']
        print('  %-16s %-10s  ecart median/max sur les medianes %9.3e'
              '  |  par sujet : max %9.3e, lignes > 1e-9 : %d  |  parametres identiques : %s' %
              (e, k['verdict'], k['ecart_maximal'],
               k['ecart_maximal_par_sujet'],
               sum(v['au_dessus_de_1e_9'] for v in ps.values() if isinstance(v, dict)),
               ps['parametres_identiques']))

    # ---------------------------------------------------------------- 7. integrite
    titre('7. INTEGRITE')
    import hashlib
    cj = lire(V / 'CORRECTIONS_APRES_VERROU_6B.json') if (V / 'CORRECTIONS_APRES_VERROU_6B.json').exists() else None
    corr = {c['fichier']: c for c in (cj['corrections'] if cj else [])}
    for n, h in sorted(p['code_sha256'].items()):
        f = O / 'code' / n
        a = sha(f) if f.exists() else None
        if a == h:
            etat = 'identique au verrou'
        elif n in corr and corr[n].get('sha256_apres_correction') == a:
            etat = 'correction CONSIGNEE'
        else:
            etat = '*** ECART NON CONSIGNE ***'
        print('  %-30s %s' % (n, etat))
    try:
        dec = decoupage()                      # leve si l empreinte ne correspond plus
        print('  DECOUPAGE_3B_LOCK : INTACT, effectifs',
              {q: len(dec['partitions'][q]) if isinstance(dec.get('partitions', {}).get(q), list)
               else dec.get('effectifs', {}).get(q) for q in PARTS})
    except AssertionError as e:
        print('  DECOUPAGE_3B_LOCK : *** ECART ***', e)
    for n in ('v3_core.py', 'v5_final.py'):
        a = O / 'code' / n
        b = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2')) / n
        print('  %-30s %s' % (n + ', source de reference',
                              'identique' if sha(a) == sha(b) else '*** MODIFIE ***'))
