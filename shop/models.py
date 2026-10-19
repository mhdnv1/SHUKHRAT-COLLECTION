from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, FileExtensionValidator
from django.utils.html import format_html
from pathlib import Path

IMAGE_EXTENSIONS = ['jpg','jpeg','png','webp','gif','avif']
VIDEO_EXTENSIONS = ['mp4','webm','mov','m4v']

def validate_media_size(file):
    if file.size > 150 * 1024 * 1024:
        raise ValidationError('Максимум 150 МБ на файл.')

class OrderedModel(models.Model):
    position = models.PositiveIntegerField('Порядок', default=0, help_text='Меньшее число показывается раньше.')
    is_active = models.BooleanField('Опубликовано', default=True)
    class Meta:
        abstract = True
        ordering = ['position','pk']

class Category(OrderedModel):
    product_type = models.CharField('Тип характеристик',max_length=20,choices=[('inherit','Как у основной категории'),('shoes','Обувь'),('clothing','Одежда'),('accessories','Аксессуары'),('other','Другие товары')],default='inherit',help_text='Определяет поля товара. Для подкатегории обычно оставляют наследование.')
    name = models.CharField('Название', max_length=100)
    slug = models.SlugField('Код в ссылке', max_length=100, unique=True)
    parent = models.ForeignKey('self', verbose_name='Основная категория', blank=True, null=True, on_delete=models.PROTECT, related_name='children', limit_choices_to={'parent__isnull':True})
    description = models.CharField('Подпись раздела', max_length=200, blank=True)
    icon = models.CharField('Иконка меню', max_length=20, choices=[('shoes','Обувь'),('clothing','Одежда'),('accessories','Аксессуары'),('other','Другое')], default='other')
    class Meta(OrderedModel.Meta):
        verbose_name = 'Категория'; verbose_name_plural = 'Категории и подкатегории'
    @property
    def effective_type(self):
        if self.product_type!='inherit':return self.product_type
        return self.parent.effective_type if self.parent_id else self.icon
    def __str__(self): return f'{self.parent.name} / {self.name}' if self.parent else self.name
    def clean(self):
        if self.parent_id and (self.parent_id == self.pk or self.parent.parent_id):
            raise ValidationError({'parent':'Поддерживаются основная категория и один уровень подкатегорий.'})
        if self.pk and self.parent_id and self.children.exists():
            raise ValidationError({'parent':'Категорию с подкатегориями нельзя сделать подкатегорией.'})

class Banner(models.Model):
    category = models.OneToOneField(Category, verbose_name='Основная категория', on_delete=models.CASCADE, related_name='banner', limit_choices_to={'parent__isnull':True})
    image = models.ImageField('Фотография', upload_to='banners/', blank=True)
    image_url = models.CharField('Путь к готовому изображению', max_length=500, blank=True, help_text='Например /assets/hero.jpg. Загруженный файл имеет приоритет.')
    alt = models.CharField('Описание фотографии', max_length=200, blank=True)
    eyebrow = models.CharField('Надпись над заголовком', max_length=200)
    title = models.TextField('Заголовок', help_text='Каждая строка — отдельная строка баннера. Последняя выделяется цветом.')
    description = models.TextField('Описание', blank=True)
    button = models.CharField('Текст кнопки', max_length=100)
    footer = models.CharField('Надпись внизу', max_length=200, blank=True)
    heading = models.CharField('Заголовок каталога', max_length=200)
    note = models.TextField('Подпись каталога', blank=True)
    accent = models.CharField('Цвет акцента', max_length=7, default='#d9fb71')
    class Meta:
        verbose_name='Баннер категории'; verbose_name_plural='Баннеры категорий'
    def __str__(self): return self.category.name
    def clean(self):
        import re
        if not re.fullmatch(r'#[0-9a-fA-F]{6}',self.accent): raise ValidationError({'accent':'Введите цвет в формате #d9fb71.'})
        if self.category_id and self.category.parent_id: raise ValidationError({'category':'Баннер относится к основной категории.'})

