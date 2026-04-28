from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Area, User

area_bp = Blueprint('area', __name__)

@area_bp.route('/')
@login_required
def list():
    areas = Area.query.order_by(Area.created_at.desc()).all()
    managers = User.query.filter(User.role_id != None).all()
    return render_template('area/list.html', areas=areas, managers=managers)

@area_bp.route('/add', methods=['POST'])
@login_required
def add():
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    name = request.form.get('name')
    code = request.form.get('code')
    description = request.form.get('description')
    area_type = request.form.get('type')
    location = request.form.get('location')
    area_size = request.form.get('area_size', 0)
    manager_id = request.form.get('manager_id')
    
    if code and Area.query.filter_by(code=code).first():
        flash('区域编码已存在', 'danger')
        return redirect(url_for('area.list'))
    
    area = Area(
        name=name,
        code=code if code else None,
        description=description,
        type=area_type,
        location=location,
        area_size=float(area_size) if area_size else 0,
        manager_id=manager_id if manager_id else None
    )
    
    try:
        db.session.add(area)
        db.session.commit()
        flash('区域添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('area.list'))

@area_bp.route('/edit/<int:area_id>', methods=['POST'])
@login_required
def edit(area_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    area = Area.query.get_or_404(area_id)
    
    area.name = request.form.get('name')
    area.code = request.form.get('code')
    area.description = request.form.get('description')
    area.type = request.form.get('type')
    area.location = request.form.get('location')
    area_size = request.form.get('area_size')
    area.area_size = float(area_size) if area_size else 0
    manager_id = request.form.get('manager_id')
    area.manager_id = manager_id if manager_id else None
    area.status = int(request.form.get('status', 1))
    
    try:
        db.session.commit()
        flash('区域信息更新成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('area.list'))

@area_bp.route('/delete/<int:area_id>')
@login_required
def delete(area_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    area = Area.query.get_or_404(area_id)
    
    if area.users.count() > 0:
        flash('该区域有关联的员工，无法删除', 'danger')
        return redirect(url_for('area.list'))
    
    try:
        db.session.delete(area)
        db.session.commit()
        flash('区域删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('area.list'))

@area_bp.route('/detail/<int:area_id>')
@login_required
def detail(area_id):
    area = Area.query.get_or_404(area_id)
    users = area.users.all()
    tasks = area.tasks.order_by(Task.created_at.desc()).limit(20).all()
    inspections = area.inspections.order_by(Inspection.created_at.desc()).limit(10).all()
    
    return render_template('area/detail.html', 
                          area=area, 
                          users=users, 
                          tasks=tasks, 
                          inspections=inspections)

from app.models import Task, Inspection
