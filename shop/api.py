from django.db.models import Q, Prefetch
from rest_framework import serializers, viewsets, filters
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Category, Product, ProductSize, ProductMedia, Banner, Brand, Contact, SiteSettings, ProductAttribute, Benefit, OrderMethod

def media_url(file, fallback=''):
    return file.url if file else fallback

def visible_products():
    return Product.objects.filter(is_active=True,brand__is_active=True,category__is_active=True,category__parent__is_active=True).select_related('brand','category__parent','badge').prefetch_related('variants','order_links',Prefetch('media',queryset=ProductMedia.objects.filter(is_active=True)),Prefetch('attributes',queryset=ProductAttribute.objects.filter(is_active=True)))

class SizeSerializer(serializers.ModelSerializer):
    class Meta:
        model=ProductSize; fields=['label','foot_length_cm','chest_cm','waist_cm','hips_cm','length_cm','sleeve_cm','quantity']
    def to_representation(self,instance):
        result=super().to_representation(instance)
        profile=instance.product.product_type
        if profile!='shoes':result['foot_length_cm']=None
        if profile!='clothing':
            for field in ['chest_cm','waist_cm','hips_cm','length_cm','sleeve_cm']:result[field]=None
        return result
class MediaSerializer(serializers.ModelSerializer):
    type=serializers.CharField(source='kind'); src=serializers.SerializerMethodField(); poster=serializers.SerializerMethodField()
    def get_src(self,obj): return media_url(obj.file,obj.url)
    def get_poster(self,obj): return media_url(obj.poster)
    class Meta:
        model=ProductMedia; fields=['id','type','src','poster','alt','position']
class AttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model=ProductAttribute; fields=['name','value']
class ProductSerializer(serializers.ModelSerializer):
    productType=serializers.CharField(source='product_type')
    orderMethods=serializers.SerializerMethodField()
    def get_orderMethods(self,obj):
        from .ordering import product_order_methods
        if not hasattr(self,'_order_methods'):
            self._order_methods=list(OrderMethod.objects.filter(is_active=True))
            self._primary_order_id=SiteSettings.objects.values_list('primary_order_method_id',flat=True).first()
        return product_order_methods(obj,self._order_methods,self._primary_order_id)

    discountPercent=serializers.IntegerField(source='discount_percent',read_only=True)
    badge=serializers.SerializerMethodField()
    def get_badge(self,obj): return obj.badge.name if obj.badge and obj.badge.is_active else ''
    brand=serializers.CharField(source='brand.name'); category=serializers.CharField(source='category.name'); section=serializers.CharField(source='category.name'); sectionId=serializers.CharField(source='category.slug'); mainCategory=serializers.CharField(source='category.parent.name'); mainCategoryKey=serializers.CharField(source='category.parent.slug')
    old=serializers.DecimalField(source='old_price',max_digits=10,decimal_places=2,allow_null=True)
    inStock=serializers.SerializerMethodField(); sizes=serializers.SerializerMethodField(); sizeMeasurements=serializers.SerializerMethodField(); image=serializers.SerializerMethodField()
    attributes=AttributeSerializer(many=True,read_only=True)
    variants=SizeSerializer(many=True,read_only=True); media=MediaSerializer(many=True,read_only=True)
    gender=serializers.CharField(source='get_gender_display'); condition=serializers.CharField(source='get_condition_display'); fit=serializers.CharField(source='get_fit_display')
    sizeSystem=serializers.CharField(source='size_system'); measurementsVerified=serializers.BooleanField(source='measurements_verified'); isDemo=serializers.BooleanField(source='is_demo')
    def get_inStock(self,obj): return obj.in_stock and any(size.quantity>0 for size in obj.variants.all())
    def get_sizes(self,obj): return [size.label for size in obj.variants.all()]
    def get_sizeMeasurements(self,obj): return {size.label:float(size.foot_length_cm) if size.foot_length_cm and obj.product_type=='shoes' else None for size in obj.variants.all()}
    def get_image(self,obj):
        for item in obj.media.all():
            if item.kind=='image': return media_url(item.file,item.url)
            if item.poster: return item.poster.url
        return '/assets/brand/sh-bag-symbol.png'
    class Meta:
        model=Product; fields=['id','sku','name','brand','category','section','sectionId','mainCategory','mainCategoryKey','price','old','description','subtitle','productType','material','composition','dimensions','color','gender','season','condition','fit','inStock','badge','discountPercent','sizes','sizeMeasurements','sizeSystem','measurementsVerified','isDemo','variants','attributes','image','media','orderMethods','updated_at']
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model=Category; fields=['id','name','slug','parent','description','icon','position']
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=ProductSerializer; filter_backends=[filters.SearchFilter,filters.OrderingFilter]; search_fields=['name','sku','brand__name','color']; ordering_fields=['price','position','updated_at']; ordering=['position','pk']
    def get_queryset(self):
        qs=visible_products();q=self.request.query_params
        if q.get('category'): qs=qs.filter(Q(category__slug=q['category'])|Q(category__parent__slug=q['category']))
        if q.get('brand'): qs=qs.filter(brand__name=q['brand'])
        if q.get('size'): qs=qs.filter(variants__label=q['size'],variants__quantity__gt=0).distinct()
        if q.get('in_stock')=='true': qs=qs.filter(in_stock=True,variants__quantity__gt=0).distinct()
        return qs
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=CategorySerializer; pagination_class=None
    def get_queryset(self): return Category.objects.filter(is_active=True).filter(Q(parent__isnull=True)|Q(parent__is_active=True))

