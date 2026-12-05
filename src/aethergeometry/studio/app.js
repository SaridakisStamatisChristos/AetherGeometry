"use strict";
const $=id=>document.getElementById(id);
let token="",pid="",project=null,construction={},selected=null,result=null,job=null,lastJob=null,capabilities=null,extent=null,drag=null,angle=.7,playing=null,selectedSite=null,page=0,pinned=null,previewSeq=0,previewTimer=null,previewNodes=null;
const NS="http://www.w3.org/2000/svg";
function status(t){$("status").textContent=t;}
async function api(path,method="GET",data=null,raw=false){
  const headers={};if(method!=="GET")headers["X-Aether-Token"]=token;
  let body;if(data!==null){body=raw?data:JSON.stringify(data);if(!raw)headers["Content-Type"]="application/json";}
  const response=await fetch("/api/v1"+path,{method,headers,body});
  const payload=await response.json();if(!response.ok)throw Error(payload.message||payload.detail||response.status);
  return payload;
}
function safe(fn){return async e=>{try{await fn(e);}catch(err){status(String(err.message||err));}};}
function option(select,value,label){const o=document.createElement("option");o.value=value;o.textContent=label;select.append(o);}
function setPacket(p,reset=false){
  project=p.project;construction=p.constructions.nodes;result=null;job=null;lastJob=null;previewNodes=null;
  if(p.recovery_notice)status(p.recovery_notice);
  document.body.classList.toggle("dark",project.scenes[0]?.theme==="dark");
  $("sceneSettings").value=JSON.stringify(project.scenes[0]||{},null,2);
  $("revision").textContent="Revision "+project.revision+" · "+project.space.unit;
  $("projectName").textContent=project.name;
  if(reset||!project.objects.some(o=>o.id===selected)){selected=project.objects[0]?.id||null;extent=project.scenes[0]?.extent||null;page=0;selectedSite=null;}
  if(reset){$("inputs").value="";$("parameters").value="{}";if(project.scenes[0]?.camera)angle=project.scenes[0].camera[1]*Math.PI/180;}const exp=project.experiments[0];if(exp&&reset){$("operation").value=exp.request.op;$("inputs").value=exp.request.input_ids.join(", ");$("parameters").value=JSON.stringify(exp.request.parameters||{},null,2);}
  $("unit").value=project.space.unit;showObjects();quickParams();draw();showTable();$("quality").textContent="No current run";$("diagnostics").textContent="Project hash: "+p.sha256;
}
function showObjects(){
  $("objects").replaceChildren();
  for(const o of project.objects){const b=document.createElement("button");b.textContent=o.id+" · "+o.kind;b.className=o.id===selected?"selected":"";b.onclick=()=>{selected=o.id;selectedSite=null;page=0;showObjects();showTable();draw();};$("objects").append(b);}
  const o=project.objects.find(o=>o.id===selected);$("selection").textContent=o?o.id+" / "+o.kind:"No object";
  $("data").value=o?JSON.stringify(o.data,null,2):"";
  $("nodes").replaceChildren();
  for(const [id,n] of Object.entries(construction)){const p=document.createElement("div");p.textContent=id+" · "+n.status+(n.diagnostic?" · "+n.diagnostic:"");$("nodes").append(p);}
}
const allCoords=o=>{
  const d=o.data;switch(o.kind){case"point":return[d.coordinates];case"point_set":case"polyline":return d.coordinates;case"segment":return[d.a,d.b];case"line":return[d.point];case"circle":return[[d.center[0]-d.radius,d.center[1]-d.radius],[d.center[0]+d.radius,d.center[1]+d.radius]];case"polygon":return[d.exterior,...d.holes].flat();case"triangle_mesh":return d.vertices;case"section":return d.vertices;case"collection":return d.members.flatMap(allCoords);default:return[];}
};
function project3(p){if(p.length===2)return p;const [x,y,z]=p;return[Math.cos(angle)*x-Math.sin(angle)*y,.45*(Math.sin(angle)*x+Math.cos(angle)*y)+.89*z];}
function bounds(){
  const pts=project.objects.flatMap(allCoords).map(project3);
  if(!pts.length)return[-2,-2,2,2];
  let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
  for(const [x,y] of pts){x0=Math.min(x,x0);x1=Math.max(x,x1);y0=Math.min(y,y0);y1=Math.max(y,y1);}
  const pad=Math.max(.2,.15*Math.max(x1-x0,y1-y0));
  return[x0-pad,y0-pad,x1+pad,y1+pad];
}
function transform(){
  const [x0,y0,x1,y1]=extent||bounds();const scale=Math.min(740/(x1-x0),540/(y1-y0));
  return {scale,xy:p=>{const [x,y]=project3(p);return[400+(x-(x0+x1)/2)*scale,300-(y-(y0+y1)/2)*scale];},inverse:(x,y)=>[(x-400)/scale+(x0+x1)/2,(300-y)/scale+(y0+y1)/2]};
}
function svg(tag,attrs={},text=null){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(text!==null)e.textContent=text;return e;}
function draw(){
 if(!project)return;const view=$("view");view.replaceChildren();const t=transform(),xy=t.xy;
 const grid=svg("g",{stroke:"var(--grid)","stroke-width":1});
 const [x0,y0,x1,y1]=extent||bounds();let step=10**Math.floor(Math.log10(Math.max(x1-x0,y1-y0)/8));if(!Number.isFinite(step)||step<=0)step=1;
 for(let x=Math.ceil(x0/step)*step,n=0;x<=x1&&n<120;x+=step,n++){const a=xy([x,y0]),b=xy([x,y1]);grid.append(svg("line",{x1:a[0],y1:a[1],x2:b[0],y2:b[1]}));}
 for(let y=Math.ceil(y0/step)*step,n=0;y<=y1&&n<120;y+=step,n++){const a=xy([x0,y]),b=xy([x1,y]);grid.append(svg("line",{x1:a[0],y1:a[1],x2:b[0],y2:b[1]}));}
 view.append(grid);const axis=xy([0,0]);view.append(svg("line",{x1:0,y1:axis[1],x2:800,y2:axis[1],stroke:"var(--line)"}),svg("line",{x1:axis[0],y1:0,x2:axis[0],y2:600,stroke:"var(--line)"}));
 const path=(points,color,closed=false,fill="none",width=1.6)=>{if(!points.length)return;view.append(svg(closed?"polygon":"polyline",{points:points.map(p=>xy(p).join(",")).join(" "),stroke:color,fill,"stroke-width":width,"stroke-linejoin":"round"}));};
 const dot=(p,color,label=null,obj=null,index=null)=>{const [x,y]=xy(p);const e=svg("circle",{cx:x,cy:y,r:obj?5:3.5,fill:color,stroke:"var(--paper)","stroke-width":1.2});if(obj){e.setAttribute("data-id",obj);if(index!==null)e.setAttribute("data-index",index);e.style.cursor="grab";}view.append(e);if(label)view.append(svg("text",{x:x+7,y:y-7,fill:"var(--ink)","font-size":10},label));};
 function polygon(rings,color){const d=rings.map(r=>r.map((p,i)=>(i?"L":"M")+xy(p).join(",")).join(" ")+" Z").join(" ");view.append(svg("path",{d,fill:color,"fill-opacity":.13,"fill-rule":"evenodd",stroke:color,"stroke-width":1.6}));}
 function object(o,color,editable=true){const d=o.data, id=editable?o.id:null;
  if(o.kind==="point")dot(d.coordinates,color,o.id,id,0);
  else if(o.kind==="point_set"||o.kind==="polyline"){if(o.kind==="polyline")path(d.coordinates,color);d.coordinates.slice(0,25000).forEach((p,i)=>dot(p,o.kind==="point_set"&&d.site_ids[i]===selectedSite?"var(--teal)":color,o.kind==="point_set"&&d.site_ids[i]===selectedSite?selectedSite:null,id,i));}
  else if(o.kind==="polygon"){polygon([d.exterior,...d.holes],color);d.exterior.forEach((p,i)=>dot(p,color,null,id,i));d.holes.forEach((r,j)=>r.forEach((p,i)=>dot(p,color,null,id,"h"+j+":"+i)));}
  else if(o.kind==="segment"){path([d.a,d.b],color);dot(d.a,color,null,id,0);dot(d.b,color,null,id,1);}
  else if(o.kind==="line"){const p=d.point,w=d.direction,l=Math.hypot(...w),s=Math.max(x1-x0,y1-y0)*2;path([p.map((x,i)=>x-w[i]/l*s),p.map((x,i)=>x+w[i]/l*s)],color);}
  else if(o.kind==="circle"){const [x,y]=xy(d.center);view.append(svg("circle",{cx:x,cy:y,r:d.radius*t.scale,stroke:color,fill:"none","stroke-width":1.6}));dot(d.center,color,o.id,id,0);}
  else if(o.kind==="triangle_mesh"){for(const f of d.faces.slice(0,25000))path(f.map(i=>d.vertices[i]),color,true,"none",.8);}
  else if(o.kind==="section"){for(const [a,b] of d.segments)path([d.vertices[a],d.vertices[b]],color);}
  else if(o.kind==="collection"){for(const m of d.members)object(m,color,false);}
 }
 for(const o of project.objects)object(o,o.id===selected?"var(--blue)":"var(--orig)");
 const truncated=project.objects.some(o=>(o.kind==="triangle_mesh"&&o.data.faces.length>25000)||(o.kind==="point_set"&&o.data.coordinates.length>25000));
 const liveNodes=drag&&drag.id?(previewNodes||{}):construction;
 for(const [id,n] of Object.entries(liveNodes))if(n.status==="ok")object({id,kind:n.kind,data:n.data},"var(--teal)",false);
 for(const a of project.scenes[0]?.annotations||[]){const [x,y]=xy(a.anchor);view.append(svg("text",{x:x+6,y:y-8,fill:"var(--ink)","font-size":12},a.text));}
 const out=drag?.id?null:result?.output, color="var(--teal)", frame=Number($("frame").value),max=Number($("frame").max)+1,ratio=(frame+1)/max;
 $("traceLabel").textContent="Final result";
 function geom(g){if(!g)return;if(g.type==="Polygon"&&g.coordinates.length)polygon(g.coordinates,color);else if(g.type==="LineString")path(g.coordinates,color);else if(g.type==="Point"&&g.coordinates.length)dot(g.coordinates,color);else if(g.type==="GeometryCollection")g.geometries.forEach(geom);else if(g.type.startsWith("Multi"))g.coordinates.forEach(c=>geom({type:g.type.slice(5),coordinates:c}));}
 if(result?.status==="ok"&&out){
  if(out.geometry)geom(out.geometry);
  if(out.vertices&&out.dimension!==undefined){const trace=out.trace||[];if(trace.length&&frame<max-1){const event=trace[Math.min(trace.length-1,Math.floor(ratio*trace.length))];const o=project.objects.find(o=>o.kind==="point_set");const lookup=new Map(o.data.site_ids.map((id,i)=>[id,o.data.coordinates[i]]));path(event.stack.map(id=>lookup.get(id)),color);$("traceLabel").textContent="Actual event · "+event.chain+" "+event.event;}else path(out.vertices,color,out.dimension===2);}
  if(out.faces&&out.site_ids){const lookup=new Map(out.site_ids.map((id,i)=>[id,out.coordinates[i]]));for(const f of out.faces.slice(0,Math.ceil(out.faces.length*ratio)))path(f.map(id=>lookup.get(id)),color,true);$("traceLabel").textContent="Presentation only · final faces";}
  if(out.cells){const palette=["#268c96","#b47738","#5672ac","#7a699b","#578551"];for(const c of out.cells.slice(0,Math.ceil(out.cells.length*ratio))){const idx=Array.from(c.site_id).reduce((a,ch)=>(a*31+ch.charCodeAt(0))>>>0,0)%palette.length;polygon([c.vertices],c.site_id===selectedSite?"var(--blue)":palette[idx]);}$("traceLabel").textContent="Presentation only · final cells";}
  if(out.circumcenter){dot(out.circumcenter,color,"circumcenter");dot(out.incenter,color,"incenter");}
  if(out.points)out.points.forEach(p=>dot(p,color));
  if(out.neighbors)out.neighbors.forEach(p=>dot(p.coordinates,color,p.site_id));
  if(out.nodes&&out.segments)for(const e of out.segments)path(e.nodes.map(id=>out.nodes[id].xyz),color);
  if(out.boundary_edges){const m=project.objects.find(o=>o.kind==="triangle_mesh");const lookup=new Map(m.data.vertex_ids.map((id,i)=>[id,m.data.vertices[i]]));for(const e of [...out.boundary_edges,...out.nonmanifold_edges])path(e.map(id=>lookup.get(id)),"var(--bad)",false,"none",3);}
 }
 view.append(svg("text",{x:12,y:585,fill:"var(--sub)","font-size":12},"Grid "+step.toPrecision(3)+" "+project.space.unit+" · equal projected scale"));
 if(drag?.id)$("traceLabel").textContent=previewNodes?"Computed construction preview":"Edit preview · derived nodes pending";
 if(truncated)view.append(svg("text",{x:12,y:20,fill:"var(--bad)","font-size":12},"Preview capped at 25,000 items per large object; computations retain all input."));
 drawSection(out);
}
async function patch(edit){
  if(edit.objects&&!edit.scenes){
    const old=new Set(project.objects.map(o=>o.id));const next=new Set(edit.objects.map(o=>o.id));
    const added=[...next].filter(id=>!old.has(id));
    edit.scenes=project.scenes.map(s=>({...s,object_ids:[...s.object_ids.filter(id=>!old.has(id)||next.has(id)),...added]}));
  }
  const p=await api("/projects/"+pid,"PATCH",{revision:project.revision,edit});setPacket(p);
}
function showTable(){
  const o=project.objects.find(x=>x.id===selected),root=$("dataTable");root.replaceChildren();
  if(!o){$("pageInfo").textContent="";return;}
  const d=o.data;let rows=[];
  if(o.kind==="point_set")rows=d.site_ids.map((id,i)=>[id,d.coordinates[i]]);
  else if(o.kind==="triangle_mesh")rows=d.vertex_ids.map((id,i)=>[id,d.vertices[i]]);
  else if(o.kind==="polygon")rows=d.exterior.map((v,i)=>["outer:"+i,v]);
  else if(o.kind==="point")rows=[[o.id,d.coordinates]];
  page=Math.min(page,Math.max(0,Math.ceil(rows.length/50)-1));$("pageInfo").textContent=(page+1)+" / "+Math.max(1,Math.ceil(rows.length/50));
  const table=document.createElement("table"),head=document.createElement("tr");
  for(const s of ["Stable ID","Coordinates"]) {const th=document.createElement("th");th.textContent=s;head.append(th);}table.append(head);
  for(const [id,coord] of rows.slice(page*50,page*50+50)){
    const tr=document.createElement("tr"),td=document.createElement("td"),b=document.createElement("button"),v=document.createElement("td");
    b.textContent=id;b.onclick=()=>{selectedSite=id;draw();};td.append(b);v.textContent=coord.map(x=>Number(x).toPrecision(8)).join(", ");tr.append(td,v);table.append(tr);
  }root.append(table);
}
function drawSection(out){
 const view=$("sectionView");view.replaceChildren();const nodes=out?.nodes,segments=out?.segments;
 view.toggleAttribute("hidden",!nodes||!segments);if(!nodes||!segments)return;
 const pts=Object.values(nodes).map(n=>n.xy);
 if(!pts.length)return;
 let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
 for(const [x,y] of pts){x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);}
 const scale=Math.min(320/Math.max(x1-x0,.1),160/Math.max(y1-y0,.1));
 const t=p=>[180+(p[0]-(x0+x1)/2)*scale,95-(p[1]-(y0+y1)/2)*scale];
 for(const s of segments){const [a,b]=s.nodes.map(id=>t(nodes[id].xy));view.append(svg("line",{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke:"var(--teal)","stroke-width":2}));}
 view.append(svg("text",{x:8,y:188,fill:"var(--ink)","font-size":11},"In-plane section · area "+(out.area===null?"undefined":Number(out.area).toPrecision(6)+" "+project.space.unit+"²")));
}
function currentRequest(){return {op:$("operation").value,input_ids:$("inputs").value.split(",").map(x=>x.trim()).filter(Boolean),parameters:JSON.parse($("parameters").value||"{}"),revision:project.revision};}
function quickParams(){
 const root=$("quickParams");root.replaceChildren();let params;try{params=JSON.parse($("parameters").value||"{}");}catch{return;}
 const op=$("operation").value;
 function field(label,key,index,initial){const l=document.createElement("label"),i=document.createElement("input");l.textContent=label;i.type="number";i.step="any";i.value=index===null?(params[key]??initial):(params[key]?.[index]??initial);i.onchange=()=>{let p=JSON.parse($("parameters").value||"{}");if(index===null)p[key]=Number(i.value);else{const arr=p[key]||([...Array(key==="window"?4:key==="q"?2:3)].map(()=>0));arr[index]=Number(i.value);p[key]=arr;}$("parameters").value=JSON.stringify(p,null,2);};l.append(i);root.append(l);}
 if(op==="mesh.section"){for(let j=0;j<3;j++){field("Origin "+"xyz"[j],"origin",j,0);field("Normal "+"xyz"[j],"normal",j,j===2?1:0);}field("Plane tolerance","tolerance",null,0);}
 if(op==="point_set.voronoi"){["xmin","ymin","xmax","ymax"].forEach((v,j)=>field(v,"window",j,j<2?-1:1));}
 if(op==="point_set.nearest"||op==="point_set.radius"){field("Query x","q",0,0);field("Query y","q",1,0);if(op==="point_set.nearest")field("Neighbors","k",null,1);else field("Radius","radius",null,1);}
 if(op==="polygon.precision")field("Explicit grid","grid",null,.1);
 if(op==="polygon.buffer")field("Distance","distance",null,.1);
}
async function history(action){setPacket(await api("/projects/"+pid,"PATCH",{revision:project.revision,history:action}));}
async function run(){
 if(job)throw Error("A computation is running");
 const req=currentRequest(),revision=project.revision;
 $("quality").textContent="Submitting";$("run").disabled=true;
 let accepted;
 try{accepted=await api("/projects/"+pid+"/runs","POST",req);}
 catch(e){$("quality").textContent="Submission failed";$("run").disabled=false;throw e;}
 $("run").disabled=false;
 if(revision!==project.revision){await api("/runs/"+accepted.job_id+"/cancel","POST",{});return;}
 job=accepted.job_id;const current=job;
 $("quality").textContent="Running";$("cancel").disabled=false;
 while(job===current){
  const r=await api("/runs/"+current);
  if(!["running","queued","cancel_requested"].includes(r.state)){
   job=null;$("cancel").disabled=true;
   if(r.result&&r.result.revision===project.revision){result=r.result;lastJob=current;$("quality").textContent=result.status+" · "+result.quality;$("diagnostics").textContent=JSON.stringify({input_hash:result.input_hash,output:result.output,validation:result.validation,diagnostics:result.diagnostics},null,2);if(pinned){$("comparison").hidden=false;$("comparison").textContent=JSON.stringify({pinned,current:{revision:result.revision,input_hash:result.input_hash,output:result.output}},null,2);}draw();showTable();}
   else $("quality").textContent=r.state;
   return;
  }
  await new Promise(resolve=>setTimeout(resolve,150));
 }
}
function viewportPoint(event){const p=$("view").createSVGPoint();p.x=event.clientX;p.y=event.clientY;return p.matrixTransform($("view").getScreenCTM().inverse());}
function setPoint(o,index,p){const d=o.data;if(o.kind==="point")d.coordinates=p;else if(o.kind==="point_set"||o.kind==="polyline")d.coordinates[Number(index)]=p;else if(o.kind==="polygon"){if(index.startsWith("h")){const [j,i]=index.slice(1).split(":").map(Number);d.holes[j][i]=p;}else d.exterior[Number(index)]=p;}else if(o.kind==="segment")d[Number(index)?"b":"a"]=p;else if(o.kind==="circle")d.center=p;}
$("view").addEventListener("pointerdown",e=>{
 if(!project)return;const id=e.target.getAttribute("data-id"),p=viewportPoint(e);
 extent=extent||bounds();const tr=transform();
 if(!id||project.space.dimension!==2){drag={pan:true,start:p,extent:[...extent],scale:tr.scale};$("view").setPointerCapture(e.pointerId);return;}
 selected=id;const index=e.target.getAttribute("data-index"),o=project.objects.find(x=>x.id===id);
 if(o.kind==="point_set")selectedSite=o.data.site_ids[Number(index)];
 drag={id,index,before:structuredClone(project.objects),transform:tr,revision:project.revision};
 previewNodes=null;$("view").setPointerCapture(e.pointerId);showObjects();showTable();draw();
});
$("view").addEventListener("pointermove",e=>{
 if(!drag)return;const p=viewportPoint(e);
 if(drag.pan){const dx=(p.x-drag.start.x)/drag.scale,dy=(p.y-drag.start.y)/drag.scale;extent=drag.extent.map((x,i)=>x+(i%2?dy:-dx));draw();return;}
 drag.moved=true;const o=project.objects.find(o=>o.id===drag.id);setPoint(o,drag.index,drag.transform.inverse(p.x,p.y));previewNodes=null;draw();
 const seq=++previewSeq;clearTimeout(previewTimer);
 previewTimer=setTimeout(async()=>{if(!drag?.id)return;try{const r=await api("/projects/"+pid+"/preview","POST",{revision:drag.revision,objects:project.objects});if(drag?.id&&seq===previewSeq){previewNodes=r.constructions.nodes;draw();}}catch(e){if(drag?.id)status(e.message);}},80);
});
$("view").addEventListener("pointerup",safe(async()=>{
 if(!drag)return;if(drag.pan){drag=null;return;}
 if(!drag.moved){drag=null;draw();return;}const before=drag.before;drag=null;previewSeq++;clearTimeout(previewTimer);previewNodes=null;
 const next=structuredClone(project.objects);project.objects=before;try{await patch({objects:next});}catch(e){showObjects();draw();throw e;}
}));
$("view").addEventListener("pointercancel",()=>{if(drag?.id)project.objects=drag.before;drag=null;previewSeq++;clearTimeout(previewTimer);previewNodes=null;draw();});
$("view").addEventListener("keydown",safe(async e=>{
 const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!delta)return;e.preventDefault();
 const o=project.objects.find(x=>x.id===selected),step=(e.shiftKey?10:1)/transform().scale;
 if(o?.kind==="point"&&project.space.dimension===2){await patch({objects:project.objects.map(x=>x.id===o.id?{...x,data:{coordinates:o.data.coordinates.map((v,i)=>v+step*delta[i])}}:x)});}
 else{extent=(extent||bounds()).map((x,i)=>x+step*delta[i%2]);draw();}
}));
$("load").onclick=safe(async()=>setPacket(await api("/projects","POST",{template:$("gallery").value,revision:project.revision,seed:Number($("seed").value)}),true));
$("blank").onclick=safe(async()=>{const dimension=Number(prompt("Coordinate dimension (2 or 3)","2"));if(![2,3].includes(dimension))return;setPacket(await api("/projects","POST",{revision:project.revision,blank:{dimension,unit:$("unit").value}}),true);});
$("saveView").onclick=safe(async()=>{const scene={...project.scenes[0],extent:extent||bounds()};if(project.space.dimension===3){delete scene.extent;scene.camera=[27,angle*180/Math.PI];}await patch({scenes:[scene,...project.scenes.slice(1)]});});
$("generate").onclick=safe(async()=>{setPacket(await api("/projects/"+pid+"/generate","POST",{revision:project.revision,count:Number($("pointCount").value),seed:Number($("seed").value),window:[-1,-1,1,1]}));});
$("prevPage").onclick=()=>{page=Math.max(0,page-1);showTable();};$("nextPage").onclick=()=>{page++;showTable();};
$("saveScene").onclick=safe(async()=>{await patch({scenes:[JSON.parse($("sceneSettings").value),...project.scenes.slice(1)]});});
$("annotate").onclick=safe(async()=>{const o=project.objects.find(o=>o.id===selected);if(o?.kind!=="point")throw Error("Select a point anchor");const scene=project.scenes[0],text=$("annotationText").value;if(!text)throw Error("Enter annotation text");await patch({scenes:[{...scene,annotations:[...(scene.annotations||[]),{text,anchor:o.data.coordinates,object_id:o.id}]},...project.scenes.slice(1)]});});
$("saveRequest").onclick=safe(async()=>{const req=currentRequest(),id=project.experiments[0]?.id||"user-experiment";const exp={id,request:req,source:"user-edited request",seed:Number($("seed").value)};await patch({experiments:[exp,...project.experiments.slice(1)],scenes:[{...project.scenes[0],experiment_id:id},...project.scenes.slice(1)]});});
$("pinRun").onclick=safe(async()=>{if(!result)throw Error("Run a computation first");pinned={revision:result.revision,input_hash:result.input_hash,output:structuredClone(result.output)};$("comparison").hidden=false;$("comparison").textContent=JSON.stringify({pinned},null,2);});
$("undo").onclick=safe(()=>history("undo"));$("redo").onclick=safe(()=>history("redo"));
$("fit").onclick=()=>{extent=null;draw();};$("rotate").onclick=()=>{angle+=.35;extent=null;draw();};
function zoom(f){const [a,b,c,d]=extent||bounds(),x=(a+c)/2,y=(b+d)/2;extent=[x+(a-x)*f,y+(b-y)*f,x+(c-x)*f,y+(d-y)*f];draw();}
$("zoomIn").onclick=()=>zoom(.8);$("zoomOut").onclick=()=>zoom(1.25);
$("theme").onclick=safe(async()=>{const dark=document.body.classList.toggle("dark");await patch({scenes:project.scenes.map(s=>({...s,theme:dark?"dark":"light"}))});});
$("apply").onclick=safe(async()=>{if(!selected)throw Error("Select an object");await patch({objects:project.objects.map(o=>o.id===selected?{...o,data:JSON.parse($("data").value)}:o)});});
const source={kind:"user",reference:"local construction",license:"user supplied"};
function newId(){return "o-"+crypto.randomUUID();}
$("addPoint").onclick=safe(async()=>{if(project.space.dimension!==2)throw Error("Select a 2D project");const id=newId();await patch({objects:[...project.objects,{id,kind:"point",data:{coordinates:[0,0]},source,attributes:{}}]});selected=id;showObjects();showTable();draw();});
$("addPolygon").onclick=safe(async()=>{if(project.space.dimension!==2)throw Error("Select a 2D project");const id=newId();await patch({objects:[...project.objects,{id,kind:"polygon",data:{exterior:[[0,0],[1,0],[1,1],[0,1]],holes:[]},source,attributes:{}}]});selected=id;showObjects();draw();});
$("deleteObject").onclick=safe(async()=>{await patch({objects:project.objects.filter(o=>o.id!==selected)});});
$("addConstruction").onclick=safe(async()=>{const op=$("operation").value==="triangle.centers"?"triangle.circumcenter":$("operation").value;await patch({constructions:[...project.constructions,{id:newId(),op,inputs:$("inputs").value.split(",").map(x=>x.trim()).filter(Boolean),branch_policy:"first",parameters:{}}]});});
$("operation").onchange=()=>{const op=capabilities.operations.find(x=>x.op===$("operation").value);$("inputs").value=op.inputs.map(k=>project.objects.find(o=>k.includes(o.kind))?.id||"").join(", ");$("parameters").value="{}";quickParams();};
$("run").onclick=safe(run);$("cancel").onclick=safe(async()=>{if(job){const r=await api("/runs/"+job+"/cancel","POST",{});job=null;$("quality").textContent=r.state;$("cancel").disabled=true;}});
$("import").onclick=safe(async()=>{const f=$("importFile").files[0];if(!f)throw Error("Select a file");const q=new URLSearchParams({format:$("importFormat").value,unit:$("unit").value,revision:project.revision});setPacket(await api("/projects/"+pid+"/imports?"+q,"POST",f,true),["json","bundle"].includes($("importFormat").value));});
$("parameters").onchange=quickParams;$("frameCount").onchange=()=>{$("frame").max=Math.max(0,Number($("frameCount").value)-1);$("frame").value=$("frame").max;draw();};$("frame").oninput=draw;$("step").onclick=()=>{$("frame").value=(Number($("frame").value)+1)%(Number($("frame").max)+1);draw();};
$("play").onclick=()=>{if(playing){clearInterval(playing);playing=null;$("play").textContent="Play";}else{$("frame").value=0;playing=setInterval(()=>{$("step").click();},1000/Number($("fps").value));$("play").textContent="Pause";}};
$("export").onclick=safe(async()=>{status("Rendering publication…");$("download").hidden=true;const x=await api("/projects/"+pid+"/renders","POST",{format:$("format").value,revision:project.revision,scene:"main",job_id:lastJob,frames:Number($("frameCount").value),fps:Number($("fps").value)});const a=$("download");a.href=x.url+"?download=true";a.hidden=false;a.textContent="Download "+$("format").value.toUpperCase()+" · "+x.size+" bytes";status("SHA-256: "+x.sha256);});
(async()=>{try{const s=await api("/session");token=s.token;pid=s.project_id;capabilities=await api("/capabilities");for(const [id,name] of Object.entries(capabilities.gallery))option($("gallery"),id,name);for(const x of capabilities.operations)option($("operation"),x.op,x.op);setPacket(await api("/projects/"+pid),true);$("cancel").disabled=true;}catch(e){status(e.message);}})();
