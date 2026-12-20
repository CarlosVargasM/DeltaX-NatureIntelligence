import {parsePubPlant,searchPubPlant,fetchPubPlantIndex} from './pubplant.mjs';
const $=id=>document.getElementById(id),params=new URLSearchParams(location.search);
let en=params.get('lang')==='en',catalogue=null,origin='',state='waiting',revision=0,shown=50;
const t=(es,english)=>en?english:es;
$('query').value=params.get('q')??(params.get('project')==='CoffeeProbability'?'Coffea':'');
function render(){
 document.documentElement.lang=en?'en':'es';$('lang').textContent=en?'ES':'EN';
 const labels={heading:t('Genomas vegetales publicados','Published plant genomes'),intro:t('Consulta la referencia científica por especie o familia. Índice de nombres, familias y primeras publicaciones, comprobado automáticamente cada semana.','Find scientific references by species or family. Names, families and first publication dates, checked automatically every week.'),online:t('Actualizar catálogo','Refresh catalogue'),download:t('Descargar TSV oficial ↗','Download official TSV ↗'),fileLabel:t('Abrir archivo descargado','Open downloaded file'),queryLabel:t('Especie o familia','Species or family'),modeLabel:t('Coincidencia','Match'),search:t('Buscar','Search'),more:t('Mostrar más','Show more'),limits:t('Un genoma publicado no prueba presencia local, identidad de una foto, variedad, rendimiento, resistencia, edad ni carbono. La consulta no sustituye GBIF, observaciones de campo ni los modelos de DeltaX. Sin coincidencias no significa que la especie carezca de genoma.','A published genome does not establish local presence, photo identity, variety, yield, resistance, age or carbon. This does not replace GBIF, field observations or DeltaX models. No matches does not mean a genome is absent.')};
 for(const [id,value] of Object.entries(labels))$(id).textContent=value;
 $('mode').options[0].textContent=t('Contiene','Contains');$('mode').options[1].textContent=t('Nombre exacto','Exact name');
 $('status').textContent=state==='loading'?t('Consultando fuente…','Loading source…'):state==='failed'?t('No se pudo leer el índice central. Puedes intentar nuevamente o abrir el TSV oficial como respaldo.','Central index unavailable. Retry or open the official TSV as a fallback.'):state==='invalid'?t('Archivo inválido: selecciona pubplant.tab oficial.','Invalid file: select the official pubplant.tab.'):catalogue?t('Catálogo leído','Catalogue loaded'):t('Carga el catálogo para consultar.','Load the catalogue to search.');
 $('origin').textContent=catalogue?[origin==='local'?t('Archivo local no autenticado','Unauthenticated local file'):catalogue.indexLocation==='pages-fallback'?t('Copia web de respaldo','Web fallback copy'):t('Índice DeltaX · comprobación semanal','DeltaX index · weekly check'),catalogue.updated??t('Fecha no declarada','Date not declared'),catalogue.rows.length.toLocaleString(),origin==='local'?'TSV':'JSON'].join(' · '):'';
 $('head').replaceChildren();for(const x of [t('Especie','Species'),t('Familia','Family'),t('Primera publicación','First publication'),t('Referencia científica','Scientific reference')]){const th=document.createElement('th');th.scope='col';th.textContent=x;$('head').append(th);}
 $('results').replaceChildren();const rows=catalogue?searchPubPlant(catalogue,$('query').value,$('mode').value):[];
 $('count').textContent=catalogue?rows.length.toLocaleString()+' '+t('coincidencias en el catálogo','catalogue matches'):'';
 for(const r of rows.slice(0,shown)){const tr=document.createElement('tr');for(const x of [r.species,r.family,r.published])tr.insertCell().textContent=x;
 const cell=tr.insertCell();if(r.reference){cell.textContent=[r.authors,r.title,r.reference].join(' · ');}else{const a=document.createElement('a');a.href='https://www.plabipd.de/pubplant_stats.html';a.target='_blank';a.rel='noopener';a.textContent=t('Consultar referencia en PubPlant','Find reference in PubPlant');cell.append(a);}$('results').append(tr);}
 $('more').hidden=rows.length<=shown;
}
async function load(read,kind){const id=++revision;catalogue=null;state='loading';render();try{const c=await read();if(id!==revision)return;catalogue=c;origin=kind;state='loaded';shown=50;}catch(e){if(id!==revision)return;state=kind==='local'?'invalid':'failed';}render();}
$('online').onclick=()=>load(fetchPubPlantIndex,'online');
$('file').onchange=()=>{const f=$('file').files[0];if(f)load(async()=>parsePubPlant(await f.text()),'local');};
$('form').onsubmit=e=>{e.preventDefault();shown=50;render();};
$('query').oninput=()=>{shown=50;render()};$('mode').onchange=()=>{shown=50;render()};
$('more').onclick=()=>{shown+=50;render()};$('lang').onclick=()=>{en=!en;render()};
render();load(fetchPubPlantIndex,'online');
