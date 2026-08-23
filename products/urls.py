from django.urls import path
from django.contrib.auth.decorators import login_required
from . import views

app_name = 'products'

urlpatterns = [
    # همه آدرس‌ها با login_required
    path('', login_required(views.product_list, login_url='/accounts/login/'), name='product_list'),
    path('product/<int:product_id>/', login_required(views.product_detail, login_url='/accounts/login/'), name='product_detail'),
    
    # پنل مدیریت
    path('dashboard/', login_required(views.dashboard, login_url='/accounts/login/'), name='dashboard'),
    
    # مدیریت دسته‌بندی‌ها
    path('dashboard/categories/', login_required(views.category_list, login_url='/accounts/login/'), name='category_list'),
    path('dashboard/categories/create/', login_required(views.category_create, login_url='/accounts/login/'), name='category_create'),
    path('dashboard/categories/<int:category_id>/edit/', login_required(views.category_edit, login_url='/accounts/login/'), name='category_edit'),
    path('dashboard/categories/<int:category_id>/delete/', login_required(views.category_delete, login_url='/accounts/login/'), name='category_delete'),
    
    # مدیریت ویژگی‌ها
    path('dashboard/attributes/', login_required(views.attribute_list, login_url='/accounts/login/'), name='attribute_list'),
    path('dashboard/attributes/create/', login_required(views.attribute_create, login_url='/accounts/login/'), name='attribute_create'),
    path('dashboard/attributes/<int:attribute_id>/edit/', login_required(views.attribute_edit, login_url='/accounts/login/'), name='attribute_edit'),
    path('dashboard/attributes/<int:attribute_id>/delete/', login_required(views.attribute_delete, login_url='/accounts/login/'), name='attribute_delete'),

    # مدیریت محصولات
    path('dashboard/products/create/', login_required(views.product_create, login_url='/accounts/login/'), name='product_create'),
    path('dashboard/products/<int:product_id>/edit/', login_required(views.product_edit, login_url='/accounts/login/'), name='product_edit'),
    path('dashboard/products/<int:product_id>/delete/', login_required(views.product_delete, login_url='/accounts/login/'), name='product_delete'),
    
    # مدیریت کاربران (فقط سوپر یوزر)
    path('dashboard/users/', views.user_list, name='user_list'),
    path('dashboard/users/create/', views.user_create, name='user_create'),
    path('dashboard/users/<int:user_id>/edit/', views.user_edit, name='user_edit'),
    path('dashboard/users/<int:user_id>/delete/', views.user_delete, name='user_delete'),
    path('dashboard/users/<int:user_id>/toggle-active/', views.user_toggle_active, name='user_toggle_active'),

    # مدیریت لاگ‌ها (فقط سوپر یوزر)
    path('dashboard/logs/', views.activity_log_list, name='activity_log_list'),

    # مدیریت وظایف
    path('tasks/', views.task_list, name='task_list'),
    path('tasks/create/', views.task_create, name='task_create'),
    path('tasks/<int:task_id>/', views.task_detail, name='task_detail'),
    path('tasks/<int:task_id>/update-status/', views.task_update_status, name='task_update_status'),

    # اعلان‌ها (فقط برای AJAX)
    path('notifications/unread/', views.get_unread_notifications, name='unread_notifications'),

    # خروج
    path('logout/', views.custom_logout, name='logout'),

    # ===== مدیریت مشتریان (فقط مدیر و سوپر یوزر) =====
    path('customers/', login_required(views.customer_list, login_url='/accounts/login/'), name='customer_list'),
    path('customers/create/', login_required(views.customer_create, login_url='/accounts/login/'), name='customer_create'),
    path('customers/<int:customer_id>/edit/', login_required(views.customer_edit, login_url='/accounts/login/'), name='customer_edit'),
    path('customers/<int:customer_id>/delete/', login_required(views.customer_delete, login_url='/accounts/login/'), name='customer_delete'),

    # ===== یادآوری و پاسخ به فیدبک =====
    path('tasks/<int:task_id>/reminder/', views.task_reminder, name='task_reminder'),
    path('feedback/<int:feedback_id>/reply/', views.feedback_reply, name='feedback_reply'),

    path('tasks/<int:task_id>/delete/', views.task_delete, name='task_delete'),

]