"""Partage de l'exces de Pcal sur D entre lambda et le couplage. python k_partage7b.py

LA FORMULE EST CELLE DU VERROU, ecrite avant tout entrainement, et n'est pas renegociee ici :

    part de lambda   = (MARD_Pcal - X) / exces
    part du couplage = (X - MARD_D)   / exces

ou X est la MARD de Pcal0 sur 60-90-120 et `exces` la CONSTANTE declaree dans
CONTRASTES_PREVUS_7B.json (DEV 0,46250325 ; VALIDATION 0,557278753 point de MARD), verifiee aux neuf
decimales contre RESULTATS_7.csv et VALIDATION_7.csv. AUCUNE TRONCATURE : une part negative ou
superieure a 100 % est un resultat, pas une erreur.

DEUX PROPAGATIONS, et le mandant a tranche laquelle porte le verdict, CONTRE la proposition de
l'assistant, le 2026-12-27 :
  (i)  DENOMINATEUR FIXE, part_lambda(s) = (Pcal_s - X_s) / exces -> PORTE LE VERDICT. L'IC vient
       alors de la seule dispersion de Pcal0 entre graines, qui est ce qu'on veut mesurer.
  (ii) denominateur apparie, part_lambda(s) = (Pcal_s - X_s) / (Pcal_s - D_s) -> rapportee A COTE,
       avec ses douze valeurs par graine visibles. Ecartee pour le PROBLEME DE FIELLER : sur DEV les
       douze Pcal_s - D_s vont de -0,029329 (graine 829) a +0,850500 (graine 101), donc le
       denominateur traverse zero et une seule graine suffit a rendre l'IC inutilisable.

La lecture (A / C / B / D) vient de `lecture_du_partage`, dont le code source est inscrit au verrou,
et ne depend QUE de la part de lambda ponctuelle. Le contraste 1 est rapporte separement par
i_contrastes7b.py : il n'est la condition d'aucune lecture.

Sortie : PARTAGE_LAMBDA_7B.json
"""
from commun7b import *
from stat6c import verifier_identite
from scipy import stats
import inspect


def mard_long(part):
    """MARD sur 60-90-120 par graine et par bras, DEFINITION DE g_evaluer : nanmean sur la tranche
    (sujets x 3 horizons) de la matrice par sujet. C'est celle que RESULTATS_*.csv rapporte."""
    garde_validation_7b(part)
    out = {}
    for b in ('D', 'Pcal', 'Pcal0'):
        Z = np.load(P / part / f'mard_sujets_{b}.npz')
        out[b] = {int(c.split('|')[3]): float(np.nanmean(Z[c][:, LONG])) for c in Z.files}
        assert sorted(out[b]) == sorted(GRAINES), f'{part}/{b} : graines manquantes'
    return out


def student(v):
    v = np.asarray(v, float); n = len(v)
    m = float(v.mean()); sd = float(v.std(ddof=1)); se = sd / np.sqrt(n)
    tc = float(stats.t.ppf(.975, n - 1))
    return dict(n=n, moyenne=m, ecart_type=sd, IC_bas=m - tc * se, IC_haut=m + tc * se)


