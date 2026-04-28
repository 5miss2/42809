from datetime import datetime
from app import db

class CheckIn(db.Model):
    __tablename__ = 'checkins'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedules.id'))
    checkin_type = db.Column(db.String(20), nullable=False)  # 上班打卡、下班打卡、任务打卡
    checkin_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    location = db.Column(db.String(200))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    photo = db.Column(db.String(200))
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default='正常')  # 正常、迟到、早退、异常
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<CheckIn {self.id} - {self.checkin_time}>'
