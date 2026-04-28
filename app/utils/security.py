from urllib.parse import urlparse, urljoin
from flask import request, url_for
import re
import secrets
import string

def is_safe_url(target):
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ('http', 'https') and ref_url.netloc == ref_url.netloc

def validate_password(password):
    errors = []
    
    if len(password) < 8:
        errors.append('密码长度至少为8位')
    if len(password) > 128:
        errors.append('密码长度不能超过128位')
    
    if not re.search(r'[A-Z]', password):
        errors.append('密码必须包含至少一个大写字母')
    if not re.search(r'[a-z]', password):
        errors.append('密码必须包含至少一个小写字母')
    if not re.search(r'[0-9]', password):
        errors.append('密码必须包含至少一个数字')
    
    common_patterns = [
        r'123456', r'password', r'qwerty', r'admin', r'111111',
        r'abc123', r'123123', r'12345678', r'password123'
    ]
    password_lower = password.lower()
    for pattern in common_patterns:
        if pattern in password_lower:
            errors.append('密码过于常见或包含常见模式')
            break
    
    return len(errors) == 0, errors

def generate_secure_token(length=16):
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def sanitize_input(text):
    text = str(text) if text is not None else ''
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;').replace('>', '&gt;')
    text = text.replace('"', '&quot;').replace("'", '&#39;')
    return text.strip()

def validate_positive_integer(value, field_name='值'):
    try:
        num = int(value)
        if num < 0:
            return False, f'{field_name}不能为负数'
        return True, num
    except (TypeError, ValueError):
        return False, f'{field_name}必须是有效的整数'

def validate_positive_float(value, field_name='值'):
    try:
        num = float(value)
        if num < 0:
            return False, f'{field_name}不能为负数'
        return True, num
    except (TypeError, ValueError):
        return False, f'{field_name}必须是有效的数字'
