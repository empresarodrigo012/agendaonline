from __future__ import annotations
import os, re, secrets, sqlite3
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import quote
from flask import Flask, jsonify, render_template, request, session, redirect, url_for, abort
from werkzeug.security import check_password_hash, generate_password_hash
from database import init_db, get_connection, transaction

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE', '1') == '1',
    MAX_CONTENT_LENGTH=1 * 1024 * 1024,
)
BUSINESS_WHATSAPP = re.sub(r'\D', '', os.environ.get('BUSINESS_WHATSAPP', '5575988930919'))

@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    return response

def csrf_token():
    if 'csrf_token' not in session: session['csrf_token'] = secrets.token_urlsafe(32)
    return session['csrf_token']
app.jinja_env.globals['csrf_token'] = csrf_token

@app.before_request
def enforce_csrf():
    if request.method in ('POST','PUT','PATCH','DELETE'):
        token = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token')
        if not token or not secrets.compare_digest(token, session.get('csrf_token','')):
            abort(400, description='Token de segurança inválido. Atualize a página e tente novamente.')

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('admin_id'):
            if request.path.startswith('/api/'): return jsonify(error='Faça login novamente.'), 401
            return redirect(url_for('admin'))
        return fn(*args, **kwargs)
    return wrapped

def ensure_admin():
    init_db()
    username = os.environ.get('ADMIN_USERNAME', 'admin').strip()
    password = os.environ.get('ADMIN_PASSWORD', 'Glow@2026!')
    if len(password) < 10:
        raise RuntimeError('ADMIN_PASSWORD precisa ter pelo menos 10 caracteres.')
    with transaction(immediate=True) as db:
        row = db.execute('SELECT id FROM admins WHERE username=?', (username,)).fetchone()
        if not row:
            db.execute('INSERT INTO admins(username,password_hash) VALUES(?,?)', (username, generate_password_hash(password)))
        elif os.environ.get('RESET_ADMIN_FROM_ENV') == '1':
            db.execute('UPDATE admins SET password_hash=?, updated_at=CURRENT_TIMESTAMP WHERE id=?', (generate_password_hash(password), row['id']))

with app.app_context(): ensure_admin()

@app.get('/')
def home(): return render_template('index.html', business_whatsapp=BUSINESS_WHATSAPP)

@app.get('/admin')
def admin(): return render_template('admin.html')

@app.post('/api/login')
def login():
    data=request.get_json(silent=True) or {}
    username=str(data.get('username','')).strip(); password=str(data.get('password',''))
    db=get_connection()
    try: row=db.execute('SELECT * FROM admins WHERE username=? AND is_active=1',(username,)).fetchone()
    finally: db.close()
    if not row or not check_password_hash(row['password_hash'], password): return jsonify(error='Usuário ou senha incorretos.'), 401
    session.clear(); session['admin_id']=row['id']; session['admin_username']=row['username']; csrf_token()
    return jsonify(ok=True, username=row['username'], csrf=session['csrf_token'])

@app.post('/api/logout')
@admin_required
def logout(): session.clear(); return jsonify(ok=True)

@app.get('/api/session')
def session_info(): return jsonify(authenticated=bool(session.get('admin_id')), username=session.get('admin_username'), csrf=csrf_token())

@app.get('/api/public-data')
def public_data():
    db=get_connection()
    try:
        services=[dict(r) for r in db.execute('SELECT id,name,description,price_cents,duration_minutes,buffer_minutes FROM services WHERE is_active=1 ORDER BY sort_order,name')]
        settings=db.execute('SELECT is_open,closed_message FROM calendar_settings WHERE id=1').fetchone()
    finally: db.close()
    return jsonify(services=services, agenda_open=bool(settings['is_open']), closed_message=settings['closed_message'])

def local_now():
    return datetime.now(ZoneInfo('America/Sao_Paulo'))

def parse_date_time(d,t):
    try:
        day=date.fromisoformat(d); datetime.strptime(t,'%H:%M')
        if day < local_now().date(): raise ValueError()
        return day
    except Exception: raise ValueError('Data ou horário inválido.')

def overlaps(a,b,c,d): return a < d and c < b

