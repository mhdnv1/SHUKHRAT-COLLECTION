from .models import OrderMethod, SiteSettings

def product_order_methods(product,methods=None,primary_id=None):
    if methods is None:
        methods=list(OrderMethod.objects.filter(is_active=True))
        primary_id=SiteSettings.objects.values_list('primary_order_method_id',flat=True).first()
    links={item.method_id:item.url for item in product.order_links.all()}
    result=[{'id':method.pk,'slug':method.slug,'name':method.name,'label':method.button_text,'url':links.get(method.pk,'') if method.individual_link else method.url,'isPrimary':False} for method in methods]
    result.sort(key=lambda item:item['id']!=primary_id)
    if result:result[0]['isPrimary']=True
    return result
