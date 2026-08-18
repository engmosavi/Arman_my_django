from .models import ActivityLog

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