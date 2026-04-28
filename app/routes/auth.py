from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from app import db
from app.models import User, Role, AuditLog
from app.utils.security import is_safe_url, validate_password, sanitize_input
from datetime import timedelta, datetime

auth_bp = Blueprint('auth', __name__)

LOGIN_FAILURE_LIMIT = 5
LOGIN_LOCKOUT_MINUTES = 30

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'
        
        if not username or not password:
            flash('请输入用户名和密码', 'danger')
            return redirect(url_for('auth.login'))
        
        login_key = f'login_failures_{request.remote_addr}_{username}'
        lockout_key = f'login_lockout_{request.remote_addr}_{username}'
        
        if session.get(lockout_key):
            lockout_time = session.get(lockout_key)
            if datetime.now() < lockout_time:
                remaining = (lockout_time - datetime.now()).seconds // 60
                flash(f'登录尝试次数过多，请等待 {remaining} 分钟后再试', 'danger')
                return redirect(url_for('auth.login'))
            else:
                session.pop(lockout_key, None)
                session.pop(login_key, None)
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            failures = session.get(login_key, 0) + 1
            session[login_key] = failures
            
            if failures >= LOGIN_FAILURE_LIMIT:
                session[lockout_key] = datetime.now() + timedelta(minutes=LOGIN_LOCKOUT_MINUTES)
                flash(f'登录尝试次数过多，请等待 {LOGIN_LOCKOUT_MINUTES} 分钟后再试', 'danger')
                AuditLog.log(
                    action='登录失败（账号锁定）',
                    module='认证',
                    details=f'用户名: {username}, IP: {request.remote_addr}'
                )
            else:
                remaining = LOGIN_FAILURE_LIMIT - failures
                flash(f'用户名或密码错误，剩余尝试次数: {remaining}', 'danger')
                AuditLog.log(
                    action='登录失败',
                    module='认证',
                    details=f'用户名: {username}, IP: {request.remote_addr}'
                )
            return redirect(url_for('auth.login'))
        
        if user.status == 0:
            flash('您的账户已被禁用，请联系管理员', 'danger')
            AuditLog.log(
                action='登录失败（账户禁用）',
                module='认证',
                target_type='User',
                target_id=user.id,
                details=f'用户名: {username}'
            )
            return redirect(url_for('auth.login'))
        
        session.pop(login_key, None)
        session.pop(lockout_key, None)
        
        if remember:
            session.permanent = True
        else:
            session.permanent = False
        
        login_user(user, remember=remember)
        flash(f'欢迎回来，{user.name}！', 'success')
        
        AuditLog.log(
            action='登录成功',
            module='认证',
            target_type='User',
            target_id=user.id
        )
        
        next_page = request.args.get('next')
        if next_page and is_safe_url(next_page):
            return redirect(next_page)
        return redirect(url_for('main.index'))
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    AuditLog.log(
        action='退出登录',
        module='认证',
        target_type='User',
        target_id=current_user.id
    )
    logout_user()
    flash('您已成功退出登录', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        name = sanitize_input(request.form.get('name', ''))
        phone = sanitize_input(request.form.get('phone', ''))
        email = sanitize_input(request.form.get('email', ''))
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not name:
            flash('姓名不能为空', 'danger')
            return redirect(url_for('auth.profile'))
        
        original_name = current_user.name
        original_phone = current_user.phone
        original_email = current_user.email
        
        current_user.name = name
        current_user.phone = phone
        current_user.email = email
        
        password_changed = False
        if new_password:
            if not current_password:
                flash('请输入当前密码', 'danger')
                return redirect(url_for('auth.profile'))
            
            if not current_user.check_password(current_password):
                flash('当前密码错误', 'danger')
                AuditLog.log(
                    action='密码修改失败（当前密码错误）',
                    module='用户',
                    target_type='User',
                    target_id=current_user.id
                )
                return redirect(url_for('auth.profile'))
            
            if new_password != confirm_password:
                flash('两次输入的新密码不一致', 'danger')
                return redirect(url_for('auth.profile'))
            
            is_valid, errors = validate_password(new_password)
            if not is_valid:
                for error in errors:
                    flash(error, 'danger')
                return redirect(url_for('auth.profile'))
            
            current_user.set_password(new_password)
            password_changed = True
            flash('密码修改成功', 'success')
        
        try:
            db.session.commit()
            
            details = []
            if original_name != name:
                details.append(f'姓名: {original_name} -> {name}')
            if original_phone != phone:
                details.append(f'电话: {original_phone} -> {phone}')
            if original_email != email:
                details.append(f'邮箱: {original_email} -> {email}')
            if password_changed:
                details.append('密码已修改')
            
            if details:
                AuditLog.log(
                    action='修改个人资料',
                    module='用户',
                    target_type='User',
                    target_id=current_user.id,
                    details='; '.join(details)
                )
            
            flash('个人信息更新成功', 'success')
        except Exception as e:
            db.session.rollback()
            flash('更新失败，请重试', 'danger')
        
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html')

@auth_bp.route('/users')
@login_required
def users():
    if not current_user.is_admin():
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('main.index'))
    
    users = User.query.order_by(User.created_at.desc()).all()
    roles = Role.query.all()
    return render_template('auth/users.html', users=users, roles=roles)

