"""Small bounded rational predicate and construction kernel."""
from fractions import Fraction as F
import math
import numpy as np
from .contracts import coordinate, DomainError, P2

def point(p):
    if len(p)!=2: raise DomainError("expected 2D point")
    return tuple(coordinate(x) for x in p)

def rational(p):
    return tuple(F.from_float(x) for x in point(p))

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def sign(x):
    return (x>0)-(x<0)

def det(a,b,c):
    a,b,c=map(rational,(a,b,c))
    return cross(sub(b,a),sub(c,a))

def orient2d(a,b,c):
    """Sign of the exact determinant of represented binary64 points."""
    return sign(det(a,b,c))

def incircle(a,b,c,d):
    a,b,c,d=map(rational,(a,b,c,d))
    orientation=sign(cross(sub(b,a),sub(c,a)))
    if not orientation: raise DomainError("collinear triangle","degenerate")
    x,y,z=[sub(p,d) for p in (a,b,c)]
    norm=lambda p:p[0]**2+p[1]**2
    return orientation*sign(norm(x)*cross(y,z)-norm(y)*cross(x,z)+norm(z)*cross(x,y))

def intersect_segments(a,b,c,d):
    a,b,c,d=map(rational,(a,b,c,d))
    u,v=sub(b,a),sub(d,c)
    on=lambda p,x,y: cross(sub(p,x),sub(y,x))==0 and all(min(i,j)<=k<=max(i,j) for i,j,k in zip(x,y,p))
    if a==b or c==d:
        p,x,y=(a,c,d) if a==b else (c,a,b)
        return {"kind":"point","coordinates":list(map(float,p)),"construction":"exact_input"} if on(p,x,y) else {"kind":"none"}
    den=cross(u,v)
    if den:
        t=cross(sub(c,a),v)/den
        s=cross(sub(c,a),u)/den
        if not (0<=t<=1 and 0<=s<=1): return {"kind":"none"}
        p=tuple(x+t*y for x,y in zip(a,u))
        rounded=tuple(map(float,p))
        return {"kind":"point","coordinates":rounded,"construction":"rounded_rational",
                "max_coordinate_rounding_error":float(max(abs(F.from_float(x)-y) for x,y in zip(rounded,p)))}
    if cross(sub(c,a),u): return {"kind":"none"}
    common=sorted(set(p for p in (a,b,c,d) if on(p,a,b) and on(p,c,d)))
    if not common: return {"kind":"none"}
    if len(common)==1: return {"kind":"point","coordinates":list(map(float,common[0])),"construction":"exact_input"}
    return {"kind":"overlap_segment","coordinates":[list(map(float,p)) for p in (common[0],common[-1])]}

def intersect_lines(a,u,b,v):
    a,u,b,v=map(rational,(a,u,b,v))
    if u==(0,0) or v==(0,0): raise DomainError("zero direction","degenerate")
    den=cross(u,v)
    if not den: return {"kind":"infinite" if not cross(sub(b,a),u) else "none"}
    t=cross(sub(b,a),v)/den
    p=tuple(x+t*y for x,y in zip(a,u))
    return {"kind":"point","coordinates":list(map(float,p)),"construction":"rounded_rational"}

def midpoint(a,b):
    a,b=map(point,(a,b))
    return tuple(x+(y-x)*.5 for x,y in zip(a,b))

def project(p,a,b,segment=False):
    p,a,b=map(point,(p,a,b))
    u=np.subtract(b,a)
    scale=float(np.max(np.abs(u)))
    if scale==0:
        if not segment: raise DomainError("zero direction","degenerate")
        return {"point":a,"distance":math.dist(p,a),"t":0.0}
    unit=u/scale
    t=float(np.subtract(p,a)@unit/float(unit@unit)/scale)
    if not math.isfinite(t): raise DomainError("projection parameter overflow","numerical_failure")
    if segment: t=min(1.,max(0.,t))
    q=np.asarray(a)+t*u
    return {"point":q.tolist(),"distance":math.dist(p,q),"t":t}

