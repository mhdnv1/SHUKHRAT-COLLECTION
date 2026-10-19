import os
import secrets
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
class Command(BaseCommand):
    help='Создать администратора только для локальной разработки. Пароль записывается в /private/tmp/shukhrat-local-admin-credentials.txt.'
    def handle(self,*args,**options):
        if not settings.DEBUG: raise CommandError('Команда доступна только локально при DEBUG=true.')
        User=get_user_model()
        if User.objects.filter(username='admin').exists():
            self.stdout.write('Пользователь admin уже существует. Его пароль не изменён.');return
        password=secrets.token_urlsafe(18)
        User.objects.create_superuser('admin','',password)
        path=Path('/private/tmp/shukhrat-local-admin-credentials.txt')
        descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(descriptor,'w') as file:
            file.write('Локальная админка: http://127.0.0.1:8001/admin/\nЛогин: admin\nПароль: '+password+'\n\nТолько для локальной разработки. Не публиковать.\n')
        self.stdout.write('Администратор создан. Данные входа: /private/tmp/shukhrat-local-admin-credentials.txt (доступ только владельцу).')
