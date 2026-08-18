from django.contrib import admin
from django import forms
from .models import Category, Attribute, Product

# ========== فرم داینامیک برای محصولات ==========
class ProductAdminForm(forms.ModelForm):
    """فرمی که ویژگی‌های پویا را به صورت خودکار نمایش میدهد"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.instance and self.instance.pk:
            category = self.instance.category
            if category:
                for attr in category.attributes.all():
                    field_name = f"attr_{attr.id}"
                    current_value = self.instance.attributes.get(attr.name, '')
                    
                    if attr.attribute_type == 'text':
                        self.fields[field_name] = forms.CharField(
                            label=attr.name,
                            required=attr.is_required,
                            initial=current_value,
                            widget=forms.TextInput(attrs={'class': 'form-control'})
                        )
                    elif attr.attribute_type == 'number':
                        self.fields[field_name] = forms.FloatField(
                            label=attr.name,
                            required=attr.is_required,
                            initial=current_value,
                            widget=forms.NumberInput(attrs={'class': 'form-control'})
                        )
                    elif attr.attribute_type == 'boolean':
                        self.fields[field_name] = forms.BooleanField(
                            label=attr.name,
                            required=False,
                            initial=current_value == 'True' or current_value is True,
                            widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
                        )
                    elif attr.attribute_type == 'select':
                        choices = [(opt.strip(), opt.strip()) for opt in attr.options.split(',') if opt.strip()]
                        self.fields[field_name] = forms.ChoiceField(
                            label=attr.name,
                            required=attr.is_required,
                            choices=choices,
                            initial=current_value,
                            widget=forms.Select(attrs={'class': 'form-select'})
                        )
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        attributes_dict = {}
        if instance.category:
            for attr in instance.category.attributes.all():
                field_name = f"attr_{attr.id}"
                if field_name in self.cleaned_data:
                    value = self.cleaned_data[field_name]
                    if isinstance(value, bool):
                        value = 'بله' if value else 'خیر'
                    attributes_dict[attr.name] = value
        
        instance.attributes = attributes_dict
        
        if commit:
            instance.save()
        return instance


# ========== تنظیمات ادمین ==========
class AttributeInline(admin.TabularInline):
    model = Attribute
    extra = 3
    fields = ['name', 'attribute_type', 'options', 'is_required', 'order']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']
    inlines = [AttributeInline]


@admin.register(Attribute)
class AttributeAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'attribute_type', 'is_required']
    list_filter = ['category', 'attribute_type', 'is_required']
    search_fields = ['name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ['name', 'brand', 'category', 'price', 'created_at']
    list_filter = ['category', 'brand']
    search_fields = ['name', 'brand', 'model', 'description']
    
    def get_fieldsets(self, request, obj=None):
        """فیلدست را داینامیک میکنیم"""
        fieldsets = (
            ('اطلاعات پایه', {
                'fields': ('category', 'name', 'brand', 'model')
            }),
            ('فایل‌ها و تصاویر', {
                'fields': ('image', 'datasheet')
            }),
            ('قیمت و توضیحات', {
                'fields': ('price', 'description')
            }),
        )
        
        category_id = None
        if obj and obj.category_id:
            category_id = obj.category_id
        elif request.POST and 'category' in request.POST:
            category_id = request.POST.get('category')
        
        if category_id:
            try:
                category = Category.objects.get(id=category_id)
                attr_fields = [f"attr_{attr.id}" for attr in category.attributes.all()]
                if attr_fields:
                    fieldsets = (
                        ('اطلاعات پایه', {
                            'fields': ('category', 'name', 'brand', 'model')
                        }),
                        ('ویژگی‌های اختصاصی', {
                            'fields': tuple(attr_fields),
                            'description': 'ویژگی‌های اختصاصی بر اساس دسته‌بندی انتخاب شده'
                        }),
                        ('فایل‌ها و تصاویر', {
                            'fields': ('image', 'datasheet')
                        }),
                        ('قیمت و توضیحات', {
                            'fields': ('price', 'description')
                        }),
                    )
            except:
                pass
        
        return fieldsets