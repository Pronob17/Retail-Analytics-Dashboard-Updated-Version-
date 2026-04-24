from datetime import datetime, timezone

# here the 'db' SQLAlchemy() object that we have created is imported and used to create the User, Post, Calculation etc.
# child class
from .extensions import db


class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    # Links user to their posts
    posts = db.relationship('Post', backref='author', lazy=True)
    calculations = db.relationship('Calculation', backref='author', lazy=True)


class Post(db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)


class Calculation(db.Model):
    __tablename__ = 'calc'
    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    # the calculated objects

