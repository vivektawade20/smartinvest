from flask import Blueprint,jsonify,request
from db import get_db_connection

sip_bp=Blueprint('sip',__name__)

@sip_bp.route('/api/sip-calculator',methods=['GET','POST'])
def sip_calculator():
    data=request.get_json() if request.method=='POST' else request.args
    try:
        monthly=float(data.get('monthlyInvestment',data.get('monthly',0))); annual=float(data.get('annualReturn',data.get('return',12))); years=int(data.get('years',10)); user_id=data.get('userId')
        if monthly<=0 or years<=0 or annual<0: raise ValueError
        months=years*12; rate=annual/100/12
        future=monthly*months if rate==0 else monthly*((1+rate)**months-1)/rate*(1+rate)
        invested=monthly*months; returns=future-invested
        response={'monthlyInvestment':round(monthly,2),'annualReturn':round(annual,2),'years':years,'totalInvestment':round(invested,2),'estimatedReturns':round(returns,2),'futureValue':round(future,2),'hypothetical':True,'note':'This SIP calculation is hypothetical and is not an actual investment or transaction.'}
        if user_id:
            try:
                c=get_db_connection(); cur=c.cursor(); cur.execute('INSERT INTO sip_plans (user_id,monthly_investment,annual_return,years,total_investment,estimated_returns,future_value) VALUES (%s,%s,%s,%s,%s,%s,%s)',(user_id,monthly,annual,years,invested,returns,future)); c.commit(); cur.close(); c.close()
            except Exception: pass
        return jsonify(response)
    except Exception:return jsonify({'error':'Please enter valid SIP values'}),400
