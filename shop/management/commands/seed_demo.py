import json
import re
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from shop.models import Category, Banner, Brand, Product, ProductSize, ProductMedia, Contact, SiteSettings, Benefit, Badge, AssistantSettings, KnowledgeArticle

def text(value): return re.sub('<[^>]+>','',value.replace('<br>','\n'))
class Command(BaseCommand):
    help='Добавить демонстрационные данные без изменения уже существующих товаров и настроек.'
    @transaction.atomic
    def handle(self,*args,**options):
        data=json.loads((settings.BASE_DIR/'shop/fixtures/demo.json').read_text())
        SiteSettings.objects.get_or_create(pk=1)
        for position,(icon,label) in enumerate([('↗','Доставка по России'),('◎','Поможем с размером'),('✓','Фото перед отправкой'),('↔','Всегда на связи')]):
            Benefit.objects.get_or_create(text=label,defaults={'icon':icon,'position':position})
        AssistantSettings.objects.get_or_create(pk=1)
        site=SiteSettings.objects.get(pk=1)
        for pos,(title,keywords,answer) in enumerate([('Как заказать?','заказ,купить,оформ','Открой товар, выбери размер и удобный способ заказа. Отправь подготовленное сообщение продавцу.'),('Доставка','достав,отправ,срок',site.delivery_text),('Размеры','размер,стоп,маломер',site.size_help),('Оплата и возврат','оплат,возврат,обмен',site.returns_text)]):
            KnowledgeArticle.objects.get_or_create(title=title,defaults={'keywords':keywords,'answer':answer,'position':pos})
        roots={}
        for position,(name,b) in enumerate(data['banners'].items()):
            root,_=Category.objects.get_or_create(slug=b['key'],defaults={'name':name,'position':position,'icon':b['key']})
            roots[name]=root
            defaults={key:text(b[key]) for key in ['alt','eyebrow','title','description','button','footer','heading','note']}
            defaults['image_url']='/'+b['image']; defaults['accent']={'shoes':'#d9fb71','clothing':'#f5dfa7','accessories':'#c8e3d0','other':'#bedbfa'}[b['key']]
            Banner.objects.get_or_create(category=root,defaults=defaults)
        section_map={'Мужские кроссовки':('men-sneakers','На каждый день и любой маршрут'),'Женские кроссовки':('women-sneakers','Лёгкость в каждом шаге'),'Кеды':('casual-shoes','Классика твоего гардероба')}
        for position,(name,(slug,note)) in enumerate(section_map.items()): Category.objects.get_or_create(slug=slug,defaults={'name':name,'parent':roots['Обувь'],'description':note,'position':position})
        for root_name,children in [('Одежда',[('Футболки','tshirts'),('Худи','hoodies'),('Брюки','trousers')]),('Аксессуары',[('Сумки и рюкзаки','bags'),('Головные уборы','headwear')]),('Другое',[('Другие товары','other-items')])]:
            for pos,(name,slug) in enumerate(children): Category.objects.get_or_create(slug=slug,defaults={'name':name,'parent':roots[root_name],'position':pos})
        for p in data['products']:
            brand,_=Brand.objects.get_or_create(name=p['brand'])
            badge=Badge.objects.get_or_create(name=p['badge'])[0] if '%' not in p['badge'] else None
            product,created=Product.objects.get_or_create(sku=f"SH-{p['id']:04}", defaults={'name':p['name'],'brand':brand,'category':Category.objects.get(slug=section_map[p['section']][0]),'price':p['price'],'old_price':p.get('old'),'description':'Универсальная пара для повседневного гардероба. Сочетай с любимыми джинсами, свободными брюками или спортивным образом.','subtitle':'Твоя новая любимая пара. На каждый день.','color':p.get('color',''),'gender':{'Мужской':'male','Женский':'female','Унисекс':'unisex'}[p['gender']],'condition':'used' if p['condition']=='Б/у' else 'new','fit':{'Маломерит':'small','Большемерит':'large','Соответствует размеру':'normal'}[p['fit']],'season':p['season'],'in_stock':p['inStock'],'badge':badge,'position':p['id'],'is_demo':True})
            if not created: continue
            for pos,size in enumerate(p['sizes']): ProductSize.objects.create(product=product,label=str(size),foot_length_cm=p['sizeMeasurements'][str(size)],quantity=1 if p['inStock'] else 0,position=pos)
            for pos,m in enumerate(p.get('media',[{'type':'image','src':p['image']}])): ProductMedia.objects.create(product=product,kind=m['type'],url='/'+m['src'],alt=m.get('alt',p['name']),position=pos)
        for pos,c in enumerate(data['contacts']): Contact.objects.get_or_create(channel=['avito','whatsapp','telegram','instagram','email'][pos],defaults={'label':c['label'],'description':c['description'],'position':pos})
        self.stdout.write(self.style.SUCCESS('Демонстрационные данные добавлены. Уже существующие записи сохранены.'))
