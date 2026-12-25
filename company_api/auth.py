import os,json,hmac
from pathlib import Path

def settings():
    try:return json.loads(Path(os.environ['COMPANY_CHANNEL_CONFIG']).read_text())
    except (KeyError,OSError,ValueError):return {}
def allowed(headers):
    cfg=settings();bearer=headers.get('authorization','')
    if bearer.startswith('Bearer '):
        if any(v and hmac.compare_digest(v,bearer[7:]) for v in cfg.get('tokens',{}).values()):return True
    expected=cfg.get('rapidapi_proxy_secret','');given=headers.get('x-rapidapi-proxy-secret','')
    return bool(expected and given and hmac.compare_digest(expected,given))
