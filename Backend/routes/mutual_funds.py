from flask import Blueprint,jsonify,request
import yfinance as yf
from utils import safe_float,serialize_market_cap,json_history,get_stock_object

funds_bp=Blueprint('funds',__name__)

@funds_bp.get('/api/mutual-fund/<path:ticker>')
def mutual_fund(ticker):
    try:
        stock,resolved=get_stock_object(ticker); 
        if not stock:return jsonify({'error':'Fund not found'}),404
        i=stock.info; h=stock.history(period='1y',auto_adjust=False)
        return jsonify({'ticker':resolved,'name':i.get('longName') or i.get('shortName') or resolved,'category':i.get('category'),'nav':safe_float(i.get('navPrice') or i.get('regularMarketPrice')),'price':safe_float(i.get('regularMarketPrice') or i.get('currentPrice')),'expenseRatio':safe_float(i.get('annualReportExpenseRatio'),4),'assets':serialize_market_cap(i.get('totalAssets')),'history':json_history(h)})
    except Exception as e:return jsonify({'error':str(e)}),500

@funds_bp.get('/api/etf/<path:ticker>')
def etf(ticker):
    try:
        stock,resolved=get_stock_object(ticker)
        if not stock:return jsonify({'error':'ETF not found'}),404
        i=stock.info; h=stock.history(period='1y',auto_adjust=False)
        return jsonify({'ticker':resolved,'name':i.get('longName') or i.get('shortName') or resolved,'category':i.get('category'),'price':safe_float(i.get('regularMarketPrice') or i.get('currentPrice')),'nav':safe_float(i.get('navPrice')),'expenseRatio':safe_float(i.get('annualReportExpenseRatio'),4),'assets':serialize_market_cap(i.get('totalAssets')),'history':json_history(h)})
    except Exception as e:return jsonify({'error':str(e)}),500
