"""Company analytics payment adapter for NWCA's existing x402 service."""
from pathlib import Path
from datetime import date
from fastapi import Request
from starlette.responses import JSONResponse
from x402.extensions.bazaar import OutputConfig,declare_discovery_extension
from x402.http import PaymentOption
from x402.http.types import RouteConfig

PREFIX='/agent-payments/company'
SYMBOLS=['AAPL','MSFT','AMZN','GOOGL','META','NVDA','WMT','COST']
COMMON={'years':{'type':'integer','minimum':2,'maximum':10},'filed_before':{'type':'string','pattern':r'^\d{4}-\d{2}-\d{2}$'}}
DEFINITIONS={
 'analysis':{'description':'Annual company revenue growth, profit margins, cash flow, medians and SEC filing evidence.','schema':{'type':'object','properties':{'symbol':{'type':'string','enum':SYMBOLS},**COMMON},'required':['symbol'],'additionalProperties':False},'example':{'symbol':'AAPL','years':5}},
 'compare':{'description':'Compare annual financial trends of two or three companies with fiscal-period warnings and SEC filing evidence.','schema':{'type':'object','properties':{'symbols':{'type':'string','maxLength':35},**COMMON},'required':['symbols'],'additionalProperties':False},'example':{'symbols':'AAPL,MSFT','years':5}},
}

def validate(key,items):
    from jsonschema import Draft202012Validator
    values=dict(items)
    if len(items)!=len(values):raise ValueError('Repeated parameters are not supported.')
    if 'years' in values:values['years']=int(values['years'])
    errors=list(Draft202012Validator(DEFINITIONS[key]['schema']).iter_errors(values))
    if errors:raise ValueError('Unsupported or missing company analysis parameters.')
    if values.get('filed_before') and date.fromisoformat(values['filed_before'])>date.today():raise ValueError('Filing cutoff cannot be in the future.')
    if key=='compare':
        names=values['symbols'].split(',')
        if not 2<=len(names)<=3 or len(set(names))!=len(names) or not set(names)<=set(SYMBOLS):raise ValueError('Choose two or three distinct supported company symbols.')
    return values

def install(app,routes,manifest,http_client,network,receiver,private):
    token=(Path(private)/'company_token').read_text().strip()
    if not token:raise RuntimeError('Missing company channel credential.')
    for name,d in DEFINITIONS.items():
        path=PREFIX+'/'+name
        desc='NWCA Company Revenue, Profit and Cash Flow Trends: '+d['description']+' Original SEC data is freely available; charges cover NWCA calculations. Eight supported companies. Annual reports only. 0.01 USDC per successful analysis on Base.'
        routes['GET '+path]=RouteConfig(accepts=[PaymentOption(scheme='exact',pay_to=receiver['address'],price='$0.01',network=network)],resource='https://api.nwc-advisory.com'+path,description=desc,mime_type='application/json',extensions=declare_discovery_extension(input=d['example'],input_schema=d['schema'],output=OutputConfig(example={'summary':'Annual company trends with SEC filing evidence','warnings':[]})))
        manifest.append({'url':'https://api.nwc-advisory.com'+path,'method':'GET','operation':'company-'+name,'description':desc,'price_usdc':'0.01','mime_type':'application/json','example':d['example'],'input_schema':d['schema']})
    @app.middleware('http')
    async def company_guard(request,call_next):
        key=request.url.path.removeprefix(PREFIX+'/')
        if request.method=='GET' and key in DEFINITIONS:
            try:request.state.company_query=validate(key,request.query_params.multi_items()) if request.query_params else None
            except (ValueError,TypeError):return JSONResponse({'error':'Invalid company analysis parameters.','charged':False},status_code=400)
        return await call_next(request)
    async def paid(request:Request):
        key=request.url.path.removeprefix(PREFIX+'/');query=request.state.company_query
        if query is None:return JSONResponse({'error':'Company symbols required.','charged':False},status_code=400)
        try:
            r=await http_client.get('http://127.0.0.1:8201/company-financials/'+key,params=query,headers={'Authorization':'Bearer '+token},timeout=30)
            if r.status_code!=200:return JSONResponse({'error':'Company analysis unavailable.','charged':False},status_code=422 if r.status_code==422 else 502)
            payload=r.json()
            if not isinstance(payload,dict) or 'summary' not in payload:raise ValueError()
            payload['payment_terms']={'price_usdc':'0.01','network':network};return JSONResponse(payload)
        except Exception:return JSONResponse({'error':'Company analysis unavailable.','charged':False},status_code=502)
    for name in DEFINITIONS:app.add_api_route(PREFIX+'/'+name,paid,methods=['GET'])
