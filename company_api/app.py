from contextlib import asynccontextmanager
import json
from pathlib import Path
from fastapi import FastAPI,Request,Depends,HTTPException,Query
from fastapi.responses import JSONResponse,HTMLResponse,PlainTextResponse
from fastapi.security import APIKeyHeader
from .catalog import TITLE,PREFIX,BASE,VERSION
from . import auth,analytics,service
from .storage import InputError,UnavailableError
from .mcp_server import mcp

@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():yield

app=FastAPI(title=TITLE,version=VERSION,description='Annual company financial analytics from free SEC filings: growth, margins, cash flow, historical medians and filing evidence. $0.01 per successful analysis. No stock prices or forecasts.',docs_url=PREFIX+'/docs',openapi_url=PREFIX+'/openapi.json',redoc_url=None,lifespan=lifespan)
key_header=APIKeyHeader(name='X-RapidAPI-Proxy-Secret',auto_error=False,description='Provider gateway credential. Buyers use their own subscription key on the marketplace hostname.')
def require_access(request:Request,key=Depends(key_header)):
    if not auth.allowed(request.headers):raise HTTPException(401,'Paid channel access required. Coverage and methodology are free.')

@app.middleware('http')
async def billing(request,call_next):
    response=await call_next(request)
    paid=request.method=='GET' and request.url.path in (PREFIX+'/analysis',PREFIX+'/compare') and response.status_code==200
    response.headers['X-RapidAPI-Billing']='Analytics='+('1' if paid else '0')
    return response

@app.exception_handler(InputError)
async def invalid(request,exc):return JSONResponse({'error':str(exc),'charged':False},status_code=422)
@app.exception_handler(UnavailableError)
async def unavailable(request,exc):return JSONResponse({'error':str(exc),'charged':False},status_code=503)

@app.get(PREFIX+'/coverage',tags=['Discovery'],operation_id='listCompanyFinancialCoverage')
def coverage():return service.coverage()
@app.get(PREFIX+'/sample',tags=['Discovery'],operation_id='getCompanyFinancialSample')
def sample():
    """Free fixed dated company analysis example. Not refreshed live output."""
    return json.loads((Path(__file__).parent/'sample.json').read_text(encoding='utf8'))
@app.get(PREFIX+'/health',tags=['Discovery'])
def health():
    cov=service.coverage();n=sum(x['available'] for x in cov['companies'])
    return {'status':'ok' if n==len(cov['companies']) else 'degraded','available_companies':n}
@app.get(PREFIX+'/analysis',tags=['Analytics'],dependencies=[Depends(require_access)],operation_id='analyzeCompanyFinancialTrends')
def analysis(symbol:str=Query(...,max_length=10),years:int=Query(5,ge=2,le=10),filed_before:str|None=Query(None,max_length=10)):
    """Annual revenue, profit and cash flow trends, medians, source filing links and quality flags."""
    return analytics.calculate(symbol,years,filed_before)
@app.get(PREFIX+'/compare',tags=['Analytics'],dependencies=[Depends(require_access)],operation_id='compareCompanyFinancialTrends')
def compare(symbols:str=Query(...,max_length=35),years:int=Query(5,ge=2,le=10),filed_before:str|None=Query(None,max_length=10)):
    """Compare two or three supported companies; includes fiscal-period and comparability warnings."""
    return service.compare(symbols,years,filed_before)
@app.get(PREFIX+'/',include_in_schema=False,response_class=HTMLResponse)
def homepage():return (Path(__file__).parent/'index.html').read_text(encoding='utf8')
@app.get(PREFIX+'/llms.txt',include_in_schema=False,response_class=PlainTextResponse)
def llms():return f'# {TITLE}\nPublisher: NWCA\nDocumentation: {BASE}/docs\nFree coverage: {BASE}/coverage\nMCP: {BASE}/mcp\nPrice: $0.01 per successful analysis. Annual SEC financial filings, eight supported companies. Returns growth, margins, cash flow, medians and filing evidence, not raw downloads. Original SEC data is free. Read fiscal-period, revision and completeness warnings. No quarterly results or market prices.\n'
app.mount('/',mcp.streamable_http_app())
