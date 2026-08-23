from .models import ActivityLog
from .models import Notification
# ===== در بالای فایل، importها را اضافه کن =====
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.urls import reverse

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
    """
    Notification را در دیتابیس ذخیره می‌کند
    و از طریق WebSocket برای کاربر ارسال می‌کند.
    """
    # 1. ذخیره در دیتابیس
    notification = Notification.objects.create(
        user=user,
        sender=sender,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link,
    )

    # 2. تلاش برای ارسال از طریق WebSocket
    try:
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f'user_{user.id}',
            {
                'type': 'notification_message',
                'notification_type': notification_type,
                'title': title,
                'message': message,
                'link': link,
                'sender': sender.username if sender else None,
            }
        )
        print(f"✅ WebSocket ارسال شد به {user.username}")
    except Exception as e:
        # اگر WebSocket کار نکرد، فقط در دیتابیس ذخیره می‌شود
        print(f"⚠️ WebSocket ارسال نشد: {e}")

    return notification

def create_and_send_notification(
    user,
    sender,
    notification_type,
    title,
    message,
    link=None,
):
    """
    Notification را در دیتابیس ذخیره می‌کند
    و از طریق WebSocket برای کاربر ارسال می‌کند.
    """
    from .models import Notification

    # 1. ذخیره در دیتابیس
    notification = Notification.objects.create(
        user=user,
        sender=sender,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link,
    )

    # 2. دریافت Channel Layer
    channel_layer = get_channel_layer()

    # 3. ارسال Real-Time از طریق WebSocket
    async_to_sync(
        channel_layer.group_send
    )(
        f'user_{user.id}',
        {
            'type': 'notification_message',
            'notification_type': notification_type,
            'title': title,
            'message': message,
            'link': link,
            'sender': sender.username if sender else None,
        }
    )

    return notification