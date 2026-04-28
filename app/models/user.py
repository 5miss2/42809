from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db

class Role(db.Model):
    __tablename__ = 'roles'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    users = db.relationship('User', backref='role', lazy='dynamic')
    
    def __repr__(self):
        return f'<Role {self.name}>'

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    avatar = db.Column(db.String(200))
    status = db.Column(db.Integer, default=1)  # 1: 在职, 0: 离职
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    schedules = db.relationship('Schedule', backref='user', lazy='dynamic')
    tasks = db.relationship('Task', backref='assignee', lazy='dynamic')
    checkins = db.relationship('CheckIn', backref='user', lazy='dynamic')
    inspections = db.relationship('Inspection', backref='inspector', lazy='dynamic')
    rectifications = db.relationship('Rectification', backref='handler', lazy='dynamic')
    material_usages = db.relationship('MaterialUsage', foreign_keys='MaterialUsage.user_id', backref='user', lazy='dynamic')
    approved_usages = db.relationship('MaterialUsage', foreign_keys='MaterialUsage.approver_id', backref='approver', lazy='dynamic')
    assessments = db.relationship('Assessment', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role and self.role.name == '管理员'
    
    def is_manager(self):
        return self.role and (self.role.name == '管理员' or self.role.name == '经理')
    
    def __repr__(self):
        return f'<User {self.username}>'
