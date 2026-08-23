from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages  # ← این خط مهم است
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User, Group
from django.db.models import Q
from .models import Product, Category, Attribute, Task, TaskFeedback, Notification, Customer, TaskReminder, ChatMessage ,FeedbackReply
from .utils import log_activity, create_notification
from django.db import connection
from django.utils import timezone
from django.http import JsonResponse
from django.contrib.auth import logout

# ============================================================
# توابع کمکی برای بررسی دسترسی
# ============================================================

def user_in_group(user, group_name):
    """بررسی اینکه کاربر در گروه خاصی هست یا نه"""
    if user.is_superuser:
        return True
    return user.groups.filter(name=group_name).exists()

def can_edit_price(user):
    """آیا کاربر می‌تواند قیمت را ویرایش کند؟"""
    if user.is_superuser:
        return True
    return user.groups.filter(name__in=['کارشناس قیمت', 'مدیر']).exists()

def can_delete_product(user):
    """آیا کاربر می‌تواند محصول را حذف کند؟"""
    if user.is_superuser:
        return True
    return user.groups.filter(name='مدیر').exists()

def can_manage_categories(user):
    """آیا کاربر می‌تواند دسته‌بندی‌ها را مدیریت کند؟"""
    if user.is_superuser:
        return True
    return user.groups.filter(name='مدیر').exists()

def is_superuser(user):
    return user.is_superuser

# ============================================================
# مدیریت کاربران (فقط سوپر یوزر)
# ============================================================

@login_required(login_url='/accounts/login/')
@user_passes_test(is_superuser)
def user_list(request):
    """لیست تمام کاربران"""
    users = User.objects.all().order_by('-date_joined')
    return render(request, 'products/user_list.html', {'users': users})

@login_required(login_url='/accounts/login/')
@user_passes_test(is_superuser)
def user_create(request):
    """ایجاد کاربر جدید"""
    groups = Group.objects.all()
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        email = request.POST.get('email', '')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        group_id = request.POST.get('group')
        
        if not username:
            messages.error(request, 'نام کاربری الزامی است!')
            return render(request, 'products/user_form.html', {'groups': groups})
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'این نام کاربری قبلاً ثبت شده است!')
            return render(request, 'products/user_form.html', {'groups': groups})
        
        if not password:
            messages.error(request, 'رمز عبور الزامی است!')
            return render(request, 'products/user_form.html', {'groups': groups})
        
        if password != password_confirm:
            messages.error(request, 'رمز عبور و تکرار آن مطابقت ندارند!')
            return render(request, 'products/user_form.html', {'groups': groups})
        
        if len(password) < 6:
            messages.error(request, 'رمز عبور باید حداقل ۶ کاراکتر باشد!')
            return render(request, 'products/user_form.html', {'groups': groups})
        
        try:
            user = User.objects.create_user(
                username=username,
                password=password,
                email=email,
                first_name=first_name,
                last_name=last_name
            )
            
            if group_id:
                try:
                    group = Group.objects.get(id=group_id)
                    user.groups.add(group)
                except Group.DoesNotExist:
                    pass
            
            log_activity(
                user=request.user,
                action='CREATE',
                model_name='User',
                object_name=username,
                details=f'کاربر جدید "{username}" با دسترسی {group.name if group_id else "بدون دسترسی"} ایجاد شد',
                request=request
            )
            
            messages.success(request, f'کاربر "{username}" با موفقیت ایجاد شد!')
            return redirect('products:user_list')
            
        except Exception as e:
            messages.error(request, f'خطا در ایجاد کاربر: {str(e)}')
    
    context = {
        'groups': groups,
        'is_edit': False,
    }
    return render(request, 'products/user_form.html', context)

