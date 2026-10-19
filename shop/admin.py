from pathlib import Path
from django import forms
from django.contrib import admin, messages
from django.urls import path, reverse
from django.shortcuts import get_object_or_404, redirect
from django.http import FileResponse, HttpResponseNotAllowed
from django.template.response import TemplateResponse
from django.utils.html import format_html_join
from .models import Publication, PublicationSettings
from .publications import request_publication, PublicationError, configuration, local_file
from django.utils.html import format_html
from .models import Category, Banner, Brand, Product, ProductSize, ProductMedia, Contact, SiteSettings, VIDEO_EXTENSIONS

admin.site.site_header = 'SHUKHRAT COLLECTION — управление магазином'
admin.site.site_title = 'Админ-панель SHUKHRAT'
admin.site.index_title = 'Каталог, оформление и настройки'

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True
class MultipleFileField(forms.FileField):
    widget = MultipleFileInput
    def clean(self, data, initial=None):
        return [super(MultipleFileField,self).clean(item,initial) for item in (data if isinstance(data,(list,tuple)) else [data]) if item]
class ProductForm(forms.ModelForm):
    publish_telegram = forms.BooleanField(label='Опубликовать в Telegram-группе',required=False,help_text='Создать пост после сохранения товара. Без подключённого бота пост будет ждать настройки.')
    prepare_whatsapp = forms.BooleanField(label='Подготовить для WhatsApp-группы',required=False,help_text='Подготовить текст и медиа. Вы отправите их в группу вручную.')
    repeat_publication = forms.BooleanField(label='Повторная публикация',required=False,help_text='Создать новый пост, если товар уже публиковался. Без этой галочки дубликат не отправится.')

    upload_media = MultipleFileField(label='Добавить несколько фото и видео', required=False, help_text='Выберите сразу несколько файлов. Фото: JPG, PNG, WEBP, GIF, AVIF. Видео: MP4, WEBM, MOV. До 150 МБ на файл. Фото оптимизируются до WebP, максимум 2000 px; видео до MP4, максимум 1920 px при наличии FFmpeg. Если файл не уменьшился или обработка не удалась, сохраняется оригинал. Порядок меняется ниже.')
    class Meta:
        model=Product; fields='__all__'; labels={'is_active':'Опубликовать на сайте'}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['price'].required=False
        if 'old_price' in self.fields:
            self.fields['old_price'].widget.attrs['readonly']=True
            self.fields['old_price'].help_text='Заполняется автоматически: текущая цена / 0,82, чтобы скидка составляла 18%.'
        for name in ['purchase_cost','delivery_cost','promotion_cost','commission_percent','profit_multiplier']:
            if name in self.fields:self.fields[name].required=False
    def clean(self):
        cleaned=super().clean()
        for name,default in [('purchase_cost',0),('delivery_cost',0),('promotion_cost',0),('commission_percent',10),('profit_multiplier',1)]:
            if name in self.fields and cleaned.get(name) in (None,'') and name not in self.errors:cleaned[name]=default
        if cleaned.get('auto_price'):
            required=['purchase_cost','delivery_cost','promotion_cost','commission_percent','profit_multiplier']
            if not any(name in self.errors for name in required):
                from .pricing import calculate_price
                cleaned['price']=calculate_price(*(cleaned[name] for name in required))['price']
                if cleaned['purchase_cost']<=0:self.add_error('purchase_cost','Укажите закупочную цену больше нуля.')
        elif cleaned.get('price') is None:self.add_error('price','Укажите цену или включите автоматический расчёт.')
        if 'old_price' in self.fields:
            from .pricing import old_price_for_discount
            cleaned['old_price']=old_price_for_discount(cleaned.get('price')) if cleaned.get('show_discount') else None
        if (cleaned.get('publish_telegram') or cleaned.get('prepare_whatsapp')) and not cleaned.get('is_active'):
            raise forms.ValidationError('Для публикации в группах включите «Опубликовать на сайте».')
        return cleaned
    def clean_upload_media(self):
        files=self.cleaned_data.get('upload_media',[])
        for file in files:
            kind='video' if Path(file.name).suffix.lower().lstrip('.') in VIDEO_EXTENSIONS else 'image'
            media=ProductMedia(product=self.instance,kind=kind,file=file)
            media.full_clean(exclude=['product'])
        return files
class SizeInline(admin.TabularInline):
    model=ProductSize; extra=1
