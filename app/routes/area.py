from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Area, User, Task, Inspection, AuditLog
from app.utils.security import sanitize_input, validate_positive_float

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
    
    name = sanitize_input(request.form.get('name', ''))
    code = sanitize_input(request.form.get('code', ''))
    description = sanitize_input(request.form.get('description', ''))
    area_type = sanitize_input(request.form.get('type', ''))
    location = sanitize_input(request.form.get('location', ''))
    area_size_str = request.form.get('area_size', '0')
    manager_id = request.form.get('manager_id')
    
    if not name:
        flash('区域名称不能为空', 'danger')
        return redirect(url_for('area.list'))
    
    if code and Area.query.filter_by(code=code).first():
        flash('区域编码已存在', 'danger')
        return redirect(url_for('area.list'))
    
    is_valid, area_size = validate_positive_float(area_size_str, '区域面积')
    if not is_valid:
        flash(area_size, 'danger')
        return redirect(url_for('area.list'))
    
    area = Area(
        name=name,
        code=code if code else None,
        description=description,
        type=area_type,
        location=location,
        area_size=float(area_size),
        manager_id=int(manager_id) if manager_id and manager_id.isdigit() else None
    )
    
    try:
        db.session.add(area)
        db.session.commit()
        
        AuditLog.log(
            action='创建区域',
            module='区域分配',
            target_type='Area',
            target_id=area.id,
            details=f'区域名称: {name}'
        )
        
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
    
    original_name = area.name
    
    name = sanitize_input(request.form.get('name', ''))
    code = sanitize_input(request.form.get('code', ''))
    description = sanitize_input(request.form.get('description', ''))
    area_type = sanitize_input(request.form.get('type', ''))
    location = sanitize_input(request.form.get('location', ''))
    area_size_str = request.form.get('area_size')
    manager_id = request.form.get('manager_id')
    status = request.form.get('status', '1')
    
    if not name:
        flash('区域名称不能为空', 'danger')
        return redirect(url_for('area.list'))
    
    if code:
        existing = Area.query.filter_by(code=code).first()
        if existing and existing.id != area_id:
            flash('区域编码已存在', 'danger')
            return redirect(url_for('area.list'))
    
    area.name = name
    area.code = code if code else None
    area.description = description
    area.type = area_type
    area.location = location
    area.manager_id = int(manager_id) if manager_id and manager_id.isdigit() else None
    area.status = int(status)
    
    if area_size_str:
        is_valid, area_size = validate_positive_float(area_size_str, '区域面积')
        if is_valid:
            area.area_size = float(area_size)
    
    try:
        db.session.commit()
        
        if original_name != name:
            AuditLog.log(
                action='修改区域',
                module='区域分配',
                target_type='Area',
                target_id=area.id,
                details=f'区域名称: {original_name} -> {name}'
            )
        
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
    
    area_name = area.name
    
    try:
        db.session.delete(area)
        db.session.commit()
        
        AuditLog.log(
            action='删除区域',
            module='区域分配',
            target_type='Area',
            target_id=area_id,
            details=f'区域名称: {area_name}'
        )
        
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
