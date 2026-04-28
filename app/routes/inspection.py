from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Inspection, InspectionItem, User, Area, Rectification
from datetime import datetime
import random
import string

inspection_bp = Blueprint('inspection', __name__)

def generate_inspection_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f'INSP{timestamp}{random_str}'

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
    
    title = request.form.get('title')
    area_id = request.form.get('area_id')
    inspector_id = request.form.get('inspector_id')
    inspection_type = request.form.get('inspection_type')
    notes = request.form.get('notes')
    
    inspection = Inspection(
        inspection_no=generate_inspection_no(),
        title=title,
        area_id=area_id if area_id else None,
        inspector_id=inspector_id if inspector_id else current_user.id,
        inspection_type=inspection_type,
        notes=notes,
        status='进行中'
    )
    
    try:
        db.session.add(inspection)
        db.session.commit()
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
    
    if inspection.status != '进行中':
        flash('只有进行中的巡查才能添加检查项', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection_id))
    
    item_name = request.form.get('item_name')
    item_category = request.form.get('item_category')
    standard = request.form.get('standard')
    max_score = request.form.get('max_score', 10)
    score = request.form.get('score', 10)
    result = request.form.get('result', '合格')
    photo = request.form.get('photo')
    notes = request.form.get('notes')
    has_problem = request.form.get('has_problem') == 'on'
    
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
    
    if inspection.status != '进行中' and inspection.status != '有问题待整改':
        flash('只有进行中的巡查才能修改检查项', 'danger')
        return redirect(url_for('inspection.detail', inspection_id=inspection.id))
    
    item.item_name = request.form.get('item_name')
    item.item_category = request.form.get('item_category')
    item.standard = request.form.get('standard')
    item.max_score = float(request.form.get('max_score', 10))
    item.score = float(request.form.get('score', 10))
    item.result = request.form.get('result', '合格')
    item.photo = request.form.get('photo')
    item.notes = request.form.get('notes')
    item.has_problem = request.form.get('has_problem') == 'on'
    
    try:
        all_items = inspection.items.all()
        total_max_score = sum(i.max_score for i in all_items)
        total_score = sum(i.score for i in all_items)
        
        if total_max_score > 0:
            inspection.overall_score = round((total_score / total_max_score) * 100, 2)
        
        has_any_problem = any(i.has_problem for i in all_items)
        if has_any_problem:
            inspection.status = '有问题待整改'
        
        db.session.commit()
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
    
    try:
        for item in inspection.items:
            db.session.delete(item)
        db.session.delete(inspection)
        db.session.commit()
        flash('巡查删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('inspection.list'))
