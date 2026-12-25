import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,Request,Depends,HTTPException,Query
from fastapi.responses import JSONResponse,HTMLResponse,PlainTextResponse
from fastapi.security import APIKeyHeader
from . import analytics,auth,service
from .catalog import TITLE,PREFIX,BASE,VERSION
from .mcp_server import mcp
@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():yield
app=FastAPI(title=TITLE,version=VERSION,description='Measures the percentage of comparable SEC reporters with increasing quarterly earnings and its change over ten years. Changes are in percentage points; includes matched-cohort shares, denominators and filing evidence. $0.01 per successful query. Original SEC data is free.',docs_url=PREFIX+'/docs',openapi_url=PREFIX+'/openapi.json',redoc_url=None,lifespan=lifespan)
key_header=APIKeyHeader(name='X-RapidAPI-Proxy-Secret',auto_error=False)
def access(request:Request,key=Depends(key_header)):
    if not auth.allowed(request.headers):raise HTTPException(401,'Paid channel access required; coverage and sample are free.')
@app.middleware('http')
async def billing(request,call_next):
    response=await call_next(request)
    paid=request.method=='GET' and request.url.path in tuple(PREFIX+'/'+x for x in ('latest','history','contributors')) and response.status_code==200
    response.headers['X-RapidAPI-Billing']='Analytics='+('1' if paid else '0');return response
@app.exception_handler(analytics.InputError)
async def invalid(request,exc):return JSONResponse({'error':str(exc),'charged':False},status_code=422)
@app.exception_handler(analytics.UnavailableError)
async def unavailable(request,exc):return JSONResponse({'error':str(exc),'charged':False},status_code=503)
@app.get(PREFIX+'/coverage',tags=['Discovery'],operation_id='listQuarterlyEarningsCountCoverage')
def coverage():return analytics.coverage()
@app.get(PREFIX+'/health',tags=['Discovery'])
def health():
    snap=analytics.load();return {'status':'ok','latest_completed_quarter':snap['latest_completed_quarter'],'entities_scanned':snap['quality']['archive_entities_scanned']}
@app.get(PREFIX+'/sample',tags=['Discovery'],operation_id='getQuarterlyEarningsCountSample')
def sample():return json.loads((Path(__file__).parent/'sample.json').read_text())
Comparison=Literal['year_over_year','quarter_over_quarter']
@app.get(PREFIX+'/latest',tags=['Analytics'],dependencies=[Depends(access)],operation_id='countCompaniesWithGrowingQuarterlyEarnings')
def latest(quarter:str|None=Query(None,max_length=6),comparison:Comparison='year_over_year',include_derived:bool=True):return analytics.latest(quarter,comparison,include_derived)
@app.get(PREFIX+'/history',tags=['Analytics'],dependencies=[Depends(access)],operation_id='trackGrowingEarningsCompanyCountTenYears')
def history(comparison:Comparison='year_over_year',include_derived:bool=True):return service.history(comparison,include_derived)
@app.get(PREFIX+'/contributors',tags=['Analytics'],dependencies=[Depends(access)],operation_id='inspectEarningsCountContributors')
def contributors(quarter:str|None=Query(None,max_length=6),comparison:Comparison='year_over_year',include_derived:bool=True,status:Literal['increasing','decreasing','unchanged','unavailable']='increasing',limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0)):
    return analytics.members(quarter,comparison,include_derived,status,limit,offset)
@app.get(PREFIX+'/',include_in_schema=False,response_class=HTMLResponse)
def home():return (Path(__file__).parent/'index.html').read_text(encoding='utf8')
@app.get(PREFIX+'/llms.txt',include_in_schema=False,response_class=PlainTextResponse)
def llms():return f'# {TITLE}\nPublisher: NWCA\nDocs: {BASE}/docs\nCoverage: {BASE}/coverage\nMCP: {BASE}/mcp\nMeasure the percentage of comparable SEC reporters with improving quarterly net income, and track 40 quarters of percentage-point changes. Year-over-year default; quarter-over-quarter also supported. Counts include denominators, loss narrowing, matched-cohort changes, filing references and missing-data warnings. Historical latest revisions, not point-in-time vintages. $0.01 per successful analysis. SEC source is free.\n'
app.mount('/',mcp.streamable_http_app())