if __name__ == '__main__':
    p = verifier('PROTOCOLE_7B'); verifier_identite(); verrous_bien_places()
    prev = lire(V / 'CONTRASTES_PREVUS_7B.json')
    assert sha(V / 'CONTRASTES_PREVUS_7B.json') == p['contrastes_sha256'], 'les contrastes ont change'
    code_verrou = prev['lectures']['code']
    code_vivant = inspect.getsource(lecture_du_partage)
    assert code_verrou == code_vivant, 'la regle de lecture a change depuis le verrou'
    print('regle de lecture : identique au verrou, au caractere pres')

    out = dict(quand=maintenant(), formule=prev['partage']['formule'],
               troncature=prev['partage']['troncature'],
               IC_principal=prev['partage']['IC_principal'],
               IC_secondaire=prev['partage']['IC_secondaire'],
               regle_de_lecture=dict(code=code_vivant, source='verrous\\CONTRASTES_PREVUS_7B.json'),
               partitions={})

    for part in ('DEV', 'VALIDATION'):
        try:
            m = mard_long(part)
        except ValidationFermee as e:
            print(f'  {part} : {e}')
            continue
        exces = EXCES[part]
        att = prev['partage']['exces_en_points_de_MARD'][part]
        assert abs(exces - att) < 5e-10, f'{part} : exces {exces} contre {att} au verrou'
        gr = sorted(GRAINES)
        D_s = np.array([m['D'][s] for s in gr]); P_s = np.array([m['Pcal'][s] for s in gr])
        X_s = np.array([m['Pcal0'][s] for s in gr])
        MD, MP, MX = float(D_s.mean()), float(P_s.mean()), float(X_s.mean())

        # --- controle : les deux moyennes de reference doivent redonner l exces declare
        ctrl = dict(MARD_D=round(MD, 9), MARD_Pcal=round(MP, 9), MARD_Pcal0=round(MX, 9),
                    exces_recalcule=round(MP - MD, 9), exces_du_verrou=round(exces, 9),
                    ecart=round((MP - MD) - exces, 11))
        ctrl['concorde'] = bool(abs(ctrl['ecart']) < 5e-9)
        print(f'--- {part} : D {MD:.9f} | Pcal {MP:.9f} | Pcal0 {MX:.9f} | exces recalcule '
              f'{MP - MD:.9f} contre {exces:.9f} ({"concorde" if ctrl["concorde"] else "ECART"})')

        pl = (MP - MX) / exces; pc = (MX - MD) / exces
        i_s = (P_s - X_s) / exces                                  # (i) denominateur fixe
        with np.errstate(divide='ignore', invalid='ignore'):
            ii_s = (P_s - X_s) / (P_s - D_s)                       # (ii) denominateur apparie
        si, sii = student(i_s), student(ii_s)
        lect = lecture_du_partage(pl)

        out['partitions'][part] = dict(
            controle=ctrl,
            exces_en_points=round(exces, 9),
            ponctuel=dict(part_lambda=round(pl, 6), part_couplage=round(pc, 6),
                          somme=round(pl + pc, 12),
                          points_lambda=round(MP - MX, 9), points_couplage=round(MX - MD, 9)),
            IC_i_denominateur_fixe=dict(
                porte_le_verdict=True,
                moyenne=round(si['moyenne'], 6), ecart_type=round(si['ecart_type'], 6),
                IC95=[round(si['IC_bas'], 6), round(si['IC_haut'], 6)],
                par_graine={str(s): round(float(v), 6) for s, v in zip(gr, i_s)},
                note='la moyenne des douze vaut exactement la part ponctuelle, par linearite'),
            IC_ii_denominateur_apparie=dict(
                porte_le_verdict=False,
                moyenne=round(sii['moyenne'], 6), ecart_type=round(sii['ecart_type'], 6),
                IC95=[round(sii['IC_bas'], 6), round(sii['IC_haut'], 6)],
                par_graine={str(s): round(float(v), 6) for s, v in zip(gr, ii_s)},
                denominateur_par_graine={str(s): round(float(v), 6) for s, v in zip(gr, P_s - D_s)},
                denominateurs_negatifs=[str(s) for s, v in zip(gr, P_s - D_s) if v < 0],
                pourquoi_ecarte=prev['partage']['IC_secondaire']['pourquoi_ecarte']),
            MARD_par_graine={b: {str(s): round(m[b][s], 9) for s in gr} for b in ('D', 'Pcal', 'Pcal0')},
            lecture=dict(laquelle=lect, texte=prev['lectures'][lect],
                         decidee_par='la part de lambda ponctuelle, et elle seule'))

        print(f'    part de lambda {100 * pl:.2f} %, part du couplage {100 * pc:.2f} %, somme '
              f'{100 * (pl + pc):.6f} %')
        print(f'    (i)  denominateur fixe    : moyenne {100 * si["moyenne"]:.2f} %, IC 95 % '
              f'[{100 * si["IC_bas"]:.2f} ; {100 * si["IC_haut"]:.2f}]  <- PORTE LE VERDICT')
        print(f'    (ii) denominateur apparie : moyenne {100 * sii["moyenne"]:.2f} %, IC 95 % '
              f'[{100 * sii["IC_bas"]:.2f} ; {100 * sii["IC_haut"]:.2f}]  (Fieller, ecartee)')
        print(f'    denominateurs negatifs en (ii) : '
              f'{[s for s, v in zip(gr, P_s - D_s) if v < 0] or "aucun"}')
        print(f'    LECTURE : {lect} — {prev["lectures"][lect]}')

    f = O / 'PARTAGE_LAMBDA_7B.json'
    if f.exists():                      # un second passage n ecrase pas la partition deja ecrite
        anc = lire(f)
        for c, v in anc.get('partitions', {}).items():
            out['partitions'].setdefault(c, v)
    ecrire(f, out)
    print(f'\necrit : {f}')