@login_required(login_url='/accounts/login/')
@user_passes_test(is_superuser)
def user_edit(request, user_id):
    """ویرایش کاربر"""
    user = get_object_or_404(User, id=user_id)
    groups = Group.objects.all()
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email', '')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        password = request.POST.get('password', '')
        group_id = request.POST.get('group')
        is_active = request.POST.get('is_active') == 'on'
        
        if not username:
            messages.error(request, 'نام کاربری الزامی است!')
            return render(request, 'products/user_form.html', {
                'user': user,
                'groups': groups,
                'is_edit': True
            })
        
        old_username = user.username
        old_group = user.groups.first()
        old_status = "فعال" if user.is_active else "غیرفعال"
        
        if user.username != username:
            if User.objects.filter(username=username).exists():
                messages.error(request, 'این نام کاربری قبلاً ثبت شده است!')
                return render(request, 'products/user_form.html', {
                    'user': user,
                    'groups': groups,
                    'is_edit': True
                })
            user.username = username
        
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.is_active = is_active
        
        if password:
            if len(password) < 6:
                messages.error(request, 'رمز عبور باید حداقل ۶ کاراکتر باشد!')
                return render(request, 'products/user_form.html', {
                    'user': user,
                    'groups': groups,
                    'is_edit': True
                })
            user.set_password(password)
        
        user.save()
        
        user.groups.clear()
        new_group_name = None
        if group_id:
            try:
                group = Group.objects.get(id=group_id)
                user.groups.add(group)
                new_group_name = group.name
            except Group.DoesNotExist:
                pass
        
        new_status = "فعال" if user.is_active else "غیرفعال"
        details = f'کاربر "{old_username}" ویرایش شد'
        if old_username != username:
            details += f' (نام کاربری: {old_username} → {username})'
        if old_status != new_status:
            details += f' (وضعیت: {old_status} → {new_status})'
        if new_group_name:
            details += f' (دسترسی: {new_group_name})'
        
        log_activity(
            user=request.user,
            action='EDIT',
            model_name='User',
            object_name=username,
            details=details,
            request=request
        )
        
        messages.success(request, f'کاربر "{username}" با موفقیت ویرایش شد!')
        return redirect('products:user_list')
    
    context = {
        'user': user,
        'groups': groups,
        'is_edit': True,
    }
    return render(request, 'products/user_form.html', context)

@login_required(login_url='/accounts/login/')
@user_passes_test(is_superuser)
def user_delete(request, user_id):
    """حذف کاربر"""
    user = get_object_or_404(User, id=user_id)
    
    if request.user.id == user.id:
        messages.error(request, 'شما نمی‌توانید حساب خودتان را حذف کنید!')
        return redirect('products:user_list')
    
    if request.method == 'POST':
        username = user.username
        
        log_activity(
            user=request.user,
            action='DELETE',
            model_name='User',
            object_name=username,
            details=f'کاربر "{username}" حذف شد',
            request=request
        )
        
        user.delete()
        messages.success(request, f'کاربر "{username}" با موفقیت حذف شد!')
        return redirect('products:user_list')
    
    return render(request, 'products/user_confirm_delete.html', {'user': user})

@login_required(login_url='/accounts/login/')
@user_passes_test(is_superuser)
def user_toggle_active(request, user_id):
    """فعال/غیرفعال کردن کاربر"""
    user = get_object_or_404(User, id=user_id)
    
    if request.user.id == user.id:
        messages.error(request, 'شما نمی‌توانید حساب خودتان را غیرفعال کنید!')
        return redirect('products:user_list')
    
    old_status = "فعال" if user.is_active else "غیرفعال"
    user.is_active = not user.is_active
    user.save()
    new_status = "فعال" if user.is_active else "غیرفعال"
    
    log_activity(
        user=request.user,
        action='EDIT',
        model_name='User',
        object_name=user.username,
        details=f'وضعیت کاربر "{user.username}" از {old_status} به {new_status} تغییر کرد',
        request=request
    )
    
    status = "فعال" if user.is_active else "غیرفعال"
    messages.success(request, f'کاربر "{user.username}" {status} شد!')
    return redirect('products:user_list')

# ============================================================
# صفحات عمومی (همه نیاز به لاگین دارند)
# ============================================================

@login_required(login_url='/accounts/login/')
def product_list(request):
    """نمایش لیست تمام محصولات با قابلیت جستجو در ویژگی‌ها"""
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    
    print(f"🔍 جستجو: {query}")
    
    if query:
        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(brand__icontains=query) |
            Q(model__icontains=query) |
            Q(description__icontains=query)
        )
        print(f"   فیلدهای معمولی: {products.count()}")
        
        category_products = Product.objects.filter(
            category__name__icontains=query
        )
        if category_products.exists():
            products = products | category_products
            print(f"   دسته‌بندی: {category_products.count()}")
        
        all_products = Product.objects.all()
        json_product_ids = []
        
        print(f"   بررسی {all_products.count()} محصول برای جستجو...")
        
        for product in all_products:
            if product.attributes:
                for key, value in product.attributes.items():
                    if value and query.lower() in str(value).lower():
                        json_product_ids.append(product.id)
                        print(f"      ✅ پیدا شد در ویژگی: {key} = {value}")
                        break
        
        if json_product_ids:
            json_products = Product.objects.filter(id__in=json_product_ids)
            products = products | json_products
            print(f"   ویژگی‌ها (JSON): {json_products.count()}")
        
        products = products.distinct()
        
    else:
        products = Product.objects.all()
    
    if category_id:
        products = products.filter(category_id=category_id)
    
    categories = Category.objects.all()
    
    print(f"🔍 نتیجه نهایی: {products.count()} محصول")
    
    context = {
        'products': products,
        'query': query,
        'category_id': category_id,
        'categories': categories,
        'can_edit_price': can_edit_price(request.user),
        'can_delete': can_delete_product(request.user),
        'can_manage_categories': can_manage_categories(request.user),
        'is_operator': user_in_group(request.user, 'اپراتور'),
        'is_pricer': user_in_group(request.user, 'کارشناس قیمت'),
        'is_manager': user_in_group(request.user, 'مدیر'),
        'is_superuser': request.user.is_superuser,
    }
    return render(request, 'products/product_list.html', context)

