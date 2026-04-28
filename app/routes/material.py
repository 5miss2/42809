from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Material, MaterialUsage, User, Area, Task
from datetime import datetime
import random
import string

material_bp = Blueprint('material', __name__)

def generate_material_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f'MAT{timestamp}{random_str}'

def generate_usage_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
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
    
    name = request.form.get('name')
    category = request.form.get('category')
    specification = request.form.get('specification')
    unit = request.form.get('unit')
    unit_price = request.form.get('unit_price', 0)
    stock_quantity = request.form.get('stock_quantity', 0)
    min_stock = request.form.get('min_stock', 10)
    location = request.form.get('location')
    supplier = request.form.get('supplier')
    notes = request.form.get('notes')
    
    material = Material(
        material_no=generate_material_no(),
        name=name,
        category=category,
        specification=specification,
        unit=unit,
        unit_price=float(unit_price) if unit_price else 0,
        stock_quantity=int(stock_quantity) if stock_quantity else 0,
        min_stock=int(min_stock) if min_stock else 10,
        location=location,
        supplier=supplier,
        notes=notes
    )
    
    try:
        db.session.add(material)
        db.session.commit()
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
    
    material.name = request.form.get('name')
    material.category = request.form.get('category')
    material.specification = request.form.get('specification')
    material.unit = request.form.get('unit')
    material.unit_price = float(request.form.get('unit_price', 0))
    material.stock_quantity = int(request.form.get('stock_quantity', 0))
    material.min_stock = int(request.form.get('min_stock', 10))
    material.location = request.form.get('location')
    material.supplier = request.form.get('supplier')
    material.status = request.form.get('status', '正常')
    material.notes = request.form.get('notes')
    
    try:
        db.session.commit()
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
    
    try:
        db.session.delete(material)
        db.session.commit()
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
    quantity = request.form.get('quantity')
    usage_type = request.form.get('usage_type', '领用')
    purpose = request.form.get('purpose')
    area_id = request.form.get('area_id')
    task_id = request.form.get('task_id')
    
    material = Material.query.get_or_404(material_id)
    
    if usage_type == '领用' and int(quantity) > material.stock_quantity:
        flash(f'库存不足，当前库存为 {material.stock_quantity} {material.unit}', 'danger')
        return redirect(url_for('material.usage_list'))
    
    usage = MaterialUsage(
        usage_no=generate_usage_no(),
        material_id=material_id,
        user_id=current_user.id,
        quantity=int(quantity),
        usage_type=usage_type,
        purpose=purpose,
        area_id=area_id if area_id else None,
        task_id=task_id if task_id else None,
        status='待审批' if current_user.is_manager() else '待审批'
    )
    
    if current_user.is_manager():
        usage.status = '已批准'
        usage.approver_id = current_user.id
        usage.approve_time = datetime.utcnow()
        
        if usage_type == '领用':
            material.stock_quantity -= int(quantity)
        elif usage_type == '归还':
            material.stock_quantity += int(quantity)
    
    try:
        db.session.add(usage)
        db.session.commit()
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
    
    material = usage.material
    
    if usage.usage_type == '领用' and usage.quantity > material.stock_quantity:
        flash(f'库存不足，当前库存为 {material.stock_quantity} {material.unit}', 'danger')
        return redirect(url_for('material.usage_list'))
    
    usage.status = '已批准'
    usage.approver_id = current_user.id
    usage.approve_time = datetime.utcnow()
    
    if usage.usage_type == '领用':
        material.stock_quantity -= usage.quantity
    elif usage.usage_type == '归还':
        material.stock_quantity += usage.quantity
    
    try:
        db.session.commit()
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
    usage.approve_notes = request.form.get('notes', '')
    
    try:
        db.session.commit()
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
    
    try:
        db.session.delete(usage)
        db.session.commit()
        flash('领用记录删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('material.usage_list'))
