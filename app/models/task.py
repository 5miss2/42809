from datetime import datetime
from app import db

class Task(db.Model):
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    task_type = db.Column(db.String(50))  # 日常保洁、绿化维护、专项任务等
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id'))
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedules.id'))
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    priority = db.Column(db.String(20), default='普通')  # 低、普通、高、紧急
    status = db.Column(db.String(20), default='待分配')  # 待分配、待执行、进行中、待验收、已完成、已取消
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    due_time = db.Column(db.DateTime)
    actual_start_time = db.Column(db.DateTime)
    actual_end_time = db.Column(db.DateTime)
    completed_notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    checkins = db.relationship('CheckIn', backref='task', lazy='dynamic')
    
    def __repr__(self):
        return f'<Task {self.id} - {self.title}>'
