from datetime import datetime
from app import db

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    username = db.Column(db.String(80))
    action = db.Column(db.String(100), nullable=False)
    module = db.Column(db.String(50))
    target_type = db.Column(db.String(50))
    target_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f'<AuditLog {self.id} - {self.action}>'
    
    @staticmethod
    def log(action, module=None, target_type=None, target_id=None, details=None):
        from flask_login import current_user
        from flask import request
        
        log = AuditLog(
            action=action,
            module=module,
            target_type=target_type,
            target_id=target_id,
            details=details
        )
        
        if current_user and current_user.is_authenticated:
            log.user_id = current_user.id
            log.username = current_user.username
        
        if request:
            log.ip_address = request.remote_addr
            log.user_agent = request.user_agent.string[:255] if request.user_agent else None
        
        db.session.add(log)
        try:
            db.session.commit()
        except:
            db.session.rollback()
        
        return log
