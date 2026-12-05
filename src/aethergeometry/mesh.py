"""Indexed mesh inspection without implicit processing or solid certification."""
from collections import defaultdict
import math
import numpy as np
from .contracts import TriangleMesh, DomainError

def arrays(data):
    m=TriangleMesh.model_validate(data)
    v=np.array(m.vertices,dtype=float).reshape(-1,3)
    f=np.array(m.faces,dtype=np.int64).reshape(-1,3)
    if len(f):
        n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
        if np.any(np.linalg.norm(n,axis=1)==0): raise DomainError("zero geometric area face")
    return m,v,f

def mesh_inspect(data):
    m,v,f=arrays(data)
    edges=defaultdict(list); links=defaultdict(list); duplicate=[]; seen={}
    for i,(a,b,c) in enumerate(m.faces):
        key=tuple(sorted((a,b,c)))
        if key in seen: duplicate.append(m.face_ids[i])
        seen[key]=i
        for u,w in ((a,b),(b,c),(c,a)): edges[tuple(sorted((u,w)))].append((i,u,w))
        for u,w,z in ((a,b,c),(b,c,a),(c,a,b)): links[u].append((w,z))
    boundary=[e for e,x in edges.items() if len(x)==1]; nonmanifold=[e for e,x in edges.items() if len(x)>2]
    winding=[e for e,x in edges.items() if len(x)==2 and x[0][1:]==x[1][1:]]
    bad_vertices=[]
    def components(graph):
        unseen=set(graph); result=[]
        while unseen:
            stack=[unseen.pop()]; comp=[]
            while stack:
                a=stack.pop(); comp.append(a)
                for b in graph[a]:
                    if b in unseen: unseen.remove(b); stack.append(b)
            result.append(sorted(comp))
        return sorted(result)
    for i,segments in links.items():
        g=defaultdict(list)
        for a,b in segments: g[a].append(b); g[b].append(a)
        degrees=[len(x) for x in g.values()]
        if len(components(g))!=1 or any(n>2 for n in degrees) or degrees.count(1) not in (0,2): bad_vertices.append(i)
    graph={i:set() for i in range(len(f))}
    for x in edges.values():
        first=x[0][0]
        for i,*_ in x[1:]:
            graph[first].add(i);graph[i].add(first)
    comps=components(graph)
    origin=v[0] if len(v) else np.zeros(3); w=v-origin
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    areas=np.linalg.norm(n,axis=1)/2
    volume=math.fsum(float(np.dot(w[a],np.cross(w[b],w[c])))/6 for a,b,c in f)
    ids=lambda es:[[m.vertex_ids[i] for i in e] for e in es]
    surface_centroid=(np.sum((v[f[:,0]]+v[f[:,1]]+v[f[:,2]])/3*areas[:,None],axis=0)/math.fsum(areas)).tolist() if len(f) else None
    return {"vertices":len(v),"active_vertices":len(links),"edges":len(edges),"faces":len(f),
            "euler_characteristic":len(links)-len(edges)+len(f),"boundary_edges":ids(boundary),
            "nonmanifold_edges":ids(nonmanifold),"winding_conflicts":ids(winding),
            "nonmanifold_vertices":[m.vertex_ids[i] for i in bad_vertices],"duplicate_faces":duplicate,
            "isolated_vertices":[m.vertex_ids[i] for i in range(len(v)) if i not in links],
            "components":[[m.face_ids[i] for i in c] for c in comps],
            "surface_area":math.fsum(areas),"raw_signed_volume":volume,"physical_volume":None,
            "solid_status":"unverified_solid","watertight_topology":bool(len(f) and not boundary and not nonmanifold and not bad_vertices and not duplicate),
            "orientation_consistent":not winding,"surface_centroid":surface_centroid,"volume_reference_origin":origin.tolist(),
            "normals":(n/(2*areas[:,None])).tolist() if len(f) else []}