class MediaInline(admin.TabularInline):
    model=ProductMedia; extra=0; fields=['preview','kind','file','url','poster','alt','position','is_active']; readonly_fields=['preview']
    def preview(self,obj):
        if not obj.pk: return '—'
        src=obj.file.url if obj.file else obj.url
        if obj.kind=='image': return format_html('<img src="{}" alt="" style="width:70px;height:70px;object-fit:contain">',src)
        return '▶ Видео'
    preview.short_description='Просмотр'
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form=ProductForm; inlines=[SizeInline,MediaInline]
    list_display=['sku','name','brand','category','price','in_stock','is_active','position','updated_at']
    list_editable=['price','in_stock','is_active','position']
    list_filter=['is_active','in_stock','is_demo','category','brand','gender','condition','fit']
    search_fields=['sku','name','brand__name','color']; autocomplete_fields=['category','brand']
    readonly_fields=['sku','updated_at','publication_status','automatic_discount','pricing_summary']
    fieldsets=[('Товар',{'fields':['sku','name','category','brand','price','show_discount','old_price','automatic_discount','subtitle','description']}),('Расчёт цены и прибыли',{'fields':['auto_price','purchase_cost','delivery_cost','promotion_cost','commission_percent','profit_multiplier','pricing_summary'],'description':'Себестоимость = закупка + доставка + расходы на просмотры на одну единицу. Чистая прибыль = закупочная цена × множитель (1 = заработать столько же, сколько стоил сам товар). Цена = (себестоимость + прибыль) / (1 − комиссия / 100). Округление вверх до рубля.'}),('Характеристики',{'fields':['color','material','composition','dimensions','gender','season','condition','fit','size_system','measurements_verified']}),('Наличие и оформление',{'fields':['in_stock','position','badge','is_demo']}),('Где опубликовать товар',{'fields':['is_active','publish_telegram','prepare_whatsapp','repeat_publication','publication_status'],'description':'Сайт публикуется сразу. Telegram отправляется подключённым ботом через очередь. WhatsApp — подготовка для ручной отправки в группу. Галочки отправки действуют только на это сохранение.'}),('Загрузить фото и видео',{'fields':['upload_media']}),('Служебное',{'fields':['updated_at'],'classes':['collapse']})]
    class Media:
        js=['shop/product-profiles.js','shop/pricing.js']
        css={'all':['shop/product-profiles.css']}
    def get_urls(self):
        return [path('category-profiles/',self.admin_site.admin_view(self.category_profiles),name='shop_product_category_profiles')]+super().get_urls()
    def category_profiles(self,request):
        from django.http import JsonResponse
        from django.core.exceptions import PermissionDenied
        if not (self.has_add_permission(request) or self.has_change_permission(request)):raise PermissionDenied
        return JsonResponse({str(c.pk):c.effective_type for c in Category.objects.select_related('parent')})
    @admin.display(description='Итог расчёта')
    def pricing_summary(self,obj):
        if not obj.pk:return format_html('<div id="pricing-preview">Введите расходы для расчёта.</div>')
        data=obj.pricing
        return format_html('<div id="pricing-preview">Себестоимость: {} ₽ · Цена: {} ₽ · Комиссия: {} ₽ · Чистая прибыль: {} ₽</div>',data['cost'],data['price'],data['commission'],data['profit'])
    @admin.display(description='Скидка автоматически')
    def automatic_discount(self,obj):
        return format_html('<span id="automatic-discount-preview">−18% · старая цена заполняется автоматически при сохранении.</span>')
    def save_model(self,request,obj,form,change):
        from .pricing import old_price_for_discount
        if obj.auto_price:obj.price=obj.pricing['price']
        obj.old_price=old_price_for_discount(obj.price) if obj.show_discount else None
        super().save_model(request,obj,form,change)
    def save_related(self,request,form,formsets,change):
        super().save_related(request,form,formsets,change)
        position=form.instance.media.order_by('-position').values_list('position',flat=True).first() or 0
        for offset,file in enumerate(form.cleaned_data.get('upload_media',[]),1):
            kind='video' if Path(file.name).suffix.lower().lstrip('.') in VIDEO_EXTENSIONS else 'image'
            ProductMedia.objects.create(product=form.instance,kind=kind,file=file,position=position+offset,alt=Path(file.name).stem)
        for field,channel in [('publish_telegram','telegram'),('prepare_whatsapp','whatsapp')]:
            if not form.cleaned_data.get(field):continue
            try:
                publication,created=request_publication(form.instance,channel,repeat=form.cleaned_data.get('repeat_publication',False))
                if channel=='telegram' and publication.status in ['waiting','queued']:
                    from django.conf import settings
                    from django.db import transaction
                    from .publications import dispatch_admin_publication
                    if settings.IS_VERCEL:
                        transaction.on_commit(lambda pk=publication.pk:dispatch_admin_publication(pk,request,self))
                self.message_user(request,f'{publication.get_channel_display()}: {publication.get_status_display()}.',messages.SUCCESS if created else messages.INFO)
            except PublicationError as error:self.message_user(request,str(error),messages.ERROR)
    @admin.display(description='Статусы и предпросмотр')
    def publication_status(self,obj):
        if not obj.pk:return 'Статусы появятся после сохранения. После подготовки WhatsApp откроется предпросмотр.'
        items=list(obj.publications.all())
        if not items:return 'Публикаций пока нет.'
        return format_html_join('', '<p><b>{}</b>: {} — <a href="{}">Открыть пост</a></p>',[(item.get_channel_display(),item.get_status_display(),reverse('admin:shop_publication_preview',args=[item.pk])) for item in items])
    def response_add(self,request,obj,post_url_continue=None):
        if request.POST.get('prepare_whatsapp') and not request.POST.get('_addanother'):
            publication=obj.publications.filter(channel='whatsapp').first()
            if publication:return redirect('admin:shop_publication_preview',publication.pk)
        return super().response_add(request,obj,post_url_continue)
    def response_change(self,request,obj):
        if request.POST.get('prepare_whatsapp') and not request.POST.get('_addanother'):
            publication=obj.publications.filter(channel='whatsapp').first()
            if publication:return redirect('admin:shop_publication_preview',publication.pk)
        return super().response_change(request,obj)


