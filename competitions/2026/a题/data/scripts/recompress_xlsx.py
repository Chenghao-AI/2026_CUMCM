from __future__ import annotations
import argparse,shutil,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("target",type=Path);a=p.parse_args()
with zipfile.ZipFile(a.source,"r") as zin, zipfile.ZipFile(a.target,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=True) as zout:
    for info in zin.infolist():
        clone=zipfile.ZipInfo(info.filename,date_time=info.date_time); clone.compress_type=zipfile.ZIP_DEFLATED; clone.external_attr=info.external_attr; clone.flag_bits=info.flag_bits
        with zin.open(info,"r") as src, zout.open(clone,"w",force_zip64=True) as dst: shutil.copyfileobj(src,dst,1024*1024)
print(a.source.stat().st_size,a.target.stat().st_size)
