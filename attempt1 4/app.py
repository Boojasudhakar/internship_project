import os
import base64
import datetime as dt
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from sqlalchemy import func
import json

# Configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'app.db')
SECRET = os.environ.get('JWT_SECRET', 'change_this_secret')

app = Flask(__name__, static_folder='.', static_url_path='')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(120), nullable=False)
    last_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, index=True, nullable=False)
    mobile = db.Column(db.String(50))
    password_hash = db.Column(db.String(255), nullable=False)
    location = db.Column(db.String(120))
    resume_data = db.Column(db.Text)  # base64
    resume_name = db.Column(db.String(255))
    extracted_skills = db.Column(db.Text)  # comma separated
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)

class TestAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date = db.Column(db.DateTime, default=dt.datetime.utcnow)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    percentage = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    company = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(50), default='Applied')
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)

# Question bank models
class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    skill = db.Column(db.String(120), index=True, nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text, nullable=False)  # JSON list of strings
    correct_index = db.Column(db.Integer, nullable=False)
    source = db.Column(db.String(255))  # e.g., 'interview'
    difficulty = db.Column(db.String(50))  # optional: easy/medium/hard
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)

class UserQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), index=True)
    served_at = db.Column(db.DateTime, default=dt.datetime.utcnow)
    answered = db.Column(db.Boolean, default=False)
    correct = db.Column(db.Boolean)

# Helpers

def create_token(user_id: int):
    payload = { 'sub': user_id, 'exp': dt.datetime.utcnow() + dt.timedelta(days=7) }
    return jwt.encode(payload, SECRET, algorithm='HS256')

def require_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        token = auth_header[7:] if auth_header.startswith('Bearer ') else None
        if not token:
            return jsonify({ 'error': 'Missing token' }), 401
        try:
            payload = jwt.decode(token, SECRET, algorithms=['HS256'])
            request.user_id = int(payload['sub'])
        except Exception:
            return jsonify({ 'error': 'Invalid token' }), 401
        return f(*args, **kwargs)
    return wrapper

# API Routes
@app.get('/api/health')
def health():
    return jsonify({ 'ok': True })

# -------- Question bank utilities --------
def _seed_questions_if_empty():
    if Question.query.first():
        return
    samples = [
        # Python
        { 'skill': 'python', 'prompt': 'What is the output of len({1,2,2,3})?', 'options': ['3','4','2','1'], 'answer': 0 },
        { 'skill': 'python', 'prompt': 'Which keyword is used to create a generator?', 'options': ['yield','return','gen','lambda'], 'answer': 0 },
        # SQL
        { 'skill': 'sql', 'prompt': 'Which SQL clause filters rows after grouping?', 'options': ['WHERE','HAVING','GROUP BY','ORDER BY'], 'answer': 1 },
        { 'skill': 'sql', 'prompt': 'What does PRIMARY KEY ensure?', 'options': ['Uniqueness only','Not null only','Uniqueness and not null','Foreign relation'], 'answer': 2 },
        # DSA
        { 'skill': 'data structures', 'prompt': 'Average time complexity of binary search?', 'options': ['O(n)','O(log n)','O(n log n)','O(1)'], 'answer': 1 },
        { 'skill': 'algorithms', 'prompt': 'Stable sorting algorithm among these:', 'options': ['Quick sort','Heap sort','Merge sort','Selection sort'], 'answer': 2 },
        # OOP
        { 'skill': 'oops', 'prompt': 'Which is NOT a pillar of OOP?', 'options': ['Encapsulation','Polymorphism','Abstraction','Compilation'], 'answer': 3 },
        # Web
        { 'skill': 'html', 'prompt': 'Semantic tag best for defining navigation links:', 'options': ['<div>','<nav>','<section>','<aside>'], 'answer': 1 },
        { 'skill': 'css', 'prompt': 'Which CSS layout enables two-dimensional grid?', 'options': ['Flexbox','Grid','Float','Position'], 'answer': 1 },
        { 'skill': 'javascript', 'prompt': 'Which is NOT a primitive in JS?', 'options': ['string','number','object','boolean'], 'answer': 2 },
        # Java
        { 'skill': 'java', 'prompt': 'Which keyword prevents inheritance in Java?', 'options': ['final','static','private','abstract'], 'answer': 0 },
    ]
    for s in samples:
        q = Question(
            skill=s['skill'].lower(),
            prompt=s['prompt'],
            options_json=json.dumps(s['options']),
            correct_index=int(s['answer']),
            source='interview',
            difficulty='easy'
        )
        db.session.add(q)
    db.session.commit()

