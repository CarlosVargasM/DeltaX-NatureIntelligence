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