@login_required(login_url='/accounts/login/')
def product_detail(request, product_id):
    """نمایش جزئیات یک محصول"""
    product = get_object_or_404(Product, id=product_id)
    
    context = {
        'product': product,
        'can_edit_price': can_edit_price(request.user),
        'can_delete': can_delete_product(request.user),
        'is_operator': user_in_group(request.user, 'اپراتور'),
    }
    return render(request, 'products/product_detail.html', context)

# ============================================================
# داشبورد
# ============================================================

@login_required(login_url='/accounts/login/')
def dashboard(request):
    """داشبورد مدیریت"""
    categories_count = Category.objects.count()
    products_count = Product.objects.count()
    attributes_count = Attribute.objects.count()
    
    context = {
        'categories_count': categories_count,
        'products_count': products_count,
        'attributes_count': attributes_count,
        'can_manage_users': request.user.is_superuser,
        'can_manage_categories': can_manage_categories(request.user),
        'can_edit_price': can_edit_price(request.user),
        'can_delete': can_delete_product(request.user),
    }
    return render(request, 'products/dashboard.html', context)

# ============================================================
# مدیریت دسته‌بندی‌ها
# ============================================================

@login_required(login_url='/accounts/login/')
def category_list(request):
    """لیست دسته‌بندی‌ها"""
    categories = Category.objects.all()
    return render(request, 'products/category_list.html', {'categories': categories})

@login_required(login_url='/accounts/login/')
def category_create(request):
    """ایجاد دسته‌بندی جدید"""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        if Category.objects.filter(name=name).exists():
            messages.error(request, 'این دسته‌بندی قبلاً وجود دارد!')
        else:
            category = Category.objects.create(name=name, description=description)
            
            log_activity(
                user=request.user,
                action='CREATE',
                model_name='Category',
                object_name=category.name,
                object_id=category.id,
                details=f'دسته‌بندی جدید "{category.name}" ایجاد شد',
                request=request
            )
            
            messages.success(request, f'دسته‌بندی "{name}" با موفقیت ایجاد شد!')
            return redirect('products:category_list')
    
    return render(request, 'products/category_form.html')

@login_required(login_url='/accounts/login/')
def category_edit(request, category_id):
    """ویرایش دسته‌بندی"""
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'POST':
        old_name = category.name
        category.name = request.POST.get('name')
        category.description = request.POST.get('description', '')
        category.save()
        
        log_activity(
            user=request.user,
            action='EDIT',
            model_name='Category',
            object_name=category.name,
            object_id=category.id,
            details=f'دسته‌بندی "{category.name}" ویرایش شد (نام قبلی: {old_name})',
            request=request
        )
        
        messages.success(request, f'دسته‌بندی "{category.name}" با موفقیت ویرایش شد!')
        return redirect('products:category_list')
    
    return render(request, 'products/category_form.html', {'category': category})

@login_required(login_url='/accounts/login/')
def category_delete(request, category_id):
    """حذف دسته‌بندی"""
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'POST':
        category_name = category.name
        
        log_activity(
            user=request.user,
            action='DELETE',
            model_name='Category',
            object_name=category_name,
            object_id=category.id,
            details=f'دسته‌بندی "{category_name}" حذف شد',
            request=request
        )
        
        category.delete()
        messages.success(request, f'دسته‌بندی "{category_name}" با موفقیت حذف شد!')
        return redirect('products:category_list')
    
    return render(request, 'products/category_confirm_delete.html', {'category': category})

# ============================================================
# مدیریت ویژگی‌ها
# ============================================================

@login_required(login_url='/accounts/login/')
def attribute_list(request):
    """لیست ویژگی‌ها"""
    attributes = Attribute.objects.all().select_related('category')
    return render(request, 'products/attribute_list.html', {'attributes': attributes})

