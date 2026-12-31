"""Reproduction AU BIT d'une epoque de 6C sous modeles7.py. python d_reprise7.py

Regle d'integrite du mandat, §6 : « Reproduction au bit d'une epoque d'un reseau de 6C avant la
campagne, comme en 6C, pour prouver que le regime n'a pas bouge. Si ce controle echoue, arrete avant
d'entrainer. »

Deux reseaux sont rejoues, une epoque chacun :
  * D|149    : il exerce la tete et la sortie que Pin reprend, et lambda = 0 ;
  * Pcal|149 : il exerce le chemin du prior et le terme physique, que les substitutions 2 a 5 ont
               touche de pres.
Les quatre grandeurs de l'historique de 6C sont comparees a l'identique : la perte d'observation
`obs`, le terme physique `phys`, les sept MARD sur le sous-echantillon de DEV, et `DEV_long`.
L'ecart doit etre EXACTEMENT nul : ce sont les memes donnees, la meme graine, le meme code.

Aucun reseau n'est ecrit : l'entrainement se fait dans un dossier temporaire, efface ensuite.

Sortie : sorties\\REPRISE_6C_SOUS_7.json
"""
from commun7 import *
import modeles7 as M
import shutil, sys, torch


def une_epoque(bras, graine, racine):
    """Une epoque, exactement comme entrainer() la ferait, et l'historique qu'elle produit."""
    E = M.Jeu('DEV', NT, avec_q=False, sel=M.selection_dev(), serie_gpu=True,
              bras=('Pord' if bras == 'Pord' else bras))
    J = M.Jeu('TRAIN', NT, avec_q=(M.LAM[bras] > 0), bras=bras)
    net, hist = M.entrainer(J, E, bras, NT, W, graine, M.taux(), racine, stop=1)
    del J, E, net; torch.cuda.empty_cache()
    return hist[0]


if __name__ == '__main__':
    tmp = P / 'reprise_tmp'
    if tmp.exists():
        shutil.rmtree(tmp)
    R = []
    for bras in ('D', 'Pcal'):
        att = lire(O6C / 'modeles' / bras / f'{NT}_{W}' / '149' / 'fini.json')['hist'][0]
        obt = une_epoque(bras, 149, tmp / bras)
        e = dict(bras=bras, graine=149,
                 obs_6C=att['obs'], obs_7=obt['obs'], ecart_obs=abs(att['obs'] - obt['obs']),
                 phys_6C=att['phys'], phys_7=obt['phys'], ecart_phys=abs(att['phys'] - obt['phys']),
                 DEV_6C=att['DEV'], DEV_7=obt['DEV'],
                 ecart_DEV=float(np.max(np.abs(np.array(att['DEV']) - np.array(obt['DEV'])))),
                 DEV_long_6C=att['DEV_long'], DEV_long_7=obt['DEV_long'],
                 ecart_DEV_long=abs(att['DEV_long'] - obt['DEV_long']))
        e['identique'] = bool(e['ecart_obs'] == 0 and e['ecart_phys'] == 0
                              and e['ecart_DEV'] == 0 and e['ecart_DEV_long'] == 0)
        R.append(e)
        print(f'  {bras:5s} graine 149, epoque 1 : obs {e["ecart_obs"]:.3e}  phys '
              f'{e["ecart_phys"]:.3e}  DEV {e["ecart_DEV"]:.3e}  DEV_long '
              f'{e["ecart_DEV_long"]:.3e}  -> {"IDENTIQUE" if e["identique"] else "DIFFERENT"}',
              flush=True)
    if tmp.exists():
        shutil.rmtree(tmp)
    verdict = 'REGIME INCHANGE' if all(x['identique'] for x in R) else 'REGIME DEVIE'
    print()
    print('VERDICT :', verdict)
    ecrire(S / 'REPRISE_6C_SOUS_7.json',
           dict(quand=maintenant(), verdict=verdict,
                regle='mandat 7, §6 : si ce controle echoue, arreter avant d entrainer',
                compare='obs, phys, les 7 MARD du sous-echantillon de DEV, et DEV_long, '
                        'a l epoque 1, contre fini.json de 6C',
                reseaux=R))
    if verdict != 'REGIME INCHANGE':
        sys.exit(1)
