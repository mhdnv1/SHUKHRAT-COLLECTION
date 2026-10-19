import hashlib
import json
import os
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from django.conf import settings
from django.core.cache import cache
from rest_framework import serializers
from rest_framework.decorators import api_view, throttle_classes, authentication_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from .models import AssistantSettings, KnowledgeArticle, SiteSettings
from .api import visible_products

class AssistantThrottle(AnonRateThrottle):
    rate='10/min'
    def get_ident(self,request):return request.META.get('REMOTE_ADDR','unknown')
class Question(serializers.Serializer):
    message=serializers.CharField(max_length=1500,allow_blank=False)
    product_id=serializers.IntegerField(required=False,min_value=1)
    visitor=serializers.RegexField(r'^[A-Za-z0-9_-]{8,64}$',required=False)

def current_settings():return AssistantSettings.objects.first() or AssistantSettings()
def dify_ready(config):return config.use_dify and bool(os.getenv('DIFY_API_KEY'))

@api_view(['GET'])
@authentication_classes([])
def assistant_config(request):
    config=current_settings()
    return Response({'enabled':config.enabled,'title':config.title,'greeting':config.greeting,'mode':'ai' if dify_ready(config) else 'knowledge','suggestions':['Как заказать?','Как выбрать размер?','Как работает доставка?']})

def articles_for(query):
    tokens=[word for word in re.findall(r'[\w-]+',query.lower()) if len(word)>2]
    scored=[]
    for article in KnowledgeArticle.objects.filter(is_active=True):
        keywords=[word.strip().lower() for word in article.keywords.split(',') if word.strip()]
        score=sum(4 for word in keywords if word in query.lower())+sum(1 for word in tokens if word in article.title.lower())
        if score:scored.append((score,article))
    return [article for _,article in sorted(scored,key=lambda pair:-pair[0])[:3]]

def products_for(query,product_id=None):
    qs=visible_products()
    if product_id:
        product=qs.filter(pk=product_id).first()
        if product:return [product]
    sku=re.search(r'\bSH-\d+\b',query,re.I)
    if sku:return list(qs.filter(sku__iexact=sku.group())[:3])
    tokens=[word for word in re.findall(r'[\w-]+',query) if len(word)>2]
    from django.db.models import Q
    condition=Q()
    for word in tokens:condition|=Q(name__icontains=word)|Q(brand__name__icontains=word)
    return list(qs.filter(condition)[:4]) if tokens and condition else []

def product_fact(product):
    sizes=[size for size in product.variants.all() if product.in_stock and size.quantity>0]
    lines=[f'{product.brand.name} {product.name}',f'Артикул: {product.sku}',f'Цена: {product.price} ₽',f'Наличие: {"в наличии" if sizes else "нет в наличии"}']
    if sizes:lines.append('Размеры: '+', '.join(f'{s.label} {product.size_system}'+(f' / {s.foot_length_cm} см' if s.foot_length_cm and product.product_type=='shoes' else '') for s in sizes))
    if product.product_type in ['shoes','clothing'] and not product.measurements_verified:lines.append('Замеры нужно уточнить у продавца.')
    return '\n'.join(lines)

def dify_answer(message,context,visitor):
    base=os.getenv('DIFY_API_URL','https://api.dify.ai/v1').rstrip('/')
    # The host is server configuration, never customer-controlled.
    if not base.startswith('https://'):raise ValueError('HTTPS required')
    payload={'inputs':{'shop_context':context},'query':message,'response_mode':'streaming','user':visitor}
    req=Request(base+'/chat-messages',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+os.environ['DIFY_API_KEY'],'Content-Type':'application/json'})
    with urlopen(req,timeout=25) as response:
        if 'text/event-stream' in getattr(response,'headers',{}).get('Content-Type',''):
            parts=[];agent_parts=[]
            for raw in response:
                line=raw.decode('utf-8').strip()
                if not line.startswith('data:'):continue
                payload=line[5:].strip()
                if payload=='[DONE]':break
                event=json.loads(payload)
                if event.get('event')=='error':raise ValueError('Dify stream error')
                if event.get('event')=='agent_message':agent_parts.append(event.get('answer',''))
                elif event.get('event')=='message':parts.append(event.get('answer',''))
                elif event.get('event')=='message_replace':parts=[event.get('answer','')]
                elif event.get('event')=='message_end':break
            answer=''.join(parts or agent_parts)
        else:
            answer=json.load(response).get('answer')
    if not isinstance(answer,str) or not answer.strip():raise ValueError('Empty answer')
    return answer[:12000]

@api_view(['POST'])
@authentication_classes([])
@throttle_classes([AssistantThrottle])
def assistant_chat(request):
    config=current_settings()
    if not config.enabled:return Response({'detail':'Чат отключён.'},status=404)
    form=Question(data=request.data);form.is_valid(raise_exception=True)
    question=form.validated_data['message']
    products=products_for(question,form.validated_data.get('product_id'))
    articles=articles_for(question)
    cards=[{'id':p.pk,'name':f'{p.brand.name} {p.name}','sku':p.sku,'price':str(p.price),'inStock':p.in_stock and any(v.quantity>0 for v in p.variants.all())} for p in products]
    # Facts about stock, prices, sizes come directly from the database, not a model.
    fact_question=any(stem in question.lower() for stem in ['налич','цен','стоим','сколько','размер','артикул','есть ли'])
    if products and fact_question:
        return Response({'answer':'\n\n'.join(product_fact(p) for p in products),'mode':'catalog','products':cards,'sources':[]})
    context='\n\n'.join([f'БАЗА ЗНАНИЙ: {a.title}\n{a.answer[:6000]}' for a in articles]+[f'ТОВАР СЕЙЧАС:\n{product_fact(p)}' for p in products])
    site=SiteSettings.objects.first()
    if site:context+='\n\nПРАВИЛА МАГАЗИНА:\n'+ '\n'.join([site.delivery_text[:3000],site.returns_text[:3000],site.size_help[:3000]])
    if dify_ready(config):
        # Budget cap for this process, in addition to per-client throttling.
        key='assistant-global-minute'
        cache.add(key,0,60)
        if cache.incr(key)>30:return Response({'detail':'Помощник занят. Попробуй через минуту.'},status=429)
        visitor=hashlib.sha256((settings.SECRET_KEY+form.validated_data.get('visitor',request.META.get('REMOTE_ADDR','guest'))).encode()).hexdigest()[:32]
        try:
            answer=dify_answer(question,context[:20000],visitor)
            return Response({'answer':answer,'mode':'ai','products':cards,'sources':[a.title for a in articles]})
        except (HTTPError,URLError,TimeoutError,OSError,ValueError,KeyError):
            return Response({'answer':'ИИ сейчас недоступен. '+(articles[0].answer if articles else config.unknown_answer),'mode':'knowledge','products':cards,'sources':[a.title for a in articles]})
    answer='\n\n'.join(a.answer for a in articles) or config.unknown_answer
    return Response({'answer':answer,'mode':'knowledge','products':cards,'sources':[a.title for a in articles]})
