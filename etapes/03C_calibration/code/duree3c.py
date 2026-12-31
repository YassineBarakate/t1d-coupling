"""Une epoque par bras, dans un dossier temporaire. Ecrit sorties\\DUREE_3C.json."""
from modeles3c import *
import tempfile, shutil, time

if __name__ == '__main__':
    lr = verrou_3b('TAUX_LOCK')['taux']
    d = Path(tempfile.mkdtemp(dir=S))
    r = {}
    t0 = time.perf_counter()
    for prior, bras in (('calibre', ('D2', 'Pcal', 'Pcal0')), ('M', ('M',))):
        J = Jeu('TRAIN', prior, avec_q=('Pcal' in bras))
        E = Jeu('DEV', prior, False)
        for b in bras:
            a = time.perf_counter()
            entrainer(J, E, b, 149, lr, d / b, stop=1)
            r[b] = time.perf_counter() - a
            print(b, round(r[b], 1), 's', flush=True)
        del J, E
        torch.cuda.empty_cache()
    vram = torch.cuda.max_memory_allocated() / 2 ** 20
    charge_s = time.perf_counter() - t0 - sum(r.values())
    tot = (sum(r.values()) / len(r)) * EPOCHS * len(BRAS) * len(SEEDS) + charge_s
    out = dict(date=maintenant(), secondes_par_epoque={b: round(v, 2) for b, v in r.items()},
               secondes_chargement=round(charge_s, 1), reseaux=len(BRAS) * len(SEEDS), epoques=EPOCHS,
               total_h=tot / 3600, VRAM_Mio=vram, taux=lr, origines_TRAIN=int(len(charge('TRAIN', 'pat'))),
               origines_DEV=int(len(charge('DEV', 'pat'))))
    (S / 'DUREE_3C.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    shutil.rmtree(d)
    print(json.dumps(out, ensure_ascii=False, indent=1))
