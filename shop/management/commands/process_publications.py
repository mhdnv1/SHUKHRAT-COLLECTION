import time
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from shop.publications import process_one
class Command(BaseCommand):
    help='Отправить очередь Telegram. --watch: проверять очередь каждые 3 секунды.'
    def add_arguments(self,parser):parser.add_argument('--watch',action='store_true')
    def handle(self,*args,**options):
        self.stdout.write('Обработка публикаций. Без настроенного токена и группы отправка не выполняется.')
        try:
            while True:
                close_old_connections()
                if process_one():continue
                if not options['watch']:break
                time.sleep(3)
        except KeyboardInterrupt:self.stdout.write('Обработчик остановлен.')
