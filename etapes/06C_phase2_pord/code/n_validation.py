"""Phase 3 : ouverture UNIQUE de VALIDATION. python n_validation.py ouvrir | VALIDATION | tableaux

AUCUN REENTRAINEMENT, et ce n est pas un raccourci. entrainer() (modeles5.py) ne calcule de gradient que
sur J, qui est TRAIN : lignes 275-278, perte(J, ...) puis backward() puis opt.step(). DEV n intervient
qu a la ligne 280, mard_patient(E, prevoir(E, net)), qui ne fait que noter le score pour retenir la
meilleure epoque. Les poids de meilleur.pt sont donc deja ceux d un reseau entraine sur TRAIN ENTIER
(885 890 origines retenues, toute la partition) a l epoque fixee sur DEV. Un reentrainement redonnerait
les memes bits : c est ce que le test de reprise de la phase 0 a montre. 3B a procede de meme
(evaluer.py : 'ouvrir' fige les empreintes, puis 'VALIDATION' evalue, sans reentrainer).

ouvrir     : verifie le verrou de phase 2, les empreintes du code et des 24 reseaux finaux, puis ecrit
             le verrou OUVERTURE_VALIDATION_5. verrou() refuse une seconde ecriture : l ouverture est unique.
VALIDATION : construit la partition si besoin, evalue, ecrit les previsions brutes et VALIDATION_5.csv.
tableaux   : reconstruit VALIDATION_5.csv depuis les metriques par sujet deja ecrites, sans inference.

Par horizon : MARD, MAE, RMSE, biais, MARD sous 3,9 et au-dessus de 10 mmol/L, persistance, et les
proportions de sujets sous les seuils de 7 % et de 12 %, qui sont DESCRIPTIFS et n ont servi a regler
quoi que ce soit.
"""
from commun5 import *
from modeles5 import *
from i_evaluer import metriques
import sys, subprocess

SEUILS = ((30, 7.0), (60, 12.0))   # horizon en minutes, seuil de MARD en % ; jamais optimises


def configurations():
    p = verifier('PROTOCOLE_5_PHASE2')
    return p, [(b, int(r['nt']), int(r['w'])) for r in p['regimes'] for b in ('D', 'Pcal')]


def empreintes(cfg):
    m = {}
    for bras, nt, w in cfg:
        for s in SEEDS:
            rd = M / bras / f'{nt}_{w}' / str(s)
            f = lire(rd / 'fini.json')
            assert sha(rd / 'meilleur.pt') == f['sha_meilleur'], f'empreinte changee : {rd}'
            m[f'{bras}|{nt}|{w}|{s}'] = f['sha_meilleur']
    return m


def tableaux(X, k, norig):
    """X[(bras, nt, w, graine)][mesure] = (sujets, 7) -> VALIDATION_5.csv."""
    L = []
    for (bras, nt, w, s), d in X.items():
        for j, h in [*enumerate(H), ('long', '60-90-120')]:
            ligne = dict(bras=bras, nt=nt, w=w, graine=s, horizon=str(h), sujets=k, origines=norig,
                         **{c: round(float(np.nanmean(v[:, 4:7] if j == 'long' else v[:, j])), 9)
                            for c, v in d.items()})
            for hs, seuil in SEUILS:
                ligne[f'sujets_sous_{seuil:g}pct_a_{hs}min'] = round(
                    100 * float(np.nanmean(d['MARD'][:, H.index(hs)] <= seuil)), 2)
            L.append(ligne)
    T = pd.DataFrame(L)
    mes = ['MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper'] + \
          [c for c in T.columns if c.startswith('sujets_sous_')]
    moy = T[T.bras != 'persistance'].groupby(['bras', 'nt', 'w', 'horizon'])[mes].mean().reset_index()
    moy['graine'] = 'moyenne'; moy['sujets'] = k; moy['origines'] = norig
    R = pd.concat([T, moy], ignore_index=True).sort_values(['bras', 'nt', 'w', 'horizon', 'graine'])
    R.to_csv(O / 'VALIDATION_5.csv', index=False, encoding='utf-8-sig')
    print(R[R.graine == 'moyenne'].to_string(index=False))
    print()
    print(T[T.bras == 'persistance'].to_string(index=False))
    return R


