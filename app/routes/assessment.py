from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Assessment, AssessmentItem, User, AuditLog
from datetime import datetime, date
from app.utils.security import generate_secure_token, sanitize_input, validate_positive_float

assessment_bp = Blueprint('assessment', __name__)

def generate_assessment_no():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = generate_secure_token(4)
    return f'ASMT{timestamp}{random_str}'

DEFAULT_ITEMS = [
    {'name': '工作态度', 'category': '综合素质', 'weight': 1.0, 'max_score': 15},
    {'name': '出勤率', 'category': '纪律性', 'weight': 1.0, 'max_score': 15},
    {'name': '工作完成质量', 'category': '工作业绩', 'weight': 1.5, 'max_score': 25},
    {'name': '工作效率', 'category': '工作业绩', 'weight': 1.0, 'max_score': 15},
    {'name': '服从安排', 'category': '综合素质', 'weight': 1.0, 'max_score': 10},
    {'name': '团队协作', 'category': '综合素质', 'weight': 0.8, 'max_score': 10},
    {'name': '安全意识', 'category': '纪律性', 'weight': 0.8, 'max_score': 10},
]

@assessment_bp.route('/')
@login_required
def list():
    if not current_user.is_manager():
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    assessment_type = request.args.get('type', 'all')
    status = request.args.get('status', 'all')
    
    query = Assessment.query
    
    if assessment_type != 'all':
        query = query.filter_by(assessment_type=assessment_type)
    
    if status != 'all':
        query = query.filter_by(status=status)
    
    assessments = query.order_by(Assessment.created_at.desc()).all()
    
    users = User.query.filter_by(status=1).all()
    
    return render_template('assessment/list.html',
                          assessments=assessments,
                          users=users,
                          current_type=assessment_type,
                          current_status=status)

