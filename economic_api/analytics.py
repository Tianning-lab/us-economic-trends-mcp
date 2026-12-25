"""Descriptive analytics over internal observations. No raw series in responses."""
from datetime import date
from statistics import mean, median
from . import core
from .catalog import SERIES


def rounded(value):
    return None if value is None else round(value, 6)


def describe(rows, window, frequency, units):
    """Monthly windows are calendar months; daily windows are source observations."""
    if not rows:
        raise core.DataError('No observations available for this analysis.')
    rows = sorted(rows, key=lambda r: r['date'])
    last = rows[-1]
    if frequency == 'monthly':
        dates = [core.month_before(date.fromisoformat(last['date']), i) for i in reversed(range(window))]
        lookup = {r['date']: r['value'] for r in rows}
        selected = [{'date': d, 'value': lookup.get(d)} for d in dates]
        block = 3
        window_basis = 'calendar months ending at latest source period'
    else:
        selected = rows[-window:]
        block = 21
        window_basis = 'most recent published daily observations, including null observations; weekends and holidays are not filled'
    values = [r['value'] for r in selected if r['value'] is not None]
    current = last['value']
    mid = median(values) if values else None
    recent = selected[-block:]
    previous = selected[-2*block:-block]
    complete = (len(recent) == len(previous) == block
                and all(r['value'] is not None for r in recent + previous))
    recent_mean = mean(r['value'] for r in recent) if complete else None
    prior_mean = mean(r['value'] for r in previous) if complete else None
    delta = rounded(recent_mean - prior_mean) if complete else None
    direction = ('rising' if delta > 0 else 'falling' if delta < 0 else 'unchanged') if complete else 'insufficient_data'
    percentile = (100 * (sum(v < current for v in values) + 0.5 * sum(v == current for v in values)) / len(values)) if values and current is not None else None
    warnings = []
    if len(values) < window:
        warnings.append('Historical statistics use available values only; the requested window is incomplete.')
    if not complete:
        warnings.append('Trend unavailable: both comparison blocks must contain all required values.')
    if current is None:
        warnings.append('The latest derived value is unavailable; no older value has been substituted.')
    difference_units = 'percentage points' if units == 'percent' else units
    return {
        'as_of': last['date'], 'units': units, 'current_value': rounded(current),
        'window': {'requested_periods': window, 'basis': window_basis,
                   'start': selected[0]['date'], 'end': selected[-1]['date'],
                   'valid_values': len(values), 'missing_or_unavailable_periods': window-len(values),
                   'complete': len(values) == window},
        'historical_comparison': {'median': rounded(mid), 'mean': rounded(mean(values)) if values else None,
            'minimum': rounded(min(values)) if values else None, 'maximum': rounded(max(values)) if values else None,
            'current_minus_median': rounded(current-mid) if current is not None and mid is not None else None,
            'difference_units': difference_units, 'current_percentile_rank': rounded(percentile),
            'percentile_method': '100 * (count below current + 0.5 * count equal to current) / valid count; includes current value'},
        'trend': {'direction': direction, 'recent_mean': rounded(recent_mean), 'previous_mean': rounded(prior_mean),
            'change': delta, 'change_units': difference_units,
            'method': f'mean of latest {block} periods minus mean of preceding {block} periods; direction uses change rounded to 6 decimals',
            'recent_start': recent[0]['date'], 'recent_end': recent[-1]['date'],
            'previous_start': previous[0]['date'] if previous else None,
            'previous_end': previous[-1]['date'] if previous else None},
        'warnings': warnings,
    }


