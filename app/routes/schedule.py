from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Schedule, User, Area, Task, AuditLog
from datetime import datetime, timedelta, date
from app.utils.security import sanitize_input

schedule_bp = Blueprint('schedule', __name__)

@schedule_bp.route('/')
@login_required
def list():
    today = datetime.utcnow().date()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    
    selected_date = request.args.get('date')
    if selected_date:
        try:
            selected_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            selected_date = today
    else:
        selected_date = today
    
    schedules = Schedule.query.filter(
        Schedule.schedule_date >= week_start,
        Schedule.schedule_date <= week_end
    ).order_by(Schedule.schedule_date, Schedule.start_time).all()
    
    users = User.query.filter_by(status=1).all()
    areas = Area.query.filter_by(status=1).all()
    
    calendar_data = {}
    for schedule in schedules:
        date_str = schedule.schedule_date.strftime('%Y-%m-%d')
        if date_str not in calendar_data:
            calendar_data[date_str] = []
        calendar_data[date_str].append(schedule)
    
    return render_template('schedule/list.html', 
                          schedules=schedules,
                          calendar_data=calendar_data,
                          users=users,
                          areas=areas,
                          today=today,
                          week_start=week_start,
                          week_end=week_end,
                          selected_date=selected_date)

@schedule_bp.route('/add', methods=['POST'])
@login_required
def add():
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    user_id = request.form.get('user_id')
    area_id = request.form.get('area_id')
    schedule_date = request.form.get('schedule_date')
    start_time = request.form.get('start_time')
    end_time = request.form.get('end_time')
    shift_type = sanitize_input(request.form.get('shift_type', ''))
    notes = sanitize_input(request.form.get('notes', ''))
    
    if not user_id:
        flash('请选择员工', 'danger')
        return redirect(url_for('schedule.list'))
    
    try:
        schedule_date = datetime.strptime(schedule_date, '%Y-%m-%d').date()
        start_time_parsed = datetime.strptime(start_time, '%H:%M').time()
        end_time_parsed = datetime.strptime(end_time, '%H:%M').time()
    except ValueError as e:
        flash('日期或时间格式错误', 'danger')
        return redirect(url_for('schedule.list'))
    
    if start_time_parsed >= end_time_parsed:
        flash('开始时间必须早于结束时间', 'danger')
        return redirect(url_for('schedule.list'))
    
    schedule = Schedule(
        user_id=int(user_id) if user_id and user_id.isdigit() else None,
        area_id=int(area_id) if area_id and area_id.isdigit() else None,
        schedule_date=schedule_date,
        start_time=start_time_parsed,
        end_time=end_time_parsed,
        shift_type=shift_type,
        notes=notes,
        status='待执行'
    )
    
    try:
        db.session.add(schedule)
        db.session.commit()
        
        AuditLog.log(
            action='创建排班',
            module='作业排班',
            target_type='Schedule',
            target_id=schedule.id,
            details=f'日期: {schedule_date}, 班次: {shift_type}'
        )
        
        flash('排班添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('schedule.list'))

@schedule_bp.route('/edit/<int:schedule_id>', methods=['POST'])
@login_required
def edit(schedule_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    schedule = Schedule.query.get_or_404(schedule_id)
    
    original_date = schedule.schedule_date
    original_shift = schedule.shift_type
    
    try:
        schedule_date = request.form.get('schedule_date')
        if schedule_date:
            schedule.schedule_date = datetime.strptime(schedule_date, '%Y-%m-%d').date()
        
        start_time = request.form.get('start_time')
        if start_time:
            schedule.start_time = datetime.strptime(start_time, '%H:%M').time()
        
        end_time = request.form.get('end_time')
        if end_time:
            schedule.end_time = datetime.strptime(end_time, '%H:%M').time()
    except ValueError:
        flash('日期或时间格式错误', 'danger')
        return redirect(url_for('schedule.list'))
    
    if schedule.start_time >= schedule.end_time:
        flash('开始时间必须早于结束时间', 'danger')
        return redirect(url_for('schedule.list'))
    
    user_id = request.form.get('user_id')
    area_id = request.form.get('area_id')
    shift_type = sanitize_input(request.form.get('shift_type', ''))
    notes = sanitize_input(request.form.get('notes', ''))
    status = sanitize_input(request.form.get('status', '待执行'))
    
    schedule.user_id = int(user_id) if user_id and user_id.isdigit() else None
    schedule.area_id = int(area_id) if area_id and area_id.isdigit() else None
    schedule.shift_type = shift_type
    schedule.notes = notes
    schedule.status = status
    
    try:
        db.session.commit()
        
        details = []
        if original_date != schedule.schedule_date:
            details.append(f'日期: {original_date} -> {schedule.schedule_date}')
        if original_shift != shift_type:
            details.append(f'班次: {original_shift} -> {shift_type}')
        
        if details:
            AuditLog.log(
                action='修改排班',
                module='作业排班',
                target_type='Schedule',
                target_id=schedule.id,
                details='; '.join(details)
            )
        
        flash('排班更新成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('schedule.list'))

@schedule_bp.route('/delete/<int:schedule_id>')
@login_required
def delete(schedule_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    schedule = Schedule.query.get_or_404(schedule_id)
    
    if schedule.tasks.count() > 0:
        flash('该排班有关联的任务，无法删除', 'danger')
        return redirect(url_for('schedule.list'))
    
    schedule_date = schedule.schedule_date
    schedule_shift = schedule.shift_type
    
    try:
        db.session.delete(schedule)
        db.session.commit()
        
        AuditLog.log(
            action='删除排班',
            module='作业排班',
            target_type='Schedule',
            target_id=schedule_id,
            details=f'日期: {schedule_date}, 班次: {schedule_shift}'
        )
        
        flash('排班删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('schedule.list'))

@schedule_bp.route('/calendar')
@login_required
def calendar():
    today = datetime.utcnow().date()
    year = request.args.get('year', today.year, type=int)
    month = request.args.get('month', today.month, type=int)
    
    first_day = date(year, month, 1)
    last_day = date(year, month + 1, 1) - timedelta(days=1)
    
    schedules = Schedule.query.filter(
        Schedule.schedule_date >= first_day,
        Schedule.schedule_date <= last_day
    ).all()
    
    calendar_data = {}
    for schedule in schedules:
        date_str = schedule.schedule_date.strftime('%Y-%m-%d')
        if date_str not in calendar_data:
            calendar_data[date_str] = []
        calendar_data[date_str].append(schedule)
    
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    
    return render_template('schedule/calendar.html',
                          calendar_data=calendar_data,
                          year=year,
                          month=month,
                          today=today,
                          first_day=first_day,
                          prev_year=prev_year,
                          prev_month=prev_month,
                          next_year=next_year,
                          next_month=next_month)

@schedule_bp.route('/my')
@login_required
def my_schedules():
    today = datetime.utcnow().date()
    
    today_schedules = Schedule.query.filter_by(
        user_id=current_user.id,
        schedule_date=today
    ).order_by(Schedule.start_time).all()
    
    upcoming_schedules = Schedule.query.filter(
        Schedule.user_id == current_user.id,
        Schedule.schedule_date > today
    ).order_by(Schedule.schedule_date, Schedule.start_time).limit(10).all()
    
    return render_template('schedule/my.html',
                          today_schedules=today_schedules,
                          upcoming_schedules=upcoming_schedules,
                          today=today)
