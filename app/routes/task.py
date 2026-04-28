from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Task, User, Area, Schedule, CheckIn
from datetime import datetime

task_bp = Blueprint('task', __name__)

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
    
    title = request.form.get('title')
    description = request.form.get('description')
    task_type = request.form.get('task_type')
    area_id = request.form.get('area_id')
    schedule_id = request.form.get('schedule_id')
    assignee_id = request.form.get('assignee_id')
    priority = request.form.get('priority', '普通')
    start_time = request.form.get('start_time')
    end_time = request.form.get('end_time')
    due_time = request.form.get('due_time')
    
    task = Task(
        title=title,
        description=description,
        task_type=task_type,
        area_id=area_id if area_id else None,
        schedule_id=schedule_id if schedule_id else None,
        assignee_id=assignee_id if assignee_id else None,
        priority=priority,
        status='待分配' if not assignee_id else '待执行'
    )
    
    if start_time:
        try:
            task.start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M')
        except:
            pass
    
    if end_time:
        try:
            task.end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M')
        except:
            pass
    
    if due_time:
        try:
            task.due_time = datetime.strptime(due_time, '%Y-%m-%dT%H:%M')
        except:
            pass
    
    try:
        db.session.add(task)
        db.session.commit()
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
    
    task.title = request.form.get('title')
    task.description = request.form.get('description')
    task.task_type = request.form.get('task_type')
    task.area_id = request.form.get('area_id') if request.form.get('area_id') else None
    task.schedule_id = request.form.get('schedule_id') if request.form.get('schedule_id') else None
    task.priority = request.form.get('priority', '普通')
    task.status = request.form.get('status', '待执行')
    
    assignee_id = request.form.get('assignee_id')
    if assignee_id and assignee_id != str(task.assignee_id or ''):
        task.assignee_id = assignee_id
        if task.status == '待分配':
            task.status = '待执行'
    
    start_time = request.form.get('start_time')
    if start_time:
        try:
            task.start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M')
        except:
            pass
    
    end_time = request.form.get('end_time')
    if end_time:
        try:
            task.end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M')
        except:
            pass
    
    due_time = request.form.get('due_time')
    if due_time:
        try:
            task.due_time = datetime.strptime(due_time, '%Y-%m-%dT%H:%M')
        except:
            pass
    
    try:
        db.session.commit()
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
    
    try:
        db.session.delete(task)
        db.session.commit()
        flash('任务删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('task.list'))

@task_bp.route('/detail/<int:task_id>')
@login_required
def detail(task_id):
    task = Task.query.get_or_404(task_id)
    checkins = task.checkins.order_by(CheckIn.checkin_time.desc()).all()
    
    return render_template('task/detail.html', task=task, checkins=checkins)

@task_bp.route('/start/<int:task_id>')
@login_required
def start(task_id):
    task = Task.query.get_or_404(task_id)
    
    if not current_user.is_manager() and task.assignee_id != current_user.id:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    if task.status != '待执行':
        flash('只有待执行的任务才能开始', 'danger')
        return redirect(url_for('task.detail', task_id=task_id))
    
    task.status = '进行中'
    task.actual_start_time = datetime.utcnow()
    
    try:
        db.session.commit()
        flash('任务已开始', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('task.detail', task_id=task_id))

@task_bp.route('/complete/<int:task_id>', methods=['POST'])
@login_required
def complete(task_id):
    task = Task.query.get_or_404(task_id)
    
    if not current_user.is_manager() and task.assignee_id != current_user.id:
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    if task.status != '进行中':
        flash('只有进行中的任务才能完成', 'danger')
        return redirect(url_for('task.detail', task_id=task_id))
    
    completed_notes = request.form.get('completed_notes', '')
    task.status = '待验收'
    task.actual_end_time = datetime.utcnow()
    task.completed_notes = completed_notes
    
    try:
        db.session.commit()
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
