import os
from typing import Literal
import httpx
from mcp.server.fastmcp import FastMCP,Context
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from . import auth,analytics,service
from .catalog import TITLE,BASE,PREFIX

mcp=FastMCP(TITLE,website_url=BASE+'/',instructions='Measure the share of comparable SEC reporters with growing quarterly net income; track the percentage and percentage-point changes over 40 quarters. Use free coverage first. Preserve comparison basis, reporting denominator, aligned fiscal periods, revision basis and matched-cohort decomposition. Loss narrowing counts as improvement. Not EPS growth or earnings beats. Paid analytics cost $0.01 per successful query; do not retry payment failures automatically.',stateless_http=True,json_response=True,streamable_http_path=PREFIX+'/mcp',transport_security=TransportSecuritySettings(allowed_hosts=['api.nwc-advisory.com','127.0.0.1:*','localhost:*','testserver'],allowed_origins=['https://api.nwc-advisory.com']))
ANNOTATIONS=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=True)
Comparison=Literal['year_over_year','quarter_over_quarter']
async def call(operation,params,ctx):
    req=ctx.request_context.request if ctx else None;headers=req.headers if req else {}
    try:
        if auth.allowed(headers):return service.run(operation,params)
        key=headers.get('x-rapidapi-key','') if req else os.getenv('RAPIDAPI_KEY','');host=auth.settings().get('rapidapi_host') or os.getenv('RAPIDAPI_HOST','')
        if not key or not host or not host.endswith('.p.rapidapi.com') or '/' in host:raise ToolError('Paid provider connection required. Coverage is free.')
        query={k:v for k,v in params.items() if v is not None}
        async with httpx.AsyncClient(timeout=45) as c:r=await c.get('https://'+host+'/'+operation,params=query,headers={'X-RapidAPI-Key':key,'X-RapidAPI-Host':host})
        if r.status_code!=200:raise ToolError(f'Provider returned HTTP {r.status_code}. Check inputs and subscription; do not automatically retry.')
        return r.json()
    except (analytics.InputError,analytics.UnavailableError) as exc:raise ToolError(str(exc)) from None
    except httpx.HTTPError:raise ToolError('Provider unavailable.') from None
@mcp.tool(annotations=ANNOTATIONS)
def list_quarterly_earnings_count_coverage()->dict:
    """Free: check the ten-year window, SEC entity coverage, methodology and price before buying aggregate earnings analysis."""
    return analytics.coverage()
@mcp.tool(annotations=ANNOTATIONS)
async def count_companies_with_growing_quarterly_earnings(ctx:Context,quarter:str|None=None,comparison:Comparison='year_over_year',include_derived:bool=True)->dict:
    """What percentage of comparable companies reported increasing quarterly earnings? Latest completed calendar-aligned quarter by default; optional YYYYQ1..YYYYQ4. Returns the growth percentage, percentage-point changes, matched-cohort shares and supporting counts. Net income, not EPS or analyst surprises. One paid query."""
    return await call('latest',{'quarter':quarter,'comparison':comparison,'include_derived':include_derived},ctx)
@mcp.tool(annotations=ANNOTATIONS)
async def track_growing_earnings_company_count_ten_years(ctx:Context,comparison:Comparison='year_over_year',include_derived:bool=True)->dict:
    """Return 40 quarters of the percentage of companies with growing earnings, percentage-point changes, matched-cohort shares and supporting denominators. Historical latest-revised filings, not point-in-time backtest data. One paid query."""
    return await call('history',{'comparison':comparison,'include_derived':include_derived},ctx)
@mcp.tool(annotations=ANNOTATIONS)
async def inspect_earnings_count_contributors(ctx:Context,quarter:str|None=None,comparison:Comparison='year_over_year',include_derived:bool=True,status:Literal['increasing','decreasing','unchanged','unavailable']='increasing',limit:int=25,offset:int=0)->dict:
    """Audit the companies behind the earnings-growth proportion. Returns CIK, name, classification and filing references, not raw earnings history. Limit 1-100; paginated. One paid query."""
    return await call('contributors',{'quarter':quarter,'comparison':comparison,'include_derived':include_derived,'status':status,'limit':limit,'offset':offset},ctx)
if __name__=='__main__':mcp.run(transport='stdio')
