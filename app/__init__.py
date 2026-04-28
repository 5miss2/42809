from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from app.config import Config

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录以访问此页面。'
    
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
    return User.query.get(int(user_id))