def mesh_section(data,origin,normal,tolerance=0.0):
    m,v,f=arrays(data)
    o=np.asarray(origin,dtype=float); n=np.asarray(normal,dtype=float)
    if o.shape!=(3,) or n.shape!=(3,) or not np.isfinite(o).all() or not np.isfinite(n).all() or not math.isfinite(tolerance) or tolerance<0:
        raise DomainError("invalid plane")
    length=math.hypot(*n)
    if length==0: raise DomainError("zero plane normal","degenerate")
    n=n/length; axis=np.eye(3)[np.argmin(np.abs(n))]; u=np.cross(axis,n); u/=np.linalg.norm(u); w=np.cross(n,u)
    ds=(v-o)@n; sides=np.where(np.abs(ds)<=tolerance,0,np.sign(ds))
    nodes={}; segs={}; points=set(); coplanar=[]
    def vertex(i):
        key=("vertex",i); nodes[key]=v[i].copy(); return key
    def edge(i,j):
        i,j=sorted((i,j)); key=("edge",i,j)
        if key not in nodes: nodes[key]=v[i]+(ds[i]/(ds[i]-ds[j]))*(v[j]-v[i])
        return key
    for idx,face in enumerate(m.faces):
        if all(sides[i]==0 for i in face): coplanar.append(m.face_ids[idx]); continue
        hits=set()
        for i,j in zip(face,face[1:]+face[:1]):
            if sides[i]==0: hits.add(vertex(i))
            if sides[i]*sides[j]<0: hits.add(edge(i,j))
        if len(hits)==1: points.update(hits)
        elif len(hits)==2: segs.setdefault(tuple(sorted(hits)),[]).append(m.face_ids[idx])
    graph=defaultdict(set)
    for a,b in segs: graph[a].add(b); graph[b].add(a)
    loops=[]; chains=[]; remaining=set(segs)
    while remaining:
        a,b=min(remaining); component={a,b}; todo=[a,b]
        while todo:
            for q in graph[todo.pop()]:
                if q not in component: component.add(q); todo.append(q)
        local={e for e in remaining if e[0] in component}; remaining-=local
        if all(len(graph[q])==2 for q in component):
            start=min(component); path=[start]; prev=None; cur=start
            while True:
                nxt=min(graph[cur]-({prev} if prev is not None else set()))
                if nxt==start: break
                path.append(nxt); prev,cur=cur,nxt
            loops.append(path)
        else: chains.append(sorted(local))
    from shapely.geometry import Polygon
    xy=lambda p:[float((p-o)@u),float((p-o)@w)]
    ring=[ [xy(nodes[k]) for k in loop] for loop in loops]
    area=None
    if len(ring)==1 and not chains and not coplanar:
        poly=Polygon(ring[0])
        if poly.is_valid: area=poly.area
    keystr=lambda k:":".join(map(str,k))
    residual=max((abs(float((p-o)@n)) for p in nodes.values()),default=0.)
    scale=max(1.,float(np.max(np.abs(v-o),initial=0.)))
    allowance=float(tolerance+64*np.finfo(float).eps*scale)
    if residual>allowance:raise DomainError("section plane residual exceeds declared tolerance plus rounding bound","numerical_failure")
    basis_residual=max(abs(float(u@n)),abs(float(w@n)),abs(float(u@w)),abs(float(u@u)-1),abs(float(w@w)-1))
    reconstruction=max((float(np.linalg.norm((p-o)-xy(p)[0]*u-xy(p)[1]*w)) for p in nodes.values()),default=0.)
    if reconstruction>allowance*2:raise DomainError("section reconstruction residual","numerical_failure")
    return {"origin":o.tolist(),"normal":n.tolist(),"basis":[u.tolist(),w.tolist()],"plane_tolerance":tolerance,
            "nodes":{keystr(k):{"xyz":p.tolist(),"xy":xy(p)} for k,p in nodes.items()},
            "segments":[{"nodes":[keystr(a),keystr(b)],"face_ids":faces} for (a,b),faces in segs.items()],
            "isolated_points":[keystr(k) for k in sorted(points-set(graph))],"coplanar_faces":coplanar,"loops":ring,
            "open_or_branched_components":len(chains),"branch_nodes":[keystr(k) for k,v in graph.items() if len(v)>2],
            "area":area,"area_status":"single_simple_loop" if area is not None else "undefined",
            "max_plane_residual":residual,"plane_residual_allowance":allowance,"basis_orthogonality_residual":basis_residual,"max_reconstruction_residual":reconstruction,"open_or_branched_edges":[[[keystr(a),keystr(b)] for a,b in chain] for chain in chains]}
