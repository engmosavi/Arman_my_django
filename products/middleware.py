from django.shortcuts import redirect
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from .models import ActivityLog
import re
import logging

logger = logging.getLogger('products')


# ============================================================
# سیگنال‌های لاگین و خروج
# ============================================================

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    ip_address = None
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
    
    ActivityLog.objects.create(
        user=user,
        action='LOGIN',
        model_name='User',
        object_name=user.username,
        details=f'کاربر {user.username} وارد سیستم شد',
        ip_address=ip_address
    )
    logger.info(f"✅ لاگین: {user.username} از {ip_address}")


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    ip_address = None
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
    
    ActivityLog.objects.create(
        user=user,
        action='LOGOUT',
        model_name='User',
        object_name=user.username,
        details=f'کاربر {user.username} از سیستم خارج شد',
        ip_address=ip_address
    )
    logger.info(f"✅ خروج: {user.username} از {ip_address}")


# ============================================================
# میدلور امنیتی - هدرها

# ============================================================
# میدلور - قفل کردن صفحات
# ============================================================

class LoginRequiredMiddleware:
    """قفل کردن تمام صفحات بدون لاگین"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.public_urls = [
            '/accounts/login/',
            '/accounts/logout/',
            '/admin/',
            '/static/',
            '/media/',
            '/blocked/',
        ]
    
    def __call__(self, request):
        if request.user.is_authenticated:
            response = self.get_response(request)
            return response
        
        current_path = request.path
        for public_url in self.public_urls:
            if current_path.startswith(public_url):
                response = self.get_response(request)
                return response
        
        return redirect(f'/accounts/login/?next={current_path}')


# ============================================================
# میدلور - جلوگیری از حملات Brute Force
# ============================================================

class BruteForceProtectionMiddleware:
    """جلوگیری از حملات Brute Force"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.failed_attempts = {}  # {ip: count}
        self.blocked_ips = set()   # {ip}
        self.max_attempts = 5
        self.block_duration = 300  # 5 دقیقه (ثانیه)
    
    def __call__(self, request):
        ip = self.get_client_ip(request)
        
        # بررسی IP مسدود شده
        if ip in self.blocked_ips:
            return redirect('/blocked/')
        
        response = self.get_response(request)
        
        # ثبت تلاش‌های ناموفق لاگین
        if request.path == '/accounts/login/' and request.method == 'POST':
            if response.status_code == 200 and 'form' in str(response.content):
                self.failed_attempts[ip] = self.failed_attempts.get(ip, 0) + 1
                attempts = self.failed_attempts[ip]
                
                if attempts >= self.max_attempts:
                    self.blocked_ips.add(ip)
                    # لاگ در ActivityLog
                    ActivityLog.objects.create(
                        user=None,
                        action='VIEW',
                        model_name='Security',
                        object_name='BruteForce',
                        details=f'IP {ip} به دلیل {attempts} تلاش ناموفق مسدود شد',
                        ip_address=ip
                    )
                    logger.warning(f"⚠️ IP {ip} مسدود شد - {attempts} تلاش ناموفق")
        
        return response
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR')
# ============================================================
# سیگنال‌های لاگین و خروج
# ============================================================

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """ثبت لاگین با استفاده از سیگنال"""
    ip_address = None
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
    
    ActivityLog.objects.create(
        user=user,
        action='LOGIN',
        model_name='User',
        object_name=user.username,
        details=f'کاربر {user.username} وارد سیستم شد',
        ip_address=ip_address
    )
    print(f"✅ لاگین ثبت شد: {user.username}")

@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """ثبت خروج با استفاده از سیگنال"""
    ip_address = None
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
    
    ActivityLog.objects.create(
        user=user,
        action='LOGOUT',
        model_name='User',
        object_name=user.username,
        details=f'کاربر {user.username} از سیستم خارج شد',
        ip_address=ip_address
    )
    print(f"✅ خروج ثبت شد: {user.username}")


class GlobalLoginRequiredMiddleware:
    """
    Middleware که تمام صفحات سایت را قفل می‌کند.
    """
    def __init__(self, get_response):
        self.get_response = get_response
        self.public_urls = [
            '/accounts/login/',
            '/accounts/logout/',
            '/admin/',
            '/static/',
            '/media/',
        ]
    
    def __call__(self, request):
        if request.user.is_authenticated:
            response = self.get_response(request)
            return response
        
        current_path = request.path
        for public_url in self.public_urls:
            if current_path.startswith(public_url):
                response = self.get_response(request)
                return response
        
        return redirect(f'/accounts/login/?next={current_path}')
class SecurityHeadersMiddleware:
    """افزودن هدرهای امنیتی به پاسخ‌ها"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # ===== هدرهای امنیتی ساده =====
        response['X-Frame-Options'] = 'DENY'
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-XSS-Protection'] = '1; mode=block'
        
        # ===== CSP را کاملاً غیرفعال کنید =====
        # این خط را کاملاً حذف کنید یا کامنت کنید:
        # response['Content-Security-Policy'] = ...
        
        return response

class LoginRequiredMiddleware:
    """قفل کردن صفحات بدون لاگین"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.public_urls = [
            '/accounts/login/',
            '/accounts/logout/',
            '/admin/',
            '/static/',
            '/media/',
        ]
    
    def __call__(self, request):
        if request.user.is_authenticated:
            response = self.get_response(request)
            return response
        
        current_path = request.path
        for public_url in self.public_urls:
            if current_path.startswith(public_url):
                response = self.get_response(request)
                return response
        
        return redirect(f'/accounts/login/?next={current_path}')


class BruteForceProtectionMiddleware:
    """جلوگیری از حملات Brute Force (ساده)"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.failed_attempts = {}  # {ip: count}
        self.blocked_ips = set()   # {ip}
    
    def __call__(self, request):
        ip = self.get_client_ip(request)
        
        # بررسی IP مسدود شده
        if ip in self.blocked_ips:
            return redirect('/blocked/')
        
        response = self.get_response(request)
        
        # ثبت تلاش‌های ناموفق لاگین
        if request.path == '/accounts/login/' and request.method == 'POST':
            if response.status_code == 200 and 'form' in str(response.content):
                self.failed_attempts[ip] = self.failed_attempts.get(ip, 0) + 1
                if self.failed_attempts[ip] >= 5:
                    self.blocked_ips.add(ip)
                    # لاگ در ActivityLog
                    ActivityLog.objects.create(
                        user=None,
                        action='VIEW',
                        model_name='Security',
                        object_name='BruteForce',
                        details=f'IP {ip} به دلیل ۵ تلاش ناموفق مسدود شد',
                        ip_address=ip
                    )
        
        return response
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR')