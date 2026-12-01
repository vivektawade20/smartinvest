from flask import Blueprint,jsonify,request
import yfinance as yf
from utils import get_stock_object

news_bp=Blueprint('news',__name__)

@news_bp.get('/api/news/<path:ticker>')
def news(ticker):
    try:
        stock,resolved=get_stock_object(ticker)
        if not stock:return jsonify({'error':'Company not found'}),404
        items=[]
        for n in (stock.news or [])[:10]:
            content=n.get('content',n)
            title=content.get('title') or n.get('title')
            publisher=(content.get('provider',{}).get('displayName') if isinstance(content.get('provider'),dict) else None) or n.get('publisher')
            link=content.get('canonicalUrl',{}).get('url') if isinstance(content.get('canonicalUrl'),dict) else None
            if title:items.append({'title':title,'publisher':publisher,'url':link})
        return jsonify({'ticker':resolved,'news':items})
    except Exception as e:return jsonify({'error':str(e)}),500
