from flask import Blueprint,jsonify,request
import yfinance as yf
from utils import COMMON_STOCKS,safe_float,serialize_market_cap

screener_bp=Blueprint('screener',__name__)

@screener_bp.get('/api/screener')
def screener():
    sector=request.args.get('sector','').strip().lower(); max_pe=request.args.get('maxPE',type=float); min_price=request.args.get('minPrice',type=float); max_price=request.args.get('maxPrice',type=float); limit=min(request.args.get('limit',type=int) or 30,50)
    rows=[]; seen=set()
    for symbol in COMMON_STOCKS.values():
        if symbol in seen:continue
        seen.add(symbol)
        try:
            i=yf.Ticker(symbol).info; price=i.get('currentPrice') or i.get('regularMarketPrice'); pe=i.get('trailingPE'); sec=(i.get('sector') or '')
            if sector and sector not in sec.lower():continue
            if max_pe is not None and (pe is None or pe>max_pe):continue
            if min_price is not None and (price is None or price<min_price):continue
            if max_price is not None and (price is None or price>max_price):continue
            rows.append({'ticker':symbol,'companyName':i.get('longName') or i.get('shortName') or symbol,'price':safe_float(price),'changePercent':safe_float(i.get('regularMarketChangePercent')),'marketCap':serialize_market_cap(i.get('marketCap')),'peRatio':safe_float(pe),'sector':sec})
        except Exception:continue
        if len(rows)>=limit:break
    return jsonify({'count':len(rows),'results':rows})
