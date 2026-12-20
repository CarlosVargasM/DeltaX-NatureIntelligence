import {parsePubPlant,searchPubPlant,fetchPubPlant} from './pubplant.mjs';
const $=id=>document.getElementById(id),params=new URLSearchParams(location.search);
let en=params.get('lang')==='en',catalogue=null,origin='',state='waiting',revision=0,shown=50;
const t=(es,english)=>en?english:es;
$('query').value=params.get('q')??(params.get('project')==='CoffeeProbability'?'Coffea':'');
function render(){
 document.documentElement.lang=en?'en':'es';$('lang').textContent=en?'ES':'EN';
 const labels={heading:t('Genomas vegetales publicados','Published plant genomes'),intro:t('Consulta la referencia científica por especie o familia. Los datos se leen desde la fuente o un archivo oficial local; no se redistribuye el catálogo.','Find scientific references by species or family. Read data from the source or a local official file; the catalogue is not redistributed.'),online:t('Cargar desde PubPlant','Load from PubPlant'),download:t('Descargar TSV oficial ↗','Download official TSV ↗'),fileLabel:t('Abrir archivo descargado','Open downloaded file'),queryLabel:t('Especie o familia','Species or family'),modeLabel:t('Coincidencia','Match'),search:t('Buscar','Search'),more:t('Mostrar más','Show more'),limits:t('Un genoma publicado no prueba presencia local, identidad de una foto, variedad, rendimiento, resistencia, edad ni carbono. La consulta no sustituye GBIF, observaciones de campo ni los modelos de DeltaX. Sin coincidencias no significa que la especie carezca de genoma.','A published genome does not establish local presence, photo identity, variety, yield, resistance, age or carbon. This does not replace GBIF, field observations or DeltaX models. No matches does not mean a genome is absent.')};
 for(const [id,value] of Object.entries(labels))$(id).textContent=value;
 $('mode').options[0].textContent=t('Contiene','Contains');$('mode').options[1].textContent=t('Nombre exacto','Exact name');
 $('status').textContent=state==='loading'?t('Consultando fuente…','Loading source…'):state==='failed'?t('No se pudo leer en línea. Descarga el TSV oficial y ábrelo aquí; no se inventarán datos.','Online read failed. Download the official TSV and open it here; no data will be fabricated.'):state==='invalid'?t('Archivo inválido: selecciona pubplant.tab oficial.','Invalid file: select the official pubplant.tab.'):catalogue?t('Catálogo leído','Catalogue loaded'):t('Carga el catálogo para consultar.','Load the catalogue to search.');
 $('origin').textContent=catalogue?[origin==='local'?t('Archivo local no autenticado','Unauthenticated local file'):t('Fuente oficial consultada','Official source fetched'),catalogue.updated??t('Fecha no declarada','Date not declared'),catalogue.rows.length.toLocaleString(),'TSV'].join(' · '):'';
 $('head').replaceChildren();for(const x of [t('Especie','Species'),t('Familia','Family'),t('Primera publicación','First publication'),t('Referencia científica','Scientific reference')]){const th=document.createElement('th');th.scope='col';th.textContent=x;$('head').append(th);}
 $('results').replaceChildren();const rows=catalogue?searchPubPlant(catalogue,$('query').value,$('mode').value):[];
 $('count').textContent=catalogue?rows.length.toLocaleString()+' '+t('coincidencias en el catálogo','catalogue matches'):'';
 for(const r of rows.slice(0,shown)){const tr=document.createElement('tr');for(const x of [r.species,r.family,r.published,[r.authors,r.title,r.reference].join(' · ')])tr.insertCell().textContent=x;$('results').append(tr);}
 $('more').hidden=rows.length<=shown;
}
async function load(read,kind){const id=++revision;catalogue=null;state='loading';render();try{const c=await read();if(id!==revision)return;catalogue=c;origin=kind;state='loaded';shown=50;}catch(e){if(id!==revision)return;state=kind==='local'?'invalid':'failed';}render();}
$('online').onclick=()=>load(fetchPubPlant,'online');
$('file').onchange=()=>{const f=$('file').files[0];if(f)load(async()=>parsePubPlant(await f.text()),'local');};
$('form').onsubmit=e=>{e.preventDefault();shown=50;render();};
$('query').oninput=()=>{shown=50;render()};$('mode').onchange=()=>{shown=50;render()};
$('more').onclick=()=>{shown+=50;render()};$('lang').onclick=()=>{en=!en;render()};
render();load(fetchPubPlant,'online');
