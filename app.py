from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_socketio import SocketIO
from db import db
import os, json

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bracc.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

socketio = SocketIO(app, cors_allowed_origins="*")

from models import User, Team, Player, Match, Scorecard, Ball, Innings


@app.route('/')
def index():
    matches = Match.query.order_by(Match.id.desc()).limit(6).all()
    return render_template('index.html', matches=matches)


@app.route('/about')
def about():
    founder = "Naveen Kumar K"
    return render_template('about.html', founder=founder)


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('signup'))
        user = User(name=name, email=email,
                    password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        session['user_id'] = user.id
        flash('Signup successful', 'success')
        return redirect(url_for('index'))
    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            flash('Logged in', 'success')
            return redirect(url_for('index'))
        flash('Invalid credentials', 'danger')
        return redirect(url_for('login'))
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Logged out', 'info')
    return redirect(url_for('index'))


@app.route('/scoreboard')
def scoreboard():
    match = Match.query.first()
    return render_template('scoreboard.html', match=match)


@app.route('/api/score/<int:match_id>')
def api_score(match_id):
    sc = Scorecard.query.filter_by(match_id=match_id).first()
    if sc and sc.data:
        # stored as JSON string
        return app.response_class(sc.data, mimetype='application/json')
    # fallback sample
    sample = {
        "teamA": {"name": "Blue Warriors", "runs": 128, "wickets": 5, "overs": "18.4"},
        "teamB": {"name": "Red Strikers", "runs": 120, "wickets": 7, "overs": "20.0"},
        "recent_overs": ["6","1","W","0","4","2"],
        "status": "Live"
    }
    return jsonify(sample)


def build_scorecard(match_id):
    # Build a simple aggregated JSON from Ball rows
    balls = Ball.query.filter_by(match_id=match_id).order_by(Ball.created_at).all()
    if not balls:
        return None
    innings_map = {}
    for b in balls:
        key = b.innings
        if key not in innings_map:
            innings_map[key] = {"runs":0, "wickets":0, "balls":0}
        innings_map[key]['runs'] += b.runs
        innings_map[key]['wickets'] += 1 if b.is_wicket else 0
        innings_map[key]['balls'] += 1

    # pick first innings as teamA, second as teamB if present
    teamA = {"name": Match.query.get(match_id).team_a_id if Match.query.get(match_id) else 'Team A'}
    teamB = {"name": Match.query.get(match_id).team_b_id if Match.query.get(match_id) else 'Team B'}
    def fmt(i):
        overs = f"{i['balls']//6}.{i['balls']%6}"
        return {"runs": i['runs'], "wickets": i['wickets'], "overs": overs}

    out = {
        "teamA": fmt(innings_map.get(1, {"runs":0,"wickets":0,"balls":0})),
        "teamB": fmt(innings_map.get(2, {"runs":0,"wickets":0,"balls":0})),
        "recent_overs": [],
        "status": "Live"
    }
    return out


def init_db():
    with app.app_context():
        db.create_all()
        # add a sample match if none
        if Match.query.count() == 0:
            t1 = Team(name='Blue Warriors')
            t2 = Team(name='Red Strikers')
            db.session.add_all([t1, t2])
            db.session.commit()
            m = Match(team_a_id=t1.id, team_b_id=t2.id, title='Sample Match')
            db.session.add(m)
            db.session.commit()
            # add a sample scorecard JSON for the match
            sample = {
                "teamA": {"name": t1.name, "runs": 128, "wickets": 5, "overs": "18.4"},
                "teamB": {"name": t2.name, "runs": 120, "wickets": 7, "overs": "20.0"},
                "recent_overs": ["6","1","W","0","4","2"],
                "status": "Live"
            }
            sc = Scorecard(match_id=m.id, data=json.dumps(sample))
            db.session.add(sc)
            db.session.commit()


@app.route('/admin/match/<int:match_id>')
def admin_match(match_id):
    match = Match.query.get(match_id)
    return render_template('admin_match.html', match=match)


@app.route('/admin/match/<int:match_id>/ball', methods=['POST'])
def admin_add_ball(match_id):
    data = request.get_json() or {}
    runs = int(data.get('runs', 0))
    is_wicket = bool(data.get('is_wicket', False))
    batsman = data.get('batsman')
    bowler = data.get('bowler')
    notes = data.get('notes')
    innings = int(data.get('innings', 1))
    # compute over & ball_in_over based on last ball
    last = Ball.query.filter_by(match_id=match_id, innings=innings).order_by(Ball.id.desc()).first()
    if last:
        over = last.over
        ball_in_over = last.ball_in_over + 1
        if ball_in_over > 6:
            over += 1
            ball_in_over = 1
    else:
        over = 0
        ball_in_over = 1

    b = Ball(match_id=match_id, innings=innings, over=over, ball_in_over=ball_in_over,
             runs=runs, is_wicket=is_wicket, batsman=batsman, bowler=bowler, notes=notes)
    db.session.add(b)
    db.session.commit()

    # rebuild score summary and update Scorecard.data
    summary = build_scorecard(match_id)
    if summary:
        sc = Scorecard.query.filter_by(match_id=match_id).first()
        if sc:
            sc.data = json.dumps(summary)
            db.session.commit()
        socketio.emit('score_update', summary)
    return jsonify({"ok": True})


if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    host = '0.0.0.0'
    socketio.run(app, host=host, port=port, debug=True)
