import hashlib,json,os
from functools import lru_cache
from datetime import datetime,timezone
from pathlib import Path

class InputError(ValueError): pass
class UnavailableError(RuntimeError): pass

def directory(): return Path(os.getenv('COMPANY_DATA_DIR','data/companies'))
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
@lru_cache(maxsize=16)
def _read(path,modified):return json.loads(Path(path).read_text(encoding='utf8'))
def load(symbol):
    try:
        path=directory()/'current'/f'{symbol}.json'
        return _read(str(path),path.stat().st_mtime_ns)
    except (OSError,ValueError): raise UnavailableError('Company source is unavailable. Check the free coverage catalog.') from None
def provenance(snapshot):
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(snapshot['retrieved_at'])).total_seconds()/3600
    return {'provider':'US Securities and Exchange Commission','url':snapshot['source_url'],
            'retrieved_at':snapshot['retrieved_at'],'source_sha256':snapshot['source_sha256'],
            'cache_age_hours':round(max(age,0),2),'cache_stale':age>48,
            'notice':'Original SEC filing data is freely available. NWCA charges for calculated analytics and API delivery.'}