def analysis(identifier, window=None, snapshot=None):
    if identifier not in SERIES:
        raise core.DataError('Unknown indicator. Call the indicator catalog.')
    meta = SERIES[identifier]
    monthly = meta['frequency'] == 'monthly'
    window = (12 if monthly else 63) if window is None else window
    allowed = (6, 12, 24) if monthly else (42, 63, 126, 252)
    if type(window) is not int or window not in allowed:
        raise core.DataError(f'window must be one of {allowed} for this indicator.')
    snap = snapshot or core.load()
    provenance = core.observations(identifier, limit=1, snapshot=snap)
    rows = snap['series'][identifier]['observations']
    lookup = {r['date']: r['value'] for r in rows}
    derived = []
    for row in rows:
        value = row['value']
        if meta['category'] == 'inflation' or identifier == 'payroll_employment':
            prior = lookup.get(core.month_before(date.fromisoformat(row['date']), 12 if meta['category'] == 'inflation' else 1))
            if value is None or prior is None or (meta['category'] == 'inflation' and prior == 0):
                value = None
            elif meta['category'] == 'inflation':
                value = (value/prior-1)*100
            else:
                value = (value-prior)*1000
        derived.append({'date': row['date'], 'value': rounded(value)})
    if meta['category'] == 'inflation':
        measure = 'Annual core consumer price inflation' if identifier == 'core_consumer_prices' else 'Annual consumer price inflation'
        units, formula = 'percent', '(current seasonally adjusted price index / index in same calendar month last year - 1) * 100'
    elif identifier == 'payroll_employment':
        measure, units, formula = 'Monthly US jobs added or lost', 'jobs', '(current payroll employment - previous calendar month payroll employment) * 1000'
    else:
        measure, units, formula = meta['name'], 'percent', 'Published rate; changes between rates are expressed in percentage points'
    result = describe(derived, window, meta['frequency'], units)
    result.update({'indicator_id': identifier, 'measure': measure, 'calculation': formula,
                   'seasonal_adjustment': meta['seasonal_adjustment'],
                   **{k: provenance[k] for k in ('freshness', 'source', 'revision_basis')}})
    if result['freshness']['stale']:
        result['warnings'].append('Source data or retrieval is stale according to the freshness definition.')
    if meta['category'] == 'inflation':
        result['warnings'].append('Annual inflation is calculated from seasonally adjusted indexes; it can differ from the headline rate based on unadjusted indexes.')
    value, med = result['current_value'], result['historical_comparison']['median']
    if value is None:
        summary = f'{measure}: latest value unavailable for {result["as_of"]}.'
    else:
        summary = f'{measure}: {value:g} {units} for {result["as_of"]}.'
        if med is not None:
            summary += f' Median over {result["window"]["valid_values"]} available periods: {med:g} {units}.'
        summary += f' Recent trend: {result["trend"]["direction"].replace("_", " ")}.'
    result['summary'] = summary
    result['interpretation_limits'] = 'Descriptive history only. Rising or falling does not imply good or bad conditions, a forecast, or statistical significance. No point-in-time backtest support.'
    return result


def summary(category=None, snapshot=None):
    if category not in (None, 'inflation', 'jobs', 'interest_rates'):
        raise core.DataError('Unknown category.')
    snap = snapshot or core.load()
    items = []
    for key, meta in SERIES.items():
        if category and meta['category'] != category:
            continue
        try:
            items.append(analysis(key, snapshot=snap))
        except core.DataError as exc:
            items.append({'indicator_id': key, 'status': 'unavailable', 'reason': str(exc)})
    return {'analyses': items, 'note': 'Monthly measures use 12 calendar months; daily yields use 63 source observations. Each measure has its own date and units. No raw time series are returned.'}


def yield_curve(window=63, snapshot=None):
    if type(window) is not int or window not in (42, 63, 126, 252):
        raise core.DataError('window must be 42, 63, 126 or 252 published daily observations.')
    snap = snapshot or core.load()
    two = core.observations('treasury_2_year', limit=1, snapshot=snap)
    ten = core.observations('treasury_10_year', limit=1, snapshot=snap)
    a = {r['date']: r['value'] for r in snap['series']['treasury_2_year']['observations']}
    b = {r['date']: r['value'] for r in snap['series']['treasury_10_year']['observations']}
    rows = [{'date': d, 'value': rounded(b[d]-a[d]) if a.get(d) is not None and b.get(d) is not None else None} for d in sorted(a.keys() | b.keys())]
    result = describe(rows, window, 'daily', 'percentage points')
    value = result['current_value']
    result.update({'measure': 'US 10-year minus 2-year Treasury yield spread',
        'calculation': '10-year par yield minus 2-year par yield on the same date; no forward filling',
        'curve_shape': 'unavailable' if value is None else 'inverted' if value < 0 else 'flat' if value == 0 else 'upward_sloping',
        'sources': [two['source'], ten['source']], 'freshness': [two['freshness'], ten['freshness']],
        'revision_basis': two['revision_basis'],
        'interpretation_limits': 'Curve shape refers only to the 2-year and 10-year maturities. Inversion is not a recession probability or forecast.'})
    if any(f['stale'] for f in result['freshness']):
        result['warnings'].append('One or more source series are stale according to the freshness definition.')
    valid = [r['value'] for r in rows[-window:] if r['value'] is not None]
    result['inverted_observations'] = sum(v < 0 for v in valid)
    result['share_of_valid_observations_inverted_percent'] = rounded(100*sum(v < 0 for v in valid)/len(valid)) if valid else None
    result['summary'] = f'The 2-to-10-year curve is {result["curve_shape"].replace("_", " ")} as of {result["as_of"]}; recent spread trend: {result["trend"]["direction"].replace("_", " ")}.'
    return result
