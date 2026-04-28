from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Material, MaterialUsage, User, Area, Task, AuditLog
from datetime import datetime
from app.utils.security import (
    generate_secure_token, 
    sanitize_input, 
    validate_positive_integer
)
from sqlalchemy import text

material_bp = Blueprint('material', __name__)

def generate_material_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = generate_secure_token(4)
    return f'MAT{timestamp}{random_str}'

def generate_usage_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = generate_secure_token(4)
    return f'USA{timestamp}{random_str}'

@material_bp.route('/')
@login_required
def list():
    category = request.args.get('category', 'all')
    status = request.args.get('status', 'all')
    
    query = Material.query
    
    if category != 'all':
        query = query.filter_by(category=category)
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    materials = query.order_by(Material.created_at.desc()).all()
    
    categories = db.session.query(Material.category).distinct().all()
    categories = [c[0] for c in categories if c[0]]
    
    return render_template('material/list.html',
                          materials=materials,
                          categories=categories,
                          current_category=category,
                          current_status=status)

@material_bp.route('/add', methods=['POST'])
@login_required
def add():
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    name = sanitize_input(request.form.get('name', ''))
    category = sanitize_input(request.form.get('category', ''))
    specification = sanitize_input(request.form.get('specification', ''))
    unit = sanitize_input(request.form.get('unit', ''))
    unit_price_str = request.form.get('unit_price', '0')
    stock_quantity_str = request.form.get('stock_quantity', '0')
    min_stock_str = request.form.get('min_stock', '10')
    location = sanitize_input(request.form.get('location', ''))
    supplier = sanitize_input(request.form.get('supplier', ''))
    notes = sanitize_input(request.form.get('notes', ''))
    
    if not name:
        flash('物料名称不能为空', 'danger')
        return redirect(url_for('material.list'))
    
    is_valid, unit_price = validate_positive_integer(unit_price_str, '单价')
    if not is_valid:
        flash(unit_price, 'danger')
        return redirect(url_for('material.list'))
    
    is_valid, stock_quantity = validate_positive_integer(stock_quantity_str, '库存数量')
    if not is_valid:
        flash(stock_quantity, 'danger')
        return redirect(url_for('material.list'))
    
    is_valid, min_stock = validate_positive_integer(min_stock_str, '最低库存')
    if not is_valid:
        flash(min_stock, 'danger')
        return redirect(url_for('material.list'))
    
    material = Material(
        material_no=generate_material_no(),
        name=name,
        category=category,
        specification=specification,
        unit=unit,
        unit_price=float(unit_price),
        stock_quantity=stock_quantity,
        min_stock=min_stock,
        location=location,
        supplier=supplier,
        notes=notes
    )
    
    try:
        db.session.add(material)
        db.session.commit()
        
        AuditLog.log(
            action='创建物料',
            module='物料管理',
            target_type='Material',
            target_id=material.id,
            details=f'物料名称: {name}, 初始库存: {stock_quantity}'
        )
        
        flash('物料添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('material.list'))

@material_bp.route('/edit/<int:material_id>', methods=['POST'])
@login_required
def edit(material_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    material = Material.query.get_or_404(material_id)
    
    original_name = material.name
    original_stock = material.stock_quantity
    
    name = sanitize_input(request.form.get('name', ''))
    category = sanitize_input(request.form.get('category', ''))
    specification = sanitize_input(request.form.get('specification', ''))
    unit = sanitize_input(request.form.get('unit', ''))
    status = sanitize_input(request.form.get('status', '正常'))
    location = sanitize_input(request.form.get('location', ''))
    supplier = sanitize_input(request.form.get('supplier', ''))
    notes = sanitize_input(request.form.get('notes', ''))
    
    if not name:
        flash('物料名称不能为空', 'danger')
        return redirect(url_for('material.list'))
    
    unit_price_str = request.form.get('unit_price', '0')
    stock_quantity_str = request.form.get('stock_quantity', '0')
    min_stock_str = request.form.get('min_stock', '10')
    
    is_valid, unit_price = validate_positive_integer(unit_price_str, '单价')
    if not is_valid:
        flash(unit_price, 'danger')
        return redirect(url_for('material.list'))
    
    is_valid, stock_quantity = validate_positive_integer(stock_quantity_str, '库存数量')
    if not is_valid:
        flash(stock_quantity, 'danger')
        return redirect(url_for('material.list'))
    
    is_valid, min_stock = validate_positive_integer(min_stock_str, '最低库存')
    if not is_valid:
        flash(min_stock, 'danger')
        return redirect(url_for('material.list'))
    
    material.name = name
    material.category = category
    material.specification = specification
    material.unit = unit
    material.unit_price = float(unit_price)
    material.stock_quantity = stock_quantity
    material.min_stock = min_stock
    material.location = location
    material.supplier = supplier
    material.status = status
    material.notes = notes
    
    try:
        db.session.commit()
        
        details = []
        if original_name != name:
            details.append(f'名称: {original_name} -> {name}')
        if original_stock != stock_quantity:
            details.append(f'库存: {original_stock} -> {stock_quantity}')
        
        if details:
            AuditLog.log(
                action='修改物料',
                module='物料管理',
                target_type='Material',
                target_id=material.id,
                details='; '.join(details)
            )
        
        flash('物料信息更新成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('material.list'))

@material_bp.route('/delete/<int:material_id>')
@login_required
def delete(material_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    material = Material.query.get_or_404(material_id)
    
    if material.usages.count() > 0:
        flash('该物料有关联的领用记录，无法删除', 'danger')
        return redirect(url_for('material.list'))
    
    material_name = material.name
    material_no = material.material_no
    
    try:
        db.session.delete(material)
        db.session.commit()
        
        AuditLog.log(
            action='删除物料',
            module='物料管理',
            target_type='Material',
            target_id=material_id,
            details=f'物料编号: {material_no}, 名称: {material_name}'
        )
        
        flash('物料删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('material.list'))

@material_bp.route('/usage')
@login_required
def usage_list():
    status = request.args.get('status', 'all')
    usage_type = request.args.get('type', 'all')
    
    query = MaterialUsage.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    if usage_type != 'all':
        query = query.filter_by(usage_type=usage_type)
    
    if not current_user.is_manager():
        query = query.filter_by(user_id=current_user.id)
    
    usages = query.order_by(MaterialUsage.created_at.desc()).all()
    
    materials = Material.query.filter_by(status='正常').all()
    users = User.query.filter_by(status=1).all()
    
    return render_template('material/usage_list.html',
                          usages=usages,
                          materials=materials,
                          users=users,
                          current_status=status,
                          current_type=usage_type)

@material_bp.route('/usage/add', methods=['POST'])
@login_required
def usage_add():
    material_id = request.form.get('material_id')
    quantity_str = request.form.get('quantity', '1')
    usage_type = sanitize_input(request.form.get('usage_type', '领用'))
    purpose = sanitize_input(request.form.get('purpose', ''))
    area_id = request.form.get('area_id')
    task_id = request.form.get('task_id')
    
    if not material_id:
        flash('请选择物料', 'danger')
        return redirect(url_for('material.usage_list'))
    
    is_valid, quantity = validate_positive_integer(quantity_str, '领用数量')
    if not is_valid:
        flash(quantity, 'danger')
        return redirect(url_for('material.usage_list'))
    
    if quantity <= 0:
        flash('领用数量必须大于0', 'danger')
        return redirect(url_for('material.usage_list'))
    
    material = Material.query.get_or_404(material_id)
    
    if material.status != '正常':
        flash('该物料当前不可用', 'danger')
        return redirect(url_for('material.usage_list'))
    
    if usage_type == '领用' and quantity > material.stock_quantity:
        flash(f'库存不足，当前库存为 {material.stock_quantity} {material.unit}', 'danger')
        return redirect(url_for('material.usage_list'))
    
    usage = MaterialUsage(
        usage_no=generate_usage_no(),
        material_id=material_id,
        user_id=current_user.id,
        quantity=quantity,
        usage_type=usage_type,
        purpose=purpose,
        area_id=int(area_id) if area_id and area_id.isdigit() else None,
        task_id=int(task_id) if task_id and task_id.isdigit() else None,
        status='待审批'
    )
    
    if current_user.is_manager():
        usage.status = '已批准'
        usage.approver_id = current_user.id
        usage.approve_time = datetime.utcnow()
        
        if usage_type == '领用':
            Material.query.filter_by(id=material_id).update(
                {'stock_quantity': Material.stock_quantity - quantity}
            )
        elif usage_type == '归还':
            Material.query.filter_by(id=material_id).update(
                {'stock_quantity': Material.stock_quantity + quantity}
            )
    
    try:
        db.session.add(usage)
        db.session.commit()
        
        AuditLog.log(
            action='创建领用申请',
            module='物料管理',
            target_type='MaterialUsage',
            target_id=usage.id,
            details=f'物料: {material.name}, 数量: {quantity}, 类型: {usage_type}'
        )
        
        if current_user.is_manager():
            flash('领用申请已创建并自动批准', 'success')
        else:
            flash('领用申请已提交，等待审批', 'success')
    except Exception as e:
        db.session.rollback()
        flash('创建失败，请重试', 'danger')
    
    return redirect(url_for('material.usage_list'))

@material_bp.route('/usage/approve/<int:usage_id>')
@login_required
def usage_approve(usage_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    usage = MaterialUsage.query.get_or_404(usage_id)
    
    if usage.status != '待审批':
        flash('只有待审批的领用申请才能批准', 'danger')
        return redirect(url_for('material.usage_list'))
    
    material = Material.query.get(usage.material_id)
    if not material:
        flash('物料不存在', 'danger')
        return redirect(url_for('material.usage_list'))
    
    if material.status != '正常':
        flash('该物料当前不可用', 'danger')
        return redirect(url_for('material.usage_list'))
    
    if usage.usage_type == '领用' and usage.quantity > material.stock_quantity:
        flash(f'库存不足，当前库存为 {material.stock_quantity} {material.unit}', 'danger')
        return redirect(url_for('material.usage_list'))
    
    usage.status = '已批准'
    usage.approver_id = current_user.id
    usage.approve_time = datetime.utcnow()
    
    if usage.usage_type == '领用':
        Material.query.filter_by(id=usage.material_id).update(
            {'stock_quantity': Material.stock_quantity - usage.quantity}
        )
    elif usage.usage_type == '归还':
        Material.query.filter_by(id=usage.material_id).update(
            {'stock_quantity': Material.stock_quantity + usage.quantity}
        )
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='批准领用申请',
            module='物料管理',
            target_type='MaterialUsage',
            target_id=usage_id,
            details=f'物料: {material.name}, 数量: {usage.quantity}'
        )
        
        flash('领用申请已批准', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('material.usage_list'))

@material_bp.route('/usage/reject/<int:usage_id>', methods=['POST'])
@login_required
def usage_reject(usage_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    usage = MaterialUsage.query.get_or_404(usage_id)
    
    if usage.status != '待审批':
        flash('只有待审批的领用申请才能拒绝', 'danger')
        return redirect(url_for('material.usage_list'))
    
    usage.status = '已拒绝'
    usage.approver_id = current_user.id
    usage.approve_time = datetime.utcnow()
    usage.approve_notes = sanitize_input(request.form.get('notes', ''))
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='拒绝领用申请',
            module='物料管理',
            target_type='MaterialUsage',
            target_id=usage_id,
            details=f'拒绝原因: {usage.approve_notes}'
        )
        
        flash('领用申请已拒绝', 'warning')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('material.usage_list'))

@material_bp.route('/usage/delete/<int:usage_id>')
@login_required
def usage_delete(usage_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    usage = MaterialUsage.query.get_or_404(usage_id)
    usage_no = usage.usage_no
    
    try:
        db.session.delete(usage)
        db.session.commit()
        
        AuditLog.log(
            action='删除领用记录',
            module='物料管理',
            target_type='MaterialUsage',
            target_id=usage_id,
            details=f'领用编号: {usage_no}'
        )
        
        flash('领用记录删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('material.usage_list'))
