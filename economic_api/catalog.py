TITLE = 'US Inflation, Jobs and Interest Rate Trends API'
BASE = 'https://api.nwc-advisory.com/economic-data'
PREFIX = '/economic-data'
SERIES = {
 'consumer_prices': {'name':'US consumer prices, all items','provider_id':'CUSR0000SA0','fred_reference':'CPIAUCSL','provider':'BLS','units':'index, 1982-1984=100','frequency':'monthly','seasonal_adjustment':'seasonally adjusted','category':'inflation'},
 'core_consumer_prices': {'name':'US consumer prices excluding food and energy','provider_id':'CUSR0000SA0L1E','fred_reference':'CPILFESL','provider':'BLS','units':'index, 1982-1984=100','frequency':'monthly','seasonal_adjustment':'seasonally adjusted','category':'inflation'},
 'unemployment_rate': {'name':'US unemployment rate','provider_id':'LNS14000000','fred_reference':'UNRATE','provider':'BLS','units':'percent','frequency':'monthly','seasonal_adjustment':'seasonally adjusted','category':'jobs'},
 'payroll_employment': {'name':'US total nonfarm payroll employment','provider_id':'CES0000000001','fred_reference':'PAYEMS','provider':'BLS','units':'thousands of jobs','frequency':'monthly','seasonal_adjustment':'seasonally adjusted','category':'jobs'},
 'treasury_2_year': {'name':'US 2-year Treasury par yield','provider_id':'BC_2YEAR','fred_reference':'DGS2','provider':'US Treasury','units':'percent','frequency':'daily','seasonal_adjustment':'not seasonally adjusted','category':'interest_rates'},
 'treasury_10_year': {'name':'US 10-year Treasury par yield','provider_id':'BC_10YEAR','fred_reference':'DGS10','provider':'US Treasury','units':'percent','frequency':'daily','seasonal_adjustment':'not seasonally adjusted','category':'interest_rates'},
 'treasury_30_year': {'name':'US 30-year Treasury par yield','provider_id':'BC_30YEAR','fred_reference':'DGS30','provider':'US Treasury','units':'percent','frequency':'daily','seasonal_adjustment':'not seasonally adjusted','category':'interest_rates'},
}
for identifier, item in SERIES.items():
 item['id']=identifier
 item['source_url']=('https://data.bls.gov/timeseries/'+item['provider_id'] if item['provider']=='BLS' else 'https://home.treasury.gov/resource-center-data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve')
 item['attribution']='Source: '+item['provider']+'. Retrieved directly by NWCA.'
 item['revision_policy']='Latest retrieved values; historical observations can be revised. This is not an as-of vintage archive.'
