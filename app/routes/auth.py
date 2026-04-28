from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from app import db
from app.models import User, Role
from datetime import timedelta

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember') == 'on'
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            flash('用户名或密码错误', 'danger')
            return redirect(url_for('auth.login'))
        
        if user.status == 0:
            flash('您的账户已被禁用，请联系管理员', 'danger')
            return redirect(url_for('auth.login'))
        
        if remember:
            session.permanent = True
        else:
            session.permanent = False
        
        login_user(user, remember=remember)
        flash(f'欢迎回来，{user.name}！', 'success')
        
        next_page = request.args.get('next')
        if next_page:
            return redirect(next_page)
        return redirect(url_for('main.index'))
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        current_user.name = name
        current_user.phone = phone
        current_user.email = email
        
        if new_password:
            if not current_user.check_password(current_password):
                flash('当前密码错误', 'danger')
                return redirect(url_for('auth.profile'))
            
            if new_password != confirm_password:
                flash('两次输入的新密码不一致', 'danger')
                return redirect(url_for('auth.profile'))
            
            if len(new_password) < 6:
                flash('密码长度至少为6位', 'danger')
                return redirect(url_for('auth.profile'))
            
            current_user.set_password(new_password)
            flash('密码修改成功', 'success')
        
        try:
            db.session.commit()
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
    
    username = request.form.get('username')
    password = request.form.get('password')
    name = request.form.get('name')
    phone = request.form.get('phone')
    email = request.form.get('email')
    role_id = request.form.get('role_id')
    area_id = request.form.get('area_id')
    
    if User.query.filter_by(username=username).first():
        flash('用户名已存在', 'danger')
        return redirect(url_for('auth.users'))
    
    user = User(
        username=username,
        name=name,
        phone=phone,
        email=email,
        role_id=role_id if role_id else None,
        area_id=area_id if area_id else None
    )
    user.set_password(password if password else '123456')
    
    try:
        db.session.add(user)
        db.session.commit()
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
    
    user.name = request.form.get('name')
    user.phone = request.form.get('phone')
    user.email = request.form.get('email')
    user.role_id = request.form.get('role_id') if request.form.get('role_id') else None
    user.area_id = request.form.get('area_id') if request.form.get('area_id') else None
    user.status = int(request.form.get('status', 1))
    
    new_password = request.form.get('new_password')
    if new_password:
        user.set_password(new_password)
    
    try:
        db.session.commit()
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
    
    try:
        db.session.delete(user)
        db.session.commit()
        flash('用户删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，该用户可能有关联数据', 'danger')
    
    return redirect(url_for('auth.users'))
