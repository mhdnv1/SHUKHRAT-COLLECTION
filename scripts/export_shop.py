"""Export only shop content, excluding logins, password hashes and sessions."""
import os
from pathlib import Path
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.core.management import call_command

def main():
    target=Path('backups/shop-data.json')
    target.parent.mkdir(exist_ok=True)
    with target.open('w',encoding='utf-8') as stream:
        call_command('dumpdata','shop',exclude=['shop.Publication'],indent=2,stdout=stream)
    target.chmod(0o600)
    print('Каталог и настройки сохранены в backups/shop-data.json. Аккаунты и сессии не экспортированы.')

if __name__=='__main__':main()
