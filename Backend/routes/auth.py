from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection

auth_bp=Blueprint('auth',__name__)

@auth_bp.post('/api/register')
def register():
    data=request.get_json() or {}
    name=str(data.get('name','')).strip(); email=str(data.get('email','')).strip().lower(); password=str(data.get('password',''))
    if not name or not email or not password: return jsonify({'error':'Name, email and password are required'}),400
    conn=cur=None
    try:
        conn=get_db_connection(); cur=conn.cursor(dictionary=True)
        cur.execute('SELECT id FROM users WHERE email=%s',(email,))
        if cur.fetchone(): return jsonify({'error':'Email already registered'}),409
        cur.execute('INSERT INTO users (name,email,password) VALUES (%s,%s,%s)',(name,email,generate_password_hash(password)))
        conn.commit(); user_id=cur.lastrowid
        return jsonify({'message':'Registration successful','userId':user_id,'name':name,'email':email}),201
    except Exception as e: return jsonify({'error':str(e)}),500
    finally:
        if cur: cur.close()
        if conn and conn.is_connected(): conn.close()

@auth_bp.post('/api/login')
def login():
    data=request.get_json() or {}; email=str(data.get('email','')).strip().lower(); password=str(data.get('password',''))
    conn=cur=None
    try:
        conn=get_db_connection(); cur=conn.cursor(dictionary=True); cur.execute('SELECT id,name,email,password FROM users WHERE email=%s',(email,)); user=cur.fetchone()
        if not user or not check_password_hash(user['password'],password): return jsonify({'error':'Invalid email or password'}),401
        return jsonify({'message':'Login successful','userId':user['id'],'name':user['name'],'email':user['email']})
    except Exception as e: return jsonify({'error':str(e)}),500
    finally:
        if cur: cur.close()
        if conn and conn.is_connected(): conn.close()

@auth_bp.post('/api/admin/login')
def admin_login():
    data=request.get_json() or {}; email=str(data.get('email','')).strip().lower(); password=str(data.get('password',''))
    conn=cur=None
    try:
        conn=get_db_connection(); cur=conn.cursor(dictionary=True); cur.execute('SELECT id,name,email,password FROM admins WHERE email=%s',(email,)); admin=cur.fetchone()
        if not admin or not check_password_hash(admin['password'],password): return jsonify({'error':'Invalid admin credentials'}),401
        return jsonify({'message':'Admin login successful','adminId':admin['id'],'name':admin['name'],'email':admin['email']})
    except Exception as e: return jsonify({'error':str(e)}),500
    finally:
        if cur: cur.close()
        if conn and conn.is_connected(): conn.close()