@login_required(login_url='/accounts/login/')
def attribute_create(request):
    """ایجاد ویژگی جدید"""
    categories = Category.objects.all()
    
    if request.method == 'POST':
        category_id = request.POST.get('category')
        name = request.POST.get('name')
        attribute_type = request.POST.get('attribute_type')
        options = request.POST.get('options', '')
        is_required = request.POST.get('is_required') == 'on'
        order = request.POST.get('order', 0)
        
        category = get_object_or_404(Category, id=category_id)
        
        attribute = Attribute.objects.create(
            category=category,
            name=name,
            attribute_type=attribute_type,
            options=options,
            is_required=is_required,
            order=order
        )
        
        log_activity(
            user=request.user,
            action='CREATE',
            model_name='Attribute',
            object_name=attribute.name,
            object_id=attribute.id,
            details=f'ویژگی "{name}" برای دسته "{category.name}" ایجاد شد',
            request=request
        )
        
        messages.success(request, f'ویژگی "{name}" با موفقیت ایجاد شد!')
        return redirect('products:attribute_list')
    
    return render(request, 'products/attribute_form.html', {'categories': categories})

@login_required(login_url='/accounts/login/')
def attribute_edit(request, attribute_id):
    """ویرایش ویژگی"""
    attribute = get_object_or_404(Attribute, id=attribute_id)
    categories = Category.objects.all()
    
    if request.method == 'POST':
        old_name = attribute.name
        old_category = attribute.category.name
        attribute.category_id = request.POST.get('category')
        attribute.name = request.POST.get('name')
        attribute.attribute_type = request.POST.get('attribute_type')
        attribute.options = request.POST.get('options', '')
        attribute.is_required = request.POST.get('is_required') == 'on'
        attribute.order = request.POST.get('order', 0)
        attribute.save()
        
        log_activity(
            user=request.user,
            action='EDIT',
            model_name='Attribute',
            object_name=attribute.name,
            object_id=attribute.id,
            details=f'ویژگی "{attribute.name}" ویرایش شد (نام قبلی: {old_name}, دسته: {old_category} → {attribute.category.name})',
            request=request
        )
        
        messages.success(request, f'ویژگی "{attribute.name}" با موفقیت ویرایش شد!')
        return redirect('products:attribute_list')
    
    return render(request, 'products/attribute_form.html', {
        'attribute': attribute,
        'categories': categories
    })

@login_required(login_url='/accounts/login/')
def attribute_delete(request, attribute_id):
    """حذف ویژگی"""
    attribute = get_object_or_404(Attribute, id=attribute_id)
    
    if request.method == 'POST':
        attribute_name = attribute.name
        
        log_activity(
            user=request.user,
            action='DELETE',
            model_name='Attribute',
            object_name=attribute_name,
            object_id=attribute.id,
            details=f'ویژگی "{attribute_name}" حذف شد',
            request=request
        )
        
        attribute.delete()
        messages.success(request, f'ویژگی "{attribute_name}" با موفقیت حذف شد!')
        return redirect('products:attribute_list')
    
    return render(request, 'products/attribute_confirm_delete.html', {'attribute': attribute})

# ============================================================
# مدیریت محصولات
# ============================================================

@login_required(login_url='/accounts/login/')
def custom_logout(request):
    logout(request)
    return redirect('/accounts/login/')

@login_required(login_url='/accounts/login/')
def product_create(request):
    """ایجاد محصول جدید با ویژگی‌های پویا"""
    categories = Category.objects.all()
    selected_category_id = request.GET.get('category') or request.POST.get('category')
    attributes = []
    
    if selected_category_id:
        try:
            category = Category.objects.get(id=selected_category_id)
            attributes = category.attributes.all().order_by('order')
        except:
            pass
    
    if request.method == 'POST':
        category_id = request.POST.get('category')
        name = request.POST.get('name')
        brand = request.POST.get('brand')
        model = request.POST.get('model', '')
        price = request.POST.get('price', '')
        description = request.POST.get('description', '')
        image = request.FILES.get('image')
        datasheet = request.FILES.get('datasheet')
        
        category = get_object_or_404(Category, id=category_id)
        
        attributes_dict = {}
        for attr in category.attributes.all():
            value = request.POST.get(f'attr_{attr.id}', '')
            if value:
                attributes_dict[attr.name] = value
        
        product = Product.objects.create(
            category=category,
            name=name,
            brand=brand,
            model=model,
            price=price,
            description=description,
            attributes=attributes_dict,
            image=image,
            datasheet=datasheet
        )
        
        messages.success(request, f'محصول "{product.name}" با موفقیت ایجاد شد!')
        return redirect('products:product_detail', product_id=product.id)
    
    context = {
        'categories': categories,
        'selected_category_id': selected_category_id,
        'attributes': attributes,
    }
    return render(request, 'products/product_form.html', context)