def available_slots(db, day, service):
    settings=db.execute('SELECT is_open FROM calendar_settings WHERE id=1').fetchone()
    if not settings or not settings['is_open']: return []
    if db.execute('SELECT 1 FROM date_blocks WHERE block_date=?',(day.isoformat(),)).fetchone(): return []
    hours=db.execute('SELECT * FROM business_hours WHERE weekday=?',(day.weekday(),)).fetchone()
    if not hours or not hours['is_open']: return []
    step=hours['slot_interval_minutes']; duration=service['duration_minutes']+service['buffer_minutes']
    start=datetime.strptime(hours['opening_time'],'%H:%M'); close=datetime.strptime(hours['closing_time'],'%H:%M')
    busy=[]
    rows=db.execute("SELECT start_time,end_time FROM bookings WHERE appointment_date=? AND status IN ('pending','confirmed') AND (expires_at IS NULL OR expires_at > ?)",(day.isoformat(),datetime.utcnow().isoformat())).fetchall()
    busy += [(r['start_time'],r['end_time']) for r in rows]
    blocks=db.execute('SELECT start_time,end_time FROM time_blocks WHERE block_date=?',(day.isoformat(),)).fetchall()
    busy += [(r['start_time'],r['end_time']) for r in blocks]
    result=[]; cursor=start
    while cursor + timedelta(minutes=duration) <= close:
        end=cursor+timedelta(minutes=duration); s=cursor.strftime('%H:%M'); e=end.strftime('%H:%M')
        in_break=bool(hours['break_start'] and overlaps(s,e,hours['break_start'],hours['break_end']))
        in_busy=any(overlaps(s,e,x,y) for x,y in busy)
        now_local=local_now()
        if not in_break and not in_busy and (day > now_local.date() or cursor.time() > now_local.time().replace(tzinfo=None)): result.append(s)
        cursor += timedelta(minutes=step)
    return result

@app.get('/api/slots')
def slots():
    service_id=request.args.get('service_id',type=int); raw_day=request.args.get('date','')
    try: day=date.fromisoformat(raw_day)
    except ValueError: return jsonify(error='Data inválida.'),400
    db=get_connection()
    try:
        service=db.execute('SELECT * FROM services WHERE id=? AND is_active=1',(service_id,)).fetchone()
        if not service: return jsonify(error='Serviço indisponível.'),404
        return jsonify(slots=available_slots(db,day,service))
    finally: db.close()

@app.post('/api/bookings')
def create_booking():
    data=request.get_json(silent=True) or {}
    name=' '.join(str(data.get('name','')).split()); phone=re.sub(r'\D','',str(data.get('phone','')))
    try:
        service_id=int(data.get('service_id')); day=parse_date_time(str(data.get('date','')),str(data.get('start','')))
    except Exception as exc: return jsonify(error=str(exc) or 'Dados inválidos.'),400
    if len(name)<5 or len(name)>120 or len(phone) not in (10,11): return jsonify(error='Informe nome completo e telefone com DDD.'),400
    try:
        with transaction(immediate=True) as db:
            service=db.execute('SELECT * FROM services WHERE id=? AND is_active=1',(service_id,)).fetchone()
            if not service: return jsonify(error='Serviço não encontrado.'),404
            free=available_slots(db,day,service)
            if data.get('start') not in free: return jsonify(error='Este horário acabou de ficar indisponível. Escolha outro.'),409
            db.execute('INSERT INTO clients(name,phone,phone_normalized) VALUES(?,?,?) ON CONFLICT(phone_normalized) DO UPDATE SET name=excluded.name,phone=excluded.phone,updated_at=CURRENT_TIMESTAMP',(name,phone,phone))
            client=db.execute('SELECT id FROM clients WHERE phone_normalized=?',(phone,)).fetchone()
            end=(datetime.strptime(data['start'],'%H:%M')+timedelta(minutes=service['duration_minutes']+service['buffer_minutes'])).strftime('%H:%M')
            expiry=(datetime.utcnow()+timedelta(minutes=20)).isoformat()
            cur=db.execute('''INSERT INTO bookings(client_id,service_id,appointment_date,start_time,end_time,status,expires_at,service_name_snapshot,price_cents_snapshot,duration_minutes_snapshot,buffer_minutes_snapshot)
                VALUES(?,?,?,?,?,'pending',?,?,?,?,?)''',(client['id'],service_id,day.isoformat(),data['start'],end,expiry,service['name'],service['price_cents'],service['duration_minutes'],service['buffer_minutes']))
            bid=cur.lastrowid
            booking={'id':bid,'name':name,'phone':phone,'service_name':service['name'],'date':day.isoformat(),'start':data['start'],'end':end,'price_cents':service['price_cents']}
    except sqlite3.IntegrityError: return jsonify(error='Não foi possível registrar. Atualize os horários e tente novamente.'),409
    msg=f"Olá! Gostaria de solicitar um agendamento no Beatriz Silva.\n\nNome: {name}\nTelefone: {phone}\nServiço: {booking['service_name']}\nData: {day.strftime('%d/%m/%Y')}\nHorário: {booking['start']}\n\nAguardo a confirmação."
    wa=f"https://wa.me/{BUSINESS_WHATSAPP}?text={quote(msg)}"
    return jsonify(ok=True,booking=booking,whatsapp_url=wa)