def perpendicular_bisector(a,b):
    a,b=map(point,(a,b))
    dx,dy=sub(b,a)
    if dx==dy==0: raise DomainError("coincident endpoints","degenerate")
    return {"point":midpoint(a,b),"direction":(-dy,dx)}

def triangle_centers(a,b,c):
    a,b,c=map(point,(a,b,c))
    if not orient2d(a,b,c): raise DomainError("collinear triangle","degenerate")
    v=np.asarray([a,b,c]); w=v[1:]-v[0]
    if not np.isfinite(np.linalg.cond(w)) or np.linalg.cond(w)>1e14:
        raise DomainError("ill-conditioned circumcenter","numerical_failure")
    try: offset=np.linalg.solve(2*w,np.sum(w*w,axis=1))
    except np.linalg.LinAlgError as e: raise DomainError(str(e),"numerical_failure") from e
    cc=v[0]+offset
    radii=np.linalg.norm(v-cc,axis=1)
    residual=float(np.ptp(radii))
    if not np.isfinite(cc).all() or residual>1e-9*max(float(max(radii)),1e-300):
        raise DomainError("circumcenter residual","numerical_failure")
    lengths=np.array([math.dist(b,c),math.dist(a,c),math.dist(a,b)])
    ic=(lengths@v)/lengths.sum()
    return {"circumcenter":cc.tolist(),"circumradius":float(radii[0]),"incenter":ic.tolist(),"radius_residual":residual}

def barycentric(p,a,b,c):
    p,a,b,c=map(rational,(p,a,b,c))
    den=cross(sub(b,a),sub(c,a))
    if not den: raise DomainError("collinear triangle","degenerate")
    y=cross(sub(p,a),sub(c,a))/den
    z=cross(sub(b,a),sub(p,a))/den
    x=1-y-z
    return {"weights":[float(x),float(y),float(z)],"covers":all(w>=0 for w in (x,y,z))}

def circle_line(center,radius,p,d):
    center,p,d=map(rational,(center,p,d))
    r=F.from_float(coordinate(radius))
    if r<0: raise DomainError("negative radius")
    w=sub(p,center); aa=sum(x*x for x in d)
    if not aa: raise DomainError("zero direction","degenerate")
    bb=2*sum(x*y for x,y in zip(w,d)); cc=sum(x*x for x in w)-r*r
    disc=bb*bb-4*aa*cc
    if disc<0: return {"kind":"none","points":[]}
    mid=-bb/(2*aa)
    foot=[float(x+mid*y) for x,y in zip(p,d)]
    if not disc:
        if not math.isclose(math.dist(foot,list(map(float,center))),float(r),rel_tol=1e-9,abs_tol=1e-12*max(float(r),1e-300)):
            raise DomainError("tangent coordinate residual","numerical_failure")
        return {"kind":"tangent","points":[foot]}
    step=math.sqrt(float(disc/(4*aa*aa)))
    pts=[[x+s*step*float(y) for x,y in zip(foot,d)] for s in (-1,1)]
    if pts[0]==pts[1]: raise DomainError("distinct intersections collapse in binary64","numerical_failure")
    if not all(math.isclose(math.dist(q,list(map(float,center))),float(r),rel_tol=1e-9,abs_tol=1e-12*max(float(r),1e-300)) for q in pts):
        raise DomainError("circle residual","numerical_failure")
    return {"kind":"two","points":pts}

