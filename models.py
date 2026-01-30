from flask_sqlalchemy import SQLAlchemy
from datetime import date

db = SQLAlchemy()

class SDM(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    cmos = db.relationship('CMO', backref='sdm', lazy=True)

class CMO(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sheet_link = db.Column(db.String(255), nullable=True)
    sdm_id = db.Column(db.Integer, db.ForeignKey('sdm.id'), nullable=False)
    vles = db.relationship('VLE', backref='cmo', lazy=True)

class VLE(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vle_number = db.Column(db.String(50), nullable=False, unique=True)
    mobile_number = db.Column(db.String(20), nullable=True)
    cmo_id = db.Column(db.Integer, db.ForeignKey('cmo.id'), nullable=False)
    records = db.relationship('DailyRecord', backref='vle', lazy=True)

class DailyRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vle_id = db.Column(db.Integer, db.ForeignKey('vle.id'), nullable=False)
    cards_issued = db.Column(db.Integer, nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