class BannerInline(admin.StackedInline):
    model=Banner; extra=0; max_num=1
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display=['name','parent','slug','is_active','position']; list_editable=['is_active','position']; list_filter=['parent','is_active']; search_fields=['name','slug']; prepopulated_fields={'slug':['name']}; inlines=[BannerInline]
@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display=['category','heading','button']; search_fields=['category__name','title']
@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display=['name','is_active','position']; list_editable=['is_active','position']; search_fields=['name']
@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    exclude=['order_url']
    list_display=['label','channel','url','email','is_active','position']; list_editable=['is_active','position']
@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets=[('Кнопки заказа',{'fields':['primary_order_method'],'description':'Площадки, тексты кнопок, общие ссылки и порядок настраиваются в разделе «Способы заказа».'}),('Название и логотипы',{'fields':['name','logo','wordmark','favicon','footer_text']}),('Верхняя строка',{'fields':['announcement','announcement_note']}),('О магазине',{'fields':['about_eyebrow','about_title','about_text','about_image','about_caption']}),('Социальные сети',{'fields':['social_title','social_text']}),('Блок связи',{'fields':['contact_title','contact_text']}),('Условия и размеры',{'fields':['delivery_text','returns_text','size_help']}),('Заставка',{'fields':['intro_enabled','intro_once']})]
    def has_add_permission(self,request): return not SiteSettings.objects.exists()
    def has_delete_permission(self,request,obj=None): return False

from .models import ProductAttribute, Benefit
class AttributeInline(admin.TabularInline):
    model=ProductAttribute; extra=0
ProductAdmin.inlines=[SizeInline,MediaInline,AttributeInline]
@admin.register(Benefit)
class BenefitAdmin(admin.ModelAdmin):
    list_display=['text','icon','is_active','position']; list_editable=['icon','is_active','position']

@admin.register(PublicationSettings)
class PublicationSettingsAdmin(admin.ModelAdmin):
    fields=['telegram_enabled','telegram_chat_id','public_site_url','connection_status']
    readonly_fields=['connection_status']
    @admin.display(description='Подключение бота')
    def connection_status(self,obj):
        _,token,ready=configuration()
        return 'Бот настроен. Отправка выполняется обработчиком очереди.' if ready else 'Отправка пока не подключена. Укажите ID группы, включите отправку и добавьте TELEGRAM_BOT_TOKEN в локальный .env. Токен на сайте не показывается. Ссылка-приглашение группы не заменяет её ID.'
    def has_add_permission(self,request):return not PublicationSettings.objects.exists()
    def has_delete_permission(self,request,obj=None):return False

