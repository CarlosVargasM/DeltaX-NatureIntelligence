export const SOURCE='https://www.plabipd.de/json/pubplant.tab';
export const ABOUT='https://www.plabipd.de/pubplant_stats.html';
export const DOI='https://doi.org/10.3389/fpls.2025.1603547';
const header=['#','plant species','plant family','published','author(s)','title','source'];
const normal=s=>String(s??'').normalize('NFKC').toLowerCase().trim().replace(/\s+/g,' ');
export function parsePubPlant(text){
 if(typeof text!=='string')throw Error('Invalid TSV');
 const lines=text.replace(/^\uFEFF/,'').split(/\r?\n/);
 const updated=lines.find(l=>l.startsWith('***')&&l.includes('updated:'))?.match(/updated:\s*([^)]*)/)?.[1]?.trim()??null;
 const ix=lines.findIndex(l=>l.split('\t').map(normal).join('|')===header.join('|'));
 if(ix<0)throw Error('Unrecognized PubPlant header');
 const rows=[],seen=new Set();
 for(const line of lines.slice(ix+1)){if(!line.trim()||line.startsWith('***'))continue;
  const [id,species,family,published,authors,title,reference,...extra]=line.split('\t');
  if(extra.length||!/^\d+$/.test(id)||!species?.trim()||!family?.trim()||!/^\d{4}-\d{2}-\d{2}$/.test(published)||!reference?.trim()||seen.has(id))throw Error('Invalid or repeated PubPlant record: '+id);
  seen.add(id);rows.push({id,species,family,published,authors,title,reference});
 }
 if(!rows.length)throw Error('Empty PubPlant catalogue');
 return {source:SOURCE,doi:DOI,updated,rows};
}
export function searchPubPlant(catalogue,query,mode='contains'){
 const q=normal(query);
 if(!['contains','exact'].includes(mode))throw Error('Unknown matching mode');
 if(!q)return mode==='contains'?catalogue.rows:[];
 return catalogue.rows.filter(r=>mode==='exact'?normal(r.species)===q:[r.species,r.family].some(s=>normal(s).includes(q)));
}
export async function fetchPubPlant(fetcher=fetch){
 const r=await fetcher(SOURCE,{cache:'no-store',signal:AbortSignal.timeout(20000)});
 if(!r.ok)throw Error('HTTP '+r.status);
 return parsePubPlant(await r.text());
}

// Compact factual index; no third-party abstracts, full TSV or publication titles are mirrored.
export const INDEX='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-NatureIntelligence/main/data/pubplant-index.json';
export function parsePubPlantIndex(data){
 if(data?.schema!==1||data.source!==SOURCE||data.doi!==DOI||!/^\d{4}-\d{2}-\d{2}$/.test(data.updated)||!Array.isArray(data.rows)||!data.rows.length||data.count!==data.rows.length||! /^[a-f0-9]{64}$/.test(data.sourceSha256))throw Error('Invalid PubPlant index');
 const seen=new Set(), rows=data.rows.map((r,i)=>{
  if(!Array.isArray(r)||r.length!==3||r.some(x=>typeof x!=='string'||!x.trim())||!/^\d{4}-\d{2}-\d{2}$/.test(r[2]))throw Error('Invalid PubPlant index record '+i);
  const key=JSON.stringify(r);if(seen.has(key))throw Error('Duplicate PubPlant fact record');seen.add(key);
  return {species:r[0],family:r[1],published:r[2]};
 });
 return {source:SOURCE,doi:DOI,updated:data.updated,sourceSha256:data.sourceSha256,rows};
}
export async function fetchPubPlantIndex(fetcher=fetch){
 const failures=[];
 for(const url of [INDEX,'./data/pubplant-index.json']){
  try{const r=await fetcher(url,{cache:'no-store',signal:AbortSignal.timeout(15000)});
   if(!r.ok)throw Error('HTTP '+r.status);
   const catalogue=parsePubPlantIndex(await r.json());
   return {...catalogue,indexLocation:url===INDEX?'repository':'pages-fallback'};
  }catch(e){failures.push(e.message);}
 }
 throw Error('PubPlant index unavailable: '+failures.join('; '));
}
