"""Estructura de la vegetación y especies que faltan por registrar, en el informe que recibe habitatContext() de territory-taxon.mjs.
  python habitat.py PA-PNM-01 SALIDA.json
La estructura viene del láser GEDI de la NASA. Las especies esperadas son un mínimo estadístico (Chao1) sobre los registros de GBIF: no son un censo."""
import csv,gzip,hashlib,io,json,os,sys
from urllib.request import urlopen
# Una sola copia de cada tabla, en su repositorio responsable. El catálogo de DeltaX-MRV dice dónde está y cuál es su SHA-256.
CATALOGO=os.environ.get('DELTAX_CATALOGO','https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/panama-dashboard-2027/consumo/catalogo.json')
def _baja(u):
    with urlopen(u,timeout=120) as r: return r.read()
def tabla(nombre,territorio=None):
    a=next((x for x in json.loads(_baja(CATALOGO))['archivos'] if x.get('tabla')==nombre),None)
    if a is None: raise KeyError(f'{nombre} no está en el catálogo')
    b=_baja(a['url'])
    if hashlib.sha256(b).hexdigest()!=a['sha256']: raise ValueError('SHA-256 distinto: '+a['url'])
    if a['ruta'].endswith('.gz'): b=gzip.decompress(b)
    return [{k:v or None for k,v in r.items()} for r in csv.DictReader(io.StringIO(b.decode())) if territorio in(None,r['territorio'])]
PAIS={'PA':'Panamá','SV':'El Salvador'}
def informe(territorio):
    n=lambda v:None if v is None else float(v); e=[dict(tipo='estructura',indicador=r['indicador'],valor=n(r['media']),margen_95=n(r['margen_95']),puntos=int(float(r['puntos']))) for r in tabla('indicadores_territorio',territorio)]
    s=[dict(tipo='especies',grupo=r['grupo'],registradas=int(r['vistas']),esperadas_minimo=int(r['estimadas_minimo']),rango=[int(r['bajo']),int(r['alto'])],completo_pct=float(r['completo_pct'])) for r in tabla('especies_por_registrar',territorio)]
    if not e+s: raise SystemExit(f'{territorio}: sin puntos láser de calidad ni registros suficientes')
    return dict(territory=territorio,country=PAIS[territorio[:2]],kind='estimación',sources=['NASA GEDI L2A, L2B y L4A','GBIF, consulta del 1 de enero de 2027'],rows=e+s)
if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit(__doc__)
    i=informe(sys.argv[1])
    with open(sys.argv[2],'x',encoding='utf-8') as h: json.dump(i,h,ensure_ascii=False,indent=1)
    print(len(i['rows']),'filas')