def circle_circle(a,r,b,s):
    a,b=map(rational,(a,b))
    r,s=map(lambda x:F.from_float(coordinate(x)),(r,s))
    if min(r,s)<0: raise DomainError("negative radius")
    d=sub(b,a); d2=sum(x*x for x in d)
    if not d2:
        if r==s==0: return {"kind":"tangent","points":[list(map(float,a))]}
        return {"kind":"infinite" if r==s else "none","points":[]}
    if d2>(r+s)**2 or d2<(r-s)**2: return {"kind":"none","points":[]}
    t=(r*r-s*s+d2)/(2*d2)
    foot=[float(x+t*y) for x,y in zip(a,d)]
    h2=r*r-t*t*d2
    if not h2:
        if any(not math.isclose(math.dist(foot,list(map(float,center))),float(radius),rel_tol=1e-9,abs_tol=1e-12*max(float(radius),1e-300)) for center,radius in ((a,r),(b,s))):
            raise DomainError("tangent coordinate residual","numerical_failure")
        return {"kind":"tangent","points":[foot]}
    if h2<0: raise DomainError("negative exact height","numerical_failure")
    k=math.sqrt(float(h2/d2)); perp=(-float(d[1]),float(d[0]))
    pts=[[x+sg*k*y for x,y in zip(foot,perp)] for sg in (-1,1)]
    if pts[0]==pts[1]: raise DomainError("distinct intersections collapse in binary64","numerical_failure")
    for q in pts:
        for center,radius in ((a,r),(b,s)):
            if not math.isclose(math.dist(q,list(map(float,center))),float(radius),rel_tol=1e-9,abs_tol=1e-12*max(float(radius),1e-300)):
                raise DomainError("circle residual","numerical_failure")
    return {"kind":"two","points":pts}

def affine(points,matrix,offset):
    m=np.asarray(matrix,dtype=float); t=np.asarray(offset,dtype=float)
    if m.shape not in ((2,2),(3,3)) or t.shape!=(len(m),) or not np.isfinite(m).all() or not np.isfinite(t).all():
        raise DomainError("invalid affine map")
    p=np.asarray(points,dtype=float)
    if p.ndim!=2 or p.shape[1]!=len(m): raise DomainError("dimension mismatch")
    result=p@m.T+t
    if not np.isfinite(result).all() or np.max(np.abs(result),initial=0)>1e9: raise DomainError("transformed coordinates outside domain")
    if len(m)==2:
        a,b,c,d=map(lambda v:F(float(v)),m.ravel())
        exact=a*d-b*c
    else:
        a,b,c,d,e,f,g,h,i=map(lambda v:F(float(v)),m.ravel())
        exact=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)
    return {"coordinates":result.tolist(),"determinant":float(np.linalg.det(m)),
            "determinant_sign":sign(exact),"singular":exact==0}

def line_from_points(a,b):
    a,b=map(point,(a,b))
    d=sub(b,a)
    if d==(0,0): raise DomainError("coincident points","degenerate")
    return {"point":a,"direction":d}

def angle_between(a,b):
    a,b=map(point,(a,b))
    na=math.hypot(*a);nb=math.hypot(*b)
    if not na or not nb: raise DomainError("zero vector","degenerate")
    u=[x/na for x in a];v=[x/nb for x in b]
    return math.atan2(abs(cross(u,v)),sum(x*y for x,y in zip(u,v)))

def angle_bisector(a,b,c):
    a,b,c=map(point,(a,b,c))
    u=sub(a,b);v=sub(c,b);nu=math.hypot(*u);nv=math.hypot(*v)
    if not nu or not nv: raise DomainError("zero ray","degenerate")
    # Exact collinearity and dot-product sign distinguish opposing rays.
    ru,rv=sub(rational(a),rational(b)),sub(rational(c),rational(b))
    if cross(ru,rv)==0 and sum(x*y for x,y in zip(ru,rv))<0:
        raise DomainError("opposite rays","degenerate")
    d=tuple(x/nu+y/nv for x,y in zip(u,v))
    if math.hypot(*d)<1e-14: raise DomainError("ill-conditioned angle bisector","numerical_failure")
    return {"point":b,"direction":d}

def circle_from_center_point(a,b):
    a,b=map(point,(a,b))
    return {"center":a,"radius":math.dist(a,b)}

def circle_through_three(a,b,c):
    r=triangle_centers(a,b,c)
    return {"center":r["circumcenter"],"radius":r["circumradius"],"radius_residual":r["radius_residual"]}