@app.get('/api/admin/bookings')
@admin_required
def admin_bookings():
    status=request.args.get('status',''); day=request.args.get('date','')
    db=get_connection()
    try:
        sql='''SELECT b.*,c.name client_name,c.phone client_phone FROM bookings b JOIN clients c ON c.id=b.client_id WHERE 1=1'''; args=[]
        if status: sql+=' AND b.status=?'; args.append(status)
        if day: sql+=' AND b.appointment_date=?'; args.append(day)
        sql+=' ORDER BY b.appointment_date,b.start_time,b.id DESC'
        rows=[dict(r) for r in db.execute(sql,args)]
        return jsonify(bookings=rows)
    finally: db.close()

@app.post('/api/admin/bookings/<int:booking_id>/decision')
@admin_required
def decide_booking(booking_id):
    data=request.get_json(silent=True) or {}; action=data.get('action')
    if action not in ('confirm','cancel','reject'): return jsonify(error='Ação inválida.'),400
    with transaction(immediate=True) as db:
        row=db.execute('''SELECT b.*,c.name client_name,c.phone client_phone FROM bookings b JOIN clients c ON c.id=b.client_id WHERE b.id=?''',(booking_id,)).fetchone()
        if not row: return jsonify(error='Agendamento não encontrado.'),404
        if action in ('confirm','reject') and row['status'] != 'pending':
            return jsonify(error='Este pedido já foi processado. Atualize a lista.'),409
        if action=='confirm':
            service=db.execute('SELECT duration_minutes,buffer_minutes FROM services WHERE id=?',(row['service_id'],)).fetchone()
            # Revalida conflito, excluindo o próprio pedido; pedido pendente já bloqueia o horário.
            conflicts=db.execute("SELECT id FROM bookings WHERE appointment_date=? AND id<>? AND (status='confirmed' OR (status='pending' AND (expires_at IS NULL OR expires_at > ?))) AND start_time < ? AND end_time > ?",(row['appointment_date'],booking_id,datetime.utcnow().isoformat(),row['end_time'],row['start_time'])).fetchone()
            if conflicts: return jsonify(error='Este horário já foi ocupado por outro agendamento confirmado.'),409
            db.execute("UPDATE bookings SET status='confirmed',expires_at=NULL,decided_at=CURRENT_TIMESTAMP,decided_by=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(session['admin_id'],booking_id))
        else:
            new_status='cancelled' if action=='cancel' else 'rejected'
            db.execute('UPDATE bookings SET status=?,expires_at=NULL,decided_at=CURRENT_TIMESTAMP,decided_by=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(new_status,session['admin_id'],booking_id))
        b=dict(row)
    if action=='confirm':
        msg=f"Olá, {b['client_name']}! 💗\nSeu horário no Beatriz Silva foi confirmado!\n\nServiço: {b['service_name_snapshot']}\nData: {datetime.strptime(b['appointment_date'],'%Y-%m-%d').strftime('%d/%m/%Y')}\nHorário: {b['start_time']}\nValor: R$ {b['price_cents_snapshot']/100:.2f}\n\nAgradecemos pela preferência!"
    else:
        msg=f"Olá, {b['client_name']}! Sobre sua solicitação no Beatriz Silva para {datetime.strptime(b['appointment_date'],'%Y-%m-%d').strftime('%d/%m/%Y')} às {b['start_time']}: infelizmente não foi possível manter esse horário. Entre em contato para escolher outra opção."
    return jsonify(ok=True,status=('confirmed' if action=='confirm' else 'cancelled' if action=='cancel' else 'rejected'),whatsapp_url=f"https://wa.me/55{b['client_phone']}?text={quote(msg)}")

@app.get('/api/admin/services')
@admin_required
def admin_services():
    db=get_connection()
    try: return jsonify(services=[dict(r) for r in db.execute('SELECT * FROM services ORDER BY sort_order,name')])
    finally: db.close()

@app.post('/api/admin/services')
@admin_required
def save_service():
    d=request.get_json(silent=True) or {}; name=' '.join(str(d.get('name','')).split()); desc=str(d.get('description','')).strip()[:500]
    try: price=int(round(float(d.get('price',-1))*100)); duration=int(d.get('duration',0)); active=1 if d.get('active',True) else 0
    except: return jsonify(error='Preço ou duração inválidos.'),400
    if len(name)<2 or price<0 or not 5<=duration<=1440: return jsonify(error='Preencha nome, preço e duração válidos.'),400
    db=get_connection()
    try:
        if d.get('id'):
            db.execute('UPDATE services SET name=?,description=?,price_cents=?,duration_minutes=?,is_active=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(name,desc,price,duration,active,int(d['id'])))
        else: db.execute('INSERT INTO services(name,description,price_cents,duration_minutes,is_active) VALUES(?,?,?,?,?)',(name,desc,price,duration,active))
        return jsonify(ok=True)
    finally: db.close()

@app.delete('/api/admin/services/<int:sid>')
@admin_required
def delete_service(sid):
    db=get_connection()
    try:
        db.execute('UPDATE services SET is_active=0,updated_at=CURRENT_TIMESTAMP WHERE id=?',(sid,)); return jsonify(ok=True)
    finally: db.close()

@app.get('/api/admin/settings')
@admin_required
def get_settings():
    db=get_connection()
    try:
        settings=dict(db.execute('SELECT * FROM calendar_settings WHERE id=1').fetchone())
        hours=[dict(r) for r in db.execute('SELECT * FROM business_hours ORDER BY weekday')]
        return jsonify(settings=settings,hours=hours)
    finally: db.close()

@app.post('/api/admin/settings')
@admin_required
def update_settings():
    d=request.get_json(silent=True) or {}; is_open=1 if d.get('is_open') else 0; message=str(d.get('closed_message','Agenda temporariamente indisponível.'))[:300]
    with transaction(immediate=True) as db:
        db.execute('UPDATE calendar_settings SET is_open=?,closed_message=?,updated_at=CURRENT_TIMESTAMP WHERE id=1',(is_open,message))
        for h in d.get('hours',[]):
            is_day_open = bool(h.get('is_open'))
            opening = h.get('opening_time') or None
            closing = h.get('closing_time') or None
            interval = int(h.get('slot_interval_minutes',30))
            if is_day_open and (not opening or not closing or opening >= closing or not 5 <= interval <= 240):
                return jsonify(error='Revise os horários de abertura, fechamento e intervalo.'),400
            db.execute('''UPDATE business_hours SET is_open=?,opening_time=?,closing_time=?,break_start=NULL,break_end=NULL,slot_interval_minutes=? WHERE weekday=?''',
                (1 if is_day_open else 0,opening,closing,interval,int(h['weekday'])))
    return jsonify(ok=True)

@app.post('/api/admin/change-password')
@admin_required
def change_password():
    d=request.get_json(silent=True) or {}; old=str(d.get('current_password','')); new=str(d.get('new_password',''))
    db=get_connection()
    try:
        row=db.execute('SELECT password_hash FROM admins WHERE id=?',(session['admin_id'],)).fetchone()
        if not row or not check_password_hash(row['password_hash'],old): return jsonify(error='Senha atual incorreta.'),400
        if len(new)<12: return jsonify(error='A nova senha deve ter pelo menos 12 caracteres.'),400
        db.execute('UPDATE admins SET password_hash=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(generate_password_hash(new),session['admin_id']))
        return jsonify(ok=True)
    finally: db.close()

@app.cli.command('set-admin-password')
def set_admin_password():
    """Altera a senha do administrador: flask set-admin-password"""
    import getpass
    username=input('Usuário administrador: ').strip(); password=getpass.getpass('Nova senha (mínimo 12 caracteres): ')
    if len(password)<12: raise SystemExit('Senha muito curta.')
    db=get_connection(); cur=db.execute('UPDATE admins SET password_hash=?,updated_at=CURRENT_TIMESTAMP WHERE username=?',(generate_password_hash(password),username)); db.close()
    print('Senha atualizada.' if cur.rowcount else 'Usuário não encontrado.')

@app.errorhandler(400)
def bad_request(e):
    if request.path.startswith('/api/'): return jsonify(error=getattr(e,'description','Requisição inválida.')),400
    return str(e),400

if __name__=='__main__': app.run(debug=False)
