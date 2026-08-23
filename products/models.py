from django.db import models
from django.contrib.auth.models import User

class ActivityLog(models.Model):
    ACTION_TYPES = [
        ('CREATE', 'ایجاد'),
        ('EDIT', 'ویرایش'),
        ('DELETE', 'حذف'),
        ('VIEW', 'مشاهده'),
        ('LOGIN', 'ورود'),
        ('LOGOUT', 'خروج'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="کاربر")
    action = models.CharField(max_length=10, choices=ACTION_TYPES, verbose_name="نوع عملیات")
    model_name = models.CharField(max_length=100, verbose_name="نام مدل", blank=True, null=True)
    object_name = models.CharField(max_length=200, verbose_name="نام شیء", blank=True, null=True)
    object_id = models.IntegerField(verbose_name="شناسه شیء", blank=True, null=True)
    details = models.TextField(verbose_name="جزئیات", blank=True)
    ip_address = models.GenericIPAddressField(verbose_name="آدرس IP", blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="زمان")
    
    class Meta:
        verbose_name = "گزارش فعالیت"
        verbose_name_plural = "گزارش‌های فعالیت"
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_action_display()} - {self.timestamp}"
# ========== مدل دسته‌بندی ==========
class Category(models.Model):
    """دسته‌بندی محصولات با ویژگی‌های پویا"""
    name = models.CharField(max_length=100, unique=True, verbose_name="نام دسته‌بندی")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"
        ordering = ['name']


# ========== مدل ویژگی‌های پویا ==========
class Attribute(models.Model):
    """ویژگی‌های پویا که به دسته‌بندی متصل میشوند"""
    ATTRIBUTE_TYPES = [
        ('text', 'متن'),
        ('number', 'عدد'),
        ('boolean', 'بله/خیر'),
        ('date', 'تاریخ'),
        ('select', 'انتخاب از لیست'),
    ]
    
    category = models.ForeignKey(
        Category, 
        on_delete=models.CASCADE, 
        related_name='attributes',
        verbose_name="دسته‌بندی مربوطه"
    )
    name = models.CharField(max_length=100, verbose_name="نام ویژگی")
    attribute_type = models.CharField(
        max_length=20, 
        choices=ATTRIBUTE_TYPES, 
        default='text',
        verbose_name="نوع ویژگی"
    )
    options = models.TextField(
        blank=True, 
        help_text="برای نوع 'انتخاب از لیست'، گزینه‌ها را با کاما جدا کنید. مثال: SMA,N-type,BNC",
        verbose_name="گزینه‌ها"
    )
    is_required = models.BooleanField(default=False, verbose_name="اجباری")
    order = models.IntegerField(default=0, verbose_name="ترتیب نمایش")
    
    def __str__(self):
        return f"{self.category.name} - {self.name}"
    
    class Meta:
        verbose_name = "ویژگی"
        verbose_name_plural = "ویژگی‌ها"
        ordering = ['category', 'order']


# ========== مدل محصول ==========
class Product(models.Model):
    """محصول اصلی با ویژگی‌های پویا"""
    # اطلاعات پایه
    category = models.ForeignKey(
        Category, 
        on_delete=models.CASCADE, 
        related_name='products',
        verbose_name="دسته‌بندی"
    )
    name = models.CharField(max_length=200, verbose_name="نام محصول")
    brand = models.CharField(max_length=100, verbose_name="برند/شرکت سازنده")
    model = models.CharField(max_length=100, verbose_name="مدل دقیق", blank=True)
    
    # ویژگی‌های پویا در JSON ذخیره میشوند
    attributes = models.JSONField(
        default=dict, 
        blank=True,
        verbose_name="ویژگی‌های اختصاصی",
        help_text="ویژگی‌های پویا که بر اساس دسته‌بندی تعریف میشوند"
    )
    
    # فایل‌ها و تصاویر
    image = models.ImageField(
        upload_to='products/images/', 
        blank=True, 
        null=True, 
        verbose_name="تصویر محصول"
    )
    datasheet = models.FileField(
        upload_to='products/datasheets/', 
        blank=True, 
        null=True, 
        verbose_name="فایل دیتاشیت (PDF)"
    )
    
    # قیمت و توضیحات
    price = models.CharField(max_length=100, blank=True, null=True, verbose_name="قیمت")
    description = models.TextField(blank=True, verbose_name="توضیحات تکمیلی")
    
    # تاریخ ثبت
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.brand} - {self.name} ({self.model})"
    
    def get_attribute_value(self, attr_name):
        """دریافت مقدار یک ویژگی خاص"""
        return self.attributes.get(attr_name, "")
    
    class Meta:
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"
        ordering = ['-created_at']