def _serialize_question(q: Question):
    return {
        'id': q.id,
        'skill': q.skill,
        'prompt': q.prompt,
        'options': json.loads(q.options_json),
        'source': q.source,
        'difficulty': q.difficulty
    }

@app.post('/api/auth/register')
def register():
    data = request.get_json(force=True)
    for k in ['firstName','lastName','email','password']:
        if not data.get(k):
            return jsonify({ 'error': 'Missing fields' }), 400
    if User.query.filter_by(email=data['email']).first():
        return jsonify({ 'error': 'Email already registered' }), 400
    user = User(
        first_name=data['firstName'],
        last_name=data['lastName'],
        email=data['email'],
        password_hash=generate_password_hash(data['password'])
    )
    db.session.add(user)
    db.session.commit()
    token = create_token(user.id)
    return jsonify({ 'token': token, 'user': { 'id': user.id, 'firstName': user.first_name, 'lastName': user.last_name, 'email': user.email } })

@app.post('/api/auth/login')
def login():
    data = request.get_json(force=True)
    email = data.get('email'); password = data.get('password')
    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({ 'error': 'Invalid credentials' }), 400
    token = create_token(user.id)
    return jsonify({ 'token': token, 'user': { 'id': user.id, 'firstName': user.first_name, 'lastName': user.last_name, 'email': user.email } })

@app.get('/api/users/me')
@require_auth
def me():
    user = User.query.get(request.user_id)
    if not user: return jsonify({ 'error': 'Not found' }), 404
    return jsonify({
        'id': user.id,
        'firstName': user.first_name,
        'lastName': user.last_name,
        'email': user.email,
        'mobile': user.mobile,
        'location': user.location,
        'resumeName': user.resume_name,
        'extractedSkills': (user.extracted_skills.split(',') if user.extracted_skills else [])
    })

@app.put('/api/users/me')
@require_auth
def update_me():
    data = request.get_json(force=True)
    user = User.query.get(request.user_id)
    if not user: return jsonify({ 'error': 'Not found' }), 404
    user.first_name = data.get('firstName', user.first_name)
    user.last_name = data.get('lastName', user.last_name)
    user.mobile = data.get('mobile', user.mobile)
    user.location = data.get('location', user.location)
    skills = data.get('extractedSkills')
    if isinstance(skills, list):
        user.extracted_skills = ','.join(skills)
    db.session.commit()
    return jsonify({ 'ok': True })

@app.post('/api/users/me/resume')
@require_auth
def upload_resume():
    user = User.query.get(request.user_id)
    if not user: return jsonify({ 'error': 'Not found' }), 404
    data = request.get_json(silent=True) or {}
    resume_data = data.get('resumeData'); resume_name = data.get('resumeName')
    if not resume_data or not resume_name:
        return jsonify({ 'error': 'No resume provided' }), 400
    # naive validation for data URL
    if not resume_data.startswith('data:'):
        return jsonify({ 'error': 'Invalid resume data' }), 400
    user.resume_data = resume_data
    user.resume_name = resume_name
    db.session.commit()
    return jsonify({ 'ok': True })

@app.post('/api/tests')
@require_auth
def create_attempt():
    data = request.get_json(force=True)
    score = data.get('score'); total = data.get('total'); percentage = data.get('percentage')
    date = data.get('date')
    if score is None or total is None or percentage is None:
        return jsonify({ 'error': 'Missing fields' }), 400
    d = dt.datetime.fromisoformat(date.replace('Z','')) if date else dt.datetime.utcnow()
    attempt = TestAttempt(user_id=request.user_id, score=int(score), total=int(total), percentage=int(percentage), date=d)
    db.session.add(attempt)
    db.session.commit()
    return jsonify({ 'ok': True, 'attempt': {
        'id': attempt.id, 'score': attempt.score, 'total': attempt.total, 'percentage': attempt.percentage,
        'date': attempt.date.isoformat()
    } })

