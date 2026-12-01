from flask import Blueprint,jsonify,request
from db import get_db_connection
from utils import resolve_ticker

watch_bp=Blueprint('watchlist',__name__)

@watch_bp.route('/api/watchlist',methods=['GET','POST','DELETE'])
def watchlist():
    data=request.get_json(silent=True) or {}
    user_id=data.get('userId') or request.args.get('userId'); ticker=data.get('ticker') or request.args.get('ticker')
    if not user_id:return jsonify({'error':'userId is required'}),400
    conn=cur=None
    try:
        conn=get_db_connection(); cur=conn.cursor(dictionary=True)
        if request.method=='POST':
            resolved=resolve_ticker(ticker)
            if not resolved:return jsonify({'error':'Company not found'}),404
            cur.execute('INSERT IGNORE INTO watchlist (user_id,ticker) VALUES (%s,%s)',(user_id,resolved)); conn.commit(); return jsonify({'message':'Added to watchlist','ticker':resolved})
        if request.method=='DELETE':
            resolved=resolve_ticker(ticker) or ticker
            cur.execute('DELETE FROM watchlist WHERE user_id=%s AND ticker=%s',(user_id,resolved)); conn.commit(); return jsonify({'message':'Removed from watchlist'})
        cur.execute('SELECT id,ticker,created_at FROM watchlist WHERE user_id=%s ORDER BY created_at DESC',(user_id,)); rows=cur.fetchall()
        for r in rows:r['created_at']=r['created_at'].isoformat() if r.get('created_at') else None
        return jsonify({'watchlist':rows})
    except Exception as e:return jsonify({'error':str(e)}),500
    finally:
        if cur:cur.close()
        if conn and conn.is_connected():conn.close()
