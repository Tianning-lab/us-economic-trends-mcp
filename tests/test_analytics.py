import asyncio
from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient
from economic_api import analytics, core
from economic_api.app import app
from economic_api.mcp_server import mcp
from test_economic_api import snapshot


def monthly(values, start_year=2025):
    return [{'date': f'{start_year+i//12:04d}-{i%12+1:02d}-01',
             'period_end': f'{start_year+i//12:04d}-{i%12+1:02d}-28',
             'value': value, 'footnotes': []} for i, value in enumerate(values)]


def test_median_percentile_and_nonoverlapping_trend():
    result = analytics.describe(monthly([1, 2, 3, 4, 5, 6]), 6, 'monthly', 'percent')
    assert result['historical_comparison']['median'] == 3.5
    assert result['historical_comparison']['current_percentile_rank'] == pytest.approx(91.666667)
    assert result['historical_comparison']['current_minus_median'] == 2.5
    assert result['trend']['recent_mean'] == 5
    assert result['trend']['previous_mean'] == 2
    assert result['trend']['change'] == 3
    assert result['trend']['direction'] == 'rising'
    assert result['trend']['change_units'] == 'percentage points'


def test_tied_values_use_midrank():
    result = analytics.describe(monthly([4]*6), 6, 'monthly', 'percent')
    assert result['historical_comparison']['current_percentile_rank'] == 50
    assert result['trend']['direction'] == 'unchanged'


def test_gap_does_not_shift_calendar_trend():
    rows = monthly([1, 2, 3, 4, 5, 6])
    del rows[2]
    result = analytics.describe(rows, 6, 'monthly', 'percent')
    assert result['trend']['direction'] == 'insufficient_data'
    assert result['window']['missing_or_unavailable_periods'] == 1
    assert result['historical_comparison']['median'] == 4


def test_payroll_calculates_jobs_added_not_employment_stock(snapshot):
    snapshot['series']['payroll_employment']['observations'] = monthly([1000, 1001, 1003, 1006, 1010, 1015, 1021])
    result = analytics.analysis('payroll_employment', 6, snapshot)
    assert result['current_value'] == 6000
    assert result['historical_comparison']['median'] == 3500
    assert result['trend']['change'] == 3000
    assert result['units'] == 'jobs'
    assert 'observations' not in result


def test_inflation_median_is_of_annual_rates(snapshot):
    snapshot['series']['consumer_prices']['observations'] = monthly([100]*12 + [102]*6)
    result = analytics.analysis('consumer_prices', 6, snapshot)
    assert result['current_value'] == 2
    assert result['historical_comparison']['median'] == 2
    assert result['trend']['direction'] == 'unchanged'
    assert result['window']['complete']


def test_latest_missing_derived_value_is_not_replaced(snapshot):
    rows = monthly([1000, 1001, 1003, 1006, 1010, None, 1021])
    snapshot['series']['payroll_employment']['observations'] = rows
    result = analytics.analysis('payroll_employment', 6, snapshot)
    assert result['current_value'] is None
    assert result['as_of'] == '2025-07-01'
    assert result['trend']['direction'] == 'insufficient_data'
    assert result['historical_comparison']['current_percentile_rank'] is None


def test_all_missing_statistics_are_null():
    result = analytics.describe(monthly([None]*6), 6, 'monthly', 'percent')
    assert result['historical_comparison']['median'] is None
    assert result['window']['valid_values'] == 0


def test_short_daily_window_cannot_invent_trend():
    result = analytics.describe(monthly([1, 2, 3]), 63, 'daily', 'percent')
    assert result['window']['missing_or_unavailable_periods'] == 60
    assert result['trend']['direction'] == 'insufficient_data'


def test_daily_blocks_and_curve_inversion(snapshot):
    rows = [{'date': str(date(2026, 1, 1)+timedelta(days=i)),
             'period_end': str(date(2026, 1, 1)+timedelta(days=i)),
             'value': 4, 'footnotes': []} for i in range(42)]
    snapshot['series']['treasury_2_year']['observations'] = rows
    snapshot['series']['treasury_10_year']['observations'] = [{**r, 'value': 3 if i < 21 else 4.5} for i, r in enumerate(rows)]
    result = analytics.yield_curve(42, snapshot)
    assert result['current_value'] == .5
    assert result['curve_shape'] == 'upward_sloping'
    assert result['inverted_observations'] == 21
    assert result['share_of_valid_observations_inverted_percent'] == 50
    assert result['historical_comparison']['median'] == -.25
    assert result['trend']['change'] == 1.5
    # A missing latest maturity must not silently fall back to the previous date.
    snapshot['series']['treasury_2_year']['observations'] = rows[:-1]
    result = analytics.yield_curve(42, snapshot)
    assert result['current_value'] is None
    assert result['curve_shape'] == 'unavailable'
    assert result['trend']['direction'] == 'insufficient_data'


def test_bad_windows_and_unknown_indicators(snapshot):
    for key, window in [('consumer_prices', 63), ('treasury_2_year', 12), ('bad-id', 12), ('unemployment_rate', True)]:
        with pytest.raises(core.DataError):
            analytics.analysis(key, window, snapshot)


def test_partial_summary_still_returns_available_measures(snapshot):
    del snapshot['series']['consumer_prices']
    result = analytics.summary('inflation', snapshot)
    assert result['analyses'][0]['status'] == 'unavailable'
    assert result['analyses'][1]['indicator_id'] == 'core_consumer_prices'


def test_raw_routes_removed_from_rest_and_mcp(snapshot):
    paths = app.openapi()['paths']
    assert '/economic-data/summary' in paths
    assert not any('observations' in path or path.endswith('/latest') or path.endswith('/yield-spread') for path in paths)
    tools = asyncio.run(mcp.list_tools())
    assert {tool.name for tool in tools} == {'list_economic_indicators', 'summarize_us_economic_trends', 'analyze_us_economic_indicator', 'analyze_us_treasury_yield_curve'}