@assessment_bp.route('/add', methods=['POST'])
@login_required
def add():
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    user_id = request.form.get('user_id')
    assessment_type = sanitize_input(request.form.get('assessment_type', ''))
    assessment_period = sanitize_input(request.form.get('assessment_period', ''))
    assessment_date = request.form.get('assessment_date')
    
    if not user_id:
        flash('请选择被考核人', 'danger')
        return redirect(url_for('assessment.list'))
    
    assessment = Assessment(
        assessment_no=generate_assessment_no(),
        user_id=int(user_id) if user_id and user_id.isdigit() else None,
        assessor_id=current_user.id,
        assessment_type=assessment_type,
        assessment_period=assessment_period,
        status='待考核'
    )
    
    if assessment_date:
        try:
            assessment.assessment_date = datetime.strptime(assessment_date, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            pass
    
    try:
        db.session.add(assessment)
        db.session.flush()
        
        for item in DEFAULT_ITEMS:
            assessment_item = AssessmentItem(
                assessment_id=assessment.id,
                item_name=item['name'],
                item_category=item['category'],
                weight=item['weight'],
                max_score=item['max_score'],
                score=0
            )
            db.session.add(assessment_item)
        
        db.session.commit()
        
        AuditLog.log(
            action='创建考核',
            module='考核评分',
            target_type='Assessment',
            target_id=assessment.id,
            details=f'考核编号: {assessment.assessment_no}'
        )
        
        flash('考核创建成功', 'success')
        return redirect(url_for('assessment.detail', assessment_id=assessment.id))
    except Exception as e:
        db.session.rollback()
        flash('创建失败，请重试', 'danger')
        return redirect(url_for('assessment.list'))

@assessment_bp.route('/detail/<int:assessment_id>')
@login_required
def detail(assessment_id):
    assessment = Assessment.query.get_or_404(assessment_id)
    
    if not current_user.is_manager():
        if assessment.user_id != current_user.id:
            flash('您没有权限访问此考核', 'danger')
            return redirect(url_for('assessment.my_assessments'))
    
    items = assessment.items.order_by(AssessmentItem.id).all()
    
    grouped_items = {}
    for item in items:
        if item.item_category not in grouped_items:
            grouped_items[item.item_category] = []
        grouped_items[item.item_category].append(item)
    
    return render_template('assessment/detail.html',
                          assessment=assessment,
                          items=items,
                          grouped_items=grouped_items)

@assessment_bp.route('/score/<int:assessment_id>', methods=['POST'])
@login_required
def score(assessment_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    assessment = Assessment.query.get_or_404(assessment_id)
    
    if assessment.status == '已完成':
        flash('该考核已完成，无法修改评分', 'danger')
        return redirect(url_for('assessment.detail', assessment_id=assessment_id))
    
    items = assessment.items.all()
    total_weighted_score = 0
    total_weighted_max = 0
    
    for item in items:
        score_key = f'score_{item.id}'
        notes_key = f'notes_{item.id}'
        
        score_value = request.form.get(score_key)
        notes_value = sanitize_input(request.form.get(notes_key, ''))
        
        if score_value:
            is_valid, score_float = validate_positive_float(score_value, f'{item.item_name}的分数')
            if is_valid:
                if 0 <= score_float <= item.max_score:
                    item.score = score_float
                else:
                    flash(f'评分项 {item.item_name} 的分数超出范围 (0-{item.max_score})', 'warning')
            else:
                flash(score_float, 'warning')
        
        item.notes = notes_value
        
        total_weighted_score += item.score * item.weight
        total_weighted_max += item.max_score * item.weight
    
    if total_weighted_max > 0:
        assessment.final_score = round((total_weighted_score / total_weighted_max) * 100, 2)
        
        if assessment.final_score >= 90:
            assessment.grade = '优秀'
        elif assessment.final_score >= 80:
            assessment.grade = '良好'
        elif assessment.final_score >= 60:
            assessment.grade = '合格'
        else:
            assessment.grade = '不合格'
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='保存考核评分',
            module='考核评分',
            target_type='Assessment',
            target_id=assessment.id,
            details=f'考核编号: {assessment.assessment_no}, 当前得分: {assessment.final_score}'
        )
        
        flash('评分已保存', 'success')
    except Exception as e:
        db.session.rollback()
        flash('保存失败，请重试', 'danger')
    
    return redirect(url_for('assessment.detail', assessment_id=assessment_id))

@assessment_bp.route('/complete/<int:assessment_id>', methods=['POST'])
@login_required
def complete(assessment_id):
    if not current_user.is_manager():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    assessment = Assessment.query.get_or_404(assessment_id)
    
    if assessment.status == '已完成':
        flash('该考核已完成', 'warning')
        return redirect(url_for('assessment.detail', assessment_id=assessment_id))
    
    comments = sanitize_input(request.form.get('comments', ''))
    improvement_suggestions = sanitize_input(request.form.get('improvement_suggestions', ''))
    
    assessment.status = '已完成'
    assessment.comments = comments
    assessment.improvement_suggestions = improvement_suggestions
    
    try:
        db.session.commit()
        
        AuditLog.log(
            action='完成考核',
            module='考核评分',
            target_type='Assessment',
            target_id=assessment.id,
            details=f'考核编号: {assessment.assessment_no}, 最终得分: {assessment.final_score}, 等级: {assessment.grade}'
        )
        
        flash('考核已完成', 'success')
    except Exception as e:
        db.session.rollback()
        flash('操作失败，请重试', 'danger')
    
    return redirect(url_for('assessment.detail', assessment_id=assessment_id))

@assessment_bp.route('/delete/<int:assessment_id>')
@login_required
def delete(assessment_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    assessment = Assessment.query.get_or_404(assessment_id)
    assessment_no = assessment.assessment_no
    
    try:
        for item in assessment.items:
            db.session.delete(item)
        db.session.delete(assessment)
        db.session.commit()
        
        AuditLog.log(
            action='删除考核',
            module='考核评分',
            target_type='Assessment',
            target_id=assessment_id,
            details=f'考核编号: {assessment_no}'
        )
        
        flash('考核删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('assessment.list'))

@assessment_bp.route('/my')
@login_required
def my_assessments():
    assessments = Assessment.query.filter_by(
        user_id=current_user.id
    ).order_by(Assessment.created_at.desc()).all()
    
    return render_template('assessment/my.html', assessments=assessments)