def settings_data():
    obj=SiteSettings.objects.first()
    if not obj: return {}
    result={field.name:getattr(obj,field.name) for field in obj._meta.fields if field.name not in ['id','logo','wordmark','favicon','about_image','primary_order_method']}
    result.update(logo=media_url(obj.logo,'/assets/brand/sh-bag-symbol.png'),wordmark=media_url(obj.wordmark,'/assets/brand/shukhrat-collection.png'),favicon=media_url(obj.favicon,'/assets/brand/sh-bag-symbol.png'),about_image=media_url(obj.about_image,'/assets/shoe4.jpg'))
    return result

@api_view(['GET'])
def bootstrap(request):
    categories=list(Category.objects.filter(is_active=True).filter(Q(parent__isnull=True)|Q(parent__is_active=True)).select_related('parent'))
    roots=[c for c in categories if not c.parent_id]
    banners={}
    for index,category in enumerate(roots,1):
        try: b=category.banner
        except Banner.DoesNotExist: b=None
        banners[category.name]={'key':category.slug,'theme':category.icon,'image':media_url(b.image,b.image_url) if b else '/assets/hero.jpg','alt':b.alt if b else category.name,'eyebrow':b.eyebrow if b else category.name,'title':b.title if b else category.name,'description':b.description if b else category.description,'button':b.button if b else 'Посмотреть товары','footer':b.footer if b else 'SHUKHRAT COLLECTION','heading':b.heading if b else category.name,'note':b.note if b else category.description,'accent':b.accent if b else '#d9fb71','number':str(index).zfill(2)}
    contacts=[{'name':c.get_channel_display(),'channel':c.channel,'label':c.label,'description':c.description,'email':c.channel=='email','url':f'mailto:{c.email}' if c.channel=='email' and c.email else c.url,'order_url':c.order_url} for c in Contact.objects.filter(is_active=True)]
    return Response({'products':ProductSerializer(visible_products(),many=True).data,'categories':CategorySerializer(categories,many=True).data,'banners':banners,'sections':[{'title':c.name,'id':c.slug,'note':c.description,'mainCategory':c.parent.name} for c in categories if c.parent_id],'contacts':contacts,'settings':settings_data(),'benefits':list(Benefit.objects.filter(is_active=True).values('icon','text'))})