if __name__ == '__main__':
    a = sys.argv[1]
    p, cfg = configurations()

    if a == 'ouvrir':
        # ---- le code doit etre celui du verrou, ou une correction consignee
        jc = V / 'CORRECTIONS_APRES_VERROU.json'
        cor = lire(jc)['corrections'] if jc.exists() else []
        ecarts = []
        for n, h in p['code_sha256'].items():
            k = sha(O / 'code' / n)
            if k == h:
                continue
            c = [x for x in cor if x['fichier'] == n and x['sha256_apres_correction'] == k]
            assert c, f'code modifie hors consignation : {n}'
            ecarts.append(dict(fichier=n, sha_verrou=h, sha_courant=k, nature=c[-1]['nature']))
        m = empreintes(cfg)
        assert len(m) == len(cfg) * len(SEEDS), 'reseaux manquants'
        assert not (D / 'VALIDATION').exists(), 'VALIDATION deja construite avant l ouverture'
        print(verrou('OUVERTURE_VALIDATION_5', dict(
            date=maintenant(), regle='ouverture unique',
            reentrainement='aucun : les poids ne dependent que de TRAIN, voir l en-tete de n_validation.py',
            configurations=[f'{b} {nt}/{w}' for b, nt, w in cfg], graines=list(SEEDS),
            modeles_sha256=m, corrections_de_code_consignees=ecarts,
            seuils_descriptifs={f'{h} min': s for h, s in SEUILS},
            rappel='VALIDATION a deja ete ouverte en 3B et en 3C ; ce n est pas une confirmation '
                   'independante. Une confirmation propre exigera test.parquet, qui reste scelle.')))

    elif a == 'VALIDATION':
        ouv = verifier('OUVERTURE_VALIDATION_5')
        assert empreintes(cfg) == ouv['modeles_sha256'], 'les reseaux ont change depuis l ouverture'
        if not (D / 'VALIDATION' / 'patients.pkl').exists():
            print('--- construction de la partition VALIDATION', flush=True)
            r = subprocess.run([sys.executable, '-B', 'c_series.py', 'VALIDATION'], cwd=str(O / 'code'))
            assert r.returncode == 0, 'echec de c_series.py VALIDATION'
        # VALIDATION n est PAS plafonnee, comme DEV en 3B, en 3C et ici : une partition d evaluation est
        # lue en entier. d_plafond.py ne plafonne que TRAIN et n est pas rejoue, car il reecrirait
        # TRAIN\\retenu.npy et rallongerait DENSITE_ORIGINES.csv. Le masque est donc pose ici.
        fr = D / 'VALIDATION' / 'retenu.npy'
        if not fr.exists():
            np.save(fr, np.ones(len(np.load(D / 'VALIDATION' / 'pat.npy')), bool))
            print('masque retenu.npy : toutes les origines de VALIDATION, sans plafond', flush=True)

        E = Jeu('VALIDATION', 2016, avec_q=False)
        mt = pd.read_pickle(D / 'VALIDATION' / 'patients.pkl'); k = len(mt)
        y = E.y.cpu().numpy(); pat = E.pat
        rep = D / 'previsions_VALIDATION'; rep.mkdir(exist_ok=True)
        np.save(rep / 'cibles.npy', y.astype(np.float32)); np.save(rep / 'sujets.npy', pat)

        X = {}
        for bras, nt, w in cfg:
            E.set_nt(nt)
            for s in SEEDS:
                rd = M / bras / f'{nt}_{w}' / str(s)
                net = creer(bras, nt, w, s, E.c.shape[1])
                net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=DEV, weights_only=True))
                pr = prevoir(E, net).cpu().numpy()
                np.save(rep / f'{bras}_{nt}_{w}_{s}.npy', pr.astype(np.float32))
                X[(bras, nt, w, s)] = metriques(pr, y, pat, k)
                print(f'{bras:5s} {nt:5d} {w:4d} graine={s} fait', flush=True)
                del net
        pr = np.repeat(E.g0.cpu().numpy()[:, None], 7, 1)
        np.save(rep / 'persistance_0_0_0.npy', pr.astype(np.float32))
        X[('persistance', 0, 0, 0)] = metriques(pr, y, pat, k)
        np.savez_compressed(D / 'VALIDATION' / 'metriques_sujets.npz',
                            **{f'{b}|{nt}|{w}|{s}|{q}': v for (b, nt, w, s), d in X.items()
                               for q, v in d.items()})
        tableaux(X, k, int(mt.n.sum()))

    elif a == 'tableaux':
        Z = np.load(D / 'VALIDATION' / 'metriques_sujets.npz')
        X = {}
        for key in Z.files:
            b, nt, w, s, q = key.split('|')
            X.setdefault((b, int(nt), int(w), int(s)), {})[q] = Z[key]
        mt = pd.read_pickle(D / 'VALIDATION' / 'patients.pkl')
        tableaux(X, len(mt), int(mt.n.sum()))

    else:
        raise SystemExit('usage : n_validation.py ouvrir | VALIDATION | tableaux')
