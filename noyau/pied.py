"""Pied de fichier parquet nettoye (thrift compact), sans toucher a l'original.
Motif : pyarrow 19.0.0 refuse les SizeStatistics ecrites par arrow 21.
Champs retires de ColumnMetaData : 16 (size_statistics) ; et pour TEST aussi 12 (statistics)."""
import struct, io
def varint(b,p):
    r=s=0
    while True:
        x=b[p]; p+=1; r|=(x&127)<<s; s+=7
        if x<128: return r,p
def enc(n):
    o=bytearray()
    while n>127: o.append(n&127|128); n>>=7
    o.append(n); return bytes(o)
def saute(b,p,t):
    if t in(1,2): return p
    if t==3: return p+1
    if t in(4,5,6): return varint(b,p)[1]
    if t==7: return p+8
    if t==8: n,p=varint(b,p); return p+n
    if t in(9,10):
        h=b[p]; p+=1; n=h>>4; e=h&15
        if n==15: n,p=varint(b,p)
        for _ in range(n): p=p+1 if e in(1,2) else saute(b,p,e)
        return p
    if t==12:
        while b[p]:
            h=b[p]; p+=1
            if h>>4==0: p=varint(b,p)[1]
            p=saute(b,p,h&15)
        return p+1
    raise ValueError(t)
def struct_(b,p,regle):
    """regle: {fid: None (retirer) | ('s',regle) | ('l',regle)}"""
    out=bytearray(); fid=prec=0
    while b[p]:
        h=b[p]; p+=1; t=h&15
        if h>>4: fid+=h>>4
        else:
            z,p=varint(b,p); fid=(z>>1)^-(z&1)
        r=regle.get(fid,0)
        if r is None: p=saute(b,p,t); continue
        if r==0: q=saute(b,p,t); corps=b[p:q]; p=q
        elif r[0]=='s': corps,p=struct_(b,p,r[1])
        else:
            hh=b[p]; q=p+1; n=hh>>4
            if n==15: n,q=varint(b,q)
            parts=[b[p:q]]; p=q
            for _ in range(n): c,p=struct_(b,p,r[1]); parts.append(c)
            corps=b''.join(parts)
        d=fid-prec
        if 0<d<16: out.append(d<<4|t)
        else: out.append(t); out+=enc((fid<<1)^(fid>>63))
        out+=corps; prec=fid
    out.append(0); return bytes(out),p+1
def pied(chemin,retirer):
    with open(chemin,'rb') as f:
        f.seek(0,2); N=f.tell(); f.seek(N-8); n,m=struct.unpack('<I4s',f.read(8)); assert m==b'PAR1'
        f.seek(N-8-n); b=f.read(n)
    cmd={k:None for k in retirer}
    new,_=struct_(b,0,{4:('l',{1:('l',{3:('s',cmd)})})})
    return N-8-n, new+struct.pack('<I4s',len(new),b'PAR1')
class Vue(io.RawIOBase):
    """octets d'origine [0,debut) + pied nettoye ; lecture seule"""
    def __init__(s,chemin,debut,p): s.f=open(chemin,'rb',buffering=0); s.d=debut; s.p=p; s.o=0; s.N=debut+len(p)
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.o
    def seek(s,o,w=0): s.o=o if w==0 else (s.o+o if w==1 else s.N+o); return s.o
    def read(s,n=-1):
        if n is None or n<0: n=s.N-s.o
        n=min(n,s.N-s.o); out=b''
        if s.o<s.d and n>0:
            k=min(n,s.d-s.o); s.f.seek(s.o)
            while len(out)<k:
                x=s.f.read(k-len(out))
                if not x: raise EOFError
                out+=x
        if len(out)<n: a=s.o+len(out)-s.d; out+=s.p[a:a+n-len(out)]
        s.o+=len(out); return out
