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