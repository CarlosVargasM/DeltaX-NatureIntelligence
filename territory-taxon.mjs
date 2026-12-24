import {taxonomy,countries} from './taxonomy.mjs';
export function polygonWkt(geometry){
 if(geometry?.type==='MultiPolygon'&&Array.isArray(geometry.coordinates)&&geometry.coordinates.length)return 'MULTIPOLYGON('+geometry.coordinates.map(coordinates=>polygonWkt({type:'Polygon',coordinates}).slice(7)).join(',')+')';
 if(geometry?.type!=='Polygon'||!Array.isArray(geometry.coordinates)||!geometry.coordinates.length)throw Error('Consulta GBIF: un Polygon WGS84');
 const rings=geometry.coordinates.map((r,i)=>{if(!Array.isArray(r)||r.length<4||!r.every(p=>Array.isArray(p)&&p.length>=2&&Number.isFinite(p[0])&&Number.isFinite(p[1])&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90)||r[0][0]!==r.at(-1)[0]||r[0][1]!==r.at(-1)[1])throw Error('Anillo inválido');const area=r.slice(1).reduce((a,p,j)=>a+r[j][0]*p[1]-p[0]*r[j][1],0);if(!area)throw Error('Anillo sin área');const ordered=(area>0)===(i===0)?r:[...r].reverse();return '('+ordered.map(p=>p.slice(0,2).join(' ')).join(',')+')'});
 return 'POLYGON('+rings.join(',')+')';
}

// Exact local containment on the original rings; bounding box is only a retrieval filter.
export function containsPoint(geometry,x,y){
 const ringContains=ring=>{let inside=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const [a,b]=ring[j],[c,d]=ring[i];if((a!==c||b!==d)&&(x-a)*(d-b)===(y-b)*(c-a)&&x>=Math.min(a,c)&&x<=Math.max(a,c)&&y>=Math.min(b,d)&&y<=Math.max(b,d))return 2;if((b>y)!==(d>y)&&x<(c-a)*(y-b)/(d-b)+a)inside=!inside;}return inside?1:0};
 const polys=geometry.type==='MultiPolygon'?geometry.coordinates:[geometry.coordinates];
 return polys.some(r=>ringContains(r[0])!==0&&!r.slice(1).some(h=>ringContains(h)===1));
}
async function localCountExact(params,geometry,fetcher){
 const polys=geometry.type==='MultiPolygon'?geometry.coordinates:[geometry.coordinates];
 let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
 for(const p of polys)for(const ring of p)for(const [x,y] of ring){minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);}
 if(maxX-minX>180)throw Error('Consulta envolvente cruza antimeridiano; requiere tratamiento específico');
 const q=new URLSearchParams(params);q.delete('geometry');q.set('decimalLongitude',minX+','+maxX);q.set('decimalLatitude',minY+','+maxY);q.set('limit','300');
 const seen=new Set(),matches=new Set();let offset=0,expected=null;
 while(true){q.set('offset',String(offset));const response=await fetcher('https://api.gbif.org/v1/occurrence/search?'+q,{signal:AbortSignal.timeout(30000)});if(!response.ok)throw Error('GBIF consulta envolvente HTTP '+response.status);const data=await response.json();if(!Array.isArray(data.results)||!Number.isSafeInteger(data.count))throw Error('Página GBIF inválida');if(expected===null)expected=data.count;else if(expected!==data.count)throw Error('Inventario GBIF cambió durante consulta');for(const row of data.results){if(!Number.isSafeInteger(row.key)||!Number.isFinite(row.decimalLongitude)||!Number.isFinite(row.decimalLatitude))throw Error('Registro GBIF incompleto');if(seen.has(row.key))throw Error('Paginación GBIF duplicada; conteo no verificable');seen.add(row.key);if(containsPoint(geometry,row.decimalLongitude,row.decimalLatitude))matches.add(row.key);}offset+=data.results.length;if(data.endOfRecords||offset===expected){if(seen.size!==expected)throw Error('Inventario GBIF incompleto');return {count:matches.size,source:'https://api.gbif.org/v1/occurrence/search?'+q,method:'bounding-box retrieval; original geometry local filter'};}if(!data.results.length)throw Error('Paginación GBIF incompleta');}
}

export async function territorialTaxon(name,country,geometry,fetcher=fetch){const tax=await taxonomy(name,country,fetcher);if(!tax.match)return {tax,localCount:null};const wkt=polygonWkt(geometry);const params=new URLSearchParams({taxonKey:tax.match.key,country:countries[country],occurrenceStatus:'PRESENT',hasCoordinate:'true',hasGeospatialIssue:'false',geometry:wkt,limit:0});const url='https://api.gbif.org/v1/occurrence/search?'+params;const r=await fetcher(url,{signal:AbortSignal.timeout(30000)});if(!r.ok){if([400,414,431,503].includes(r.status)){const d=await localCountExact(params,geometry,fetcher);return {tax,localCount:d.count,source:d.source,method:d.method,retrievedAt:new Date().toISOString(),meaning:'Registros publicados, no abundancia, ausencia ni identificación de fotografía'};}throw Error('GBIF HTTP '+r.status);}const d=await r.json();if(!Number.isSafeInteger(d.count)||d.count<0)throw Error('Conteo inválido');return {tax,localCount:d.count,source:url,retrievedAt:new Date().toISOString(),meaning:'Registros publicados, no abundancia, ausencia ni identificación de fotografía'};}
export function habitatContext(report,country){if(!report||report.country!==country||!Array.isArray(report.rows)||!Array.isArray(report.sources)||typeof report.kind!=='string')throw Error('Informe Biodiversity no reconocido o país distinto');return {kind:report.kind,sources:report.sources,rows:report.rows,matchToPlot:'not_verified',nativeStatus:'not_inferred'};}
