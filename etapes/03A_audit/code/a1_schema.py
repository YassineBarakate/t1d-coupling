import acces, json, pyarrow.parquet as pq
for q in ('train','test'):
    print(q, acces.forme(q))
a=acces.schema('train'); b=acces.schema('test')
print('schemas identiques', a==b)
for n,t in a: print(' ',n,'|',t)
if a!=b: print('TEST seulement/differents', [x for x in b if x not in a], [x for x in a if x not in b])
md=pq.read_schema(acces.TRAIN).metadata or {}
print('cles metadonnees', [k.decode() for k in md])
for k,v in md.items():
    if k!=b'pandas' and k!=b'ARROW:schema': print(k, v[:1500])
if b'pandas' in md:
    p=json.loads(md[b'pandas']); print('index', p.get('index_columns'), 'attrs', str(p.get('attributes'))[:1500])
print('createur', pq.ParquetFile(acces.TRAIN).metadata.created_by)