class Brand(OrderedModel):
    name = models.CharField('Название',max_length=100,unique=True)
    class Meta(OrderedModel.Meta):
        verbose_name='Бренд'; verbose_name_plural='Бренды'
    def __str__(self): return self.name

class Badge(OrderedModel):
    name = models.CharField('Текст плашки',max_length=50,unique=True)
    class Meta(OrderedModel.Meta):
        verbose_name='Плашка товара'; verbose_name_plural='Плашки товаров'
    def __str__(self): return self.name
    def clean(self):
        if '%' in self.name:
            raise ValidationError({'name':'Процент скидки рассчитывается по ценам товара. Используйте текстовую плашку, например «Распродажа».'})

class Product(OrderedModel):
    name = models.CharField('Название',max_length=200)
    sku = models.CharField('Артикул магазина',max_length=60,unique=True,blank=True,help_text='Присваивается автоматически после первого сохранения товара.')
    category = models.ForeignKey(Category,verbose_name='Подкатегория',on_delete=models.PROTECT,related_name='products',limit_choices_to={'parent__isnull':False})
    brand = models.ForeignKey(Brand,verbose_name='Бренд',on_delete=models.PROTECT,related_name='products')
    price = models.DecimalField('Цена, ₽',max_digits=10,decimal_places=2,validators=[MinValueValidator(0)])
    auto_price = models.BooleanField('Рассчитывать цену автоматически',default=False,help_text='При сохранении заменяет цену продажи расчётной. Расходы видны только в админке.')
    purchase_cost = models.DecimalField('Закупка за единицу, ₽',max_digits=10,decimal_places=2,default=0,validators=[MinValueValidator(0)])
    delivery_cost = models.DecimalField('Доставка за единицу, ₽',max_digits=10,decimal_places=2,default=0,validators=[MinValueValidator(0)])
    promotion_cost = models.DecimalField('Просмотры и продвижение за единицу, ₽',max_digits=10,decimal_places=2,default=0,validators=[MinValueValidator(0)],help_text='Сумма расходов на один товар. Например: цена просмотра × ожидаемое число просмотров до продажи.')
    commission_percent = models.DecimalField('Комиссия площадки, %',max_digits=5,decimal_places=2,default=10,validators=[MinValueValidator(0),MaxValueValidator(99.99)],help_text='Процент от цены продажи. Укажите свой тариф.')
    profit_multiplier = models.DecimalField('Прибыль от закупочной цены, ×',max_digits=5,decimal_places=2,default=1,validators=[MinValueValidator(0)])
    show_discount = models.BooleanField('Показывать скидку 18%',default=False,help_text='Включите для автоматической старой цены и плашки −18%. Выключите, чтобы продавать без скидки.')
    old_price = models.DecimalField('Старая цена, ₽',max_digits=10,decimal_places=2,null=True,blank=True,validators=[MinValueValidator(0)])
    description = models.TextField('Описание',blank=True)
    subtitle = models.CharField('Краткая подпись',max_length=250,blank=True)
    material = models.CharField('Материал',max_length=200,blank=True)
    composition = models.CharField('Состав',max_length=300,blank=True,help_text='Например 95% хлопок, 5% эластан.')
    dimensions = models.CharField('Габариты',max_length=200,blank=True,help_text='Например 30 × 20 × 10 см.')
    color = models.CharField('Цвет',max_length=120,blank=True)
    gender = models.CharField('Пол',max_length=20,choices=[('male','Мужской'),('female','Женский'),('unisex','Унисекс')],default='unisex')
    season = models.CharField('Сезон',max_length=100,blank=True)
    condition = models.CharField('Состояние',max_length=10,choices=[('new','Новый'),('used','Б/у')],default='new')
    fit = models.CharField('Посадка',max_length=10,choices=[('normal','Соответствует размеру'),('small','Маломерит'),('large','Большемерит')],default='normal')
    in_stock = models.BooleanField('В наличии',default=True,help_text='Общий статус. У размеров дополнительно задаётся количество.')
    badge = models.ForeignKey(Badge,verbose_name='Плашка на карточке',null=True,blank=True,on_delete=models.SET_NULL,related_name='products',help_text='Выберите готовую плашку. Новые варианты добавляются в разделе «Плашки товаров».')
    size_system = models.CharField('Размерная сетка',max_length=20,default='EU',help_text='EU для обуви, INT для S/M/L, ONE для единого размера.')
    measurements_verified = models.BooleanField('Замеры проверены',default=False)
    is_demo = models.BooleanField('Демонстрационный товар',default=False)
    updated_at = models.DateTimeField('Изменён',auto_now=True)
    class Meta(OrderedModel.Meta):
        verbose_name='Товар'; verbose_name_plural='Товары'
    @property
    def product_type(self):
        return self.category.effective_type if self.category_id else 'other'
    @property
    def discount_percent(self):
        from decimal import Decimal, ROUND_DOWN
        if not self.old_price or self.old_price <= 0 or self.price < 0 or self.price >= self.old_price:
            return 0
        return int(((self.old_price-self.price)*Decimal('100')/self.old_price).quantize(Decimal('1'),rounding=ROUND_DOWN))
    @property
    def pricing(self):
        from .pricing import calculate_price
        return calculate_price(self.purchase_cost,self.delivery_cost,self.promotion_cost,self.commission_percent,self.profit_multiplier)
    def save(self,*args,**kwargs):
        if self.auto_price:
            self.price=self.pricing['price']
            if kwargs.get('update_fields') is not None:kwargs['update_fields']=set(kwargs['update_fields'])|{'price'}
        if self.sku:
            return super().save(*args,**kwargs)
        from django.db import transaction, router
        from django.db.models import F
        database=kwargs.get('using') or router.db_for_write(type(self),instance=self)
        with transaction.atomic(using=database):
            ProductNumber.objects.using(database).get_or_create(pk=1)
            while True:
                ProductNumber.objects.using(database).filter(pk=1).update(value=F('value')+1)
                number=ProductNumber.objects.using(database).get(pk=1).value
                candidate=f'SH-{number:04d}'
                if not type(self).objects.using(database).filter(sku=candidate).exists():break
            self.sku=candidate
            if kwargs.get('update_fields') is not None:
                kwargs['update_fields']=set(kwargs['update_fields'])|{'sku'}
            return super().save(*args,**kwargs)
    def __str__(self): return f'{self.sku} — {self.name}'
    def clean(self):
        if self.category_id and not self.category.parent_id: raise ValidationError({'category':'Выберите подкатегорию.'})
        if self.auto_price and self.commission_percent is not None and 0<=self.commission_percent<100:
            self.price=self.pricing['price']
        if self.old_price is not None and self.price is not None and self.old_price <= self.price: raise ValidationError({'old_price':'Старая цена должна быть выше текущей.'})

