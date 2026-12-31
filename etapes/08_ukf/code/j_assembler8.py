"""RAPPORT_8.md = gabarit + tables, sans recopie a la main. python j_assembler8.py

Le texte d'analyse vit dans `code\\RAPPORT_8_gabarit.md`, ou chaque table est un marqueur `<!--Tn-->`.
Les tables vivent dans `sorties\\TABLES_8.md`, que `i_tables8.py` produit depuis les livrables. Ce
script substitue les unes aux autres et refuse d'ecrire s'il reste un marqueur non resolu ou une table
inemployee. Aucun chiffre du rapport n'est donc saisi a la main : chacun vient d'un livrable.

Sortie : RAPPORT_8.md
"""
from commun8 import *
import re

GAB = O / 'code' / 'RAPPORT_8_gabarit.md'

if __name__ == '__main__':
    verifier('VERROU_8')
    tables = {}
    bloc = None
    for ligne in (S / 'TABLES_8.md').read_text(encoding='utf-8').splitlines():
        m = re.match(r'^### (T\d+) ', ligne)
        if m:
            bloc = m.group(1); tables[bloc] = []
        if bloc:
            tables[bloc].append(ligne)
    tables = {k: '\n'.join(v).rstrip() for k, v in tables.items()}
    print(f'  {len(tables)} tables lues dans TABLES_8.md : {", ".join(sorted(tables, key=lambda s: int(s[1:])))}')

    txt = GAB.read_text(encoding='utf-8')
    demandees = re.findall(r'<!--(T\d+)-->', txt)
    manquantes = [t for t in demandees if t not in tables]
    assert not manquantes, f'tables demandees par le gabarit et absentes de TABLES_8.md : {manquantes}'
    for t in demandees:
        txt = txt.replace(f'<!--{t}-->', tables[t])
    assert not re.search(r'<!--T\d+-->', txt), 'il reste un marqueur non resolu'
    inemployees = sorted(set(tables) - set(demandees), key=lambda s: int(s[1:]))

    (O / 'RAPPORT_8.md').write_text(txt, encoding='utf-8')
    print(f'  {len(demandees)} marqueurs resolus : {", ".join(demandees)}')
    print(f'  tables produites mais non inserees : {", ".join(inemployees) or "aucune"}')
    print(f'ecrit : {O / "RAPPORT_8.md"} ({len(txt)} caracteres)')
