import hmac,json,os
from pathlib import Path

def settings():
    path=os.getenv('ECON_CHANNEL_CONFIG','')
    if not path:return {}
    try:return json.loads(Path(path).read_text())
    except (OSError,ValueError):return {}

def channel(headers):
    cfg=settings();authorization=headers.get('authorization','')
    if authorization.startswith('Bearer '):
        supplied=authorization[7:]
        for name,expected in cfg.get('tokens',{}).items():
            if expected and hmac.compare_digest(supplied,expected):return name
    expected=cfg.get('rapidapi_proxy_secret','')
    supplied=headers.get('x-rapidapi-proxy-secret','')
    if expected and supplied and hmac.compare_digest(supplied,expected):return 'rapidapi'
    return None
