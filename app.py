from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit
from flask_bcrypt import Bcrypt
from datetime import datetime
import pandas as pd
import numpy as np
import os
from models.database import db, User, Task
import re

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'taskmaster-secret-2024')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    'DATABASE_URL'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
bcrypt = Bcrypt(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# ─── Auth Routes ───────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template(
        'dashboard.html',
        username=session.get("username", "User")
    )

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('auth.html', mode='login')
    data = request.get_json()
    user = User.query.filter_by(email=data['email']).first()
    if user and bcrypt.check_password_hash(user.password_hash, data['password']):
        session['user_id'] = user.id
        session['username'] = user.username
        return jsonify({'success': True, 'username': user.username})
    return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    # Empty field validation
    if not data.get('username') or not data.get('email') or not data.get('password'):
        return jsonify({
            'success': False,
            'message': 'All fields are required'
        }), 400
    email_pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'

    if not re.match(email_pattern, data.get('email')):
        return jsonify({
            'success': False,
            'message': 'Invalid email format'
        }), 400

    # Password length validation
    if len(data.get('password')) < 8:
        return jsonify({
            'success': False,
            'message': 'Password must be at least 8 characters long'
        }), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'success': False, 'message': 'Email already registered'}), 400

    pw_hash = bcrypt.generate_password_hash(data['password']).decode('utf-8')

    user = User(
        username=data['username'],
        email=data['email'],
        password_hash=pw_hash
    )

    db.session.add(user)
    db.session.commit()

    session['user_id'] = user.id
    session['username'] = user.username

    return jsonify({
        'success': True,
        'username': user.username
    })

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─── Task REST API ──────────────────────────────────────────────────────────────

def require_auth(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

@app.route('/api/tasks', methods=['GET'])
@require_auth
def get_tasks():
    tasks = Task.query.filter_by(user_id=session['user_id']).order_by(Task.created_at.desc()).all()
    return jsonify([t.to_dict() for t in tasks])

@app.route('/api/tasks', methods=['POST'])
@require_auth
def add_task():
    data = request.get_json()
    task = Task(
        title=data['title'],
        description=data.get('description', ''),
        priority=data.get('priority', 'medium'),
        status=data.get('status', 'pending'),
        user_id=session['user_id']
    )
    db.session.add(task)
    db.session.commit()
    task_dict = task.to_dict()
    socketio.emit('task_added', task_dict, room=f"user_{session['user_id']}")
    return jsonify(task_dict), 201

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@require_auth
def update_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=session['user_id']).first_or_404()
    data = request.get_json()
    for field in ['title', 'description', 'priority', 'status']:
        if field in data:
            setattr(task, field, data[field])
    db.session.commit()
    task_dict = task.to_dict()
    socketio.emit('task_updated', task_dict, room=f"user_{session['user_id']}")
    return jsonify(task_dict)

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@require_auth
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=session['user_id']).first_or_404()
    db.session.delete(task)
    db.session.commit()
    socketio.emit('task_deleted', {'id': task_id}, room=f"user_{session['user_id']}")
    return jsonify({'success': True})

# ─── Analytics API ─────────────────────────────────────────────────────────────

@app.route('/api/analytics')
@require_auth
def analytics():
    tasks = Task.query.filter_by(user_id=session['user_id']).all()
    if not tasks:
        return jsonify({
            'total': 0, 'completed': 0, 'pending': 0,
            'in_progress': 0, 'completion_pct': 0,
            'by_priority': {}, 'by_status': {}
        })

    data = [{'status': t.status, 'priority': t.priority,
              'created_at': t.created_at} for t in tasks]
    df = pd.DataFrame(data)

    total = len(df)
    completed = int((df['status'] == 'completed').sum())
    pending = int((df['status'] == 'pending').sum())
    in_progress = int((df['status'] == 'in_progress').sum())
    completion_pct = float(np.round((completed / total) * 100, 1)) if total > 0 else 0

    by_priority = df['priority'].value_counts().to_dict()
    by_status = df['status'].value_counts().to_dict()

    return jsonify({
        'total': total,
        'completed': completed,
        'pending': pending,
        'in_progress': in_progress,
        'completion_pct': completion_pct,
        'by_priority': {str(k): int(v) for k, v in by_priority.items()},
        'by_status': {str(k): int(v) for k, v in by_status.items()}
    })

# ─── WebSocket Events ──────────────────────────────────────────────────────────

@socketio.on('join')
def on_join():
    if 'user_id' in session:
        from flask_socketio import join_room
        join_room(f"user_{session['user_id']}")
        emit('connected', {'message': 'Connected to live updates'})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
