# Публикация SHUKHRAT COLLECTION

Код подготовлен под автоматическое распознавание Django в Vercel. Реальный деплой и подключение к Neon ещё не выполнены. Фотографии из assets публикуются через collectstatic; сайт и API используют один домен. Не добавляйте устаревшие builds/routes или отдельный api/index.py.

## 1. Подготовить базу Neon

Замените ранее отправленный в чат пароль в Neon. Новую строку не публикуйте. В Vercel понадобится pooled URL, для разового переноса можно использовать direct URL. Регион проекта и Vercel: Frankfurt (fra1).

Сначала сохраните локальные данные, не меняя DATABASE_URL:

```sh
.venv/bin/python -m scripts.export_shop
```

Экспорт в backups/shop-data.json содержит только данные shop, без пользователей, сессий и очереди публикаций. Это приватная резервная копия: не добавляйте её в Git. Фото в файлах она не содержит. Локальная SQLite сохраняется.

Для разовых команд создайте .env.neon по образцу .env.production.example, укажите актуальную DATABASE_URL. Этот файл игнорируется Git. Включать Neon вместо локальной SQLite в обычном .env не требуется.

Выполните из корня проекта:

```sh
.venv/bin/python -c "from dotenv import load_dotenv; load_dotenv('.env.neon', override=True); from django.core.management import execute_from_command_line; execute_from_command_line(['manage.py','migrate'])"
.venv/bin/python -c "from dotenv import load_dotenv; load_dotenv('.env.neon', override=True); from django.core.management import execute_from_command_line; execute_from_command_line(['manage.py','loaddata','backups/shop-data.json'])"
.venv/bin/python -c "from dotenv import load_dotenv; load_dotenv('.env.neon', override=True); from django.core.management import execute_from_command_line; execute_from_command_line(['manage.py','createsuperuser'])"
```

Импорт предназначен для новой пустой базы. Не запускайте повторно поверх изменённого рабочего каталога: совпадающие записи будут перезаписаны. Миграции не выполняются автоматически на каждом билде. Для будущих изменений схемы отдельно запускайте migrate перед соответствующей публикацией. Для локальных команд из .env.neon используйте DJANGO_ALLOWED_HOSTS целевого домена и отдельный production SECRET_KEY.

## 2. GitHub

Создайте приватный репозиторий и отправьте код. Не добавляйте .env*, SQLite, backups, media, output, tmp и ключи. Файлы .env.example и .env.production.example содержат только примеры и разрешены. Перед отправкой проверьте git status и список коммита.

## 3. Vercel

Add New → Project → Import Git Repository. Корень проекта: папка с manage.py. Framework Preset: Django. Install/Build/Output оставьте автоматическими: Vercel сам устанавливает requirements.txt и запускает collectstatic. Настройка entrypoint уже есть в config/wsgi.py и WSGI_APPLICATION.

Добавьте переменные Production по .env.production.example:

- DJANGO_DEBUG=false
- DJANGO_SECRET_KEY: случайный секрет, создаётся локально командой `.venv/bin/python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`. Храните приватно, не присылайте в чат.
- DATABASE_URL: новая строка Neon, SSL включён.
- DJANGO_ALLOWED_HOSTS: имя проекта.vercel.app, без https://. При своём домене добавьте его через запятую.
- DJANGO_CSRF_TRUSTED_ORIGINS: https://имя-проекта.vercel.app, при своём домене добавьте полный origin через запятую.
- CORS_ALLOWED_ORIGINS: тот же полный origin.
- DIFY_API_KEY: при подключении консультанта. Серверный секрет, не frontend-переменная.

VERCEL_URL и VERCEL_PROJECT_PRODUCTION_URL учитываются автоматически. Preview не подключайте к рабочей базе: используйте отдельную ветку Neon и отдельные переменные окружения либо пока публикуйте только Production. Нажмите Deploy и проверьте URL.

## 4. Фото и видео — отдельный незавершённый этап

Сейчас поддержаны настройки S3-совместимого хранилища через MEDIA_STORAGE=s3 и S3_* из примера. Требуется реальный bucket и доступ к нему. При отсутствии хранилища загрузки на Vercel блокируются с объяснением, чтобы не записывать файлы на временный диск. Ссылки на уже размещённые HTTPS-медиа можно добавлять в поле «Путь или URL».

Перед полноценным запуском с большими загрузками нужно реализовать прямую загрузку из браузера в выбранное хранилище и обработку видео вне Vercel. Суммарный размер обычного multipart-запроса ограничен в проекте 4 МБ (платформа допускает до 4,5 МБ). Оптимизация фото на сервере происходит уже после получения запроса и не обходит этот лимит. FFmpeg на Vercel не установлен, оригинал видео сохраняется без сжатия. Подключение S3 само по себе не добавляет прямые загрузки или видеокодировщик.

## 5. Проверка

Главная, карточка товара, картинки assets, /api/v1/bootstrap/, /admin/ и стили админки. Затем вход новым администратором, сохранение товара, фильтры и чат. Проверьте, что приватные файлы /.env, /db.sqlite3, /config/settings.py недоступны. Нельзя считать публикацию завершённой до проверки загрузок и хранения медиа.

Telegram worker --watch нельзя просто запустить внутри HTTP-функции: настройку очереди/внешнего обработчика делаем отдельно. Локальный лимитер консультанта действует в одном процессе и не является общим лимитом расходов; перед публичным включением Dify нужен общий лимитер либо лимит у провайдера. Пока не настроено, можно выключить «Ответы ИИ через Dify», оставив локальную базу знаний.

Документация: https://vercel.com/docs/frameworks/full-stack/django ; https://vercel.com/docs/functions/limitations ; https://neon.com/docs/guides/django

## Telegram на Vercel

Серверная переменная TELEGRAM_BOT_TOKEN задаётся для Production; после изменения нужен новый deploy. В «Настройках публикаций» включите Telegram, укажите @username канала и публичный URL сайта. При сохранении товара с галочкой публикации на Vercel отправка запускается синхронно после коммита транзакции, только для созданного запроса данного товара. Старые ожидающие посты автоматически не рассылаются. Отдельный постоянно запущенный worker для этого действия не требуется. Дождитесь ответа страницы сохранения; при таймауте сначала проверьте канал и статус публикации. Состояние uncertain автоматически не повторяется. Локальный worker по-прежнему доступен отдельно.
