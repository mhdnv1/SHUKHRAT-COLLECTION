from django.conf import settings
from django.http import HttpResponse

class CloudUploadGuard:
    """Explain unavailable cloud uploads rather than attempting a read-only disk write."""
    def __init__(self,get_response):self.get_response=get_response
    def __call__(self,request):
        if settings.IS_VERCEL and request.method in ('POST','PUT','PATCH') and request.content_type=='multipart/form-data':
            if int(request.META.get('CONTENT_LENGTH') or 0)>4_000_000:
                return HttpResponse('Загрузка через сайт ограничена 4 МБ на весь запрос. Для больших файлов нужна прямая загрузка в облачное хранилище.',status=413,content_type='text/plain; charset=utf-8')
            if settings.MEDIA_STORAGE!='s3' and request.FILES:
                return HttpResponse('Облачное хранилище пока не подключено. Используйте ссылку на медиа или подключите хранилище перед загрузкой файлов.',status=400,content_type='text/plain; charset=utf-8')
        return self.get_response(request)
