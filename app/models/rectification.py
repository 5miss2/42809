from datetime import datetime
from app import db

class Rectification(db.Model):
    __tablename__ = 'rectifications'
    
    id = db.Column(db.Integer, primary_key=True)
    rectification_no = db.Column(db.String(50), unique=True)
    inspection_id = db.Column(db.Integer, db.ForeignKey('inspections.id'))
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id'))
    handler_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    title = db.Column(db.String(200), nullable=False)
    problem_description = db.Column(db.Text, nullable=False)
    problem_photos = db.Column(db.Text)  # JSON格式存储多张图片路径
    priority = db.Column(db.String(20), default='普通')  # 低、普通、高、紧急
    require_deadline = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='待整改')  # 待整改、整改中、待验收、已完成、已驳回
    rectification_notes = db.Column(db.Text)
    rectification_photos = db.Column(db.Text)  # JSON格式存储整改后图片路径
    rectification_time = db.Column(db.DateTime)
    verify_notes = db.Column(db.Text)
    verify_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Rectification {self.id} - {self.title}>'
