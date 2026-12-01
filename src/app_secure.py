#!/usr/bin/env python3
"""
Aplicación Segura - Proyecto Final de Ciberseguridad
Versión con correcciones de seguridad aplicadas
"""

import os
import sqlite3
import re
import bleach
from datetime import datetime
from flask import Flask, request, render_template_string, g, redirect, url_for, session, jsonify
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'lab_ciberseguridad_2026_secret_key')

DATABASE = 'lab_app_secure.db'
LOG_DIR = 'evidencias'
LOG_FILE = os.path.join(LOG_DIR, 'security.log')


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    if not os.path.exists(DATABASE):
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                email TEXT,
                role TEXT DEFAULT 'user',
                api_key TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                price REAL,
                category TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE user_profiles (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT,
                bio TEXT,
                medical_history TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        users = [
            ('admin', 'admin123', 'admin@tecmihealth.edu', 'admin', 'sk_live_abc123xyz789'),
            ('user1', 'password1', 'user1@tecmihealth.edu', 'user', 'sk_live_def456uvw123'),
            ('user2', 'password2', 'user2@tecmihealth.edu', 'user', 'sk_live_ghi789rst345'),
            ('user3', 'password3', 'user3@tecmihealth.edu', 'user', 'sk_live_jkl012mno345'),
            ('reception1', 'pass_rec1', 'recep1@tecmihealth.edu', 'user', 'sk_live_pqr678stu901'),
        ]
        
        for username, password, email, role, api_key in users:
            cursor.execute(
                'INSERT INTO users (username, password, email, role, api_key) VALUES (?, ?, ?, ?, ?)',
                (username, password, email, role, api_key)
            )
        
        products = [
            ('Paracetamol', 'Analgésico y antipirético de primera línea', 125.50, 'Farmacia'),
            ('Ibuprofeno', 'Antiinflamatorio no esteroideo', 98.00, 'Farmacia'),
            ('Vitamin C', 'Suplemento vitalicioso con alta biodisponibilidad', 75.00, 'Farmacia'),
            ('Termómetro digital', 'Dispersión infrarroja de precisión clínica', 320.00, 'Equipos'),
            ('Mascarilla N95', 'Protección quirúrgica certificada', 180.00, 'Equipos'),
            ('Examen de sangre completo', 'Panel básico de hematología', 450.00, 'Laboratorio'),
            ('Rayos X torácico', 'Imagenología diagnóstica', 850.00, 'Imagenología'),
            ('Guitarra clínica Yamaha', 'Instrumento estetoscopio digital', 12500.00, 'Equipos'),
        ]
        
        for name, desc, price, category in products:
            cursor.execute(
                'INSERT INTO products (name, description, price, category) VALUES (?, ?, ?, ?)',
                (name, desc, price, category)
            )
        
        profiles = [
            (1, 'Dr. Carlos Méndez', 'Médico general con 15 años de experiencia', 'Hipertensión, Diabetes tipo 2'),
            (2, 'Ana Martínez', 'Recepcionista con certificación médica', 'Ninguna'),
            (3, 'Luis García', 'Paciente regular con historial completo', 'Asma, Alergias'),
            (4, 'María López', 'Paciente especial con condición crónica', 'EPOC, Obesidad mórbida'),
            (5, 'Pedro Sánchez', 'Recepcionista con formación clínica', 'Vacunas al día'),
        ]
        
        for user_id, name, bio, history in profiles:
            cursor.execute(
                'INSERT INTO user_profiles (user_id, full_name, bio, medical_history) VALUES (?, ?, ?, ?)',
                (user_id, name, bio, history)
            )
        
        conn.commit()
        conn.close()


if not os.path.exists(DATABASE):
    init_db()


def log_security_event(event_type, status_code, details):
    """Registra eventos de seguridad en archivo estructurado"""
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'level': 'INFO',
            'ip': request.remote_addr,
            'user': session.get('username', 'anonymous'),
            'endpoint': request.endpoint,
            'method': request.method,
            'status': status_code,
            'type': event_type,
            'details': details
        }
        
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            import json
            f.write(json.dumps(log_entry) + '\n')
    except Exception as e:
        print(f"Error logging security event: {e}")


def validate_product_input(query):
    """Valida y sanitiza input de búsqueda con lista blanca estricta"""
    if not query:
        return ""
    
    if not isinstance(query, str):
        log_security_event("INVALID_INPUT_BLOCKED", 400, f"Tipo inválido: {type(query)}")
        raise ValueError("Tipo de entrada inválido")
    
    if len(query) > 100:
        log_security_event("INVALID_INPUT_BLOCKED", 400, f"Input demasiado largo: {len(query)} chars")
        raise ValueError("Input excede longitud máxima")
    
    sanitized = bleach.clean(
        query,
        tags=[],
        attributes={},
        strip=True
    )
    
    suspicious_patterns = ["'", '"', "--", ";", "/*", "*/", "<", ">", "script", "union", "select", "drop", "delete", "update", "insert"]
    for pattern in suspicious_patterns:
        if pattern in sanitized.lower():
            log_security_event("SQL_INJECTION_ATTEMPT", 400, f"Patrón sospechoso detectado: {pattern}")
            raise ValueError("Caracteres no permitidos detectados")
    
    return sanitized


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
        user = cursor.fetchone()
        
        if not user or user['role'] != 'admin':
            log_security_event("UNAUTHORIZED_ACCESS", 403, f"Usuario {session['username']} intentó acceder a recurso admin")
            return jsonify({'error': 'Acceso denegado'}), 403
        
        return f(*args, **kwargs)
    return decorated_function


