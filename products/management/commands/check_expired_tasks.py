# products/management/commands/check_expired_tasks.py

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.models import User
from products.models import Task
from products.utils import create_notification
from datetime import timedelta


class Command(BaseCommand):
    help = 'بررسی و اعلان Task‌های منقضی شده'

    def handle(self, *args, **options):
        self.stdout.write('🔄 بررسی Task‌های منقضی شده...')
        
        now = timezone.now()
        
        # ============================================================
        # بخش ۱: پیدا کردن Task‌های منقضی شده (مهلت گذشته)
        # ============================================================
        expired_tasks = Task.objects.filter(
            deadline__lte=now,
            is_expired=False,
            status__in=['pending', 'in_progress']
        )
        
        count = expired_tasks.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('✅ هیچ Task منقضی شده‌ای وجود ندارد!'))
        else:
            self.stdout.write(f'🔍 {count} Task منقضی شده پیدا شد!')
            
            for task in expired_tasks:
                # تغییر وضعیت Task به منقضی شده
                task.status = 'expired'
                task.is_expired = True
                task.expired_at = now
                task.save()
                
                # ارسال اعلان به مدیر
                create_notification(
                    user=task.assigned_by,
                    sender=None,
                    notification_type='task_expired',
                    title=f'⏰ Task منقضی شد: "{task.title}"',
                    message=f'Task "{task.title}" که برای {task.assigned_to.get_full_name()} تعیین شده بود، منقضی شد.',
                    link=f'/tasks/{task.id}/'
                )
                
                # ارسال اعلان به کارشناس
                create_notification(
                    user=task.assigned_to,
                    sender=None,
                    notification_type='task_expired',
                    title=f'⏰ مهلت Task شما به پایان رسید: "{task.title}"',
                    message=f'مهلت Task "{task.title}" به پایان رسید. لطفاً هرچه سریعتر اقدام کنید.',
                    link=f'/tasks/{task.id}/'
                )
                
                self.stdout.write(f'   ✅ اعلان منقضی شدن برای Task "{task.title}" ارسال شد')
        
        # ============================================================
        # بخش ۲: یادآوری ۲۴ ساعت قبل از انقضا (کدی که پرسیدید)
        # ============================================================
        reminder_tasks = Task.objects.filter(
            deadline__lte=now + timedelta(hours=24),
            deadline__gt=now,
            reminder_sent=False,
            status__in=['pending', 'in_progress']
        )
        
        reminder_count = reminder_tasks.count()
        
        if reminder_count > 0:
            self.stdout.write(f'🔔 {reminder_count} Task نیاز به یادآوری دارند!')
            
            for task in reminder_tasks:
                create_notification(
                    user=task.assigned_to,
                    sender=None,
                    notification_type='task_reminder',
                    title=f'🔔 یادآوری: مهلت Task "{task.title}" فردا به پایان می‌رسد',
                    message=f'مهلت Task "{task.title}" کمتر از ۲۴ ساعت دیگر به پایان می‌رسد. لطفاً اقدام کنید!',
                    link=f'/tasks/{task.id}/'
                )
                task.reminder_sent = True
                task.reminder_sent_at = now
                task.save()
                self.stdout.write(f'   🔔 یادآوری برای Task "{task.title}" ارسال شد')
        else:
            self.stdout.write('✅ هیچ Task نیاز به یادآوری ندارد.')
        
        self.stdout.write(self.style.SUCCESS('✅ عملیات با موفقیت انجام شد!'))