class ProductSize(models.Model):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='variants')
    label = models.CharField('Размер',max_length=20,help_text='Например 42, 42.5, M или Единый.')
    foot_length_cm = models.DecimalField('Длина стопы, см',max_digits=4,decimal_places=1,null=True,blank=True,validators=[MinValueValidator(1)])
    chest_cm = models.DecimalField('Обхват груди изделия, см',max_digits=5,decimal_places=1,null=True,blank=True,validators=[MinValueValidator(1)])
    waist_cm = models.DecimalField('Обхват талии изделия, см',max_digits=5,decimal_places=1,null=True,blank=True,validators=[MinValueValidator(1)])
    hips_cm = models.DecimalField('Обхват бёдер изделия, см',max_digits=5,decimal_places=1,null=True,blank=True,validators=[MinValueValidator(1)])
    length_cm = models.DecimalField('Длина изделия, см',max_digits=5,decimal_places=1,null=True,blank=True,validators=[MinValueValidator(1)])
    sleeve_cm = models.DecimalField('Длина рукава, см',max_digits=5,decimal_places=1,null=True,blank=True,validators=[MinValueValidator(1)])
    quantity = models.PositiveIntegerField('Количество в наличии',default=0)
    position = models.PositiveIntegerField('Порядок',default=0)
    class Meta:
        ordering=['position','pk']; verbose_name='Размер и остаток'; verbose_name_plural='Размеры, замеры и остатки'
        constraints=[models.UniqueConstraint(fields=['product','label'],name='unique_product_size')]
    def __str__(self): return self.label

