from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from app.config import Config

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    config_class.init_app(app)
    
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录以访问此页面。'
    login_manager.session_protection = 'strong'
    
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(500)
    def internal_server_error(e):
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    @app.teardown_request
    def shutdown_session(exception=None):
        if exception:
            db.session.rollback()
        db.session.remove()
    
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.area import area_bp
    from app.routes.schedule import schedule_bp
    from app.routes.task import task_bp
    from app.routes.checkin import checkin_bp
    from app.routes.inspection import inspection_bp
    from app.routes.rectification import rectification_bp
    from app.routes.material import material_bp
    from app.routes.assessment import assessment_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(area_bp, url_prefix='/area')
    app.register_blueprint(schedule_bp, url_prefix='/schedule')
    app.register_blueprint(task_bp, url_prefix='/task')
    app.register_blueprint(checkin_bp, url_prefix='/checkin')
    app.register_blueprint(inspection_bp, url_prefix='/inspection')
    app.register_blueprint(rectification_bp, url_prefix='/rectification')
    app.register_blueprint(material_bp, url_prefix='/material')
    app.register_blueprint(assessment_bp, url_prefix='/assessment')
    
    return app

from app.models import User

@login_manager.user_loader
def load_user(user_id):
    user = User.query.get(int(user_id))
    return user
