import test from 'node:test';import assert from 'node:assert/strict';import {parsePubPlant,searchPubPlant,fetchPubPlant,SOURCE} from '../pubplant.mjs';
const header='#\tplant species\tplant family\tpublished\tauthor(s)\ttitle\tsource';
const row=(id,s,f)=>[id,s,f,'2025-01-02','Example author','Synthetic title','Synthetic reference'].join('\t');
const sample=['*** List (updated: Jan 02 2025)',header,row(1,'Coffea arabica','Rubiaceae'),row(2,'Coffea canephora','Rubiaceae'),row(3,'Zea mays','Poaceae')].join('\n');
test('parses source format and preserves date',()=>{let c=parsePubPlant(sample);assert.equal(c.rows.length,3);assert.equal(c.updated,'Jan 02 2025');assert.equal(c.source,SOURCE)});
test('genus/family search, exact name and no match',()=>{let c=parsePubPlant(sample);assert.equal(searchPubPlant(c,' coffea ').length,2);assert.equal(searchPubPlant(c,'Rubiaceae').length,2);assert.equal(searchPubPlant(c,'Coffea arabica','exact').length,1);assert.equal(searchPubPlant(c,'not a species').length,0);assert.equal(searchPubPlant(c,'','exact').length,0)});
test('invalid files fail rather than invent data',()=>{assert.throws(()=>parsePubPlant('<html>'));assert.throws(()=>parsePubPlant(header));assert.throws(()=>parsePubPlant(sample+'\n'+row(1,'Other species','Other')));});
test('official source and failed request',async()=>{const c=await fetchPubPlant(async url=>{assert.equal(url,SOURCE);return {ok:true,text:async()=>sample}});assert.equal(c.rows.length,3);await assert.rejects(()=>fetchPubPlant(async()=>({ok:false,status:503})));});
