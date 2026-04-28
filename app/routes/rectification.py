from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Rectification, User, Area, Inspection, AuditLog
from datetime import datetime
from app.utils.security import generate_secure_token, sanitize_input

rectification_bp = Blueprint('rectification', __name__)

def generate_rectification_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = generate_secure_token(4)
    return f'RECT{timestamp}{random_str}'

def can_access_rectification(rectification):
    if current_user.is_manager():
        return True
    return rectification.handler_id == current_user.id

@rectification_bp.route('/')
@login_required
def list():
    status = request.args.get('status', 'all')
    
    query = Rectification.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    if not current_user.is_manager():
        query = query.filter_by(handler_id=current_user.id)
    
    rectifications = query.order_by(Rectification.created_at.desc()).all()
    
    users = User.query.filter_by(status=1).all()
    areas = Area.query.filter_by(status=1).all()
    
    return render_template('rectification/list.html',
                          rectifications=rectifications,
                          users=users,
                          areas=areas,
                          current_status=status)

@rectification_bp.route('/add', methods=['POST'])
@login_required
def add():
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    inspection_id = request.form.get('inspection_id')
    area_id = request.form.get('area_id')
    handler_id = request.form.get('handler_id')
    title = sanitize_input(request.form.get('title', ''))
    problem_description = sanitize_input(request.form.get('problem_description', ''))
    problem_photos = request.form.get('problem_photos')
    priority = sanitize_input(request.form.get('priority', '普通'))
    require_deadline = request.form.get('require_deadline')
    
    if not title:
        flash('整改标题不能为空', 'danger')
        return redirect(url_for('rectification.list'))
    
    rectification = Rectification(
        rectification_no=generate_rectification_no(),
        inspection_id=int(inspection_id) if inspection_id and inspection_id.isdigit() else None,
        area_id=int(area_id) if area_id and area_id.isdigit() else None,
        handler_id=int(handler_id) if handler_id and handler_id.isdigit() else None,
        title=title,
        problem_description=problem_description,
        problem_photos=problem_photos,
        priority=priority,
        status='待整改'
    )
    
    if require_deadline:
        try:
            rectification.require_deadline = datetime.strptime(require_deadline, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            pass
    
    try:
        db.session.add(rectification)
        db.session.commit()
        
        AuditLog.log(
            action='创建整改任务',
            module='问题整改',
            target_type='Rectification',
            target_id=rectification.id,
            details=f'整改标题: {title}'
        )
        
        flash('整改任务创建成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('创建失败，请重试', 'danger')
    
    return redirect(url_for('rectification.list'))

@rectification_bp.route('/detail/<int:rectification_id>')
@login_required
def detail(rectification_id):
    rectification = Rectification.query.get_or_404(rectification_id)
    
    if not can_access_rectification(rectification):
        flash('您没有权限访问此整改任务', 'danger')
        return redirect(url_for('rectification.list'))
    
    return render_template('rectification/detail.html', rectification=rectification)

@rectification_bp.route('/start/<int:rectification_id>')
@login_required
def start(rectification_id):
    rectification = Rectification.query.get_or_404(rectification_id)
    
    if not can_access_rectification(rectification):
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('rectification.list'))
    
    if rectification.status != '待整改':
        flash('只有待整改的任务才能开始', 'danger')
        return redirect(url_for('rectification.detail', rectification_id=rectification_id))
    
    rectification.status = '整改中'
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='开始整改',
            module='问题整改',
            target_type='Rectification',
            target_id=rectification.id,
            details=f'整改标题: {rectification.title}'
        )
        
        flash('整改已开始', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('rectification.detail', rectification_id=rectification_id))

@rectification_bp.route('/submit/<int:rectification_id>', methods=['POST'])
@login_required
def submit(rectification_id):
    rectification = Rectification.query.get_or_404(rectification_id)
    
    if not can_access_rectification(rectification):
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('rectification.list'))
    
    if rectification.status != '整改中':
        flash('只有整改中的任务才能提交验收', 'danger')
        return redirect(url_for('rectification.detail', rectification_id=rectification_id))
    
    rectification_notes = sanitize_input(request.form.get('rectification_notes', ''))
    rectification_photos = request.form.get('rectification_photos')
    
    rectification.status = '待验收'
    rectification.rectification_notes = rectification_notes
    rectification.rectification_photos = rectification_photos
    rectification.rectification_time = datetime.utcnow()
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='提交整改验收',
            module='问题整改',
            target_type='Rectification',
            target_id=rectification.id,
            details=f'整改标题: {rectification.title}'
        )
        
        flash('整改已提交验收', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('rectification.detail', rectification_id=rectification_id))

@rectification_bp.route('/verify/<int:rectification_id>', methods=['POST'])
@login_required
def verify(rectification_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    rectification = Rectification.query.get_or_404(rectification_id)
    
    if rectification.status != '待验收':
        flash('只有待验收的整改才能进行验收', 'danger')
        return redirect(url_for('rectification.detail', rectification_id=rectification_id))
    
    result = request.form.get('result')
    verify_notes = sanitize_input(request.form.get('verify_notes', ''))
    
    original_status = rectification.status
    
    if result == 'pass':
        rectification.status = '已完成'
        flash('整改验收通过', 'success')
        
        if rectification.inspection:
            inspection = rectification.inspection
            has_pending = Rectification.query.filter(
                Rectification.inspection_id == inspection.id,
                Rectification.status.in_(['待整改', '整改中', '待验收'])
            ).count() > 0
            
            if not has_pending:
                inspection.status = '已完成'
    else:
        rectification.status = '已驳回'
        flash('整改验收不通过，已驳回', 'warning')
    
    rectification.verify_notes = verify_notes
    rectification.verify_time = datetime.utcnow()
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='验收整改',
            module='问题整改',
            target_type='Rectification',
            target_id=rectification.id,
            details=f'整改标题: {rectification.title}, 结果: {"通过" if result == "pass" else "驳回"}'
        )
        
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('rectification.detail', rectification_id=rectification_id))

@rectification_bp.route('/delete/<int:rectification_id>')
@login_required
def delete(rectification_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    rectification = Rectification.query.get_or_404(rectification_id)
    rectification_title = rectification.title
    rectification_no = rectification.rectification_no
    
    try:
        db.session.delete(rectification)
        db.session.commit()
        
        AuditLog.log(
            action='删除整改任务',
            module='问题整改',
            target_type='Rectification',
            target_id=rectification_id,
            details=f'整改编号: {rectification_no}, 标题: {rectification_title}'
        )
        
        flash('整改任务删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('rectification.list'))

@rectification_bp.route('/my')
@login_required
def my_rectifications():
    pending = Rectification.query.filter(
        Rectification.handler_id == current_user.id,
        Rectification.status.in_(['待整改', '整改中'])
    ).order_by(Rectification.priority.desc(), Rectification.created_at.desc()).all()
    
    pending_verify = Rectification.query.filter(
        Rectification.handler_id == current_user.id,
        Rectification.status == '待验收'
    ).order_by(Rectification.updated_at.desc()).all()
    
    completed = Rectification.query.filter(
        Rectification.handler_id == current_user.id,
        Rectification.status.in_(['已完成', '已驳回'])
    ).order_by(Rectification.updated_at.desc()).limit(10).all()
    
    return render_template('rectification/my.html',
                          pending=pending,
                          pending_verify=pending_verify,
                          completed=completed)