@login_required(login_url='/accounts/login/')
def product_edit(request, product_id):
    """ویرایش محصول"""
    product = get_object_or_404(Product, id=product_id)
    categories = Category.objects.all()
    attributes = product.category.attributes.all().order_by('order')
    
    if request.method == 'POST':
        old_name = product.name
        old_price = product.price
        
        product.category_id = request.POST.get('category')
        product.name = request.POST.get('name')
        product.brand = request.POST.get('brand')
        product.model = request.POST.get('model', '')
        product.description = request.POST.get('description', '')
        
        if can_edit_price(request.user):
            product.price = request.POST.get('price', '')
        
        if request.FILES.get('image'):
            product.image = request.FILES.get('image')
        if request.FILES.get('datasheet'):
            product.datasheet = request.FILES.get('datasheet')
        
        attributes_dict = {}
        for attr in product.category.attributes.all():
            value = request.POST.get(f'attr_{attr.id}', '')
            if value:
                attributes_dict[attr.name] = value
        product.attributes = attributes_dict
        
        product.save()
        
        details = f'محصول "{product.name}" ویرایش شد'
        if old_name != product.name:
            details += f' (نام قبلی: {old_name})'
        if old_price != product.price and can_edit_price(request.user):
            details += f' (قیمت قبلی: {old_price} → {product.price})'
        
        log_activity(
            user=request.user,
            action='EDIT',
            model_name='Product',
            object_name=product.name,
            object_id=product.id,
            details=details,
            request=request
        )
        
        messages.success(request, f'محصول "{product.name}" با موفقیت ویرایش شد!')
        return redirect('products:product_detail', product_id=product.id)
    
    context = {
        'product': product,
        'categories': categories,
        'attributes': attributes,
        'is_edit': True,
        'can_edit_price': can_edit_price(request.user),
        'can_delete': can_delete_product(request.user),
        'is_operator': user_in_group(request.user, 'اپراتور'),
    }
    return render(request, 'products/product_form.html', context)

@login_required(login_url='/accounts/login/')
def product_delete(request, product_id):
    """حذف محصول (فقط مدیر و سوپر یوزر)"""
    if not can_delete_product(request.user):
        messages.error(request, 'شما دسترسی کافی برای حذف محصول را ندارید!')
        return redirect('products:product_list')
    
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        product_name = product.name
        
        log_activity(
            user=request.user,
            action='DELETE',
            model_name='Product',
            object_name=product_name,
            object_id=product.id,
            details=f'محصول "{product_name}" حذف شد',
            request=request
        )
        
        product.delete()
        messages.success(request, f'محصول "{product_name}" با موفقیت حذف شد!')
        return redirect('products:product_list')
    
    return render(request, 'products/product_confirm_delete.html', {'product': product})

# ============================================================
# نمایش لاگ فعالیت‌ها (فقط سوپر یوزر)
# ============================================================

@login_required(login_url='/accounts/login/')
@user_passes_test(is_superuser)
def activity_log_list(request):
    """نمایش لیست فعالیت‌ها (فقط سوپر یوزر)"""
    from .models import ActivityLog
    
    logs = ActivityLog.objects.all().select_related('user')
    
    action_filter = request.GET.get('action')
    if action_filter:
        logs = logs.filter(action=action_filter)
    
    user_filter = request.GET.get('user')
    if user_filter:
        logs = logs.filter(user__username__icontains=user_filter)
    
    date_filter = request.GET.get('date')
    if date_filter:
        logs = logs.filter(timestamp__date=date_filter)
    
    context = {
        'logs': logs,
        'action_choices': ActivityLog.ACTION_TYPES,
    }
    return render(request, 'products/activity_log_list.html', context)

# ============================================================
# مدیریت وظایف (فقط مدیر و سوپر یوزر)
# ============================================================

@login_required(login_url='/accounts/login/')
def task_list(request):
    user = request.user
    customer_filter = request.GET.get('customer')  # ← اضافه کنید
    
    if user.is_superuser or user_in_group(user, 'مدیر'):
        tasks = Task.objects.all().select_related('assigned_to', 'assigned_by', 'customer')
        if customer_filter:
            tasks = tasks.filter(customer_id=customer_filter)
    else:
        tasks = Task.objects.filter(assigned_to=user).select_related('assigned_by', 'customer')
        if customer_filter:
            tasks = tasks.filter(customer_id=customer_filter)
    
    customers = Customer.objects.all()  # ← برای فیلتر
    
    context = {
        'tasks': tasks,
        'is_manager': user.is_superuser or user_in_group(user, 'مدیر'),
        'customers': customers,  # ← اضافه کنید
    }
    return render(request, 'products/task_list.html', context)

