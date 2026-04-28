from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Inspection, InspectionItem, User, Area, Rectification, AuditLog
from datetime import datetime
from app.utils.security import generate_secure_token, sanitize_input, validate_positive_float

inspection_bp = Blueprint('inspection', __name__)

def generate_inspection_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = generate_secure_token(4)
    return f'INSP{timestamp}{random_str}'

def can_access_inspection(inspection):
    if current_user.is_manager():
        return True
    return inspection.inspector_id == current_user.id

@inspection_bp.route('/')
@login_required
def list():
    status = request.args.get('status', 'all')
    
    query = Inspection.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    if not current_user.is_manager():
        query = query.filter_by(inspector_id=current_user.id)
    
    inspections = query.order_by(Inspection.created_at.desc()).all()
    
    users = User.query.filter_by(status=1).all()
    areas = Area.query.filter_by(status=1).all()
    
    return render_template('inspection/list.html',
                          inspections=inspections,
                          users=users,
                          areas=areas,
                          current_status=status)

@inspection_bp.route('/add', methods=['POST'])
@login_required
def add():
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    title = sanitize_input(request.form.get('title', ''))
    area_id = request.form.get('area_id')
    inspector_id = request.form.get('inspector_id')
    inspection_type = sanitize_input(request.form.get('inspection_type', ''))
    notes = sanitize_input(request.form.get('notes', ''))
    
    if not title:
        flash('巡查标题不能为空', 'danger')
        return redirect(url_for('inspection.list'))
    
    inspection = Inspection(
        inspection_no=generate_inspection_no(),
        title=title,
        area_id=int(area_id) if area_id and area_id.isdigit() else None,
        inspector_id=int(inspector_id) if inspector_id and inspector_id.isdigit() else current_user.id,
        inspection_type=inspection_type,
        notes=notes,
        status='进行中'
    )
    
    try:
        db.session.add(inspection)
        db.session.commit()
        
        AuditLog.log(
            action='创建巡查',
            module='质量巡查',
            target_type='Inspection',
            target_id=inspection.id,
            details=f'巡查标题: {title}'
        )
        
        flash('巡查创建成功', 'success')
        return redirect(url_for('inspection.detail', inspection_id=inspection.id))
    except Exception as e:
        db.session.rollback()
        flash('创建失败，请重试', 'danger')
        return redirect(url_for('inspection.list'))

@inspection_bp.route('/detail/<int:inspection_id>')
@login_required
def detail(inspection_id):
    inspection = Inspection.query.get_or_404(inspection_id)
    
    if not can_access_inspection(inspection):
        flash('您没有权限访问此巡查', 'danger')
        return redirect(url_for('inspection.list'))
    
    items = inspection.items.order_by(InspectionItem.id).all()
    rectifications = inspection.rectifications.all()
    
    return render_template('inspection/detail.html',
                          inspection=inspection,
                          items=items,
                          rectifications=rectifications)

