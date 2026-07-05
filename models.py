from app import db


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    email = db.Column(db.String(120), unique=True, index=True)
    password_hash = db.Column(db.String(256))


class Team(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))


class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'))


class Match(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    team_a_id = db.Column(db.Integer, db.ForeignKey('team.id'))
    team_b_id = db.Column(db.Integer, db.ForeignKey('team.id'))


class Scorecard(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('match.id'))
    data = db.Column(db.Text)


class Innings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('match.id'))
    number = db.Column(db.Integer, default=1)
    runs = db.Column(db.Integer, default=0)
    wickets = db.Column(db.Integer, default=0)
    overs = db.Column(db.String(32), default='0.0')


class Ball(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('match.id'))
    innings = db.Column(db.Integer, default=1)
    over = db.Column(db.Integer, default=0)
    ball_in_over = db.Column(db.Integer, default=0)
    runs = db.Column(db.Integer, default=0)
    is_wicket = db.Column(db.Boolean, default=False)
    batsman = db.Column(db.String(120))
    bowler = db.Column(db.String(120))
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, server_default=db.func.now())
