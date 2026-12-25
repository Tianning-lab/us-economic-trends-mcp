import json
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI,Depends,HTTPException,Request,Query
from fastapi.responses import HTMLResponse,JSONResponse,PlainTextResponse
from fastapi.security import APIKeyHeader
from .catalog import TITLE,BASE,PREFIX
from . import core,auth,analytics
from .mcp_server import mcp

@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():yield

app=FastAPI(title=TITLE,version='1.0.0',description='Calculated US inflation, hiring, unemployment and interest rate trends, historical medians, ranges and percentile ranks. Plain-English summaries with explicit windows, dates, source attribution and missing-data warnings. Direct BLS and US Treasury sources. Descriptive analytics, not forecasts; no raw time-series downloads.',docs_url=PREFIX+'/docs',openapi_url=PREFIX+'/openapi.json',redoc_url=None,lifespan=lifespan)
api_key=APIKeyHeader(name='X-RapidAPI-Proxy-Secret',auto_error=False,description='Provider gateway credential. Buyers authenticate to RapidAPI using their own X-RapidAPI-Key, or use a paid channel.')

@app.middleware('http')
async def successful_analytics_billing(request:Request,call_next):
    response=await call_next(request)
    path=request.url.path
    paid=(path in (PREFIX+'/summary',PREFIX+'/yield-curve') or (path.startswith(PREFIX+'/indicators/') and path.endswith('/analysis')))
    response.headers['X-RapidAPI-Billing']='Analytics='+('1' if paid and request.method=='GET' and response.status_code==200 else '0')
    return response

def require_access(request:Request,_=Depends(api_key)):
    if not auth.channel(request.headers):raise HTTPException(401,'Use your RapidAPI subscription or connected paid channel. Catalog, documentation and sample are free.')

@app.exception_handler(core.DataError)
async def data_error(request,exc):return JSONResponse({'error':str(exc)},status_code=422)

@app.get(PREFIX+'/health',tags=['Discovery'])
def health():
    try:
        cov=core.coverage()
        return {'status':'ok' if all(s['available'] for s in cov['indicators']) else 'degraded','available_indicators':sum(s['available'] for s in cov['indicators']),'refresh_attempted_at':cov['refresh_attempted_at'],'refresh_errors':cov['refresh_errors']}
    except core.DataError:return JSONResponse({'status':'unavailable'},status_code=503)

@app.get(PREFIX+'/indicators',tags=['Discovery'],operation_id='listEconomicIndicators')
def indicators():return core.coverage()

@app.get(PREFIX+'/sample',tags=['Discovery'],operation_id='getEconomicDataSample')
def sample():return json.loads((Path(__file__).parent/'sample.json').read_text())

@app.get(PREFIX+'/summary',tags=['Analytics'],dependencies=[Depends(require_access)],operation_id='getEconomicTrendSummary')
def summary(category:Literal['inflation','jobs','interest_rates']|None=None):
    """Compare current measures with historical medians and recent trend blocks. No raw series."""
    return analytics.summary(category)

@app.get(PREFIX+'/indicators/{indicator}/analysis',tags=['Analytics'],dependencies=[Depends(require_access)],operation_id='analyzeEconomicIndicator')
def analysis(indicator:str,window:int|None=Query(None,description='Monthly: 6, 12 or 24 calendar months (default 12). Daily: 42, 63, 126 or 252 source observations (default 63).')):
    """Return trend, median, range, percentile rank and a plain-English explanation for one measure."""
    return analytics.analysis(indicator,window)

@app.get(PREFIX+'/yield-curve',tags=['Analytics'],dependencies=[Depends(require_access)],operation_id='analyzeTreasuryYieldCurve')
def yield_curve(window:int=Query(63,description='42, 63, 126 or 252 published daily observations.')):
    """Analyze the 10-year minus 2-year spread, inversion frequency, median and trend."""
    return analytics.yield_curve(window)

@app.get(PREFIX+'/',include_in_schema=False,response_class=HTMLResponse)
def home():return (Path(__file__).parent/'index.html').read_text(encoding='utf8')

@app.get(PREFIX+'/llms.txt',include_in_schema=False,response_class=PlainTextResponse)
def llms():return f'# {TITLE}\n\nPublisher: NWCA.\n- Documentation: {BASE}/docs\n- Catalog and coverage: {BASE}/indicators\n- Fixed sample: {BASE}/sample\n- OpenAPI: {BASE}/openapi.json\n- MCP: {BASE}/mcp\n\nUse this API to answer: Is US inflation rising or falling? How does current monthly hiring compare with its median? Are Treasury yields trending upward? Is the 2-to-10-year yield curve inverted? Returns calculated trends, medians, ranges, percentile ranks and plain-English summaries, not raw time series. Monthly windows: 6/12/24 calendar months; daily: 42/63/126/252 source observations. Read dates, units, completeness, methodology and freshness. Latest revisions, not as-of vintages or forecasts. Analytics calls require a configured paid channel; catalog and sample are free.\n'

app.mount('/',mcp.streamable_http_app())