@inspection_bp.route('/item/add/<int:inspection_id>', methods=['POST'])
@login_required
def add_item(inspection_id):
    inspection = Inspection.query.get_or_404(inspection_id)
    
    if not can_access_inspection(inspection):
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('inspection.list'))
    
    if inspection.status != '进行中':
        flash('只有进行中的巡查才能添加检查项', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection_id))
    
    item_name = sanitize_input(request.form.get('item_name', ''))
    item_category = sanitize_input(request.form.get('item_category', ''))
    standard = sanitize_input(request.form.get('standard', ''))
    max_score_str = request.form.get('max_score', '10')
    score_str = request.form.get('score', '10')
    result = sanitize_input(request.form.get('result', '合格'))
    photo = request.form.get('photo')
    notes = sanitize_input(request.form.get('notes', ''))
    has_problem = request.form.get('has_problem') == 'on'
    
    if not item_name:
        flash('检查项名称不能为空', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection_id))
    
    is_valid, max_score = validate_positive_float(max_score_str, '满分')
    if not is_valid:
        flash(max_score, 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection_id))
    
    is_valid, score = validate_positive_float(score_str, '得分')
    if not is_valid:
        flash(score, 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection_id))
    
    if score > max_score:
        flash('得分不能超过满分', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection_id))
    
    item = InspectionItem(
        inspection_id=inspection_id,
        item_name=item_name,
        item_category=item_category,
        standard=standard,
        max_score=float(max_score),
        score=float(score),
        result=result,
        photo=photo,
        notes=notes,
        has_problem=has_problem
    )
    
    try:
        db.session.add(item)
        
        all_items = inspection.items.all()
        total_max_score = sum(i.max_score for i in all_items) + item.max_score
        total_score = sum(i.score for i in all_items) + item.score
        
        if total_max_score > 0:
            inspection.overall_score = round((total_score / total_max_score) * 100, 2)
        
        if has_problem:
            inspection.status = '有问题待整改'
        
        db.session.commit()
        
        AuditLog.log(
            action='添加巡查检查项',
            module='质量巡查',
            target_type='Inspection',
            target_id=inspection.id,
            details=f'检查项: {item_name}'
        )
        
        flash('检查项添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('inspection.detail', inspection_id=inspection_id))

@inspection_bp.route('/item/edit/<int:item_id>', methods=['POST'])
@login_required
def edit_item(item_id):
    item = InspectionItem.query.get_or_404(item_id)
    inspection = item.inspection
    
    if not can_access_inspection(inspection):
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('inspection.list'))
    
    if inspection.status != '进行中' and inspection.status != '有问题待整改':
        flash('只有进行中的巡查才能修改检查项', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection.id))
    
    item_name = sanitize_input(request.form.get('item_name', ''))
    item_category = sanitize_input(request.form.get('item_category', ''))
    standard = sanitize_input(request.form.get('standard', ''))
    max_score_str = request.form.get('max_score', '10')
    score_str = request.form.get('score', '10')
    result = sanitize_input(request.form.get('result', '合格'))
    photo = request.form.get('photo')
    notes = sanitize_input(request.form.get('notes', ''))
    has_problem = request.form.get('has_problem') == 'on'
    
    is_valid, max_score = validate_positive_float(max_score_str, '满分')
    if not is_valid:
        flash(max_score, 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection.id))
    
    is_valid, score = validate_positive_float(score_str, '得分')
    if not is_valid:
        flash(score, 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection.id))
    
    if score > max_score:
        flash('得分不能超过满分', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection.id))
    
    item.item_name = item_name
    item.item_category = item_category
    item.standard = standard
    item.max_score = float(max_score)
    item.score = float(score)
    item.result = result
    item.photo = photo
    item.notes = notes
    item.has_problem = has_problem
    
    try:
        all_items = inspection.items.all()
        total_max_score = sum(i.max_score for i in all_items)
        total_score = sum(i.score for i in all_items)
        
        if total_max_score > 0:
            inspection.overall_score = round((total_score / total_max_score) * 100, 2)
        
        has_any_problem = any(i.has_problem for i in all_items)
        if has_any_problem and inspection.status == '进行中':
            inspection.status = '有问题待整改'
        
        db.session.commit()
        
        AuditLog.log(
            action='修改巡查检查项',
            module='质量巡查',
            target_type='InspectionItem',
            target_id=item.id,
            details=f'检查项: {item_name}'
        )
        
        flash('检查项更新成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('inspection.detail', inspection_id=inspection.id))

@inspection_bp.route('/item/delete/<int:item_id>')
@login_required
def delete_item(item_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    item = InspectionItem.query.get_or_404(item_id)
    inspection = item.inspection
    
    if inspection.status != '进行中':
        flash('只有进行中的巡查才能删除检查项', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection.id))
    
    item_name = item.item_name
    
    try:
        db.session.delete(item)
        
        all_items = inspection.items.all()
        if all_items:
            total_max_score = sum(i.max_score for i in all_items)
            total_score = sum(i.score for i in all_items)
            if total_max_score > 0:
                inspection.overall_score = round((total_score / total_max_score) * 100, 2)
        else:
            inspection.overall_score = 100.0
        
        db.session.commit()
        
        AuditLog.log(
            action='删除巡查检查项',
            module='质量巡查',
            target_type='InspectionItem',
            target_id=item_id,
            details=f'检查项: {item_name}'
        )
        
        flash('检查项删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('inspection.detail', inspection_id=inspection.id))

@inspection_bp.route('/complete/<int:inspection_id>')
@login_required
def complete(inspection_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    inspection = Inspection.query.get_or_404(inspection_id)
    
    if inspection.status == '有问题待整改':
        flash('该巡查存在待整改问题，请先处理整改后再完成', 'warning')
        return redirect(url_for('inspection.detail', inspection_id=inspection_id))
    
    inspection.status = '已完成'
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='完成巡查',
            module='质量巡查',
            target_type='Inspection',
            target_id=inspection.id,
            details=f'巡查标题: {inspection.title}'
        )
        
        flash('巡查已完成', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('inspection.detail', inspection_id=inspection_id))

@inspection_bp.route('/delete/<int:inspection_id>')
@login_required
def delete(inspection_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    inspection = Inspection.query.get_or_404(inspection_id)
    
    if inspection.rectifications.count() > 0:
        flash('该巡查有关联的整改记录，无法删除', 'danger')
        return redirect(url_for('inspection.list'))
    
    inspection_title = inspection.title
    
    try:
        for item in inspection.items:
            db.session.delete(item)
        db.session.delete(inspection)
        db.session.commit()
        
        AuditLog.log(
            action='删除巡查',
            module='质量巡查',
            target_type='Inspection',
            target_id=inspection_id,
            details=f'巡查标题: {inspection_title}'
        )
        
        flash('巡查删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('inspection.list'))
