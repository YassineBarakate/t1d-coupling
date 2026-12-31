import acces
ko=0
for c in ['CGM','insulin','bolus','basal','carbs','is_test','age','weight']:
    try: acces.lire_test(['id',c]); ko+=1; print('LU !',c)
    except acces.TestScelle: pass
try: acces.lire_test([]); ko+=1
except acces.TestScelle: pass
# aucun autre script ne doit ouvrir test.parquet directement
import glob,re
# toute lecture parquet hors acces.py doit viser acces.TRAIN
MOTIF=re.compile(r'(ParquetFile|read_schema|read_table|read_parquet|read_metadata|dataset|open|memory_map)\((?!acces\.TRAIN)[^)\n]*(parquet|TEST)|acces\.TEST\b|_ouvre\(')
for x in ['pq.read_table(r"C:/x/test.parquet")','pd.read_parquet("test.parquet")','pq.ParquetFile(acces.TEST)','acces._ouvre(chemin,())']: ko+=not MOTIF.search(x)
for f in glob.glob('*.py'):
    if f in('acces.py','test_scelle.py'): continue
    t=open(f,encoding='utf-8-sig').read()
    if MOTIF.search(t): ko+=1; print('ouverture directe dans',f)
print('SCELLE TEST :', 'PASS' if ko==0 else 'FAIL')
