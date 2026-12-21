"""Read metric joint positions from the source MCAP hand-pose protobuf channels, without assuming efforts."""
import struct,sys,json,hashlib
from pathlib import Path
import zstandard,numpy as np
def extract(file,plan):
    b=file.read_bytes();i=8
    hand={6:[],7:[]};times={6:[],7:[]}
    exclude=set(sum(plan['rounds'],[]))
    while i<len(b)-8:
        kind,size=struct.unpack_from('<BQ',b,i);i+=9
        if kind==6:
            if b[i+32:i+36]!=b'zstd':raise ValueError('expected ZSTD')
            buf=zstandard.ZstdDecompressor().decompress(b[i+44:i+size])
            j=0
            while j<len(buf):
                typ,n=struct.unpack_from('<BQ',buf,j);j+=9
                if typ==5:
                    k,seq,t=struct.unpack_from('<HIQ',buf,j)
                    if k in hand:
                        a=buf[j+22:j+n]
                        if len(times[k]) in exclude:points=np.full((21,3),np.nan)
                        else:
                            import re
                            starts=[v.end() for v in re.finditer(b'\x12\x43\x0a\x1b\x09',a)]
                            if len(starts)!=21:points=np.full((21,3),np.nan)
                            else:points=np.array([[struct.unpack_from('<d',a,p+h*9)[0]for h in range(3)]for p in starts])
                        times[k].append(t);hand[k].append(points)
                j+=n
        i+=size
    C=np.array([hand[6],hand[7]]);dt=(np.array(times[6],np.int64)-times[6][0])*1e-9
    if C.shape!=(2,plan['length'],21,3) or not np.array_equal(times[6],times[7]):raise ValueError('hand schema or clock')
    np.savez('hands.npz',position=C,time=dt)
    print(C.shape,np.isfinite(C[:,:,0,0]).sum(1))
if __name__=='__main__':extract(Path(sys.argv[1]),json.loads(Path('plan.json').read_text('utf8')))