#
class Customer(models.Model):
    """مدل مشتری"""
    code = models.CharField(max_length=50, blank=True, null=True, verbose_name="کد مشتری")
    name = models.CharField(max_length=200, verbose_name="نام مشتری")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "مشتری"
        verbose_name_plural = "مشتریان"
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.code})" if self.code else self.name


class Task(models.Model):
    STATUS_CHOICES = [
        ('pending', 'در انتظار'),
        ('in_progress', 'در حال انجام'),
        ('done', 'انجام شده'),
        ('rejected', 'رد شده'),
    ]
    
    title = models.CharField(max_length=200, verbose_name="عنوان وظیفه")
    description = models.TextField(verbose_name="توضیحات")
    assigned_to = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='assigned_tasks',
        verbose_name="کارشناس مسئول"
    )
    assigned_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='created_tasks',
        verbose_name="مدیر ایجاد کننده"
    )
    customer = models.ForeignKey(
        Customer, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='tasks',
        verbose_name="مشتری مربوطه"
    )
    file = models.FileField(
        upload_to='tasks/files/',
        blank=True, 
        null=True,
        verbose_name="فایل ضمیمه"
    )
    deadline = models.DateTimeField(verbose_name="مهلت انجام")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='pending',
        verbose_name="وضعیت"
    )
    is_viewed = models.BooleanField(default=False, verbose_name="دیده شده")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "وظیفه"
        verbose_name_plural = "وظایف"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.assigned_to.username}"


class TaskFeedback(models.Model):
    task = models.ForeignKey(
        Task, 
        on_delete=models.CASCADE, 
        related_name='feedbacks',
        verbose_name="وظیفه"
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        verbose_name="ارسال‌کننده"
    )
    description = models.TextField(verbose_name="توضیحات فیدبک")
    file = models.FileField(
        upload_to='tasks/feedbacks/',
        blank=True, 
        null=True,
        verbose_name="فایل ضمیمه"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "فیدبک"
        verbose_name_plural = "فیدبک‌ها"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"فیدبک {self.task.title} - {self.user.username}"



class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('task_new', 'وظیفه جدید'),
        ('task_feedback', 'فیدبک جدید'),
        ('task_status', 'تغییر وضعیت'),
        ('feedback_reply', 'پاسخ به فیدبک'),  # ← این خط را اضافه کنید

    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"


class TaskReminder(models.Model):
    """یادآوری/پیگیری مجدد برای Task"""
    task = models.ForeignKey(
        Task, 
        on_delete=models.CASCADE, 
        related_name='reminders',
        verbose_name="وظیفه"
    )
    sent_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        related_name='sent_reminders',
        verbose_name="ارسال‌کننده"
    )
    message = models.TextField(verbose_name="پیام یادآوری")
    file = models.FileField(
        upload_to='tasks/reminders/',
        blank=True, 
        null=True,
        verbose_name="فایل ضمیمه"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "یادآوری"
        verbose_name_plural = "یادآوری‌ها"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"یادآوری {self.task.title} - {self.created_at.strftime('%Y/%m/%d %H:%M')}"


class FeedbackReply(models.Model):
    """پاسخ به فیدبک"""
    feedback = models.ForeignKey(
        TaskFeedback, 
        on_delete=models.CASCADE, 
        related_name='replies',
        verbose_name="فیدبک"
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        verbose_name="ارسال‌کننده"
    )
    description = models.TextField(verbose_name="متن پاسخ")
    file = models.FileField(
        upload_to='tasks/replies/',
        blank=True, 
        null=True,
        verbose_name="فایل ضمیمه"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "پاسخ به فیدبک"
        verbose_name_plural = "پاسخ‌های فیدبک"
        ordering = ['created_at']
    
    def __str__(self):
        return f"پاسخ به {self.feedback.task.title} - {self.user.username}"




class ChatMessage(models.Model):
    """مدل واحد برای همه پیام‌های چت"""
    MESSAGE_TYPES = [
        ('feedback', 'فیدبک'),
        ('reply', 'پاسخ به فیدبک'),
        ('reminder', 'یادآوری'),
        ('status_change', 'تغییر وضعیت'),
    ]
    
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='chat_messages')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES)
    text = models.TextField(verbose_name="متن پیام")
    file = models.FileField(upload_to='chat/files/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # برای پاسخ به فیدبک
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.text[:30]}..."