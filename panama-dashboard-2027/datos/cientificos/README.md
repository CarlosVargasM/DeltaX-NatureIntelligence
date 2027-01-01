# Tablas científicas

**`especies_por_registrar.csv`** Especies que faltan por registrar, estimador Chao1.

- Tipo: estimación. 66 filas.
- Período: Registros hasta 2026; consulta del 1 de enero de 2027.
- Fuente: GBIF, consulta del 1 de enero de 2027.
- Calidad: Intervalo del 95 % del estimador Chao1.
- Licencia: Cálculo de DeltaX sobre registros CC0, CC BY y CC BY-NC.
- Actualización: Semestral.

## Cómo se usan

`consumo/habitat.py` arma el informe que recibe `habitatContext()` de `territory-taxon.mjs`.

Cada tabla está una sola vez en GitHub. `metadatos.json` trae las unidades de cada columna. Ninguna es una medición certificada en terreno.
