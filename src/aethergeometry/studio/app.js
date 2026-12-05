"use strict";
const $=id=>document.getElementById(id);
let token="",pid="",project=null,construction={},selected=null,result=null,job=null,capabilities=null,extent=null,drag=null,angle=.7,playing=null;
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
  project=p.project;construction=p.constructions.nodes;result=null;job=null;
  $("revision").textContent="Revision "+project.revision+" · "+project.space.unit;
  $("projectName").textContent=project.name;
  if(reset||!project.objects.some(o=>o.id===selected)){selected=project.objects[0]?.id||null;extent=null;}
  const exp=project.experiments[0];if(exp&&reset){$("operation").value=exp.request.op;$("inputs").value=exp.request.input_ids.join(", ");$("parameters").value=JSON.stringify(exp.request.parameters||{},null,2);}
  $("unit").value=project.space.unit;showObjects();draw();$("quality").textContent="No current run";$("diagnostics").textContent="Project hash: "+p.sha256;
}
function showObjects(){
  $("objects").replaceChildren();
  for(const o of project.objects){const b=document.createElement("button");b.textContent=o.id+" · "+o.kind;b.className=o.id===selected?"selected":"";b.onclick=()=>{selected=o.id;showObjects();draw();};$("objects").append(b);}
  const o=project.objects.find(o=>o.id===selected);$("selection").textContent=o?o.id+" / "+o.kind:"No object";
  $("data").value=o?JSON.stringify(o.data,null,2):"";
  $("nodes").replaceChildren();
  for(const [id,n] of Object.entries(construction)){const p=document.createElement("div");p.textContent=id+" · "+n.status+(n.diagnostic?" · "+n.diagnostic:"");$("nodes").append(p);}
}
const allCoords=o=>{
  const d=o.data;switch(o.kind){case"point":return[d.coordinates];case"point_set":case"polyline":return d.coordinates;case"segment":return[d.a,d.b];case"line":return[d.point];case"circle":return[[d.center[0]-d.radius,d.center[1]-d.radius],[d.center[0]+d.radius,d.center[1]+d.radius]];case"polygon":return[d.exterior,...d.holes].flat();case"triangle_mesh":return d.vertices;default:return[];}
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
  else if(o.kind==="point_set"||o.kind==="polyline"){if(o.kind==="polyline")path(d.coordinates,color);d.coordinates.forEach((p,i)=>dot(p,color,null,id,i));}
  else if(o.kind==="polygon"){polygon([d.exterior,...d.holes],color);d.exterior.forEach((p,i)=>dot(p,color,null,id,i));d.holes.forEach((r,j)=>r.forEach((p,i)=>dot(p,color,null,id,"h"+j+":"+i)));}
  else if(o.kind==="segment"){path([d.a,d.b],color);dot(d.a,color,null,id,0);dot(d.b,color,null,id,1);}
  else if(o.kind==="line"){const p=d.point,w=d.direction,l=Math.hypot(...w),s=Math.max(x1-x0,y1-y0)*2;path([p.map((x,i)=>x-w[i]/l*s),p.map((x,i)=>x+w[i]/l*s)],color);}
  else if(o.kind==="circle"){const [x,y]=xy(d.center);view.append(svg("circle",{cx:x,cy:y,r:d.radius*t.scale,stroke:color,fill:"none","stroke-width":1.6}));dot(d.center,color,o.id,id,0);}
  else if(o.kind==="triangle_mesh"){for(const f of d.faces)path(f.map(i=>d.vertices[i]),color,true,"none",.8);}
 }
 for(const o of project.objects)object(o,o.id===selected?"var(--blue)":"var(--orig)");
 for(const [id,n] of Object.entries(construction))if(n.status==="ok")object({id,kind:n.kind,data:n.data},"var(--teal)",false);
 const out=result?.output, color="var(--teal)", frame=Number($("frame").value),max=Number($("frame").max)+1,ratio=(frame+1)/max;
 $("traceLabel").textContent="Final result";
 function geom(g){if(!g)return;if(g.type==="Polygon"&&g.coordinates.length)polygon(g.coordinates,color);else if(g.type==="LineString")path(g.coordinates,color);else if(g.type==="Point"&&g.coordinates.length)dot(g.coordinates,color);else if(g.type==="GeometryCollection")g.geometries.forEach(geom);else if(g.type.startsWith("Multi"))g.coordinates.forEach(c=>geom({type:g.type.slice(5),coordinates:c}));}
 if(result?.status==="ok"&&out){
  if(out.geometry)geom(out.geometry);
  if(out.vertices&&out.dimension!==undefined){const trace=out.trace||[];if(trace.length&&frame<max-1){const event=trace[Math.min(trace.length-1,Math.floor(ratio*trace.length))];const o=project.objects.find(o=>o.kind==="point_set");const lookup=new Map(o.data.site_ids.map((id,i)=>[id,o.data.coordinates[i]]));path(event.stack.map(id=>lookup.get(id)),color);$("traceLabel").textContent="Actual event · "+event.chain+" "+event.event;}else path(out.vertices,color,out.dimension===2);}
  if(out.faces&&out.site_ids){const lookup=new Map(out.site_ids.map((id,i)=>[id,out.coordinates[i]]));for(const f of out.faces.slice(0,Math.ceil(out.faces.length*ratio)))path(f.map(id=>lookup.get(id)),color,true);$("traceLabel").textContent="Presentation only · final faces";}
  if(out.cells){for(const c of out.cells.slice(0,Math.ceil(out.cells.length*ratio)))polygon([c.vertices],color);$("traceLabel").textContent="Presentation only · final cells";}
  if(out.circumcenter){dot(out.circumcenter,color,"circumcenter");dot(out.incenter,color,"incenter");}
  if(out.points)out.points.forEach(p=>dot(p,color));
  if(out.neighbors)out.neighbors.forEach(p=>dot(p.coordinates,color,p.site_id));
  if(out.nodes&&out.segments)for(const e of out.segments)path(e.nodes.map(id=>out.nodes[id].xyz),color);
  if(out.boundary_edges){const m=project.objects.find(o=>o.kind==="triangle_mesh");const lookup=new Map(m.data.vertex_ids.map((id,i)=>[id,m.data.vertices[i]]));for(const e of [...out.boundary_edges,...out.nonmanifold_edges])path(e.map(id=>lookup.get(id)),"var(--bad)",false,"none",3);}
 }
 view.append(svg("text",{x:12,y:585,fill:"var(--sub)","font-size":12},"Grid "+step.toPrecision(3)+" "+project.space.unit+" · equal projected scale"));
}
async function patch(edit){const p=await api("/projects/"+pid,"PATCH",{revision:project.revision,edit});setPacket(p);}
async function history(action){setPacket(await api("/projects/"+pid,"PATCH",{revision:project.revision,history:action}));}
async function run(){
 if(job)throw Error("A computation is running");
 const req={op:$("operation").value,input_ids:$("inputs").value.split(",").map(x=>x.trim()).filter(Boolean),parameters:JSON.parse($("parameters").value||"{}"),revision:project.revision};
 const accepted=await api("/projects/"+pid+"/runs","POST",req);job=accepted.job_id;const current=job;
 $("quality").textContent="Running";$("cancel").disabled=false;
 while(job===current){
  const r=await api("/runs/"+current);
  if(!["running","queued","cancel_requested"].includes(r.state)){
   job=null;$("cancel").disabled=true;
   if(r.result&&r.result.revision===project.revision){result=r.result;$("quality").textContent=result.status+" · "+result.quality;$("diagnostics").textContent=JSON.stringify({input_hash:result.input_hash,output:result.output,validation:result.validation,diagnostics:result.diagnostics},null,2);draw();}
   else $("quality").textContent=r.state;
   return;
  }
  await new Promise(resolve=>setTimeout(resolve,150));
 }
}
function viewportPoint(event){const p=$("view").createSVGPoint();p.x=event.clientX;p.y=event.clientY;return p.matrixTransform($("view").getScreenCTM().inverse());}
function setPoint(o,index,p){const d=o.data;if(o.kind==="point")d.coordinates=p;else if(o.kind==="point_set"||o.kind==="polyline")d.coordinates[Number(index)]=p;else if(o.kind==="polygon"){if(index.startsWith("h")){const [j,i]=index.slice(1).split(":").map(Number);d.holes[j][i]=p;}else d.exterior[Number(index)]=p;}else if(o.kind==="segment")d[Number(index)?"b":"a"]=p;else if(o.kind==="circle")d.center=p;}
$("view").addEventListener("pointerdown",e=>{if(project.space.dimension!==2)return;const id=e.target.getAttribute("data-id");if(!id)return;selected=id;extent=extent||bounds();drag={id,index:e.target.getAttribute("data-index"),before:structuredClone(project.objects),transform:transform()};$("view").setPointerCapture(e.pointerId);});
$("view").addEventListener("pointermove",e=>{if(!drag)return;const p=viewportPoint(e),o=project.objects.find(o=>o.id===drag.id);setPoint(o,drag.index,drag.transform.inverse(p.x,p.y));draw();});
$("view").addEventListener("pointerup",safe(async()=>{if(!drag)return;const before=drag.before;drag=null;const next=structuredClone(project.objects);project.objects=before;await patch({objects:next});}));
$("view").addEventListener("pointercancel",()=>{if(drag){project.objects=drag.before;drag=null;draw();}});
$("load").onclick=safe(async()=>setPacket(await api("/projects","POST",{template:$("gallery").value,revision:project.revision}),true));
$("undo").onclick=safe(()=>history("undo"));$("redo").onclick=safe(()=>history("redo"));
$("fit").onclick=()=>{extent=null;draw();};$("rotate").onclick=()=>{angle+=.35;extent=null;draw();};
function zoom(f){const [a,b,c,d]=extent||bounds(),x=(a+c)/2,y=(b+d)/2;extent=[x+(a-x)*f,y+(b-y)*f,x+(c-x)*f,y+(d-y)*f];draw();}
$("zoomIn").onclick=()=>zoom(.8);$("zoomOut").onclick=()=>zoom(1.25);
$("theme").onclick=safe(async()=>{const dark=document.body.classList.toggle("dark");await patch({scenes:project.scenes.map(s=>({...s,theme:dark?"dark":"light"}))});});
$("apply").onclick=safe(async()=>{if(!selected)throw Error("Select an object");await patch({objects:project.objects.map(o=>o.id===selected?{...o,data:JSON.parse($("data").value)}:o)});});
const source={kind:"user",reference:"local construction",license:"user supplied"};
function newId(){return "o-"+crypto.randomUUID();}
$("addPoint").onclick=safe(async()=>{if(project.space.dimension!==2)throw Error("Select a 2D project");const id=newId();await patch({objects:[...project.objects,{id,kind:"point",data:{coordinates:[0,0]},source,attributes:{}}]});selected=id;showObjects();draw();});
$("addPolygon").onclick=safe(async()=>{if(project.space.dimension!==2)throw Error("Select a 2D project");const id=newId();await patch({objects:[...project.objects,{id,kind:"polygon",data:{exterior:[[0,0],[1,0],[1,1],[0,1]],holes:[]},source,attributes:{}}]});selected=id;showObjects();draw();});
$("deleteObject").onclick=safe(async()=>{await patch({objects:project.objects.filter(o=>o.id!==selected)});});
$("addConstruction").onclick=safe(async()=>{const op=$("operation").value==="triangle.centers"?"triangle.circumcenter":$("operation").value;await patch({constructions:[...project.constructions,{id:newId(),op,inputs:$("inputs").value.split(",").map(x=>x.trim()).filter(Boolean),branch_policy:"first",parameters:{}}]});});
$("operation").onchange=()=>{const op=capabilities.operations.find(x=>x.op===$("operation").value);$("inputs").value=op.inputs.map(k=>project.objects.find(o=>k.includes(o.kind))?.id||"").join(", ");$("parameters").value="{}";};
$("run").onclick=safe(run);$("cancel").onclick=safe(async()=>{if(job){const r=await api("/runs/"+job+"/cancel","POST",{});job=null;$("quality").textContent=r.state;$("cancel").disabled=true;}});
$("import").onclick=safe(async()=>{const f=$("importFile").files[0];if(!f)throw Error("Select a file");const q=new URLSearchParams({format:$("importFormat").value,unit:$("unit").value,revision:project.revision});setPacket(await api("/projects/"+pid+"/imports?"+q,"POST",f,true));});
$("frame").oninput=draw;$("step").onclick=()=>{$("frame").value=(Number($("frame").value)+1)%(Number($("frame").max)+1);draw();};
$("play").onclick=()=>{if(playing){clearInterval(playing);playing=null;$("play").textContent="Play";}else{$("frame").value=0;playing=setInterval(()=>{$("step").click();},100);$("play").textContent="Pause";}};
$("export").onclick=safe(async()=>{status("Rendering publication…");$("download").hidden=true;const x=await api("/projects/"+pid+"/renders","POST",{format:$("format").value,revision:project.revision,scene:"main",frames:Number($("frameCount").value),fps:Number($("fps").value)});const a=$("download");a.href=x.url+"?download=true";a.hidden=false;a.textContent="Download "+$("format").value.toUpperCase()+" · "+x.size+" bytes";status("SHA-256: "+x.sha256);});
(async()=>{try{const s=await api("/session");token=s.token;pid=s.project_id;capabilities=await api("/capabilities");for(const [id,name] of Object.entries(capabilities.gallery))option($("gallery"),id,name);for(const x of capabilities.operations)option($("operation"),x.op,x.op);setPacket(await api("/projects/"+pid),true);$("cancel").disabled=true;}catch(e){status(e.message);}})();
