from functools import lru_cache
from . import analytics

@lru_cache(maxsize=8)
def _history(source_hash,cutoff,version,comparison,include_derived):return analytics.history(comparison,include_derived)
def history(comparison='year_over_year',include_derived=True):
    snap=analytics.load()
    return _history(snap['source_sha256'],snap['cutoff_date'],snap['methodology_version'],comparison,include_derived)
def run(operation,params):
    if operation in ('performance/latest','performance/history'):
        from .performance import result
        return result(operation.split('/')[-1],**params)
    return {'latest':analytics.latest,'history':history,'contributors':analytics.members}[operation](**params)
