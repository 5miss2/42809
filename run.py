from app import create_app, db
from app.models import User, Role, Area, Schedule, Task, CheckIn, Inspection, Rectification, Material, Assessment
from werkzeug.security import generate_password_hash
import os

app = create_app()

def init_database():
    """Initialize the database with default data."""
    with app.app_context():
        db.create_all()
        
        admin_role = Role.query.filter_by(name='管理员').first()
        if not admin_role:
            admin_role = Role(name='管理员', description='系统管理员，拥有所有权限')
            db.session.add(admin_role)
            print('创建角色: 管理员')
        
        manager_role = Role.query.filter_by(name='经理').first()
        if not manager_role:
            manager_role = Role(name='经理', description='区域经理，管理所辖区域')
            db.session.add(manager_role)
            print('创建角色: 经理')
        
        staff_role = Role.query.filter_by(name='员工').first()
        if not staff_role:
            staff_role = Role(name='员工', description='保洁/绿化员工，执行任务')
            db.session.add(staff_role)
            print('创建角色: 员工')
        
        db.session.commit()
        
        admin_role = Role.query.filter_by(name='管理员').first()
        admin = User.query.filter_by(username='admin').first()
        if not admin and admin_role:
            admin = User(
                username='admin',
                password_hash=generate_password_hash('admin123'),
                name='系统管理员',
                phone='13800138000',
                email='admin@example.com',
                role_id=admin_role.id
            )
            db.session.add(admin)
            print('创建默认管理员: admin / admin123')
            db.session.commit()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Role': Role,
        'Area': Area,
        'Schedule': Schedule,
        'Task': Task,
        'CheckIn': CheckIn,
        'Inspection': Inspection,
        'Rectification': Rectification,
        'Material': Material,
        'Assessment': Assessment
    }

@app.cli.command()
def initdb():
    """Initialize the database."""
    init_database()
    print('数据库初始化完成！')
    print('默认管理员账号: admin / admin123')

if __name__ == '__main__':
    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(basedir, 'cleaning_management.db')
    if not os.path.exists(db_path):
        print('数据库不存在，正在初始化...')
        init_database()
    else:
        with app.app_context():
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            if not inspector.has_table('roles'):
                print('数据库表不存在，正在初始化...')
                init_database()
    
    print('='*60)
    print('  保洁绿化管理系统')
    print('  Cleaning & Greening Management System')
    print('='*60)
    print('  默认管理员账号: admin / admin123')
    print('  访问地址: http://localhost:5000')
    print('='*60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
