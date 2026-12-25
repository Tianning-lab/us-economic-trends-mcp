"""Fixed-origin, successful-response earnings payment routes."""
from pathlib import Path
from datetime import datetime,timezone
from fastapi import Request
from starlette.responses import JSONResponse
PREFIX='/agent-payments/earnings'
COMMON={'comparison':{'type':'string','enum':['year_over_year','quarter_over_quarter']},'include_derived':{'type':'boolean'}}
QUARTER={'type':'string','pattern':r'^\d{4}Q[1-4]$'}
DEFINITIONS={
 'latest':{'description':'What percentage of comparable SEC companies reported higher quarterly net income? Growth share, percentage-point changes and matched-cohort shares.','properties':{**COMMON,'quarter':QUARTER},'example':{'comparison':'year_over_year'}},
 'history':{'description':'Forty quarters of earnings-growth percentages and percentage-point changes, with matched-cohort shares and comparable reporting denominators.','properties':COMMON,'example':{'comparison':'year_over_year'}},
 'contributors':{'description':'Audit companies behind the earnings-growth proportion with classifications and SEC filing references. No raw financial history.','properties':{**COMMON,'quarter':QUARTER,'status':{'type':'string','enum':['increasing','decreasing','unchanged','unavailable']},'limit':{'type':'integer','minimum':1,'maximum':100},'offset':{'type':'integer','minimum':0}},'example':{'status':'increasing','limit':25}},
}
METRIC={'type':'string','enum':['revenue_growth','operating_margin_improvement','narrowing_losses']}
DEFINITIONS['performance/latest']={'description':'Share of companies with growing revenue, improving operating profit margins, or narrowing net losses. Select metric; separate denominators, median revenue/margin changes and recovery categories. Descriptive, not causal attribution.','properties':{**COMMON,'quarter':QUARTER,'metric':METRIC},'example':{'metric':'revenue_growth','comparison':'year_over_year'}}
DEFINITIONS['performance/history']={'description':'Ten-year quarterly percentages for revenue growth, operating margin improvement or narrowing losses. Includes matched-company shares and percentage-point changes. Select metric; operating margin uses US-GAAP operating income.','properties':{**COMMON,'metric':METRIC},'example':{'metric':'operating_margin_improvement','comparison':'year_over_year'}}
for d in DEFINITIONS.values():d['schema']={'type':'object','properties':d['properties'],'additionalProperties':False}
def validate(key,items):
    from jsonschema import Draft202012Validator
    values=dict(items)
    if len(items)!=len(values):raise ValueError('Repeated parameters.')
    for name in ('limit','offset'):
        if name in values:values[name]=int(values[name])
    if 'include_derived' in values:
        if values['include_derived'] not in ('true','false'):raise ValueError('Expected true or false.')
        values['include_derived']=values['include_derived']=='true'
    if list(Draft202012Validator(DEFINITIONS[key]['schema']).iter_errors(values)):raise ValueError('Invalid parameters.')
    if 'quarter' in values:
        label=values['quarter'];qi=int(label[:4])*4+int(label[-1])-1
        today=datetime.now(timezone.utc).date();last=today.year*4+(today.month-1)//3-1
        if not last-39<=qi<=last:raise ValueError('Quarter outside current ten-year window.')
    return values
def install(app,routes,manifest,http_client,network,receiver,private):
    from x402.extensions.bazaar import OutputConfig,declare_discovery_extension
    from x402.http import PaymentOption
    from x402.http.types import RouteConfig
    token=(Path(private)/'earnings_token').read_text().strip()
    if not token:raise RuntimeError('Missing earnings channel credential.')
    for name,d in DEFINITIONS.items():
        path=PREFIX+'/'+name
        desc='NWCA Share of Companies With Growing Earnings: '+d['description']+' Free SEC source; paid calculated analytics. Latest-revised values, calendar-aligned fiscal quarters. 0.01 USDC per successful query on Base.'
        routes['GET '+path]=RouteConfig(accepts=[PaymentOption(scheme='exact',pay_to=receiver['address'],price='$0.01',network=network)],resource='https://api.nwc-advisory.com'+path,description=desc,mime_type='application/json',extensions=declare_discovery_extension(input=d['example'],input_schema=d['schema'],output=OutputConfig(example={'summary':'SEC earnings-growth percentages and percentage-point changes'})))
        manifest.append({'url':'https://api.nwc-advisory.com'+path,'method':'GET','operation':'earnings-'+name,'description':desc,'price_usdc':'0.01','mime_type':'application/json','example':d['example'],'input_schema':d['schema']})
    @app.middleware('http')
    async def earnings_guard(request,call_next):
        key=request.url.path.removeprefix(PREFIX+'/')
        if request.url.path.startswith(PREFIX+'/') and request.method=='GET' and key in DEFINITIONS:
            try:request.state.earnings_query=validate(key,request.query_params.multi_items())
            except (ValueError,TypeError):return JSONResponse({'error':'Invalid earnings analysis parameters.','charged':False},status_code=400)
        return await call_next(request)
    async def paid(request:Request):
        key=request.url.path.removeprefix(PREFIX+'/')
        try:
            r=await http_client.get('http://127.0.0.1:8202/earnings-growth/'+key,params=request.state.earnings_query,headers={'Authorization':'Bearer '+token},timeout=40)
            if r.status_code!=200:return JSONResponse({'error':'Earnings analysis unavailable.','charged':False},status_code=422 if r.status_code==422 else 502)
            payload=r.json()
            if not isinstance(payload,dict) or 'summary' not in payload:raise ValueError()
            payload['payment_terms']={'price_usdc':'0.01','network':network};return JSONResponse(payload)
        except Exception:return JSONResponse({'error':'Earnings analysis unavailable.','charged':False},status_code=502)
    for name in DEFINITIONS:app.add_api_route(PREFIX+'/'+name,paid,methods=['GET'])