class ProductMedia(OrderedModel):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='media')
    kind = models.CharField('Тип',max_length=10,choices=[('image','Фото'),('video','Видео')],default='image')
    file = models.FileField('Файл',upload_to='products/%Y/%m/',blank=True,validators=[FileExtensionValidator(IMAGE_EXTENSIONS+VIDEO_EXTENSIONS),validate_media_size])
    url = models.CharField('Путь или URL',max_length=1000,blank=True,help_text='Для готовых файлов. Загруженный файл имеет приоритет.')
    poster = models.ImageField('Обложка видео',upload_to='posters/',blank=True)
    alt = models.CharField('Описание',max_length=250,blank=True)
    class Meta(OrderedModel.Meta):
        verbose_name='Фото или видео'; verbose_name_plural='Фото и видео'
    def save(self,*args,**kwargs):
        from .media_optimization import optimize_upload
        for name,kind in [('file',self.kind),('poster','image')]:
            field=getattr(self,name)
            if field and not field._committed:
                optimized=optimize_upload(field,kind)
                if optimized is not field:setattr(self,name,optimized)
        super().save(*args,**kwargs)
    def __str__(self): return self.alt or f'{self.get_kind_display()} #{self.pk}'
    def clean(self):
        if not self.file and not self.url: raise ValidationError('Загрузите файл или задайте путь.')
        if self.file:
            ext=Path(self.file.name).suffix.lower().lstrip('.')
            if ext not in (IMAGE_EXTENSIONS if self.kind=='image' else VIDEO_EXTENSIONS): raise ValidationError({'file':'Тип файла не соответствует выбранному типу медиа.'})
            if self.kind=='image':
                from PIL import Image
                try:
                    Image.open(self.file).verify()
                except Exception as exc: raise ValidationError({'file':'Не удалось прочитать изображение.'}) from exc
                finally: self.file.seek(0)

class Contact(OrderedModel):
    channel = models.CharField('Канал',max_length=20,choices=[('avito','Авито'),('whatsapp','WhatsApp'),('telegram','Telegram'),('instagram','Instagram'),('email','Email')],unique=True)
    label = models.CharField('Заголовок',max_length=100)
    description = models.CharField('Подпись',max_length=250,blank=True)
    url = models.URLField('Ссылка',blank=True,help_text='Для соцсети, группы или страницы магазина.')
    email = models.EmailField('Электронная почта',blank=True)
    order_url = models.URLField('Общая ссылка для заказа',blank=True,help_text='Одна ссылка WhatsApp или Telegram для заказа всех товаров. Укажите личную переписку, а не группу.')
    class Meta(OrderedModel.Meta):
        verbose_name='Контакт'; verbose_name_plural='Контакты и социальные сети'
    def __str__(self): return self.get_channel_display()

