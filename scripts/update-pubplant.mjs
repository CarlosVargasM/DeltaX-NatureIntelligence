#!/usr/bin/env node
import {readFileSync,writeFileSync,existsSync,mkdirSync,renameSync} from 'node:fs';
import {dirname} from 'node:path';
import {createHash} from 'node:crypto';
import {parsePubPlant,parsePubPlantIndex,SOURCE,DOI} from '../pubplant.mjs';
const [input,output='data/pubplant-index.json',etagPath]=process.argv.slice(2);
if(!input)throw Error('Usage: node scripts/update-pubplant.mjs official.tab [index.json] [etag-file]');
const bytes=readFileSync(input);
const c=parsePubPlant(bytes.toString('utf8'));
const parsed=Date.parse(c.updated+' UTC');if(!c.updated||!Number.isFinite(parsed))throw Error('Missing or invalid official update date');
const updated=new Date(parsed).toISOString().slice(0,10);
const prior=existsSync(output)?JSON.parse(readFileSync(output,'utf8')):null;
if(prior){parsePubPlantIndex(prior);if(updated<prior.updated)throw Error('Source version older than current index; refusing downgrade');if(c.rows.length<prior.count)throw Error('Smaller catalogue; keep prior index until reviewed');}
if(c.rows.length<1000)throw Error('Unexpectedly incomplete official catalogue');
const rows=c.rows.map(r=>[r.species,r.family,r.published]);
const sourceSha256=createHash('sha256').update(bytes).digest('hex');
let etag=etagPath&&existsSync(etagPath)?readFileSync(etagPath,'utf8').trim():'';
if(etag&&!/^(W\/)?"[^"\r\n]+"$/.test(etag))etag='';
const d={schema:1,source:SOURCE,doi:DOI,updated,count:rows.length,sourceSha256,etag,rows};
parsePubPlantIndex(d);
const head=JSON.stringify({...d,rows:undefined},null,2).replace(/\n}$/,',');
const serialized=head+'\n  "rows": [\n'+rows.map(r=>'    '+JSON.stringify(r)).join(',\n')+'\n  ]\n}\n';
if(prior&&readFileSync(output,'utf8')===serialized){console.log('Unchanged:',updated,rows.length,sourceSha256);process.exit(0);}
mkdirSync(dirname(output),{recursive:true});writeFileSync(output+'.tmp',serialized);renameSync(output+'.tmp',output);
console.log('Published factual index:',updated,rows.length,sourceSha256);
