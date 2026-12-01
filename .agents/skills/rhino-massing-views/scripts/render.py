"""Render planar vertical Rhino extrusions using orthographic projection and depth buffers."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import mapbox_earcut as earcut
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import rhino3dm as rh

W,H = 1580,1080

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def unit(v):
    return np.asarray(v)/np.linalg.norm(v)

def camera(direction):
    f=unit(direction)
    x=unit(np.cross([0,0,1],f)) if abs(f[2])<.9999 else np.array([1.,0,0])
    return np.array([x,np.cross(f,x),f]).T

def load_scene(model):
    tris=[]; colors=[]; open_profiles=[]; levels=[]; roofs=0; gaps=[]
    def facet(p,c):
        tris.append(np.array(p)); colors.append(c)
    def cap(p,z):
        nonlocal roofs
        xy=np.ascontiguousarray(p[:,:2])
        ids=earcut.triangulate_float64(xy,np.array([len(xy)],np.uint32)).reshape(-1,3)
        for face in ids: facet(np.column_stack((xy[face],np.full(3,z))),[217,206,183])
        roofs+=1
    for obj in model.Objects:
        g=obj.Geometry
        if isinstance(g,rh.Curve):continue
        if not isinstance(g,rh.Extrusion) or g.ProfileCount!=1:raise ValueError('输入含不支持的三维对象')
        base=g.Profile3d(0,0); top=g.Profile3d(0,1)
        a=base.TryGetPolyline(); b=top.TryGetPolyline()
        if a is None or b is None:raise ValueError('轮廓需要为折线')
        p,q=[np.array([[v.X,v.Y,v.Z] for v in poly]) for poly in (a,b)]
        if not np.allclose(p[:,:2],q[:,:2]) or np.ptp(q[:,2])>1e-6 or np.ptp(p[:,2])>1e-6: raise ValueError('仅支持水平轮廓的竖向拉伸')
        z=q[0,2]; levels.append(round(z-p[0,2],5))
        for i in range(len(p)-1):
            c=[206,199,182] if base.IsClosed else [190,174,147]
            facet([p[i],p[i+1],q[i+1]],c); facet([p[i],q[i+1],q[i]],c)
        if base.IsClosed:cap(p[:-1],z)
        else:open_profiles.append((p,z))
    if not tris:raise ValueError('未找到可渲染的拉伸体')
    if len(open_profiles)==2:
        (a,z),(b,k)=open_profiles
        for candidate in [b,b[::-1]]:
            dist=[np.linalg.norm(a[-1]-candidate[0]),np.linalg.norm(candidate[-1]-a[0])]
            if abs(k-z)<1e-6 and max(dist)<=60*model.Settings.ModelAbsoluteTolerance:
                cap(np.vstack([a,candidate]),z);gaps=list(map(float,dist));break
    bounds=np.array(tris).reshape(-1,3)
    lo=bounds.min(0); hi=bounds.max(0)
    # Two low-poly standing figures, positioned outside the southern footprint.
    size=(hi[2]-lo[2])*.030
    def body(x,y,z,height,rx,ry,color):
        rings=[]
        for a in np.linspace(-np.pi/2,np.pi/2,7):
            rings.append([[x+rx*np.cos(a)*np.cos(t),y+ry*np.cos(a)*np.sin(t),z+height*(1+np.sin(a))/2] for t in np.linspace(0,2*np.pi,11)])
        for low,high in zip(rings,rings[1:]):
            for j in range(10):
                facet([low[j],low[j+1],high[j+1]],color);facet([low[j],high[j+1],high[j]],color)
    for shift in (0,.54):
        x=(hi[0]+lo[0])*.5+shift;y=lo[1]-.42-shift*.25;z=lo[2];s=size
        for dx in (-.07,.07):body(x+dx*s,y,z,s*.53,s*.053,s*.057,[64,68,65])
        body(x,y,z+s*.43,s*.38,s*.15,s*.095,[157,89,61])
        body(x,y,z+s*.80,s*.20,s*.084,s*.084,[98,79,63])
    return np.array(tris),np.array(colors),dict(objects=len(model.Objects),extrusions=len(levels),heights=sorted(set(levels)),roof_regions=roofs,joined_endpoint_gaps=gaps)

def raster(tris,basis,size,pad):
    w,h=size; verts=tris@basis
    lo=verts.min((0,1));hi=verts.max((0,1))
    scale=min((w-2*pad)/(hi[0]-lo[0]),(h-2*pad)/(hi[1]-lo[1]))
    offset=np.array([w/2-(lo[0]+hi[0])*scale/2,h/2+(lo[1]+hi[1])*scale/2])
    pixels=verts[:,:,:2]*[scale,-scale]+offset
    depth=np.full((h,w),-np.inf,np.float32); face=np.full((h,w),-1,np.int32)
    for i,(p,triangle) in enumerate(zip(pixels,verts)):
        a,b,c=p; e=b-a; f=c-a; den=e[0]*f[1]-e[1]*f[0]
        if abs(den)<1e-7:continue
        x0,y0=np.maximum(np.floor(p.min(0)).astype(int),0);x1,y1=np.minimum(np.ceil(p.max(0)).astype(int),[w-1,h-1])
        if x1<x0 or y1<y0:continue
        y,x=np.ogrid[y0:y1+1,x0:x1+1];x=x+.5-a[0];y=y+.5-a[1]
        u=(x*f[1]-y*f[0])/den;v=(y*e[0]-x*e[1])/den
        z=triangle[0,2]+u*(triangle[1,2]-triangle[0,2])+v*(triangle[2,2]-triangle[0,2])
        d=depth[y0:y1+1,x0:x1+1]; valid=(u>=0)&(v>=0)&(u+v<=1)&(z>d)
        d[valid]=z[valid];face[y0:y1+1,x0:x1+1][valid]=i
    return depth,face,scale,offset

def render(tris,colors,view,light,output):
    basis=camera({'axo':[.54,-.78,.92],'plan':[0,0,1],'elevation':[0,-1,0]}[view])
    sun=unit([-.6,-.65,1.55] if light=='day' else [-1,-.4,.52])
    sb=camera(sun);sd,_,ss,so=raster(tris,sb,(1600,1600),45)
    depth,face,sc,off=raster(tris,basis,(W,H),100)
    y,x=np.indices((H,W));mask=face>=0
    cx=(x+.5-off[0])/sc;cy=(off[1]-y-.5)/sc
    cz=np.zeros_like(cx) if basis[2,2]<1e-8 else -(cx*basis[2,0]+cy*basis[2,1])/basis[2,2]
    world=np.stack([cx,cy,np.where(mask,depth,cz)],-1)@basis.T
    shadowcoords=world@sb;ij=np.rint(shadowcoords[:,:,:2]*[ss,-ss]+so).astype(int).clip(0,1599)
    shadow=(sd[ij[:,:,1],ij[:,:,0]]>shadowcoords[:,:,2]+.12)
    if view=='plan':shadow[:]=False
    if view=='elevation':shadow[~mask]=False
    normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
    normals[(normals@basis[:,2])<0]*=-1
    shaded=colors*(.70+.30*np.maximum(0,normals@sun)[:,None])
    rgb=np.where(mask[:,:,None],shaded[face],np.array([247,246,241]))*np.where(shadow[:,:,None],.84,1.)
    # Outline actual depth discontinuities, without drawing triangulation diagonals.
    edge=np.zeros(mask.shape,bool)
    for axis in (0,1):
        other=np.roll(mask,1,axis)
        dz=np.abs(np.where(mask,depth,0)-np.roll(np.where(mask,depth,0),1,axis))
        edge|=mask&((~other)|(dz>.34))
    rgb[edge]*=.76
    pic=Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    canvas=Image.new('RGB',(W,H+128),(247,246,241));canvas.paste(pic)
    d=ImageDraw.Draw(canvas)
    def font(n):
        for path in ('C:/Windows/Fonts/arial.ttf','DejaVuSans.ttf'):
            try:return ImageFont.truetype(path,n)
            except OSError:pass
        return ImageFont.load_default()
    d.line((64,H,W-64,H),fill=(169,165,154),width=1)
    title={'axo':'Axonometric','plan':'Roof plan','elevation':'Elevation from -Y'}[view]
    d.text((64,H+22),title,font=font(36),fill=(49,51,46))
    d.text((65,H+77),'THE VENETIAN MACAO   /   STUDENT MASSING STUDY',font=font(17),fill=(94,93,86))
    d.text((W-64,H+43),'DIFFUSE DAYLIGHT' if light=='day' else 'LOW ANGLE LIGHT',anchor='ra',font=font(20),fill=(91,83,68))
    canvas.save(output)

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--input',type=Path,required=True);cli.add_argument('--view',choices=['plan','axo','elevation'],required=True)
    cli.add_argument('--light',choices=['day','late'],required=True);cli.add_argument('--out',type=Path,required=True)
    a=cli.parse_args()
    if not a.input.is_file():cli.exit(2,'缺少指定的 Rhino 模型文件，未生成图片。\n')
    if a.out.exists():cli.exit(2,'输出文件已存在，请换一个名称。\n')
    m=rh.File3dm.Read(str(a.input))
    if m is None:cli.exit(2,'无法读取模型。\n')
    triangles,colors,info=load_scene(m)
    render(triangles,colors,a.view,a.light,a.out)
    print(json.dumps(dict(input_sha256=digest(a.input),output_sha256=digest(a.out),skill_sha256=digest(Path(__file__).resolve().parents[1]/'SKILL.md'),script_sha256=digest(Path(__file__)),**vars(a),**info),default=str))

if __name__=='__main__':main()
