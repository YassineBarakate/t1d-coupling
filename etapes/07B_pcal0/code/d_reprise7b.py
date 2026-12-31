"""Reproduction AU BIT d'une epoque de 6C sous modeles7b.py. python d_reprise7b.py

Controle 2.1 du mandat : « Rejoue une epoque de Pcal|149 et une de D|149 sous modeles7b.py et compare
a leur fini.json de 6C : obs, phys, les 7 MARD de DEV, DEV_long. Exige : 0,000e+00 partout. lambda
n'agit que sur la perte, donc la passe avant doit etre identique ; si elle ne l'est pas, le regime a
derive et tu arretes. »

Les deux reseaux sont rejoues DANS LEUR PROPRE CONFIGURATION DE 6C, et c'est le point :
  * D|149    : lambda = 0, avec_q = False ;
  * Pcal|149 : lambda = 0,003, avec_q = True — seul moyen que `phys` soit non nul et reproduise son
               historique. LAM['Pcal'] n'est PAS modifie par l'etape 7B ; Pcal0 est un bras NOUVEAU,
               ajoute a cote, et c'est pour cela que ce controle peut encore porter sur Pcal.

Aucun reseau n'est ecrit : l'entrainement se fait dans un dossier temporaire, efface ensuite.

Sortie : sorties\\REPRISE_6C_SOUS_7B.json
"""
from commun7b import *
import modeles7b as M
import shutil
import sys
import torch


def une_epoque(bras, graine, racine):
    """Une epoque, exactement comme entrainer() la ferait, et l'historique qu'elle produit."""
    E = M.Jeu('DEV', NT, avec_q=False, sel=M.selection_dev(), serie_gpu=True, bras=bras)
    J = M.Jeu('TRAIN', NT, avec_q=(M.LAM[bras] > 0), bras=bras)
    net, hist = M.entrainer(J, E, bras, NT, W, graine, M.taux(), racine, stop=1)
    del J, E, net
    torch.cuda.empty_cache()
    return hist[0]


if __name__ == '__main__':
    verrous_bien_places()
    der = lire(S / 'DERIVATION_MODELES_7B.json')
    assert sha(O / 'code' / 'modeles7b.py') == der['sha256_destination'], 'modeles7b.py a change'
    print(f'  modeles7b.py : {der["sha256_destination"][:16]} | taux {M.taux()} | '
          f'LAM {M.LAM}')

    tmp = P / 'reprise_tmp'
    if tmp.exists():
        shutil.rmtree(tmp)
    R = []
    for bras in ('D', 'Pcal'):
        att = lire(O6C / 'modeles' / bras / f'{NT}_{W}' / '149' / 'fini.json')['hist'][0]
        obt = une_epoque(bras, 149, tmp / bras)
        e = dict(bras=bras, graine=149, lambda_employe=M.LAM[bras], avec_q=bool(M.LAM[bras] > 0),
                 obs_6C=att['obs'], obs_7B=obt['obs'], ecart_obs=abs(att['obs'] - obt['obs']),
                 phys_6C=att['phys'], phys_7B=obt['phys'], ecart_phys=abs(att['phys'] - obt['phys']),
                 DEV_6C=att['DEV'], DEV_7B=obt['DEV'],
                 ecart_DEV=float(np.max(np.abs(np.array(att['DEV']) - np.array(obt['DEV'])))),
                 DEV_long_6C=att['DEV_long'], DEV_long_7B=obt['DEV_long'],
                 ecart_DEV_long=abs(att['DEV_long'] - obt['DEV_long']))
        e['identique'] = bool(e['ecart_obs'] == 0 and e['ecart_phys'] == 0
                              and e['ecart_DEV'] == 0 and e['ecart_DEV_long'] == 0)
        R.append(e)
        print(f'  {bras:5s} graine 149, epoque 1, lambda = {M.LAM[bras]} : obs '
              f'{e["ecart_obs"]:.3e}  phys {e["ecart_phys"]:.3e}  DEV {e["ecart_DEV"]:.3e}  '
              f'DEV_long {e["ecart_DEV_long"]:.3e}  -> '
              f'{"IDENTIQUE" if e["identique"] else "DIFFERENT"}', flush=True)
    if tmp.exists():
        shutil.rmtree(tmp)
    verdict = 'REGIME INCHANGE' if all(x['identique'] for x in R) else 'REGIME DEVIE'
    print()
    print('VERDICT :', verdict)
    ecrire(S / 'REPRISE_6C_SOUS_7B.json',
           dict(quand=maintenant(), verdict=verdict,
                regle='mandat 7B, §2.1 : si ce controle echoue, arreter avant d entrainer',
                compare='obs, phys, les 7 MARD du sous-echantillon de DEV, et DEV_long, a l epoque 1, '
                        'contre fini.json de 6C',
                configuration='chaque reseau est rejoue dans SA configuration de 6C : D a lambda = 0 '
                              'et Pcal a lambda = 0,003 avec avec_q = True. LAM["Pcal"] n est pas '
                              'modifie par l etape 7B ; Pcal0 est un bras nouveau ajoute a cote.',
                modeles7b_sha256=der['sha256_destination'],
                reseaux=R))
    if verdict != 'REGIME INCHANGE':
        sys.exit(1)
