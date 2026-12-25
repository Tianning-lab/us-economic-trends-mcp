"""Add economic analytics to the owner's existing x402 gateway, with independent credentials."""
import json
from pathlib import Path
from fastapi import Request
from starlette.responses import JSONResponse
from x402.extensions.bazaar import OutputConfig, declare_discovery_extension
from x402.http import PaymentOption
from x402.http.types import RouteConfig

PREFIX='/agent-payments/economic'
INDICATORS=['consumer_prices','core_consumer_prices','unemployment_rate','payroll_employment','treasury_2_year','treasury_10_year','treasury_30_year']
DEFINITIONS={
 'summary':{'path':'/summary','description':'US inflation, jobs and interest rate trends with medians, ranges and plain-English explanations.',
   'schema':{'type':'object','properties':{'category':{'type':'string','enum':['inflation','jobs','interest_rates']}},'additionalProperties':False},'example':{'category':'inflation'}},
 'indicator':{'path':None,'description':'Analyze one US economic indicator: trend, median, range, percentile rank and source dates.',
   'schema':{'type':'object','properties':{'indicator':{'type':'string','enum':INDICATORS},'window':{'type':'integer','enum':[6,12,24,42,63,126,252]}},'required':['indicator'],'additionalProperties':False},'example':{'indicator':'payroll_employment','window':12}},
 'yield-curve':{'path':'/yield-curve','description':'US Treasury 10-year minus 2-year spread: curve shape, trend, median and inversion frequency.',
   'schema':{'type':'object','properties':{'window':{'type':'integer','enum':[42,63,126,252]}},'additionalProperties':False},'example':{'window':63}},
}

def validate(key,items):
    from jsonschema import Draft202012Validator
    values=dict(items)
    if len(values)!=len(items):raise ValueError('Repeated parameters are not accepted.')
    if 'window' in values:
        try:values['window']=int(values['window'])
        except ValueError:raise ValueError('window must be an integer.') from None
    errors=list(Draft202012Validator(DEFINITIONS[key]['schema']).iter_errors(values))
    if errors:raise ValueError(errors[0].message)
    if key=='indicator' and 'window' in values:
        allowed=(42,63,126,252) if values['indicator'].startswith('treasury_') else (6,12,24)
        if values['window'] not in allowed:raise ValueError('window does not match the indicator frequency.')
    return values

def install(app,routes,manifest,http_client,network,receiver,private):
    token=(Path(private)/'economic_token').read_text().strip()
    if not token:raise RuntimeError('Economic channel credential is missing.')
    for name,definition in DEFINITIONS.items():
        path=PREFIX+'/'+name
        description='NWCA economic analytics: '+definition['description']+' Calculated from BLS and US Treasury sources. Descriptive history, not forecasts or raw downloads. 0.01 USDC per successful request on Base.'
        routes['GET '+path]=RouteConfig(accepts=[PaymentOption(scheme='exact',pay_to=receiver['address'],price='$0.01',network=network)],resource='https://api.nwc-advisory.com'+path,description=description,mime_type='application/json',extensions=declare_discovery_extension(input=definition['example'],input_schema=definition['schema'],output=OutputConfig(example={'summary':'Dated economic trend analysis with historical comparison','units':'See individual measure','warnings':[]})))
        manifest.append({'url':'https://api.nwc-advisory.com'+path,'method':'GET','operation':'economic-'+name,'description':description,'price_usdc':'0.01','mime_type':'application/json','example':definition['example'],'input_schema':definition['schema']})

    @app.middleware('http')
    async def economic_input_guard(request,call_next):
        key=request.url.path.removeprefix(PREFIX+'/')
        if request.method=='GET' and key in DEFINITIONS:
            try:
                # Bare indicator URL may expose a payment quote; execution still validates required fields.
                items=request.query_params.multi_items()
                request.state.economic_query=None if key=='indicator' and not items else validate(key,items)
            except ValueError as exc:return JSONResponse({'error':'invalid_input','message':str(exc),'charged':False},status_code=400)
        return await call_next(request)

    async def paid_economic(request:Request):
        key=request.url.path.removeprefix(PREFIX+'/')
        query=request.state.economic_query
        if query is None:return JSONResponse({'error':'indicator_required','charged':False},status_code=400)
        query=dict(query)
        path=('/indicators/'+query.pop('indicator')+'/analysis') if key=='indicator' else DEFINITIONS[key]['path']
        try:
            r=await http_client.get('http://127.0.0.1:8196/economic-data'+path,params=query,headers={'Authorization':'Bearer '+token},timeout=25)
            if r.status_code!=200:return JSONResponse({'error':'analytics_unavailable','charged':False},status_code=422 if r.status_code==422 else 502)
            payload=r.json()
            if not isinstance(payload,dict) or not ('analyses' in payload or 'summary' in payload):raise ValueError()
            payload['payment_terms']={'price_usdc':'0.01','network':network}
            return JSONResponse(payload)
        except Exception:
            return JSONResponse({'error':'analytics_unavailable','charged':False},status_code=502)
    for name in DEFINITIONS:app.add_api_route(PREFIX+'/'+name,paid_economic,methods=['GET'])
