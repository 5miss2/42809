from datetime import datetime
from app import db

class Inspection(db.Model):
    __tablename__ = 'inspections'
    
    id = db.Column(db.Integer, primary_key=True)
    inspection_no = db.Column(db.String(50), unique=True)
    title = db.Column(db.String(200), nullable=False)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id'))
    inspector_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    inspection_type = db.Column(db.String(50))  # 日常巡查、专项检查、抽查等
    inspection_time = db.Column(db.DateTime, default=datetime.utcnow)
    overall_score = db.Column(db.Float, default=100.0)
    status = db.Column(db.String(20), default='进行中')  # 进行中、已完成、有问题待整改
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    items = db.relationship('InspectionItem', backref='inspection', lazy='dynamic')
    rectifications = db.relationship('Rectification', backref='inspection', lazy='dynamic')
    
    def __repr__(self):
        return f'<Inspection {self.id} - {self.title}>'

class InspectionItem(db.Model):
    __tablename__ = 'inspection_items'
    
    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(db.Integer, db.ForeignKey('inspections.id'), nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    item_category = db.Column(db.String(50))  # 保洁质量、绿化养护、设施设备等
    standard = db.Column(db.String(500))  # 检查标准
    score = db.Column(db.Float, default=10.0)  # 该项得分
    max_score = db.Column(db.Float, default=10.0)  # 该项满分
    result = db.Column(db.String(20), default='合格')  # 合格、不合格、需改进
    photo = db.Column(db.String(200))
    notes = db.Column(db.Text)
    has_problem = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<InspectionItem {self.id} - {self.item_name}>'
