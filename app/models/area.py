from datetime import datetime
from app import db

class Area(db.Model):
    __tablename__ = 'areas'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(50), unique=True)
    description = db.Column(db.Text)
    type = db.Column(db.String(50))  # 保洁区域、绿化区域等
    location = db.Column(db.String(200))
    area_size = db.Column(db.Float)  # 面积（平方米）
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.Integer, default=1)  # 1: 启用, 0: 禁用
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    users = db.relationship('User', backref='area', lazy='dynamic', foreign_keys='User.area_id')
    schedules = db.relationship('Schedule', backref='area', lazy='dynamic')
    tasks = db.relationship('Task', backref='area', lazy='dynamic')
    inspections = db.relationship('Inspection', backref='area', lazy='dynamic')
    
    def __repr__(self):
        return f'<Area {self.name}>'