@login_required(login_url='/accounts/login/')
def task_create(request):
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای این کار ندارید!')
        return redirect('products:dashboard')
    
    experts = User.objects.filter(groups__name='کارشناس قیمت')
    customers = Customer.objects.all()
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        assigned_to_id = request.POST.get('assigned_to')
        customer_id = request.POST.get('customer')
        deadline = request.POST.get('deadline')
        file = request.FILES.get('file')
        
        if not all([title, description, assigned_to_id, deadline]):
            messages.error(request, 'لطفاً همه فیلدهای اجباری را پر کنید!')
        else:
            assigned_to = get_object_or_404(User, id=assigned_to_id)
            
            # ===== مشتری =====
            customer = None
            if customer_id:
                customer = get_object_or_404(Customer, id=customer_id)
            
            task = Task.objects.create(
                title=title,
                description=description,
                assigned_to=assigned_to,
                assigned_by=request.user,
                customer=customer,
                deadline=deadline,
                file=file
            )
            
            # ایجاد اعلان برای کارشناس
            create_notification(
                user=assigned_to,
                sender=request.user,
                notification_type='task_new',
                title=f'وظیفه جدید: {title}',
                message=f'مدیر {request.user.get_full_name()} یک وظیفه جدید برای شما ایجاد کرد.' + 
                        (f' (مشتری: {customer.name})' if customer else ''),
                link=f'/tasks/{task.id}/'
            )
            
            log_activity(
                user=request.user,
                action='CREATE',
                model_name='Task',
                object_name=task.title,
                object_id=task.id,
                details=f'وظیفه "{task.title}" برای {assigned_to.username} ایجاد شد' + 
                        (f' (مشتری: {customer.name})' if customer else ''),
                request=request
            )
            
            messages.success(request, f'وظیفه "{title}" با موفقیت ایجاد شد!')
            return redirect('products:task_list')
    
    context = {
        'experts': experts,
        'customers': customers,
    }
    return render(request, 'products/task_form.html', context)

