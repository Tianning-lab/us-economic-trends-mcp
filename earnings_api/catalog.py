TITLE='Share of Companies With Growing Earnings API'
PREFIX='/earnings-growth'
BASE='https://api.nwc-advisory.com'+PREFIX
VERSION='1.1.0'
SOURCE='https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip'
CONCEPTS=[('us-gaap','NetIncomeLoss','net income attributable to parent'),
          ('ifrs-full','ProfitLossAttributableToOwnersOfParent','profit attributable to owners of parent'),
          ('us-gaap','ProfitLoss','consolidated profit or loss'),
          ('ifrs-full','ProfitLoss','consolidated profit or loss')]
FORMS={'10-Q','10-Q/A','10-K','10-K/A','20-F','20-F/A','40-F','40-F/A','6-K','6-K/A'}