# Templates - ruta desde WORKDIR /app donde se copian los archivos
_HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = (
    os.path.join(_HERE, 'templates')
    if os.path.isdir(os.path.join(_HERE, 'templates'))
    else os.path.abspath(os.path.join(_HERE, '..', 'templates'))
)

LOGIN_TEMPLATE = open(os.path.join(TEMPLATES_DIR, 'login.html'), encoding='utf-8').read()
SEARCH_TEMPLATE = open(os.path.join(TEMPLATES_DIR, 'search.html'), encoding='utf-8').read()
PROFILE_TEMPLATE = open(os.path.join(TEMPLATES_DIR, 'profile.html'), encoding='utf-8').read()


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('profile'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        try:
            sanitized_username = validate_product_input(username)
            sanitized_password = validate_product_input(password)
        except ValueError as e:
            log_security_event("AUTH_FAILED", 401, f"Validación rechazada: {str(e)}")
            error = 'Entrada inválida'
            return render_template_string(LOGIN_TEMPLATE, error=error)
        
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', 
                      (sanitized_username, sanitized_password))
        user = cursor.fetchone()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            log_security_event("AUTH_SUCCESS", 200, f"Usuario {username} autenticado")
            return redirect(url_for('profile'))
        else:
            log_security_event("AUTH_FAILED", 401, f"Intento fallido para usuario: {username}")
            error = 'Credenciales inválidas'
    
    return render_template_string(LOGIN_TEMPLATE, error=error)


@app.route('/search')
def search():
    query = request.args.get('q', '')
    results = None
    
    if query:
        try:
            sanitized_query = validate_product_input(query)
        except ValueError as e:
            log_security_event("INVALID_INPUT_BLOCKED", 400, f"Búsqueda rechazada: {str(e)}")
            return render_template_string(SEARCH_TEMPLATE, query="", results=None)
        
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("SELECT * FROM products WHERE name LIKE ? OR description LIKE ?",
                      (f'%{sanitized_query}%', f'%{sanitized_query}%'))
        results = cursor.fetchall()
    
    return render_template_string(SEARCH_TEMPLATE, query=query, results=results)


@app.route('/profile')
@login_required
def profile():
    user_id = session['user_id']
    username = session['username']
    
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('SELECT * FROM user_profiles WHERE user_id = ?', (user_id,))
    profile = cursor.fetchone()
    
    cursor.execute('SELECT api_key FROM users WHERE id = ?', (user_id,))
    api_key = cursor.fetchone()[0]
    
    return render_template_string(
        PROFILE_TEMPLATE,
        username=username,
        profile=profile,
        api_key=api_key
    )


@app.route('/users')
@admin_required
def users():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT id, username, email, role FROM users')
    users = cursor.fetchall()
    
    html = '<h1>Lista de Usuarios</h1><table border="1"><tr><th>ID</th><th>Usuario</th><th>Email</th><th>Rol</th></tr>'
    for user in users:
        html += f'<tr><td>{user[0]}</td><td>{user[1]}</td><td>{user[2]}</td><td>{user[3]}</td></tr>'
    html += '</table>'
    
    return html


@app.route('/api/user/<int:user_id>')
@login_required
def api_user(user_id):
    current_user_id = session['user_id']
    
    if current_user_id != user_id:
        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT role FROM users WHERE id = ?', (current_user_id,))
        user = cursor.fetchone()
        
        if not user or user['role'] != 'admin':
            log_security_event("IDOR_UNAUTHORIZED_ACCESS", 403, 
                             f"Usuario {session['username']} intentó acceder a usuario {user_id}")
            return jsonify({'error': 'Acceso denegado'}), 403
    
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('SELECT id, username, email, role FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    
    if user:
        return {
            'id': user[0],
            'username': user[1],
            'email': user[2],
            'role': user[3]
        }
    return jsonify({'error': 'Usuario no encontrado'}), 404


@app.route('/debug')
def debug():
    """Endpoint de debug para generar eventos de prueba"""
    events = []
    
    events.append({
        'type': 'SQL_INJECTION_ATTEMPT',
        'ip': '192.168.1.100',
        'endpoint': '/search',
        'payload': "' OR '1'='1",
        'timestamp': '2026-11-25T10:15:30Z'
    })
    
    events.append({
        'type': 'IDOR_ATTEMPT',
        'ip': '192.168.1.101',
        'endpoint': '/api/user/1',
        'user_agent': 'Mozilla/5.0',
        'timestamp': '2026-11-25T10:20:45Z'
    })
    
    events.append({
        'type': 'XSS_ATTEMPT',
        'ip': '192.168.1.102',
        'endpoint': '/search',
        'payload': '<script>alert(1)</script>',
        'timestamp': '2026-11-25T10:25:00Z'
    })
    
    return jsonify({'debug_events': events, 'count': len(events)})


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.after_request
def add_security_headers(response):
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'"
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
    return response


if __name__ == '__main__':
    print("=" * 60)
    print("LAB DE CIBERSEGURIDAD - APLICACIÓN SEGURA")
    print("=" * 60)
    print("Versión con correcciones de seguridad aplicadas")
    print(f"Logging estructurado habilitado en: {LOG_FILE}")
    print("=" * 60)
    print("\nCredenciales de prueba:")
    print("  admin / admin123 (rol: administrador)")
    print("  user1 / password1 (rol: usuario)")
    print("  user2 / password2 (rol: usuario)")
    print("\nAcceder a: http://localhost:5001")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5001)
