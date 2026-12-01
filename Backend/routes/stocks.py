from flask import Blueprint, jsonify, request
import yfinance as yf
from utils import get_stock_object, safe_float, safe_int, serialize_market_cap, json_history

stocks_bp=Blueprint('stocks',__name__)


@stocks_bp.get('/api/market-overview')
def market_overview():
    try:
        ticker=yf.Ticker('^NSEI'); info=ticker.info; hist=ticker.history(period='5d',auto_adjust=False)
        price=info.get('regularMarketPrice') or info.get('currentPrice')
        previous=info.get('regularMarketPreviousClose') or info.get('previousClose')
        if price is None and not hist.empty: price=hist['Close'].iloc[-1]
        change=None if previous is None or price is None else price-previous
        pct=None if previous in (None,0) or price is None else change/previous*100
        return jsonify({'name':'NIFTY 50','symbol':'^NSEI','price':safe_float(price,2),'change':safe_float(change,2),'changePercent':safe_float(pct,2),'history':json_history(hist)})
    except Exception as e:return jsonify({'error':str(e)}),500

@stocks_bp.get('/api/search-stock-old')
def search_stock():
    q=request.args.get('q','').strip()
    if not q: return jsonify({'results':[]})
    results=[]
    try:
        data=yf.Search(q,max_results=10).quotes
        for item in data:
            symbol=item.get('symbol','')
            if symbol.endswith('.NS') or symbol.endswith('.BO'):
                results.append({'symbol':symbol,'name':item.get('longname') or item.get('shortname') or symbol,'exchange':item.get('exchange')})
    except Exception: pass
    return jsonify({'results':results})

@stocks_bp.get('/api/stock-info/<path:ticker>')
def stock_info(ticker):
    try:
        stock,resolved=get_stock_object(ticker)
        if not stock: return jsonify({'error':'Company not found'}),404
        info=stock.info; hist=stock.history(period='5d',auto_adjust=False)
        price=info.get('currentPrice') or info.get('regularMarketPrice')
        if price is None and not hist.empty: price=hist['Close'].iloc[-1]
        previous=info.get('previousClose') or info.get('regularMarketPreviousClose')
        change=safe_float(price,4) if previous is None else safe_float(price-previous,4)
        pct=None if previous in (None,0) or price is None else safe_float((price-previous)/previous*100,2)
        return jsonify({'ticker':resolved,'symbol':resolved.replace('.NS','').replace('.BO',''),'companyName':info.get('longName') or info.get('shortName') or resolved,'shortName':info.get('shortName'),'sector':info.get('sector'),'industry':info.get('industry'),'country':info.get('country'),'website':info.get('website'),'exchange':info.get('exchange'),'currency':info.get('currency'),'currentPrice':safe_float(price),'previousClose':safe_float(previous),'change':change,'changePercent':pct,'todayProfitLoss':change,'todayProfitLossPercent':pct,'open':safe_float(info.get('open')),'high':safe_float(info.get('dayHigh') or info.get('regularMarketDayHigh')),'low':safe_float(info.get('dayLow') or info.get('regularMarketDayLow')),'dayHigh':safe_float(info.get('dayHigh')),'dayLow':safe_float(info.get('dayLow')),'marketCap':serialize_market_cap(info.get('marketCap')),'peRatio':safe_float(info.get('trailingPE')),'forwardPE':safe_float(info.get('forwardPE')),'eps':safe_float(info.get('trailingEps')),'dividendYield':safe_float(info.get('dividendYield'),4),'52WeekHigh':safe_float(info.get('fiftyTwoWeekHigh')),'52WeekLow':safe_float(info.get('fiftyTwoWeekLow')),'volume':safe_int(info.get('volume')),'averageVolume':safe_int(info.get('averageVolume')),'bookValue':safe_float(info.get('bookValue')),'priceToBook':safe_float(info.get('priceToBook')),'beta':safe_float(info.get('beta'))})
    except Exception as e: return jsonify({'error':str(e)}),500

@stocks_bp.get('/api/company-profile/<path:ticker>')
def company_profile(ticker):
    try:
        stock,resolved=get_stock_object(ticker)
        if not stock:return jsonify({'error':'Company not found'}),404
        i=stock.info
        return jsonify({'ticker':resolved,'companyName':i.get('longName') or i.get('shortName'),'symbol':resolved.replace('.NS','').replace('.BO',''),'sector':i.get('sector'),'industry':i.get('industry'),'country':i.get('country'),'city':i.get('city'),'website':i.get('website'),'businessSummary':i.get('longBusinessSummary'),'employees':safe_int(i.get('fullTimeEmployees')),'exchange':i.get('exchange'),'currency':i.get('currency')})
    except Exception as e:return jsonify({'error':str(e)}),500

@stocks_bp.get('/api/stock-history/<path:ticker>')
def stock_history(ticker):
    period=request.args.get('period','1y')
    allowed={'1d':'5m','5d':'15m','1mo':'1d','3mo':'1d','6mo':'1d','1y':'1d','2y':'1d','5y':'1d','10y':'1d','max':'1d'}
    if period not in allowed: period='1y'
    try:
        stock,resolved=get_stock_object(ticker)
        if not stock:return jsonify({'error':'Company not found'}),404
        data=stock.history(period=period,interval=allowed[period],auto_adjust=False)
        return jsonify({'ticker':resolved,'period':period,'history':json_history(data)})
    except Exception as e:return jsonify({'error':str(e)}),500

@stocks_bp.get('/api/fundamentals/<path:ticker>')
def fundamentals(ticker):
    try:
        stock,resolved=get_stock_object(ticker)
        if not stock:return jsonify({'error':'Company not found'}),404
        i=stock.info
        return jsonify({'ticker':resolved,'companyName':i.get('longName') or i.get('shortName'),'marketCap':serialize_market_cap(i.get('marketCap')),'enterpriseValue':serialize_market_cap(i.get('enterpriseValue')),'revenue':serialize_market_cap(i.get('totalRevenue')),'profit':serialize_market_cap(i.get('netIncomeToCommon')),'eps':safe_float(i.get('trailingEps')),'peRatio':safe_float(i.get('trailingPE')),'forwardPE':safe_float(i.get('forwardPE')),'priceToBook':safe_float(i.get('priceToBook')),'returnOnEquity':safe_float(i.get('returnOnEquity'),4),'returnOnAssets':safe_float(i.get('returnOnAssets'),4),'debtToEquity':safe_float(i.get('debtToEquity'),4),'profitMargins':safe_float(i.get('profitMargins'),4),'operatingMargins':safe_float(i.get('operatingMargins'),4),'grossMargins':safe_float(i.get('grossMargins'),4),'dividendYield':safe_float(i.get('dividendYield'),4)})
    except Exception as e:return jsonify({'error':str(e)}),500
