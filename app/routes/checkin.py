from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import CheckIn, User, Task, Schedule
from datetime import datetime, date, timedelta

checkin_bp = Blueprint('checkin', __name__)

@checkin_bp.route('/')
@login_required
def list():
    user_id = request.args.get('user_id', type=int)
    checkin_type = request.args.get('type', 'all')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = CheckIn.query
    
    if not current_user.is_manager():
        query = query.filter_by(user_id=current_user.id)
    elif user_id:
        query = query.filter_by(user_id=user_id)
    
    if checkin_type != 'all':
        query = query.filter_by(checkin_type=checkin_type)
    
    if start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(db.func.date(CheckIn.checkin_time) >= start)
        except:
            pass
    
    if end_date:
        try:
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(db.func.date(CheckIn.checkin_time) <= end)
        except:
            pass
    
    checkins = query.order_by(CheckIn.checkin_time.desc()).all()
    
    users = User.query.filter_by(status=1).all()
    
    today = datetime.utcnow().date()
    today_checkins = CheckIn.query.filter(
        db.func.date(CheckIn.checkin_time) == today
    ).all()
    
    return render_template('checkin/list.html',
                          checkins=checkins,
                          users=users,
                          today_checkins=today_checkins,
                          today=today)

@checkin_bp.route('/do', methods=['POST'])
@login_required
def do_checkin():
    checkin_type = request.form.get('checkin_type', '任务打卡')
    task_id = request.form.get('task_id')
    schedule_id = request.form.get('schedule_id')
    location = request.form.get('location')
    latitude = request.form.get('latitude')
    longitude = request.form.get('longitude')
    photo = request.form.get('photo')
    notes = request.form.get('notes')
    
    checkin = CheckIn(
        user_id=current_user.id,
        checkin_type=checkin_type,
        checkin_time=datetime.utcnow(),
        location=location,
        latitude=float(latitude) if latitude else None,
        longitude=float(longitude) if longitude else None,
        photo=photo,
        notes=notes
    )
    
    if task_id:
        checkin.task_id = task_id
    
    if schedule_id:
        checkin.schedule_id = schedule_id
    
    now = datetime.utcnow().time()
    if checkin_type == '上班打卡':
        if schedule_id:
            schedule = Schedule.query.get(schedule_id)
            if schedule and schedule.start_time:
                grace_minutes = 15
                start_delta = timedelta(hours=schedule.start_time.hour, minutes=schedule.start_time.minute)
                now_delta = timedelta(hours=now.hour, minutes=now.minute)
                if now_delta > start_delta + timedelta(minutes=grace_minutes):
                    checkin.status = '迟到'
                else:
                    checkin.status = '正常'
    
    elif checkin_type == '下班打卡':
        if schedule_id:
            schedule = Schedule.query.get(schedule_id)
            if schedule and schedule.end_time:
                end_delta = timedelta(hours=schedule.end_time.hour, minutes=schedule.end_time.minute)
                now_delta = timedelta(hours=now.hour, minutes=now.minute)
                if now_delta < end_delta:
                    checkin.status = '早退'
                else:
                    checkin.status = '正常'
    
    try:
        db.session.add(checkin)
        db.session.commit()
        flash(f'{checkin_type}成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('打卡失败，请重试', 'danger')
    
    if task_id:
        return redirect(url_for('task.detail', task_id=task_id))
    return redirect(url_for('checkin.my'))

@checkin_bp.route('/my')
@login_required
def my_checkins():
    today = datetime.utcnow().date()
    
    today_checkins = CheckIn.query.filter(
        CheckIn.user_id == current_user.id,
        db.func.date(CheckIn.checkin_time) == today
    ).order_by(CheckIn.checkin_time).all()
    
    week_start = today - timedelta(days=today.weekday())
    week_checkins = CheckIn.query.filter(
        CheckIn.user_id == current_user.id,
        db.func.date(CheckIn.checkin_time) >= week_start
    ).order_by(CheckIn.checkin_time.desc()).all()
    
    return render_template('checkin/my.html',
                          today_checkins=today_checkins,
                          week_checkins=week_checkins,
                          today=today)

@checkin_bp.route('/stats')
@login_required
def stats():
    if not current_user.is_manager():
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    today = datetime.utcnow().date()
    month_start = date(today.year, today.month, 1)
    
    users = User.query.filter_by(status=1).all()
    
    stats_data = []
    for user in users:
        month_checkins = CheckIn.query.filter(
            CheckIn.user_id == user.id,
            db.func.date(CheckIn.checkin_time) >= month_start
        ).all()
        
        total_count = len(month_checkins)
        normal_count = sum(1 for c in month_checkins if c.status == '正常')
        late_count = sum(1 for c in month_checkins if c.status == '迟到')
        early_count = sum(1 for c in month_checkins if c.status == '早退')
        
        stats_data.append({
            'user': user,
            'total_count': total_count,
            'normal_count': normal_count,
            'late_count': late_count,
            'early_count': early_count
        })
    
    return render_template('checkin/stats.html',
                          stats_data=stats_data,
                          today=today,
                          month_start=month_start)

@checkin_bp.route('/delete/<int:checkin_id>')
@login_required
def delete(checkin_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    checkin = CheckIn.query.get_or_404(checkin_id)
    
    try:
        db.session.delete(checkin)
        db.session.commit()
        flash('打卡记录删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('checkin.list'))
