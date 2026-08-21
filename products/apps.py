from django.apps import AppConfig
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver


def create_groups_and_permissions(sender, **kwargs):
    """ایجاد گروه‌ها و دسترسی‌ها بعد از هر migration"""
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.models import ContentType
    from products.models import Product

    content_type = ContentType.objects.get_for_model(Product)

    for group in Group.objects.all():
        group.permissions.clear()
    print("✅ دسترسی‌های قبلی پاک شدند")

    operator_group, created = Group.objects.get_or_create(name='اپراتور')
    for perm_name in ['view_product', 'add_product']:
        try:
            perm = Permission.objects.get(codename=perm_name, content_type=content_type)
            operator_group.permissions.add(perm)
        except Permission.DoesNotExist:
            print(f"⚠️ دسترسی {perm_name} وجود ندارد")
    if created:
        print("✅ گروه اپراتور ایجاد شد")
    else:
        print("ℹ️ گروه اپراتور قبلاً وجود داشت")

    pricer_group, created = Group.objects.get_or_create(name='کارشناس قیمت')
    for perm_name in ['view_product', 'add_product', 'change_product']:
        try:
            perm = Permission.objects.get(codename=perm_name, content_type=content_type)
            pricer_group.permissions.add(perm)
        except Permission.DoesNotExist:
            print(f"⚠️ دسترسی {perm_name} وجود ندارد")
    if created:
        print("✅ گروه کارشناس قیمت ایجاد شد")
    else:
        print("ℹ️ گروه کارشناس قیمت قبلاً وجود داشت")

    manager_group, created = Group.objects.get_or_create(name='مدیر')
    for perm_name in ['view_product', 'add_product', 'change_product', 'delete_product']:
        try:
            perm = Permission.objects.get(codename=perm_name, content_type=content_type)
            manager_group.permissions.add(perm)
        except Permission.DoesNotExist:
            print(f"⚠️ دسترسی {perm_name} وجود ندارد")
    if created:
        print("✅ گروه مدیر ایجاد شد")
    else:
        print("ℹ️ گروه مدیر قبلاً وجود داشت")

    print("\n" + "=" * 50)
    print("✅ تمام گروه‌ها و دسترسی‌ها با موفقیت ایجاد شدند!")
    print("=" * 50)
    print("\n📋 لیست گروه‌های موجود:")
    for group in Group.objects.all():
        user_count = group.user_set.count()
        perm_count = group.permissions.count()
        print(f"   - {group.name} (کاربران: {user_count} | دسترسی‌ها: {perm_count})")


# ===== سیگنال برای اضافه کردن خودکار کاربران به گروه =====
@receiver(post_save, sender='auth.User')
def add_user_to_group(sender, instance, created, **kwargs):
    """وقتی کاربر جدید ایجاد می‌شود، به گروه 'کارشناس قیمت' اضافه کن"""
    if created:
        try:
            from django.contrib.auth.models import Group
            group = Group.objects.get(name='کارشناس قیمت')
            if not instance.groups.filter(name='کارشناس قیمت').exists():
                instance.groups.add(group)
                print(f"✅ کاربر {instance.username} به گروه 'کارشناس قیمت' اضافه شد")
        except Group.DoesNotExist:
            print("⚠️ گروه 'کارشناس قیمت' وجود ندارد، ابتدا آن را ایجاد کنید")


class ProductsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'products'

    def ready(self):
        # اجرا بعد از هر migration
        post_migrate.connect(create_groups_and_permissions, sender=self)
        
        # ===== ثبت سیگنال‌های لاگین و خروج =====
        from django.contrib.auth.signals import user_logged_in, user_logged_out
        from products.middleware import log_user_login, log_user_logout
        
        user_logged_in.connect(log_user_login)
        user_logged_out.connect(log_user_logout)
        print("✅ سیگنال‌های لاگین و خروج ثبت شدند")
        
        # ===== ثبت سیگنال برای اضافه کردن خودکار کاربران به گروه =====
        post_save.connect(add_user_to_group, sender='auth.User')
        print("✅ سیگنال اضافه شدن خودکار کاربران به گروه ثبت شد")