"""Daily bulk refresh. Never replace a working snapshot with an incomplete download/build."""
import os,shutil,time
from datetime import datetime,timezone
from pathlib import Path
import httpx
from .build import build
from .catalog import SOURCE

def refresh():
    root=Path(os.getenv('EARNINGS_DATA_DIR','data/earnings'));root.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(root).free<4_000_000_000:raise RuntimeError('Insufficient free space for safe SEC bulk refresh.')
    archive=root/'companyfacts.next.zip';size=0
    try:
        with httpx.Client(timeout=120,follow_redirects=True,headers={'User-Agent':'NWCA Earnings Analytics tnk@newwaycapital.com'}) as c:
            with c.stream('GET',SOURCE) as r:
                r.raise_for_status();expected=int(r.headers.get('content-length',0))
                with archive.open('wb') as stream:
                    for chunk in r.iter_bytes(4*1024*1024):stream.write(chunk);size+=len(chunk)
                if expected and size!=expected:raise RuntimeError('Incomplete SEC bulk archive.')
        # build writes the snapshot atomically only after every archive member is read.
        build(archive,root/'snapshot.json',datetime.now(timezone.utc).date())
        from .build_performance import build as build_performance
        build_performance(archive,root/'performance.json',datetime.now(timezone.utc).date())
    finally:
        archive.unlink(missing_ok=True)
if __name__=='__main__':refresh()