class SiteSettings(models.Model):
    primary_order_method = models.ForeignKey('OrderMethod',verbose_name='Главный способ заказа',null=True,blank=True,on_delete=models.SET_NULL,help_text='Эта площадка станет большой главной кнопкой. Если она выключена, используется первый доступный способ по порядку.')
    name = models.CharField('Название магазина',max_length=150,default='SHUKHRAT COLLECTION')
    logo = models.ImageField('Знак логотипа',upload_to='brand/',blank=True)
    wordmark = models.ImageField('Название логотипом',upload_to='brand/',blank=True)
    favicon = models.ImageField('Значок вкладки',upload_to='brand/',blank=True)
    announcement = models.CharField('Верхняя строка',max_length=250,default='ХОРОШАЯ ПАРА МЕНЯЕТ ВСЁ')
    announcement_note = models.CharField('Дополнение верхней строки',max_length=200,default='Доставка по всей России ↗')
    about_eyebrow = models.CharField('Надпись над блоком о магазине',max_length=200,default='БОЛЬШЕ, ЧЕМ ПРОСТО ОБУВЬ')
    about_title = models.TextField('Заголовок о магазине',default='Не откладывай\nсвой стиль\nна потом.')
    about_text = models.TextField('Текст о магазине',default='Мы собираем вещи, которые легко становятся любимыми. Для прогулок без маршрута, больших планов и обычных дней.')
    about_image = models.ImageField('Фото о магазине',upload_to='site/',blank=True)
    about_caption = models.CharField('Подпись на фото',max_length=200,default='EVERYDAY. EVERYWHERE.')
    social_title = models.CharField('Заголовок соцсетей',max_length=200,default='Наши товары — там, где тебе удобно')
    social_text = models.TextField('Текст соцсетей',default='Смотри объявления на Авито, присоединяйся к группам WhatsApp и Telegram, следи за фотографиями и видео в Instagram.')
    contact_title = models.CharField('Заголовок блока связи',max_length=200,default='Твоя пара уже ждёт.')
    contact_text = models.TextField('Текст блока связи',default='Поможем выбрать размер, покажем детали и расскажем о доставке.')
    footer_text = models.CharField('Текст подвала',max_length=200,default='Обувь. Стиль. Твой ритм.')
    delivery_text = models.TextField('Доставка',default='Способ, стоимость и сроки доставки согласуем в переписке до оформления заказа. Перед отправкой покажем фотографии выбранной пары.')
    returns_text = models.TextField('Оплата и возврат',default='Условия оплаты, примерки и возврата уточняются у продавца до покупки.')
    size_help = models.TextField('Помощь с размером',default='Измерь обе стопы от пятки до самого длинного пальца. Сравни большее значение с замерами конкретной модели. Сантиметры — длина стопы, не стельки.')
    intro_enabled = models.BooleanField('Показывать заставку',default=True)
    intro_once = models.BooleanField('Заставка один раз за посещение',default=False)
    class Meta:
        verbose_name='Настройки магазина'; verbose_name_plural='Настройки магазина'
    def save(self,*args,**kwargs): self.pk=1; super().save(*args,**kwargs)
    def __str__(self): return self.name

class ProductAttribute(OrderedModel):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='attributes')
    name = models.CharField('Характеристика',max_length=100)
    value = models.CharField('Значение',max_length=250)
    class Meta(OrderedModel.Meta):
        verbose_name='Дополнительная характеристика'; verbose_name_plural='Дополнительные характеристики'
    def __str__(self): return f'{self.name}: {self.value}'

class Benefit(OrderedModel):
    icon = models.CharField('Значок',max_length=5,default='✓')
    text = models.CharField('Текст',max_length=150)
    class Meta(OrderedModel.Meta):
        verbose_name='Преимущество магазина'; verbose_name_plural='Преимущества магазина'
    def __str__(self): return self.text

class PublicationSettings(models.Model):
    telegram_enabled = models.BooleanField('Включить отправку в Telegram',default=False)
    telegram_chat_id = models.CharField('ID Telegram-группы или канала',max_length=120,blank=True,help_text='Например -1001234567890 или @channel. Бот должен иметь право отправлять сообщения.')
    public_site_url = models.URLField('Публичный адрес сайта',blank=True,help_text='Пока сайт локальный, оставьте пустым: localhost-ссылки не попадут в пост.')
    class Meta:
        verbose_name='Настройки публикаций'; verbose_name_plural='Настройки публикаций'
    def save(self,*args,**kwargs): self.pk=1; super().save(*args,**kwargs)
    def __str__(self): return 'Telegram и публикации в группы'

