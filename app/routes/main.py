from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import User, Area, Task, Inspection, Rectification, Material, Assessment, CheckIn, Schedule
from datetime import datetime, timedelta
from app import db

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
@login_required
def index():
    today = datetime.utcnow().date()
    
    user_count = User.query.filter_by(status=1).count()
    area_count = Area.query.filter_by(status=1).count()
    
    today_tasks = Task.query.filter(
        db.func.date(Task.start_time) == today
    ).count()
    
    pending_tasks = Task.query.filter_by(status='待执行').count()
    in_progress_tasks = Task.query.filter_by(status='进行中').count()
    completed_tasks = Task.query.filter_by(status='已完成').count()
    
    today_checkins = CheckIn.query.filter(
        db.func.date(CheckIn.checkin_time) == today
    ).count()
    
    pending_inspections = Inspection.query.filter_by(status='进行中').count()
    pending_rectifications = Rectification.query.filter(
        Rectification.status.in_(['待整改', '整改中', '待验收'])
    ).count()
    
    low_stock_materials = Material.query.filter(
        Material.stock_quantity <= Material.min_stock
    ).count()
    
    recent_tasks = Task.query.order_by(Task.created_at.desc()).limit(10).all()
    recent_inspections = Inspection.query.order_by(Inspection.created_at.desc()).limit(5).all()
    recent_rectifications = Rectification.query.order_by(Rectification.created_at.desc()).limit(5).all()
    
    today_schedules = Schedule.query.filter_by(schedule_date=today).all()
    
    return render_template('main/index.html',
                          user_count=user_count,
                          area_count=area_count,
                          today_tasks=today_tasks,
                          pending_tasks=pending_tasks,
                          in_progress_tasks=in_progress_tasks,
                          completed_tasks=completed_tasks,
                          today_checkins=today_checkins,
                          pending_inspections=pending_inspections,
                          pending_rectifications=pending_rectifications,
                          low_stock_materials=low_stock_materials,
                          recent_tasks=recent_tasks,
                          recent_inspections=recent_inspections,
                          recent_rectifications=recent_rectifications,
                          today_schedules=today_schedules,
                          today=today)
