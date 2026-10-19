"""Explicit publication requests. Never send from model signals or public API."""
import json
import mimetypes
import os
import re
import uuid
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from .models import Publication, PublicationSettings

class PublicationError(Exception): pass
class UncertainDelivery(PublicationError): pass

def configuration():
    config=PublicationSettings.objects.first()
    token=os.getenv('TELEGRAM_BOT_TOKEN','')
    ready=bool(config and config.telegram_enabled and config.telegram_chat_id and re.fullmatch(r'\d+:[A-Za-z0-9_-]+',token))
    return config,token,ready

def snapshot(product, config):
    media=[]
    for item in product.media.filter(is_active=True):
        media.append({'type':item.kind,'src':item.file.url if item.file else item.url,'alt':item.alt})
    price=f'{product.price:,.0f}'.replace(',',' ')
    sizes=[]
    for size in product.variants.filter(quantity__gt=0):
        label=f'{size.label} {product.size_system}'
        if size.foot_length_cm and product.product_type=='shoes': label+=f' / {str(size.foot_length_cm).replace(".",",")} см'
        sizes.append(label)
    lines=[f'{product.brand.name} {product.name}',f'Артикул: {product.sku}',f'Цена: {price} ₽',f'Наличие: {"в наличии" if product.in_stock and sizes else "нет в наличии"}',f'Состояние: {product.get_condition_display()}']
    for label,value in [('Цвет',product.color),('Пол',product.get_gender_display()),('Сезон',product.season),('Посадка',product.get_fit_display() if product.product_type=='shoes' else ''),('Материал',product.material),('Состав',product.composition if product.product_type=='clothing' else ''),('Габариты',product.dimensions if product.product_type in ['accessories','other'] else '')]:
        if value: lines.append(f'{label}: {value}')
    if sizes: lines.append('Размеры: '+', '.join(sizes))
    if product.product_type in ['shoes','clothing'] and not product.measurements_verified: lines.append('Замеры уточняйте у продавца.')
    # Links are retained even when a long description must be shortened.
    links=[]
    from .ordering import product_order_methods
    links.extend(f"{method['name']}: {method['url']}" for method in product_order_methods(product) if method['url'])
    if config and config.public_site_url:
        parsed=urlparse(config.public_site_url)
        if parsed.hostname not in ['localhost','127.0.0.1','::1']:links.append(config.public_site_url.rstrip('/')+f'/product.html?id={product.pk}')
    limit=1024 if media else 4096
    base='\n'.join(lines);suffix='\n\n'+'\n'.join(links) if links else ''
    description=product.description.strip()
    room=limit-len(base)-len(suffix)-2
    if len(base+suffix)>limit: raise PublicationError('Слишком длинные характеристики или ссылки для поста. Сократите их.')
    if description and room>1:
        base+='\n\n'+(description if len(description)<=room else description[:room-1]+'…')
    return base+suffix,media

@transaction.atomic
def request_publication(product, channel, repeat=False):
    config,_,ready=configuration()
    current=Publication.objects.select_for_update().filter(product=product,channel=channel).first()
    # Ordinary saves cannot resend or overwrite an in-flight publication.
    if current and (current.status in ['queued','sending','uncertain'] or (current.status=='sent' and not repeat)):
        return current,False
    text,media=snapshot(product,config)
    status='manual' if channel=='whatsapp' else ('queued' if ready else 'waiting')
    defaults={'status':status,'text':text,'media_snapshot':media,'target':config.telegram_chat_id if config and channel=='telegram' else '', 'error':'','message_ids':[],'sent_at':None}
    publication,_=Publication.objects.update_or_create(product=product,channel=channel,defaults=defaults)
    return publication,True

def local_file(src):
    # Only allow the two public media roots; never read arbitrary server files.
    for prefix,root in [('/media/',settings.MEDIA_ROOT),('/assets/',settings.BASE_DIR/'assets')]:
        if src.startswith(prefix):
            root=Path(root).resolve();path=(root/src[len(prefix):]).resolve()
            if not path.is_relative_to(root) or not path.is_file(): raise PublicationError('Файл публикации не найден.')
            return path
    return None