@app.get('/api/tests/me')
@require_auth
def my_attempts():
    items = TestAttempt.query.filter_by(user_id=request.user_id).order_by(TestAttempt.created_at.asc()).all()
    return jsonify({ 'items': [ { 'score': i.score, 'total': i.total, 'percentage': i.percentage, 'date': i.date.isoformat() } for i in items ] })

@app.get('/api/questions')
@require_auth
def get_questions():
    """
    Fetch randomized, non-repeating questions for the authenticated user.
    Query params:
      - skills: comma-separated list, e.g., python,sql
      - limit: number of questions (default 10, max 50)
    Behavior:
      - Excludes questions already served to this user (UserQuestion records)
      - Randomized ordering
      - If no questions exist yet, auto-seed a small set
    """
    _seed_questions_if_empty()
    skills_raw = request.args.get('skills', '')
    skills = [s.strip().lower() for s in skills_raw.split(',') if s.strip()]
    limit = min(int(request.args.get('limit', 10) or 10), 50)

    base_q = Question.query
    if skills:
        base_q = base_q.filter(Question.skill.in_(skills))

    # Exclude already served questions for this user
    served_ids = db.session.query(UserQuestion.question_id).filter_by(user_id=request.user_id)
    q = base_q.filter(~Question.id.in_(served_ids)).order_by(func.random()).limit(limit).all()

    # Mark served to prevent repeats
    for item in q:
        db.session.add(UserQuestion(user_id=request.user_id, question_id=item.id))
    db.session.commit()

    return jsonify({ 'items': [_serialize_question(item) for item in q] })

@app.post('/api/questions/answer')
@require_auth
def answer_question():
    """
    Body: { questionId: int, selectedIndex: int }
    Records the answer, marks served row as answered, and returns correctness.
    """
    data = request.get_json(force=True)
    qid = int(data.get('questionId'))
    sel = int(data.get('selectedIndex'))
    q = Question.query.get(qid)
    if not q:
        return jsonify({ 'error': 'Question not found' }), 404
    correct = int(q.correct_index) == sel
    # Update last served row for this user-question
    uq = UserQuestion.query.filter_by(user_id=request.user_id, question_id=qid).order_by(UserQuestion.served_at.desc()).first()
    if uq:
        uq.answered = True
        uq.correct = bool(correct)
        db.session.commit()
    return jsonify({ 'correct': bool(correct), 'correctIndex': int(q.correct_index) })

@app.post('/api/questions/reset-served')
@require_auth
def reset_served():
    """
    Optional helper to allow re-drawing questions: clears served records for the user.
    """
    db.session.query(UserQuestion).filter_by(user_id=request.user_id).delete()
    db.session.commit()
    return jsonify({ 'ok': True })

@app.post('/api/applications')
@require_auth
def apply():
    data = request.get_json(force=True)
    company = data.get('company')
    if not company: return jsonify({ 'error': 'Missing company' }), 400
    existing = Application.query.filter_by(user_id=request.user_id, company=company).first()
    if existing:
        return jsonify({ 'ok': True, 'application': { 'company': existing.company, 'status': existing.status } })
    appRow = Application(user_id=request.user_id, company=company)
    db.session.add(appRow)
    db.session.commit()
    return jsonify({ 'ok': True, 'application': { 'company': appRow.company, 'status': appRow.status } })

@app.get('/api/applications/me')
@require_auth
def my_apps():
    items = Application.query.filter_by(user_id=request.user_id).order_by(Application.created_at.desc()).all()
    return jsonify({ 'items': [ { 'company': i.company, 'status': i.status } for i in items ] })

# Static file serving: serve any file in the project root
@app.route('/')
@app.route('/<path:filename>')
def static_files(filename: str = 'login.html'):
    # Default entry page
    path = filename or 'login.html'
    full_path = os.path.join(BASE_DIR, path)
    # Basic safety: ensure path within BASE_DIR
    if not os.path.abspath(full_path).startswith(BASE_DIR):
        return 'Forbidden', 403
    if os.path.isfile(full_path):
        # serve file from project root
        return send_from_directory(BASE_DIR, path)
    # fallback to login.html
    return send_from_directory(BASE_DIR, 'login.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