@login_required(login_url='/accounts/login/')
def task_detail(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    user = request.user
    if request.GET.get('mark_read') == 'true':
        Notification.objects.filter(
            user=user,
            link__contains=f'/tasks/{task.id}/',
            is_read=False
        ).update(is_read=True)
    if not (user.is_superuser or user_in_group(user, 'مدیر') or task.assigned_to == user):
        messages.error(request, 'شما دسترسی به این وظیفه را ندارید!')
        return redirect('products:task_list')

    if task.assigned_to == user or user.is_superuser or user_in_group(user, 'مدیر'):
        if not task.is_viewed:
            task.is_viewed = True
            task.save()
    Notification.objects.filter(
        user=user,
        link__contains=f'/tasks/{task.id}/',
        is_read=False
    ).update(is_read=True)

    feedbacks = task.feedbacks.all().select_related('user')
    
    if request.method == 'POST':
        description = request.POST.get('feedback_description')
        file = request.FILES.get('feedback_file')
        
        if description:
            feedback = TaskFeedback.objects.create(
                task=task,
                user=user,
                description=description,
                file=file
            )
            
            status = request.POST.get('status')
            if status in ['in_progress', 'done']:
                task.status = status
                task.save()
            
            # ===== ایجاد اعلان برای مدیر =====
            if user == task.assigned_to:
                create_notification(
                    user=task.assigned_by,
                    sender=user,
                    notification_type='task_feedback',
                    title=f'فیدبک جدید برای "{task.title}"',
                    message=f'کارشناس {user.get_full_name()} برای وظیفه "{task.title}" فیدبک ارسال کرد.',
                    link=f'/tasks/{task.id}/'
                )
            
            messages.success(request, 'فیدبک شما با موفقیت ارسال شد!')
            return redirect('products:task_detail', task_id=task.id)
    
    context = {
        'task': task,
        'feedbacks': feedbacks,
        'is_manager': user.is_superuser or user_in_group(user, 'مدیر'),
        'is_expert': user == task.assigned_to,
    }
    return render(request, 'products/task_detail.html', context)

@login_required(login_url='/accounts/login/')
def task_update_status(request, task_id):
    """تغییر وضعیت وظیفه (فقط مدیر)"""
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای این کار ندارید!')
        return redirect('products:task_list')
    
    task = get_object_or_404(Task, id=task_id)
    
    if request.method == 'POST':
        status = request.POST.get('status')
        if status in ['pending', 'in_progress', 'done', 'rejected']:
            task.status = status
            task.save()
            messages.success(request, f'وضعیت وظیفه "{task.title}" تغییر کرد!')
    
    return redirect('products:task_detail', task_id=task.id)


@login_required(login_url='/accounts/login/')
def task_reminder(request, task_id):
    """ارسال یادآوری/پیگیری مجدد برای Task (فقط مدیر)"""
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای این کار ندارید!')
        return redirect('products:task_list')
    
    task = get_object_or_404(Task, id=task_id)
    
    if request.method == 'POST':
        message = request.POST.get('message', '').strip()
        file = request.FILES.get('file')

        
        if not message:
            messages.error(request, 'لطفاً پیام یادآوری را وارد کنید!')
            return redirect('products:task_detail', task_id=task.id)
        
        # ایجاد یادآوری
        reminder = TaskReminder.objects.create(
            task=task,
            sent_by=request.user,
            message=message,
            file=file

        )
        
        # ===== ایجاد اعلان برای کارشناس =====
        create_notification(
            user=task.assigned_to,
            sender=request.user,
            notification_type='task_reminder',
            title=f'🔔 پیگیری مجدد: {task.title}',
            message=f'مدیر {request.user.get_full_name()} درخواست پیگیری مجدد برای وظیفه "{task.title}" ارسال کرد: {message}',
            link=f'/tasks/{task.id}/'
        )
        
        # ثبت لاگ
        log_activity(
            user=request.user,
            action='CREATE',
            model_name='TaskReminder',
            object_name=task.title,
            object_id=task.id,
            details=f'یادآوری برای وظیفه "{task.title}" به {task.assigned_to.username} ارسال شد',
            request=request
        )
        
        messages.success(request, f'یادآوری با موفقیت برای {task.assigned_to.username} ارسال شد!')
        return redirect('products:task_detail', task_id=task.id)
    
    return redirect('products:task_detail', task_id=task.id)




@login_required(login_url='/accounts/login/')
def feedback_reply(request, feedback_id):
    """پاسخ به فیدبک (فقط مدیر)"""
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای این کار ندارید!')
        return redirect('products:dashboard')
    
    feedback = get_object_or_404(TaskFeedback, id=feedback_id)
    task = feedback.task
    
    if request.method == 'POST':
        description = request.POST.get('description', '').strip()
        file = request.FILES.get('file')
        
        if not description:
            messages.error(request, 'لطفاً متن پاسخ را وارد کنید!')
            return redirect('products:task_detail', task_id=task.id)
        
        # ایجاد پاسخ
        reply = FeedbackReply.objects.create(
            feedback=feedback,
            user=request.user,
            description=description,
            file=file
        )
        
        # ===== ایجاد اعلان برای کارشناس =====
        create_notification(
            user=feedback.user,  # کارشناسی که فیدبک داده
            sender=request.user,
            notification_type='feedback_reply',
            title=f'💬 پاسخ به فیدبک شما',
            message=f'مدیر {request.user.get_full_name()} به فیدبک شما در Task "{task.title}" پاسخ داد.',
            link=f'/tasks/{task.id}/'
        )
        
        # ثبت لاگ
        log_activity(
            user=request.user,
            action='CREATE',
            model_name='FeedbackReply',
            object_name=task.title,
            object_id=task.id,
            details=f'پاسخ به فیدبک در Task "{task.title}" ارسال شد',
            request=request
        )
        
        messages.success(request, 'پاسخ شما با موفقیت ارسال شد!')
        return redirect('products:task_detail', task_id=task.id)
    
    return redirect('products:task_detail', task_id=task.id)



@login_required(login_url='/accounts/login/')
def task_chat(request, task_id):
    """صفحه چت Task"""
    task = get_object_or_404(Task, id=task_id)
    user = request.user
    
    # بررسی دسترسی
    if not (user.is_superuser or user_in_group(user, 'مدیر') or task.assigned_to == user):
        messages.error(request, 'شما دسترسی به این وظیفه را ندارید!')
        return redirect('products:task_list')
    
    # نشانه‌گذاری به عنوان دیده شده
    if task.assigned_to == user and not task.is_viewed:
        task.is_viewed = True
        task.save()
    
    # دریافت پیام‌های چت
    chat_messages = task.chat_messages.all()
    
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        file = request.FILES.get('file')
        message_type = request.POST.get('message_type', 'reply')
        
        if not text:
            messages.error(request, 'لطفاً متن پیام را وارد کنید!')
            return redirect('products:task_chat', task_id=task.id)
        
        # ایجاد پیام چت
        chat_msg = ChatMessage.objects.create(
            task=task,
            user=user,
            message_type=message_type,
            text=text,
            file=file
        )
        
        # ===== ایجاد اعلان =====
        if user.is_superuser or user_in_group(user, 'مدیر'):
            recipient = task.assigned_to
            notif_title = f'💬 پیام جدید در Task: {task.title}'
            notif_type = 'task_reply'
        else:
            recipient = task.assigned_by
            notif_title = f'💬 فیدبک جدید در Task: {task.title}'
            notif_type = 'task_feedback'
        
        create_notification(
            user=recipient,
            sender=user,
            notification_type=notif_type,
            title=notif_title,
            message=f'{user.get_full_name()}: {text[:50]}...',
            link=f'/tasks/{task.id}/chat/'
        )
        
        # ثبت لاگ
        log_activity(
            user=user,
            action='CREATE',
            model_name='ChatMessage',
            object_name=task.title,
            object_id=task.id,
            details=f'پیام در Task "{task.title}" ارسال شد: {text[:30]}...',
            request=request
        )
        
        messages.success(request, 'پیام با موفقیت ارسال شد!')
        return redirect('products:task_chat', task_id=task.id)
    
    context = {
        'task': task,
        'chat_messages': chat_messages,
        'is_manager': user.is_superuser or user_in_group(user, 'مدیر'),
        'is_expert': user == task.assigned_to,
    }
    return render(request, 'products/task_chat.html', context)



# ============================================================
# مدیریت مشتریان (فقط مدیر و سوپر یوزر)
# ============================================================

@login_required(login_url='/accounts/login/')
def customer_list(request):
    """لیست مشتریان"""
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای مشاهده این بخش را ندارید!')
        return redirect('products:dashboard')
    
    customers = Customer.objects.all()
    return render(request, 'products/customer_list.html', {'customers': customers})

@login_required(login_url='/accounts/login/')
def customer_create(request):
    """ایجاد مشتری جدید"""
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای این کار را ندارید!')
        return redirect('products:dashboard')
    
    if request.method == 'POST':
        code = request.POST.get('code')
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        if not name:
            messages.error(request, 'نام مشتری الزامی است!')
        else:
            customer = Customer.objects.create(
                code=code,
                name=name,
                description=description
            )
            log_activity(
                user=request.user,
                action='CREATE',
                model_name='Customer',
                object_name=customer.name,
                object_id=customer.id,
                details=f'مشتری جدید "{customer.name}" ایجاد شد',
                request=request
            )
            messages.success(request, f'مشتری "{name}" با موفقیت ایجاد شد!')
            return redirect('products:customer_list')
    
    return render(request, 'products/customer_form.html')

@login_required(login_url='/accounts/login/')
def customer_edit(request, customer_id):
    """ویرایش مشتری"""
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای این کار را ندارید!')
        return redirect('products:dashboard')
    
    customer = get_object_or_404(Customer, id=customer_id)
    
    if request.method == 'POST':
        customer.code = request.POST.get('code')
        customer.name = request.POST.get('name')
        customer.description = request.POST.get('description', '')
        customer.save()
        
        log_activity(
            user=request.user,
            action='EDIT',
            model_name='Customer',
            object_name=customer.name,
            object_id=customer.id,
            details=f'مشتری "{customer.name}" ویرایش شد',
            request=request
        )
        messages.success(request, f'مشتری "{customer.name}" با موفقیت ویرایش شد!')
        return redirect('products:customer_list')
    
    return render(request, 'products/customer_form.html', {'customer': customer})

@login_required(login_url='/accounts/login/')
def customer_delete(request, customer_id):
    """حذف مشتری"""
    if not (request.user.is_superuser or user_in_group(request.user, 'مدیر')):
        messages.error(request, 'شما دسترسی کافی برای این کار را ندارید!')
        return redirect('products:dashboard')
    
    customer = get_object_or_404(Customer, id=customer_id)
    
    if request.method == 'POST':
        customer_name = customer.name
        customer.delete()
        log_activity(
            user=request.user,
            action='DELETE',
            model_name='Customer',
            object_name=customer_name,
            object_id=customer_id,
            details=f'مشتری "{customer_name}" حذف شد',
            request=request
        )
        messages.success(request, f'مشتری "{customer_name}" با موفقیت حذف شد!')
        return redirect('products:customer_list')
    
    return render(request, 'products/customer_confirm_delete.html', {'customer': customer})

# ============================================================
# اعلان‌ها (Toast Notifications)
# ============================================================

@login_required(login_url='/accounts/login/')
def get_unread_notifications(request):
    """دریافت اعلان‌های نخوانده (برای AJAX)"""
    # دریافت اعلان‌های نخوانده
    notifications = Notification.objects.filter(user=request.user, is_read=False).order_by('-created_at')
    
    # تبدیل به لیست JSON
    new_notifs = []
    for notif in notifications[:10]:  # حداکثر ۱۰ اعلان جدید
        new_notifs.append({
            'id': notif.id,
            'title': notif.title,
            'message': notif.message,
            'link': notif.link,
            'created_at': notif.created_at.strftime('%H:%M')
        })
    
    return JsonResponse({
        'unread_count': notifications.count(),
        'new_notifications': new_notifs,
    })