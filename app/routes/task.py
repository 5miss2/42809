from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Task, User, Area, Schedule, CheckIn, AuditLog
from datetime import datetime
from app.utils.security import sanitize_input, validate_positive_integer

task_bp = Blueprint('task', __name__)

def can_access_task(task):
    if current_user.is_manager():
        return True
    return task.assignee_id == current_user.id

@task_bp.route('/')
@login_required
def list():
    status = request.args.get('status', 'all')
    priority = request.args.get('priority', 'all')
    
    query = Task.query
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    if priority != 'all':
        query = query.filter_by(priority=priority)
    
    if not current_user.is_manager():
        query = query.filter_by(assignee_id=current_user.id)
    
    tasks = query.order_by(Task.created_at.desc()).all()
    
    users = User.query.filter_by(status=1).all()
    areas = Area.query.filter_by(status=1).all()
    schedules = Schedule.query.all()
    
    return render_template('task/list.html', 
                          tasks=tasks,
                          users=users,
                          areas=areas,
                          schedules=schedules,
                          current_status=status,
                          current_priority=priority)

@task_bp.route('/add', methods=['POST'])
@login_required
def add():
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    title = sanitize_input(request.form.get('title', ''))
    description = sanitize_input(request.form.get('description', ''))
    task_type = sanitize_input(request.form.get('task_type', ''))
    area_id = request.form.get('area_id')
    schedule_id = request.form.get('schedule_id')
    assignee_id = request.form.get('assignee_id')
    priority = sanitize_input(request.form.get('priority', '普通'))
    start_time = request.form.get('start_time')
    end_time = request.form.get('end_time')
    due_time = request.form.get('due_time')
    
    if not title:
        flash('任务标题不能为空', 'danger')
        return redirect(url_for('task.list'))
    
    task = Task(
        title=title,
        description=description,
        task_type=task_type,
        area_id=int(area_id) if area_id and area_id.isdigit() else None,
        schedule_id=int(schedule_id) if schedule_id and schedule_id.isdigit() else None,
        assignee_id=int(assignee_id) if assignee_id and assignee_id.isdigit() else None,
        priority=priority,
        status='待分配' if not assignee_id else '待执行'
    )
    
    if start_time:
        try:
            task.start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            pass
    
    if end_time:
        try:
            task.end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            pass
    
    if due_time:
        try:
            task.due_time = datetime.strptime(due_time, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            pass
    
    try:
        db.session.add(task)
        db.session.commit()
        
        AuditLog.log(
            action='创建任务',
            module='任务管理',
            target_type='Task',
            target_id=task.id,
            details=f'任务标题: {title}'
        )
        
        flash('任务添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('task.list'))

@task_bp.route('/edit/<int:task_id>', methods=['POST'])
@login_required
def edit(task_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    task = Task.query.get_or_404(task_id)
    
    original_title = task.title
    original_status = task.status
    original_assignee = task.assignee_id
    
    title = sanitize_input(request.form.get('title', ''))
    description = sanitize_input(request.form.get('description', ''))
    task_type = sanitize_input(request.form.get('task_type', ''))
    area_id = request.form.get('area_id')
    schedule_id = request.form.get('schedule_id')
    priority = sanitize_input(request.form.get('priority', '普通'))
    status = sanitize_input(request.form.get('status', '待执行'))
    
    if not title:
        flash('任务标题不能为空', 'danger')
        return redirect(url_for('task.list'))
    
    task.title = title
    task.description = description
    task.task_type = task_type
    task.area_id = int(area_id) if area_id and area_id.isdigit() else None
    task.schedule_id = int(schedule_id) if schedule_id and schedule_id.isdigit() else None
    task.priority = priority
    task.status = status
    
    assignee_id = request.form.get('assignee_id')
    if assignee_id:
        new_assignee = int(assignee_id) if assignee_id.isdigit() else None
        if new_assignee != task.assignee_id:
            task.assignee_id = new_assignee
            if task.status == '待分配' and new_assignee:
                task.status = '待执行'
    
    start_time = request.form.get('start_time')
    if start_time:
        try:
            task.start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            pass
    
    end_time = request.form.get('end_time')
    if end_time:
        try:
            task.end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            pass
    
    due_time = request.form.get('due_time')
    if due_time:
        try:
            task.due_time = datetime.strptime(due_time, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            pass
    
    try:
        db.session.commit()
        
        details = []
        if original_title != title:
            details.append(f'标题: {original_title} -> {title}')
        if original_status != status:
            details.append(f'状态: {original_status} -> {status}')
        
        if details:
            AuditLog.log(
                action='修改任务',
                module='任务管理',
                target_type='Task',
                target_id=task.id,
                details='; '.join(details)
            )
        
        flash('任务更新成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('task.list'))

@task_bp.route('/delete/<int:task_id>')
@login_required
def delete(task_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    task = Task.query.get_or_404(task_id)
    
    if task.checkins.count() > 0:
        flash('该任务有关联的打卡记录，无法删除', 'danger')
        return redirect(url_for('task.list'))
    
    task_title = task.title
    
    try:
        db.session.delete(task)
        db.session.commit()
        
        AuditLog.log(
            action='删除任务',
            module='任务管理',
            target_type='Task',
            target_id=task_id,
            details=f'任务标题: {task_title}'
        )
        
        flash('任务删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('task.list'))

@task_bp.route('/detail/<int:task_id>')
@login_required
def detail(task_id):
    task = Task.query.get_or_404(task_id)
    
    if not can_access_task(task):
        flash('您没有权限访问此任务', 'danger')
        return redirect(url_for('task.list'))
    
    checkins = task.checkins.order_by(CheckIn.checkin_time.desc()).all()
    
    return render_template('task/detail.html', task=task, checkins=checkins)

@task_bp.route('/start/<int:task_id>')
@login_required
def start(task_id):
    task = Task.query.get_or_404(task_id)
    
    if not can_access_task(task):
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('task.list'))
    
    if task.status != '待执行':
        flash('只有待执行的任务才能开始', 'danger')
        return redirect(url_for('task.detail', task_id=task_id))
    
    task.status = '进行中'
    task.actual_start_time = datetime.utcnow()
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='开始任务',
            module='任务管理',
            target_type='Task',
            target_id=task.id,
            details=f'任务标题: {task.title}'
        )
        
        flash('任务已开始', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('task.detail', task_id=task_id))

@task_bp.route('/complete/<int:task_id>', methods=['POST'])
@login_required
def complete(task_id):
    task = Task.query.get_or_404(task_id)
    
    if not can_access_task(task):
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('task.list'))
    
    if task.status != '进行中':
        flash('只有进行中的任务才能完成', 'danger')
        return redirect(url_for('task.detail', task_id=task_id))
    
    completed_notes = sanitize_input(request.form.get('completed_notes', ''))
    task.status = '待验收'
    task.actual_end_time = datetime.utcnow()
    task.completed_notes = completed_notes
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='提交任务验收',
            module='任务管理',
            target_type='Task',
            target_id=task.id,
            details=f'任务标题: {task.title}'
        )
        
        flash('任务已提交验收', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('task.detail', task_id=task_id))

@task_bp.route('/accept/<int:task_id>')
@login_required
def accept(task_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    task = Task.query.get_or_404(task_id)
    
    if task.status != '待验收':
        flash('只有待验收的任务才能验收', 'danger')
        return redirect(url_for('task.detail', task_id=task_id))
    
    task.status = '已完成'
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='验收任务通过',
            module='任务管理',
            target_type='Task',
            target_id=task.id,
            details=f'任务标题: {task.title}'
        )
        
        flash('任务已验收通过', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('task.detail', task_id=task_id))

@task_bp.route('/my')
@login_required
def my_tasks():
    today = datetime.utcnow().date()
    
    pending_tasks = Task.query.filter_by(
        assignee_id=current_user.id,
        status='待执行'
    ).order_by(Task.priority.desc(), Task.created_at.desc()).all()
    
    in_progress_tasks = Task.query.filter_by(
        assignee_id=current_user.id,
        status='进行中'
    ).order_by(Task.updated_at.desc()).all()
    
    pending_accept_tasks = Task.query.filter_by(
        assignee_id=current_user.id,
        status='待验收'
    ).order_by(Task.updated_at.desc()).all()
    
    return render_template('task/my.html',
                          pending_tasks=pending_tasks,
                          in_progress_tasks=in_progress_tasks,
                          pending_accept_tasks=pending_accept_tasks)