class Publication(models.Model):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='publications',verbose_name='Товар')
    channel = models.CharField('Площадка',max_length=20,choices=[('telegram','Telegram-группа'),('whatsapp','WhatsApp-группа')])
    status = models.CharField('Статус',max_length=20,default='waiting',choices=[('waiting','Ожидает настройки'),('queued','В очереди'),('sending','Отправляется'),('sent','Опубликовано'),('manual','Готово к ручной отправке'),('error','Ошибка'),('uncertain','Нужно проверить отправку')])
    text = models.TextField('Текст публикации')
    media_snapshot = models.JSONField('Медиа публикации',default=list,blank=True)
    target = models.CharField('Группа назначения',max_length=120,blank=True)
    message_ids = models.JSONField('ID сообщений Telegram',default=list,blank=True)
    error = models.TextField('Пояснение',blank=True)
    created_at = models.DateTimeField('Создано',auto_now_add=True)
    updated_at = models.DateTimeField('Изменено',auto_now=True)
    sent_at = models.DateTimeField('Дата публикации',null=True,blank=True)
    class Meta:
        ordering=['-updated_at']; verbose_name='Публикация'; verbose_name_plural='Публикации в группы'
        constraints=[models.UniqueConstraint(fields=['product','channel'],name='unique_product_channel_publication')]
    def __str__(self): return f'{self.product.sku} — {self.get_channel_display()} — {self.get_status_display()}'


class ProductNumber(models.Model):
    """Internal atomic counter: numbers are not reused after a product is deleted."""
    value = models.PositiveBigIntegerField(default=0)


class OrderMethod(OrderedModel):
    name = models.CharField('Название площадки',max_length=100)
    slug = models.SlugField('Код',unique=True,max_length=80)
    button_text = models.CharField('Текст кнопки',max_length=120,help_text='Например «Заказать на Авито» или «Написать в VK».')
    individual_link = models.BooleanField('Отдельная ссылка у каждого товара',default=False,help_text='Для объявлений и карточек на маркетплейсах. Иначе используется одна общая ссылка для всех товаров.')
    url = models.URLField('Общая ссылка для заказов',blank=True,help_text='Для личной переписки или магазина. Для площадки с индивидуальными ссылками не используется.')
    class Meta(OrderedModel.Meta):
        verbose_name='Способ заказа'; verbose_name_plural='Способы заказа'
    def __str__(self):return self.name

class ProductOrderLink(models.Model):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='order_links')
    method = models.ForeignKey(OrderMethod,verbose_name='Площадка',on_delete=models.CASCADE,limit_choices_to={'individual_link':True})
    url = models.URLField('Ссылка на этот товар')
    class Meta:
        verbose_name='Ссылка заказа товара'; verbose_name_plural='Ссылки на товар на площадках'
        constraints=[models.UniqueConstraint(fields=['product','method'],name='unique_product_order_method')]
    def __str__(self):return f'{self.product.sku} — {self.method.name}'
    def clean(self):
        if self.method_id and not self.method.individual_link:
            raise ValidationError({'method':'Для этой площадки используется общая ссылка из раздела «Способы заказа».'})

class KnowledgeArticle(OrderedModel):
    title = models.CharField('Вопрос или тема',max_length=200)
    keywords = models.CharField('Ключевые слова',max_length=500,blank=True,help_text='Через запятую, например: доставка, достав, отправ, срок.')
    answer = models.TextField('Ответ для покупателя')
    class Meta(OrderedModel.Meta):
        verbose_name='Статья базы знаний'; verbose_name_plural='База знаний консультанта'
    def __str__(self):return self.title

class AssistantSettings(models.Model):
    enabled = models.BooleanField('Показывать чат на сайте',default=True)
    use_dify = models.BooleanField('Включить ответы ИИ через Dify',default=False,help_text='Нужен ключ приложения DIFY_API_KEY в .env. Без него работают только ответы из базы знаний.')
    title = models.CharField('Название чата',max_length=100,default='Помощник SHUKHRAT')
    greeting = models.TextField('Приветствие',default='Привет! Помогу узнать о доставке, размерах и товарах. Что тебя интересует?')
    unknown_answer = models.TextField('Если ответ не найден',default='В базе знаний пока нет точного ответа. Уточни вопрос у продавца через способы заказа на странице товара.')
    class Meta:
        verbose_name='Настройки консультанта'; verbose_name_plural='Настройки консультанта'
    def save(self,*args,**kwargs):self.pk=1;super().save(*args,**kwargs)
    def __str__(self):return 'Чат и подключение Dify'
