"""Offline structural checks for a future TWRP boot image. Does not touch devices."""
from pathlib import Path
import gzip, hashlib, struct, sys

root=Path(__file__).resolve().parents[1]
device=root/'device/motorola/fiji_64'
def check(ok,message):
    if not ok: raise SystemExit('FAIL: '+message)
def cpio(data):
    check(data[:2]==b'\x1f\x8b','expected gzip recovery ramdisk')
    data=gzip.decompress(data);p=0;files={}
    while data[p:p+6] in [b'070701',b'070702']:
        h=data[p:p+110];size=int(h[54:62],16);ns=int(h[94:102],16)
        name=data[p+110:p+110+ns-1].decode().removeprefix('./')
        start=(p+110+ns+3)&~3
        if name=='TRAILER!!!':break
        check(start+size<=len(data),'cpio bounds')
        files[name]=data[start:start+size];p=(start+size+3)&~3
    return files
check(len(sys.argv)==2,'usage: python3 tools/verify_boot.py /path/to/boot.img')
b=Path(sys.argv[1]).read_bytes()
check(b[:8]==b'ANDROID!','Android boot magic')
check(len(b)<=33554432,'fits boot partition')
ks,ka,rs,ra,ss,sa,ta,page,hv,osv=struct.unpack_from('<10I',b,8)
check((page,hv,ka,ra,ta)==(2048,1,0x40080000,0x51b00000,0x47880000),'stock header layout')
check(ss==0,'unexpected second-stage payload')
check(osv==((9<<25)|(22<<4)|1),'stock Android 9 / January 2022 boot metadata')
check(b[page:page+ks]==(device/'prebuilt/kernel').read_bytes(),'exact stock kernel + appended DTB')
align=lambda x:(x+page-1)//page*page
ro=page+align(ks)
check(rs>0 and ro+rs<=len(b),'ramdisk bounds')
files=cpio(b[ro:ro+rs])
check(any(n in files for n in ['sbin/recovery','system/bin/recovery']),'recovery executable present')
for name in ['sbin/fiji-logs','init.recovery.mt6765.rc']:
    check(files.get(name)==(device/'recovery/root'/name).read_bytes(),'prepared file: '+name)
check(files.get('etc/recovery.fstab')==(device/'recovery.fstab').read_bytes(),'prepared recovery fstab')
check(b'import /init.recovery.${ro.hardware}.rc' in files.get('init.rc',b''),'platform init import')
size,off,header_size=struct.unpack_from('<IQI',b,1632)
dtbo=(device/'prebuilt/recovery-dtbo.img').read_bytes()
check(header_size==1648 and size==len(dtbo) and off%page==0,'header v1 recovery DTBO layout')
check(off+size<=len(b) and b[off:off+size]==dtbo,'exact stock logical recovery DTBO')
check(off>=ro+align(rs),'DTBO does not overlap ramdisk')
print('PASS: stock kernel, header, DTBO, recovery files and size. SHA256='+hashlib.sha256(b).hexdigest())
print('Offline checks only. Does not prove boot, touch, storage, pstore persistence or restoration.')
