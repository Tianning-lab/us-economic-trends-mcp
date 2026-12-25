import os
from typing import Literal
import httpx
from mcp.server.fastmcp import FastMCP,Context
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from . import core,auth,analytics
from .catalog import TITLE,BASE,PREFIX,SERIES

mcp=FastMCP(TITLE,website_url=BASE+'/',instructions='Analyze US inflation, hiring, unemployment and Treasury yield trends and historical medians. Returns summaries and statistics, not raw series. Check catalog, calculation windows, missing-data warnings and freshness. Preserve units, seasonal adjustment, sources and dates. These are descriptive latest-revision calculations, not forecasts or as-of vintages. Missing values are null. Each analytics call uses the connected provider allowance or paid access. Do not retry authentication, quota or payment failures automatically.',stateless_http=True,json_response=True,streamable_http_path=PREFIX+'/mcp',transport_security=TransportSecuritySettings(allowed_hosts=['api.nwc-advisory.com','127.0.0.1:*','localhost:*','testserver'],allowed_origins=['https://api.nwc-advisory.com']))
ANNOTATIONS=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=True)

async def request_data(path,params,ctx):
    req=ctx.request_context.request if ctx else None
    headers=req.headers if req else {}
    if auth.channel(headers):
        try:
            if path=='/summary':return analytics.summary(params.get('category'))
            if path=='/yield-curve':return analytics.yield_curve(**params)
            return analytics.analysis(**params)
        except core.DataError as exc:raise ToolError(str(exc)) from None
    key=headers.get('x-rapidapi-key','') if req else os.getenv('RAPIDAPI_KEY','')
    host=auth.settings().get('rapidapi_host') or os.getenv('RAPIDAPI_HOST','')
    if not key or not host:raise ToolError('Connect through a configured paid provider, or supply your own RapidAPI subscription key. Catalog and sample are free.')
    if not host.endswith('.p.rapidapi.com') or '/' in host:raise ToolError('Provider configuration unavailable.')
    if path=='/analysis' and params['identifier'] not in SERIES:raise ToolError('Unknown indicator. Call the indicator catalog.')
    route='/indicators/'+params['identifier']+'/analysis' if path=='/analysis' else path
    query={k:v for k,v in params.items() if k!='identifier' and v is not None}
    if 'start' in query:query['start_date']=query.pop('start')
    if 'end' in query:query['end_date']=query.pop('end')
    try:
        async with httpx.AsyncClient(timeout=25,follow_redirects=False) as c:
            r=await c.get('https://'+host+route,params=query,headers={'x-rapidapi-key':key,'x-rapidapi-host':host})
        if r.status_code!=200:raise ToolError(f'Provider returned HTTP {r.status_code}. Check subscription, inputs and quota; do not retry automatically.')
        return r.json()
    except httpx.HTTPError:raise ToolError('Economic data provider unavailable.') from None

@mcp.tool(annotations=ANNOTATIONS)
def list_economic_indicators()->dict:
    """Find available US inflation, employment and Treasury yield indicators, units, source links and cached coverage. Free; contains no observation values."""
    try:return core.coverage()
    except core.DataError:return {'indicators':list(SERIES.values()),'availability':'Use the HTTP catalog to check current coverage.'}

@mcp.tool(annotations=ANNOTATIONS)
async def summarize_us_economic_trends(ctx:Context,category:Literal['inflation','jobs','interest_rates']|None=None)->dict:
    """Explain US inflation, hiring, unemployment or interest rate trends against historical medians. Monthly measures use 12 calendar months; daily yields use 63 source observations. Returns plain-English summaries, ranges, percentile ranks, dates, units and completeness warnings. No raw series or forecasts. One paid query."""
    return await request_data('/summary',{'category':category},ctx)

@mcp.tool(annotations=ANNOTATIONS)
async def analyze_us_economic_indicator(ctx:Context,indicator:str,window:int|None=None)->dict:
    """Is inflation rising? Is hiring above its historical median? Analyze one catalog indicator with trend, median, mean, range and percentile rank. Monthly windows: 6/12/24 calendar months (default 12); daily: 42/63/126/252 source observations (default 63). Payroll measures jobs added, inflation measures annual percent change. No raw history. One paid query."""
    return await request_data('/analysis',{'identifier':indicator,'window':window},ctx)

@mcp.tool(annotations=ANNOTATIONS)
async def analyze_us_treasury_yield_curve(ctx:Context,window:int=63)->dict:
    """Is the US 2-to-10-year Treasury curve inverted? Return spread trend, median, range and share of observations inverted. Window: 42/63/126/252 published daily observations. Spread and changes are percentage points. No recession forecast or raw series. One paid query."""
    return await request_data('/yield-curve',{'window':window},ctx)

if __name__=='__main__':mcp.run(transport='stdio')
