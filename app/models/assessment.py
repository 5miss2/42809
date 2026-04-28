from datetime import datetime
from app import db

class Assessment(db.Model):
    __tablename__ = 'assessments'
    
    id = db.Column(db.Integer, primary_key=True)
    assessment_no = db.Column(db.String(50), unique=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assessor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    assessment_type = db.Column(db.String(50))  # 月度考核、季度考核、年度考核、专项考核
    assessment_period = db.Column(db.String(50))  # 考核周期，如：2024年1月
    assessment_date = db.Column(db.Date)
    total_score = db.Column(db.Float, default=100.0)
    final_score = db.Column(db.Float, default=0.0)
    grade = db.Column(db.String(20))  # 优秀、良好、合格、不合格
    status = db.Column(db.String(20), default='待考核')  # 待考核、考核中、已完成
    comments = db.Column(db.Text)
    improvement_suggestions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    items = db.relationship('AssessmentItem', backref='assessment', lazy='dynamic')
    
    def __repr__(self):
        return f'<Assessment {self.id} - {self.assessment_period}>'

class AssessmentItem(db.Model):
    __tablename__ = 'assessment_items'
    
    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    item_category = db.Column(db.String(50))  # 工作态度、工作质量、工作效率、纪律性等
    weight = db.Column(db.Float, default=1.0)  # 权重
    max_score = db.Column(db.Float, default=10.0)  # 满分
    score = db.Column(db.Float, default=0.0)  # 得分
    notes = db.Column(db.Text)  # 评分说明
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<AssessmentItem {self.id} - {self.item_name}>'