@auth_bp.route('/user/add', methods=['POST'])
@login_required
def user_add():
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    username = sanitize_input(request.form.get('username', ''))
    password = request.form.get('password', '')
    name = sanitize_input(request.form.get('name', ''))
    phone = sanitize_input(request.form.get('phone', ''))
    email = sanitize_input(request.form.get('email', ''))
    role_id = request.form.get('role_id')
    area_id = request.form.get('area_id')
    
    if not username or not name:
        flash('用户名和姓名不能为空', 'danger')
        return redirect(url_for('auth.users'))
    
    if User.query.filter_by(username=username).first():
        flash('用户名已存在', 'danger')
        return redirect(url_for('auth.users'))
    
    if password:
        is_valid, errors = validate_password(password)
        if not is_valid:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('auth.users'))
    else:
        password = 'Admin@123'
        flash('未设置密码，使用默认密码: Admin@123', 'warning')
    
    user = User(
        username=username,
        name=name,
        phone=phone,
        email=email,
        role_id=int(role_id) if role_id and role_id.isdigit() else None,
        area_id=int(area_id) if area_id and area_id.isdigit() else None
    )
    user.set_password(password)
    
    try:
        db.session.add(user)
        db.session.commit()
        
        AuditLog.log(
            action='创建用户',
            module='用户管理',
            target_type='User',
            target_id=user.id,
            details=f'用户名: {username}, 姓名: {name}'
        )
        
        flash('用户添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('添加失败，请重试', 'danger')
    
    return redirect(url_for('auth.users'))

@auth_bp.route('/user/edit/<int:user_id>', methods=['POST'])
@login_required
def user_edit(user_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    user = User.query.get_or_404(user_id)
    
    original_name = user.name
    original_phone = user.phone
    original_email = user.email
    original_role_id = user.role_id
    original_status = user.status
    
    name = sanitize_input(request.form.get('name', ''))
    phone = sanitize_input(request.form.get('phone', ''))
    email = sanitize_input(request.form.get('email', ''))
    role_id = request.form.get('role_id')
    status = request.form.get('status', '1')
    
    if not name:
        flash('姓名不能为空', 'danger')
        return redirect(url_for('auth.users'))
    
    user.name = name
    user.phone = phone
    user.email = email
    user.role_id = int(role_id) if role_id and role_id.isdigit() else None
    user.status = int(status)
    
    new_password = request.form.get('new_password', '')
    password_changed = False
    if new_password:
        is_valid, errors = validate_password(new_password)
        if not is_valid:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('auth.users'))
        user.set_password(new_password)
        password_changed = True
    
    try:
        db.session.commit()
        
        details = []
        if original_name != name:
            details.append(f'姓名: {original_name} -> {name}')
        if original_phone != phone:
            details.append(f'电话: {original_phone} -> {phone}')
        if original_email != email:
            details.append(f'邮箱: {original_email} -> {email}')
        if original_role_id != user.role_id:
            details.append(f'角色已修改')
        if original_status != user.status:
            details.append(f'状态: {"在职" if original_status == 1 else "离职"} -> {"在职" if user.status == 1 else "离职"}')
        if password_changed:
            details.append('密码已修改')
        
        if details:
            AuditLog.log(
                action='修改用户',
                module='用户管理',
                target_type='User',
                target_id=user.id,
                details='; '.join(details)
            )
        
        flash('用户信息更新成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('更新失败，请重试', 'danger')
    
    return redirect(url_for('auth.users'))

@auth_bp.route('/user/delete/<int:user_id>')
@login_required
def user_delete(user_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作', 'danger')
        return redirect(url_for('main.index'))
    
    if user_id == current_user.id:
        flash('不能删除自己的账户', 'danger')
        return redirect(url_for('auth.users'))
    
    user = User.query.get_or_404(user_id)
    username = user.username
    name = user.name
    
    try:
        db.session.delete(user)
        db.session.commit()
        
        AuditLog.log(
            action='删除用户',
            module='用户管理',
            target_type='User',
            target_id=user_id,
            details=f'用户名: {username}, 姓名: {name}'
        )
        
        flash('用户删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，该用户可能有关联数据', 'danger')
    
    return redirect(url_for('auth.users'))
