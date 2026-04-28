from datetime import datetime
from app import db

class Material(db.Model):
    __tablename__ = 'materials'
    
    id = db.Column(db.Integer, primary_key=True)
    material_no = db.Column(db.String(50), unique=True)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50))  # 清洁用品、工具设备、绿化物料等
    specification = db.Column(db.String(100))  # 规格型号
    unit = db.Column(db.String(20))  # 单位：个、件、箱、套等
    unit_price = db.Column(db.Float, default=0.0)
    stock_quantity = db.Column(db.Integer, default=0)
    min_stock = db.Column(db.Integer, default=10)  # 最低库存预警
    location = db.Column(db.String(100))  # 存放位置
    supplier = db.Column(db.String(200))  # 供应商
    status = db.Column(db.String(20), default='正常')  # 正常、停用、报废
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    usages = db.relationship('MaterialUsage', backref='material', lazy='dynamic')
    
    def __repr__(self):
        return f'<Material {self.id} - {self.name}>'

class MaterialUsage(db.Model):
    __tablename__ = 'material_usages'
    
    id = db.Column(db.Integer, primary_key=True)
    usage_no = db.Column(db.String(50), unique=True)
    material_id = db.Column(db.Integer, db.ForeignKey('materials.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    usage_type = db.Column(db.String(20))  # 领用、归还、报损等
    purpose = db.Column(db.String(500))  # 用途说明
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id'))
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    status = db.Column(db.String(20), default='待审批')  # 待审批、已批准、已拒绝、已完成
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    approve_notes = db.Column(db.Text)
    approve_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<MaterialUsage {self.id}>'