def send_telegram(publication, token):
    media=publication.media_snapshot
    if len(media)>10: raise PublicationError('Telegram: максимум 10 файлов в одном альбоме. Сократите медиа и подготовьте пост заново.')
    fields={'chat_id':publication.target};files={};album=[];total=0
    for index,item in enumerate(media):
        path=local_file(item['src']);video=item['type']=='video'
        if path:
            if video and path.suffix.lower() not in ['.mp4','.m4v']: raise PublicationError('Для Telegram-видео используйте MP4. Исходник доступен для ручной отправки.')
            if not video and path.suffix.lower() not in ['.jpg','.jpeg','.png','.webp']: raise PublicationError('Для Telegram-фото используйте JPG, PNG или WEBP.')
            size=path.stat().st_size;total+=size
            if size>(50 if video else 10)*1024*1024 or total>100*1024*1024:raise PublicationError('Превышен размер медиа Telegram: фото до 10 МБ, видео до 50 МБ, вся подборка до 100 МБ.')
            key=f'file{index}';files[key]=path;source=f'attach://{key}'
        elif urlparse(item['src']).scheme=='https': source=item['src']
        else: raise PublicationError('Медиа должно быть локальным файлом магазина или публичной HTTPS-ссылкой.')
        album.append({'type':'video' if video else 'photo','media':source,**({'caption':publication.text} if index==0 else {})})
    if not album:
        method='sendMessage';fields['text']=publication.text
    elif len(album)==1:
        method='sendVideo' if album[0]['type']=='video' else 'sendPhoto'
        fields.update({album[0]['type']:album[0]['media'],'caption':publication.text})
    else: method='sendMediaGroup';fields['media']=json.dumps(album,ensure_ascii=False)
    boundary=uuid.uuid4().hex;body=bytearray()
    for key,value in fields.items():
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
    for key,path in files.items():
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; filename="upload{path.suffix}"\r\nContent-Type: {mimetypes.guess_type(path.name)[0] or "application/octet-stream"}\r\n\r\n'.encode())
        body.extend(path.read_bytes());body.extend(b'\r\n')
    body.extend(f'--{boundary}--\r\n'.encode())
    req=Request(f'https://api.telegram.org/bot{token}/{method}',data=bytes(body),headers={'Content-Type':f'multipart/form-data; boundary={boundary}'})
    try:
        with urlopen(req,timeout=45) as response: result=json.load(response)
    except HTTPError as error:
        if error.code>=500: raise UncertainDelivery('Telegram временно недоступен. Проверьте группу перед повтором.') from None
        try: reason=json.loads(error.read()).get('description','Ошибка Telegram')
        except Exception: reason='Telegram отклонил запрос. Проверьте токен, ID группы и права бота.'
        raise PublicationError(str(reason).replace(token,'[скрыто]')) from None
    except (URLError,TimeoutError,OSError):
        raise UncertainDelivery('Нет подтверждения доставки. Проверьте группу: пост мог быть отправлен. Автоповтор отключён.') from None
    if not result.get('ok'): raise PublicationError('Telegram отклонил публикацию.')
    messages=result['result'] if isinstance(result['result'],list) else [result['result']]
    return [item['message_id'] for item in messages]

def process_one(publication_id=None):
    from datetime import timedelta
    Publication.objects.filter(status='sending',updated_at__lt=timezone.now()-timedelta(minutes=5)).update(status='uncertain',error='Обработчик не подтвердил доставку. Проверьте группу перед повтором.')
    config,token,ready=configuration()
    if not ready:return False
    # Waiting requests may be released when the owner connects a bot.
    candidates=Publication.objects.filter(channel='telegram')
    if publication_id is not None:candidates=candidates.filter(pk=publication_id)
    candidates.filter(status='waiting').update(status='queued',target=config.telegram_chat_id)
    publication=candidates.filter(status='queued').select_related('product__category__parent','product__brand').first()
    if not publication:return False
    if not Publication.objects.filter(pk=publication.pk,status='queued').update(status='sending',updated_at=timezone.now()):return True
    product=publication.product
    if not (product.is_active and product.category.is_active and product.category.parent.is_active and product.brand.is_active):
        publication.status='error';publication.error='Товар или его категория/бренд скрыты. Публикация отменена.'
    else:
        try:
            publication.message_ids=send_telegram(publication,token);publication.status='sent';publication.sent_at=timezone.now();publication.error=''
        except UncertainDelivery as error:publication.status='uncertain';publication.error=str(error)
        except PublicationError as error:publication.status='error';publication.error=str(error)
        except Exception:publication.status='uncertain';publication.error='Непредвиденная ошибка. Проверьте группу перед повторной отправкой.'
    publication.save(update_fields=['status','message_ids','sent_at','error','updated_at'])
    return True


def dispatch_admin_publication(publication_id,request,model_admin):
    """Only an explicit admin save schedules this callback, after its DB transaction commits."""
    from django.contrib import messages
    try:
        process_one(publication_id=publication_id)
        publication=Publication.objects.get(pk=publication_id)
        level=messages.SUCCESS if publication.status=='sent' else messages.WARNING
        text=f'Telegram: {publication.get_status_display()}.'
        if publication.error:text+=' '+publication.error
        if publication.status=='waiting':text+=' Проверьте токен Vercel и настройки публикаций.'
        model_admin.message_user(request,text,level)
    except Exception:
        model_admin.message_user(request,'Не удалось проверить отправку Telegram. Откройте публикацию и проверьте канал перед повтором.',messages.WARNING)
