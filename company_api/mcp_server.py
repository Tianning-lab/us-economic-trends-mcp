import os
import httpx
from mcp.server.fastmcp import FastMCP,Context
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from . import auth,analytics,service
from .catalog import TITLE,BASE,PREFIX
from .storage import InputError,UnavailableError

mcp=FastMCP(TITLE,website_url=BASE+'/',instructions='NWCA annual company analytics from free SEC filings. First check company coverage. Paid analyses cost $0.01 through a configured channel. Preserve fiscal period dates, filing links, source snapshots and missing-data warnings. No stock quotes, valuation multiples or investment recommendations. Do not retry payment or authentication failures automatically.',stateless_http=True,json_response=True,streamable_http_path=PREFIX+'/mcp',transport_security=TransportSecuritySettings(allowed_hosts=['api.nwc-advisory.com','localhost:*','127.0.0.1:*','testserver'],allowed_origins=['https://api.nwc-advisory.com']))
ANNOTATIONS=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=True)

async def call(path,params,ctx):
    req=ctx.request_context.request if ctx else None;headers=req.headers if req else {}
    try:
        if auth.allowed(headers):
            return analytics.calculate(**params) if path=='/analysis' else service.compare(**params)
        key=headers.get('x-rapidapi-key','') if req else os.getenv('RAPIDAPI_KEY','')
        host=auth.settings().get('rapidapi_host') or os.getenv('RAPIDAPI_HOST','')
        if not key or not host or not host.endswith('.p.rapidapi.com') or '/' in host:raise ToolError('Connect through a paid provider. The company catalog is free.')
        query={k:v for k,v in params.items() if v is not None}
        async with httpx.AsyncClient(timeout=30) as client:
            r=await client.get('https://'+host+path,params=query,headers={'X-RapidAPI-Key':key,'X-RapidAPI-Host':host})
        if r.status_code!=200:raise ToolError(f'Provider returned HTTP {r.status_code}; check input and subscription. Do not retry automatically.')
        return r.json()
    except (InputError,UnavailableError) as exc:raise ToolError(str(exc)) from None
    except httpx.HTTPError:raise ToolError('Provider unavailable. Do not retry automatically.') from None

@mcp.tool(annotations=ANNOTATIONS)
def list_company_financial_coverage()->dict:
    """Free catalog of supported companies, filing cadence, source and price. Check before requesting annual financial analysis."""
    return service.coverage()

@mcp.tool(annotations=ANNOTATIONS)
async def analyze_company_financial_trends(ctx:Context,symbol:str,years:int=5,filed_before:str|None=None)->dict:
    """Analyze annual revenue growth, profit margins, operating/free cash flow and liabilities/assets. Returns medians, trends, filing evidence and revision flags. Supported company ticker required; years 2-10. Optional YYYY-MM-DD filing cutoff filters today's SEC snapshot, not a full point-in-time archive. One paid analysis."""
    return await call('/analysis',{'symbol':symbol,'years':years,'filed_before':filed_before},ctx)

@mcp.tool(annotations=ANNOTATIONS)
async def compare_company_financial_trends(ctx:Context,symbols:str,years:int=5,filed_before:str|None=None)->dict:
    """Compare two or three supported company tickers, comma-separated. Shows annual growth, profitability, cash flow margins and liabilities/assets with filing evidence and fiscal-period mismatch warnings. No stock prices, peer ranking or valuation. One paid comparison."""
    return await call('/compare',{'symbols':symbols,'years':years,'filed_before':filed_before},ctx)

if __name__=='__main__':mcp.run(transport='stdio')
