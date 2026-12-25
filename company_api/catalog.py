TITLE = 'Company Revenue, Profit and Cash Flow Trends API'
PREFIX = '/company-financials'
BASE = 'https://api.nwc-advisory.com' + PREFIX
VERSION = '1.0.0'
COMPANIES = {
    'AAPL': {'cik':320193, 'name':'Apple'},
    'MSFT': {'cik':789019, 'name':'Microsoft'},
    'AMZN': {'cik':1018724, 'name':'Amazon'},
    'GOOGL': {'cik':1652044, 'name':'Alphabet'},
    'META': {'cik':1326801, 'name':'Meta Platforms'},
    'NVDA': {'cik':1045810, 'name':'NVIDIA'},
    'WMT': {'cik':104169, 'name':'Walmart'},
    'COST': {'cik':909832, 'name':'Costco'},
}
CONCEPTS = {
    'revenue': ['RevenueFromContractWithCustomerExcludingAssessedTax','RevenueFromContractWithCustomerIncludingAssessedTax','Revenues','SalesRevenueNet'],
    'net_income': ['NetIncomeLoss'],
    'operating_income': ['OperatingIncomeLoss'],
    'operating_cash_flow': ['NetCashProvidedByUsedInOperatingActivities'],
    'capital_expenditure': ['PaymentsToAcquirePropertyPlantAndEquipment'],
    'assets': ['Assets'],
    'liabilities': ['Liabilities'],
    'cash': ['CashAndCashEquivalentsAtCarryingValue'],
}
INSTANT = {'assets','liabilities','cash'}
