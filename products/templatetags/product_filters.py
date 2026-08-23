from django import template
from django.utils.safestring import SafeString
from django.contrib.auth.models import Group

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """دریافت مقدار از دیکشنری با کلید"""
    # اگر dictionary None یا رشته خالی است
    if dictionary is None:
        return ''
    
    # اگر dictionary از نوع SafeString یا str است
    if isinstance(dictionary, (str, SafeString)):
        return ''
    
    # اگر dictionary دیکشنری نیست
    if not isinstance(dictionary, dict):
        return ''
    
    # دریافت مقدار از دیکشنری
    return dictionary.get(key, '')

@register.filter
def split(value, arg):
    """جدا کردن رشته با جداکننده"""
    if not value:
        return []
    return [item.strip() for item in value.split(arg) if item.strip()]

@register.filter
def trim(value):
    """حذف فاصله‌های اضافی از ابتدا و انتهای رشته"""
    if value:
        return value.strip()
    return value

@register.filter
def user_in_group(user, group_name):
    """بررسی اینکه کاربر در گروه خاصی هست یا نه"""
    if user.is_superuser:
        return True
    return user.groups.filter(name=group_name).exists()