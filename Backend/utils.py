import math
import re
import yfinance as yf

COMMON_STOCKS = {
    'TCS': 'TCS.NS', 'TATA CONSULTANCY SERVICES': 'TCS.NS',
    'INFY': 'INFY.NS', 'INFOSYS': 'INFY.NS',
    'RELIANCE': 'RELIANCE.NS', 'HDFC BANK': 'HDFCBANK.NS', 'HDFCBANK': 'HDFCBANK.NS',
    'ICICI BANK': 'ICICIBANK.NS', 'ICICIBANK': 'ICICIBANK.NS',
    'SBI': 'SBIN.NS', 'SBIN': 'SBIN.NS', 'ITC': 'ITC.NS', 'L&T': 'LT.NS', 'LT': 'LT.NS',
    'BHARTI AIRTEL': 'BHARTIARTL.NS', 'BHARTIARTL': 'BHARTIARTL.NS',
    'AXIS BANK': 'AXISBANK.NS', 'AXISBANK': 'AXISBANK.NS', 'KOTAK BANK': 'KOTAKBANK.NS', 'KOTAKBANK': 'KOTAKBANK.NS',
    'HINDUSTAN UNILEVER': 'HINDUNILVR.NS', 'HINDUNILVR': 'HINDUNILVR.NS',
    'MARUTI': 'MARUTI.NS', 'TATA MOTORS': 'TATAMOTORS.NS', 'TATAMOTORS': 'TATAMOTORS.NS',
    'SUN PHARMA': 'SUNPHARMA.NS', 'SUNPHARMA': 'SUNPHARMA.NS', 'WIPRO': 'WIPRO.NS', 'HCL TECH': 'HCLTECH.NS', 'HCLTECH': 'HCLTECH.NS',
    'TECH MAHINDRA': 'TECHM.NS', 'TECHM': 'TECHM.NS', 'ASIAN PAINTS': 'ASIANPAINT.NS', 'ASIANPAINT': 'ASIANPAINT.NS',
    'TITAN': 'TITAN.NS', 'ADANI ENTERPRISES': 'ADANIENT.NS', 'ADANIENT': 'ADANIENT.NS',
    'ADANI PORTS': 'ADANIPORTS.NS', 'ADANIPORTS': 'ADANIPORTS.NS', 'NTPC': 'NTPC.NS', 'POWER GRID': 'POWERGRID.NS', 'POWERGRID': 'POWERGRID.NS',
    'COAL INDIA': 'COALINDIA.NS', 'COALINDIA': 'COALINDIA.NS', 'ONGC': 'ONGC.NS', 'JSW STEEL': 'JSWSTEEL.NS', 'JSWSTEEL': 'JSWSTEEL.NS',
    'TATA STEEL': 'TATASTEEL.NS', 'TATASTEEL': 'TATASTEEL.NS',
    'TAPARIA TOOLS': '505685.BO', 'TAPARIA TOOLS LIMITED': '505685.BO', 'TAPARIA': '505685.BO',
    'ELCID INVESTMENTS': '503681.BO', 'ELCID INVESTMENTS LIMITED': '503681.BO', 'ELCID': '503681.BO'
}

def clean_value(value):
    if value is None: return None
    try:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)): return None
    except Exception: pass
    return value

def safe_float(value, decimals=2):
    try:
        value = float(value)
        if math.isnan(value) or math.isinf(value): return None
        return round(value, decimals)
    except (TypeError, ValueError): return None

def safe_int(value):
    try: return int(value)
    except (TypeError, ValueError): return None

def serialize_market_cap(value):
    value = safe_float(value, 0)
    if value is None: return None
    if value >= 1e12: return f'{value/1e12:.2f} T'
    if value >= 1e9: return f'{value/1e9:.2f} B'
    if value >= 1e6: return f'{value/1e6:.2f} M'
    return f'{value:,.0f}'

def normalize_search_text(value):
    return re.sub(r'[^A-Z0-9]+', ' ', str(value or '').upper()).strip()

def resolve_ticker(query):
    q = str(query or '').strip()
    if not q: return None
    upper = q.upper().strip()
    if upper.endswith('.NS') or upper.endswith('.BO'): return upper
    key = normalize_search_text(upper)
    if key in COMMON_STOCKS: return COMMON_STOCKS[key]
    if upper.isdigit(): return f'{upper}.BO'
    if re.fullmatch(r'[A-Z0-9&.-]{1,20}', upper): return f'{upper}.NS'
    try:
        results = yf.Search(q, max_results=8).quotes
        for item in results:
            symbol = item.get('symbol')
            if symbol and (symbol.endswith('.NS') or symbol.endswith('.BO')): return symbol
        if results and results[0].get('symbol'): return results[0]['symbol']
    except Exception: pass
    return None

def get_stock_object(query):
    resolved = resolve_ticker(query)
    if not resolved: return None, None
    try:
        stock = yf.Ticker(resolved)
        return stock, resolved
    except Exception:
        return None, resolved

def json_history(data):
    rows=[]
    if data is None or data.empty: return rows
    for idx,row in data.iterrows():
        close = row.get('Close')
        if hasattr(close, 'item'): close=close.item()
        rows.append({'date': idx.isoformat(), 'close': safe_float(close), 'open': safe_float(row.get('Open')), 'high': safe_float(row.get('High')), 'low': safe_float(row.get('Low')), 'volume': safe_int(row.get('Volume'))})
    return rows
