import os
from pathlib import Path
from dotenv import load_dotenv
import dj_database_url
from django.core.exceptions import ImproperlyConfigured
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')
IS_VERCEL = os.getenv('VERCEL') == '1'
def env_list(name,default=''):
    return [value.strip() for value in os.getenv(name,default).split(',') if value.strip()]
DEBUG = os.getenv('DJANGO_DEBUG', 'false' if IS_VERCEL else 'true').lower() == 'true'
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'local-only-shukhrat-development-key-do-not-use-in-production')
if not DEBUG and SECRET_KEY.startswith('local-only'):
    raise ImproperlyConfigured('Set DJANGO_SECRET_KEY before disabling DEBUG.')
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS','localhost,127.0.0.1,testserver' if DEBUG else '')
for name in ['VERCEL_URL','VERCEL_PROJECT_PRODUCTION_URL']:
    if os.getenv(name):ALLOWED_HOSTS.append(os.environ[name])
CSRF_TRUSTED_ORIGINS=env_list('DJANGO_CSRF_TRUSTED_ORIGINS')
CSRF_TRUSTED_ORIGINS += ['https://'+host for host in ALLOWED_HOSTS if host.endswith('.vercel.app')]
if IS_VERCEL and not os.getenv('DATABASE_URL'):
    raise ImproperlyConfigured('Set DATABASE_URL to Neon PostgreSQL on Vercel.')
INSTALLED_APPS = ['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','corsheaders','rest_framework','shop']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','shop.middleware.CloudUploadGuard','corsheaders.middleware.CorsMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[], 'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': dj_database_url.parse(os.environ['DATABASE_URL'], conn_max_age=0) if os.getenv('DATABASE_URL') else {'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'db.sqlite3'}}
if DATABASES['default']['ENGINE']=='django.db.backends.postgresql':
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS']=True
    DATABASES['default']['CONN_HEALTH_CHECKS']=True
    DATABASES['default'].setdefault('OPTIONS',{}).setdefault('sslmode','require')
AUTH_PASSWORD_VALIDATORS = [{'NAME':f'django.contrib.auth.password_validation.{name}'} for name in ['UserAttributeSimilarityValidator','MinimumLengthValidator','CommonPasswordValidator','NumericPasswordValidator']]
LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR/'staticfiles'
STATICFILES_DIRS = [('assets',BASE_DIR/'assets')]
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR/'media'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS','http://127.0.0.1:5500,http://localhost:5500').split(',')
REST_FRAMEWORK = {'DEFAULT_PERMISSION_CLASSES':['rest_framework.permissions.AllowAny'],'DEFAULT_RENDERER_CLASSES':['rest_framework.renderers.JSONRenderer','rest_framework.renderers.BrowsableAPIRenderer'],'DEFAULT_PAGINATION_CLASS':'rest_framework.pagination.PageNumberPagination','PAGE_SIZE':48}
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# Vercel terminates HTTPS before forwarding requests to Django.
if IS_VERCEL:
    SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
SECURE_SSL_REDIRECT=not DEBUG
SECURE_HSTS_SECONDS=0 if DEBUG else 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=False
SECURE_HSTS_PRELOAD=False

# Uploaded files require persistent object storage in serverless deployments.
MEDIA_STORAGE=os.getenv('MEDIA_STORAGE','local')
if MEDIA_STORAGE=='s3':
    STORAGES={
        'default':{'BACKEND':'storages.backends.s3.S3Storage','OPTIONS':{
            'access_key':os.environ['S3_ACCESS_KEY_ID'],
            'secret_key':os.environ['S3_SECRET_ACCESS_KEY'],
            'bucket_name':os.environ['S3_BUCKET_NAME'],
            'endpoint_url':os.getenv('S3_ENDPOINT_URL') or None,
            'region_name':os.getenv('S3_REGION_NAME','auto'),
            'custom_domain':os.getenv('S3_CUSTOM_DOMAIN') or None,
            'querystring_auth':not bool(os.getenv('S3_CUSTOM_DOMAIN')),
            'default_acl':None,'file_overwrite':False,
        }},
        'staticfiles':{'BACKEND':'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }
elif IS_VERCEL:
    from django.core.files.storage import FileSystemStorage
    class DisabledUploadStorage(FileSystemStorage):
        def _save(self,name,content):
            raise OSError('Configure MEDIA_STORAGE=s3 before uploading files on Vercel.')
    STORAGES={
        'default':{'BACKEND':'config.settings.DisabledUploadStorage'},
        'staticfiles':{'BACKEND':'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }
