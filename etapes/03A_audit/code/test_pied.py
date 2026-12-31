import acces,time,pyarrow.parquet as pq
f=acces.fichier_train(); m=f.metadata; o=pq.ParquetFile(acces.TRAIN).metadata
print('lignes',m.num_rows==o.num_rows,'groupes',m.num_row_groups==o.num_row_groups,'schema',f.schema_arrow.equals(pq.read_schema(acces.TRAIN)))
bad=n=0
for g in (0,100,250,400,502):
    t=time.time(); x=f.read_row_group(g); assert x.num_rows==m.row_group(g).num_rows
    for c in range(37):
        k=m.row_group(g).column(c); st=k.statistics; assert k.path_in_schema==x.column_names[c]
        if st is not None and st.has_null_count: n+=1; bad+=st.null_count!=x.column(c).null_count
print('ecarts de nuls',bad,'sur',n,'| dernier groupe',round(time.time()-t,2),'s')
y=acces.lire_test(['id']); print('test lignes',y.num_rows==acces.forme('test')['lignes'])
print('stats TEST retirees',acces.stats_test_absentes())
