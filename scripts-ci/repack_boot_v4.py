#!/usr/bin/env python3
"""Replace the kernel in an Android boot.img (header v4) with a new Image.
Keeps the stock header/ramdisk, pads to the original size, drops the AVB footer
(flash vbmeta with verification disabled, as with any custom boot).
usage: repack_boot_v4.py stock_boot.img Image out_boot.img"""
import struct, sys
stock, image, out = sys.argv[1:4]
d = open(stock, 'rb').read()
assert d[:8] == b'ANDROID!'
ksz, rsz, osv, hsz, r0, r1, r2, r3 = struct.unpack('<8I', d[8:40])
ver = struct.unpack('<I', d[40:44])[0]
assert ver == 4, 'header version %d' % ver
pg = 4096
al = lambda n: (n + pg - 1) // pg * pg
kernel_off = pg
ramdisk_off = kernel_off + al(ksz)
ramdisk = d[ramdisk_off:ramdisk_off + rsz]
sig_off = ramdisk_off + al(rsz)
sigsz = struct.unpack('<I', d[1580:1584])[0]
sig = d[sig_off:sig_off + al(sigsz)] if sigsz else b''
k = open(image, 'rb').read()
hdr = bytearray(d[:pg])
hdr[8:12] = struct.pack('<I', len(k))
# header SHA/id field (not used by v4 loaders) left as-is
body = bytes(hdr) + k + b'\0' * (al(len(k)) - len(k)) + ramdisk + b'\0' * (al(rsz) - rsz) + sig
assert len(body) <= 64 * 1024 * 1024, 'new boot.img larger than the partition image (%d > %d)' % (len(body), len(d))
PART = max(len(d), 64 * 1024 * 1024)
open(out, 'wb').write(body + b'\0' * (PART - len(body)))
print('kernel %d -> %d bytes, out %d bytes' % (ksz, len(k), len(d)))