@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display=['product','channel','status','target','sent_at','updated_at','preview_link']
    list_filter=['channel','status'];search_fields=['product__sku','product__name'];actions=['retry_errors']
    readonly_fields=['product','channel','status','text','media_snapshot','target','message_ids','error','created_at','updated_at','sent_at','preview_link']
    def has_add_permission(self,request):return False
    def has_delete_permission(self,request,obj=None):return False
    @admin.display(description='Пост')
    def preview_link(self,obj):return format_html('<a href="{}">Предпросмотр</a>',reverse('admin:shop_publication_preview',args=[obj.pk]))
    def get_urls(self):
        return [path('<int:pk>/preview/',self.admin_site.admin_view(self.preview),name='shop_publication_preview'),path('<int:pk>/download/',self.admin_site.admin_view(self.download),name='shop_publication_download'),path('<int:pk>/confirm/',self.admin_site.admin_view(self.confirm_manual),name='shop_publication_confirm')]+super().get_urls()
    def permitted(self,request,pk,change=False):
        from django.core.exceptions import PermissionDenied
        obj=get_object_or_404(Publication.objects.select_related('product'),pk=pk)
        if not (self.has_change_permission(request,obj) if change else self.has_view_permission(request,obj)):raise PermissionDenied
        return obj
    def preview(self,request,pk):
        obj=self.permitted(request,pk)
        contact=Contact.objects.filter(channel=obj.channel,is_active=True).first()
        valid_media=[item for item in obj.media_snapshot if item['src'].startswith(('/media/','/assets/','https://'))]
        context={**self.admin_site.each_context(request),'title':'Предпросмотр публикации','publication':obj,'media_items':valid_media,'group_url':contact.url if contact else '', 'opts':self.model._meta,'can_confirm':obj.channel=='whatsapp' and obj.status=='manual' and self.has_change_permission(request,obj)}
        return TemplateResponse(request,'admin/shop/publication_preview.html',context)
    def download(self,request,pk):
        import tempfile,zipfile
        obj=self.permitted(request,pk)
        archive=tempfile.SpooledTemporaryFile(max_size=8*1024*1024)
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as zip:
            zip.writestr('post.txt',obj.text)
            links=[]
            for index,item in enumerate(obj.media_snapshot,1):
                try:path=local_file(item['src'])
                except PublicationError:links.append('Недоступный файл: '+item['src']);continue
                if path:zip.write(path,f'{index:02d}{path.suffix}')
                elif item['src'].startswith('https://'):links.append(item['src'])
            if links:zip.writestr('media-links.txt','\n'.join(links))
        archive.seek(0)
        return FileResponse(archive,as_attachment=True,filename=f'{obj.product.sku}-{obj.channel}.zip')
    def confirm_manual(self,request,pk):
        from django.utils import timezone
        if request.method!='POST':return HttpResponseNotAllowed(['POST'])
        obj=self.permitted(request,pk,change=True)
        if obj.channel=='whatsapp' and obj.status=='manual':
            obj.status='sent';obj.sent_at=timezone.now();obj.error='Отмечено владельцем: отправлено вручную.';obj.save()
        return redirect('admin:shop_publication_preview',obj.pk)
    @admin.action(description='Повторить Telegram-публикации со статусом «Ошибка»')
    def retry_errors(self,request,queryset):
        if not self.has_change_permission(request):return
        _,_,ready=configuration()
        count=queryset.filter(channel='telegram',status='error').update(status='queued' if ready else 'waiting',error='')
        self.message_user(request,f'Подготовлено к повтору: {count}. Отправленные и неподтверждённые сообщения не затронуты.')

from .models import Badge
@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display=['name','is_active','position']
    list_editable=['is_active','position']
    search_fields=['name']

from .models import OrderMethod, ProductOrderLink
class OrderLinkInline(admin.TabularInline):
    model=ProductOrderLink;extra=0
ProductAdmin.inlines=[SizeInline,MediaInline,AttributeInline,OrderLinkInline]
@admin.register(OrderMethod)
class OrderMethodAdmin(admin.ModelAdmin):
    list_display=['name','button_text','individual_link','url','is_active','position']
    list_editable=['button_text','is_active','position']
    prepopulated_fields={'slug':['name']}
    search_fields=['name','button_text']
    actions=['make_primary']
    @admin.action(description='Сделать выбранную площадку главной кнопкой')
    def make_primary(self,request,queryset):
        if not request.user.has_perm('shop.change_sitesettings'):
            self.message_user(request,'Нужно право изменения настроек магазина.',messages.ERROR);return
        if queryset.count()!=1 or not queryset.first().is_active:
            self.message_user(request,'Выберите одну опубликованную площадку.',messages.ERROR);return
        settings,_=SiteSettings.objects.get_or_create(pk=1)
        settings.primary_order_method=queryset.first();settings.save()
        self.message_user(request,'Главный способ заказа изменён.')

from .models import KnowledgeArticle, AssistantSettings
@admin.register(KnowledgeArticle)
class KnowledgeArticleAdmin(admin.ModelAdmin):
    list_display=['title','is_active','position'];list_editable=['is_active','position'];search_fields=['title','keywords','answer']
@admin.register(AssistantSettings)
class AssistantSettingsAdmin(admin.ModelAdmin):
    fields=['enabled','use_dify','title','greeting','unknown_answer','connection_status']
    readonly_fields=['connection_status']
    @admin.display(description='Подключение Dify')
    def connection_status(self,obj):
        import os
        return 'Ключ DIFY_API_KEY задан. Приложение Dify должно принимать переменную shop_context.' if os.getenv('DIFY_API_KEY') else 'Ключ Dify ещё не задан. Сейчас чат отвечает по базе знаний и каталогу без ИИ. Для подключения создайте Chatbot в Dify, добавьте текстовую переменную shop_context и укажите ключ приложения в .env.'
    def has_add_permission(self,request):return not AssistantSettings.objects.exists()
    def has_delete_permission(self,request,obj=None):return False
