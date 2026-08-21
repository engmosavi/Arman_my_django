from .models import ActivityLog
from .models import Notification


def log_activity(user, action, model_name=None, object_name=None, object_id=None, details=None, request=None):
    """ثبت فعالیت در لاگ"""
    ip_address = None
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
    
    ActivityLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_name=object_name,
        object_id=object_id,
        details=details,
        ip_address=ip_address
    )



def create_notification(user, sender, notification_type, title, message, link=None):
    """ایجاد اعلان جدید"""
    Notification.objects.create(
        user=user,
        sender=sender,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link
    )

def get_unread_notifications_count(user):
    """تعداد اعلان‌های نخوانده"""
    return Notification.objects.filter(user=user, is_read=False).count()

def get_notifications(user, limit=10):
    """دریافت اعلان‌های کاربر"""
    return Notification.objects.filter(user=user)[:limit]