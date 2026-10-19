from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image
from django.test import TestCase, override_settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Category, Brand, Product, ProductSize, ProductMedia, SiteSettings, Contact, Banner
from .admin import ProductForm

def photo(name='pair.png'):
    buffer=BytesIO();Image.new('RGB',(10,10),'white').save(buffer,format='PNG')
    return SimpleUploadedFile(name,buffer.getvalue(),content_type='image/png')

class ShopTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root=Category.objects.create(name='Обувь',slug='shoes',product_type='shoes')
        cls.category=Category.objects.create(name='Мужские кроссовки',slug='men-sneakers',parent=cls.root)
        cls.brand=Brand.objects.create(name='Nike')
        cls.product=Product.objects.create(name='Тестовая пара',sku='SH-TEST',category=cls.category,brand=cls.brand,price=12990,description='<script>alert(1)</script>')
        ProductSize.objects.create(product=cls.product,label='42',quantity=2,foot_length_cm='26.5')
        ProductMedia.objects.create(product=cls.product,url='/assets/shoe3.jpg')
        cls.admin=get_user_model().objects.create_superuser('tester','', 'test-password-only')
        SiteSettings.objects.create(name='SHUKHRAT COLLECTION')
    def test_bootstrap_data(self):
        data=self.client.get('/api/v1/bootstrap/').json()
        self.assertEqual(data['products'][0]['sku'],'SH-TEST')
        self.assertEqual(data['products'][0]['sizeMeasurements']['42'],26.5)
        self.assertEqual(data['products'][0]['variants'][0]['quantity'],2)
        self.assertTrue(data['products'][0]['inStock'])
        self.assertEqual(data['sections'][0]['mainCategory'],'Обувь')
        self.assertNotIn('SECRET_KEY',str(data))
    def test_public_api_is_read_only(self):
        for method in ['post','put','patch','delete']:
            response=getattr(self.client,method)(f'/api/v1/products/{self.product.pk}/',data={},content_type='application/json')
            self.assertEqual(response.status_code,405)
    def test_hidden_product_is_unavailable(self):
        self.product.is_active=False;self.product.save()
        self.assertEqual(self.client.get('/api/v1/bootstrap/').json()['products'],[])
        self.assertEqual(self.client.get(f'/api/v1/products/{self.product.pk}/').status_code,404)
    def test_hidden_parent_hides_products_and_subcategories(self):
        self.root.is_active=False;self.root.save()
        data=self.client.get('/api/v1/bootstrap/').json()
        self.assertEqual(data['products'],[]);self.assertEqual(data['categories'],[])
    def test_hidden_brand_and_media(self):
        ProductMedia.objects.create(product=self.product,url='/assets/hidden.jpg',is_active=False)
        self.assertEqual(len(self.client.get('/api/v1/bootstrap/').json()['products'][0]['media']),1)
        self.brand.is_active=False;self.brand.save()
        self.assertEqual(self.client.get('/api/v1/bootstrap/').json()['products'],[])
    def test_stock_uses_size_quantities(self):
        self.product.variants.update(quantity=0)
        self.assertFalse(self.client.get('/api/v1/bootstrap/').json()['products'][0]['inStock'])
        self.assertEqual(self.client.get('/api/v1/products/?in_stock=true').json()['count'],0)
    def test_api_filters(self):
        self.assertEqual(self.client.get('/api/v1/products/?category=shoes&size=42&search=Тестовая').json()['count'],1)
        self.assertEqual(self.client.get('/api/v1/products/?size=43').json()['count'],0)
    def test_category_and_price_validation(self):
        invalid=Category(name='Третий уровень',slug='third',parent=self.category)
        with self.assertRaises(ValidationError): invalid.full_clean()
        self.product.old_price=100
        with self.assertRaises(ValidationError): self.product.full_clean()
    def test_admin_requires_login(self):
        self.assertEqual(self.client.get('/admin/').status_code,302)
    def test_admin_forms_render_and_update_settings(self):
        self.client.force_login(self.admin)
        for model,pk in [('product',self.product.pk),('category',self.category.pk),('sitesettings',1)]:
            self.assertEqual(self.client.get(reverse(f'admin:shop_{model}_change',args=[pk])).status_code,200)
        self.assertEqual(self.client.get('/admin/').status_code,200)
        SiteSettings.objects.filter(pk=1).update(about_title='Новый заголовок')
        self.assertEqual(self.client.get('/api/v1/bootstrap/').json()['settings']['about_title'],'Новый заголовок')
    def test_multiple_upload_validation(self):
        files=[photo('one.png'),photo('two.png')]
        cleaned=ProductForm.base_fields['upload_media'].clean(files)
        self.assertEqual(len(cleaned),2)
        form=ProductForm();form.cleaned_data={'upload_media':cleaned}
        self.assertEqual(len(form.clean_upload_media()),2)
        form.cleaned_data={'upload_media':[SimpleUploadedFile('bad.png',b'not an image')]}
        with self.assertRaises(ValidationError):form.clean_upload_media()
    def test_media_validation(self):
        bad=ProductMedia(product=self.product,kind='video',file=photo())
        with self.assertRaises(ValidationError):bad.full_clean()
        with self.assertRaises(ValidationError):ProductMedia(product=self.product).full_clean()
    def test_file_upload_storage(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            item=ProductMedia(product=self.product,file=photo());item.full_clean();item.save()
            self.assertTrue(item.file.storage.exists(item.file.name))
    def test_no_sensitive_files_served(self):
        for url in ['/.env','/db.sqlite3','/manage.py','/config/settings.py','/.admin-credentials.txt']:
            self.assertEqual(self.client.get(url).status_code,404)
    def test_email_and_order_contacts(self):
        Contact.objects.create(channel='email',label='Почта',email='shop@example.com')
        data=self.client.get('/api/v1/bootstrap/').json()
        self.assertEqual(data['contacts'][0]['url'],'mailto:shop@example.com')
    def test_demo_seed_is_repeatable(self):
        from django.core.management import call_command
        call_command('seed_demo',verbosity=0)
        Product.objects.filter(sku='SH-0001').update(price=999)
        call_command('seed_demo',verbosity=0)
        self.assertEqual(Product.objects.get(sku='SH-0001').price,999)

    def test_admin_adds_product_with_multiple_files_and_sizes(self):
        self.client.force_login(self.admin)
        payload={'sku':'SH-UPLOAD','name':'Загруженная пара','category':self.category.pk,'brand':self.brand.pk,'price':'5000','color':'Белый','gender':'unisex','season':'Лето','condition':'new','fit':'normal','size_system':'EU','is_active':'on','in_stock':'on','position':'0','upload_media':[photo('front.png'),photo('side.png')],'variants-TOTAL_FORMS':'1','variants-INITIAL_FORMS':'0','variants-MIN_NUM_FORMS':'0','variants-MAX_NUM_FORMS':'1000','variants-0-label':'40','variants-0-foot_length_cm':'25','variants-0-quantity':'3','variants-0-position':'0','media-TOTAL_FORMS':'0','media-INITIAL_FORMS':'0','media-MIN_NUM_FORMS':'0','media-MAX_NUM_FORMS':'1000','attributes-TOTAL_FORMS':'0','attributes-INITIAL_FORMS':'0','attributes-MIN_NUM_FORMS':'0','attributes-MAX_NUM_FORMS':'1000','order_links-TOTAL_FORMS':'0','order_links-INITIAL_FORMS':'0','order_links-MIN_NUM_FORMS':'0','order_links-MAX_NUM_FORMS':'1000','_save':'Сохранить'}
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            response=self.client.post(reverse('admin:shop_product_add'),payload)
            self.assertEqual(response.status_code,302, getattr(response,'context',None) and str(response.context['adminform'].form.errors))
            product=Product.objects.get(name='Загруженная пара')
            self.assertTrue(product.sku.startswith('SH-'))
            self.assertNotEqual(product.sku,'SH-UPLOAD')
            self.assertEqual(product.media.count(),2)
            result=self.client.get(f'/api/v1/products/{product.pk}/').json()
            self.assertEqual(len(result['media']),2)
            self.assertEqual(result['sizes'],['40'])
            self.assertTrue(result['inStock'])

    def test_product_badge_catalog(self):
        from .models import Badge
        badge=Badge.objects.create(name='БЕСТСЕЛЛЕР')
        self.product.badge=badge;self.product.save()
        self.assertEqual(self.client.get(f'/api/v1/products/{self.product.pk}/').json()['badge'],'БЕСТСЕЛЛЕР')
        badge.name='ХИТ';badge.save()
        self.assertEqual(self.client.get(f'/api/v1/products/{self.product.pk}/').json()['badge'],'ХИТ')
        badge.is_active=False;badge.save()
        self.assertEqual(self.client.get(f'/api/v1/products/{self.product.pk}/').json()['badge'],'')
        badge.delete();self.product.refresh_from_db();self.assertIsNone(self.product.badge)

    def test_automatic_discount_uses_prices(self):
        from decimal import Decimal
        self.product.price=Decimal('9990');self.product.old_price=Decimal('12990');self.product.save()
        result=self.client.get(f'/api/v1/products/{self.product.pk}/').json()
        self.assertEqual(result['discountPercent'],23)
        self.product.price=Decimal('10000');self.product.save()
        self.assertEqual(self.product.discount_percent,23)
        self.product.old_price=None;self.assertEqual(self.product.discount_percent,0)
        self.product.old_price=Decimal('0');self.assertEqual(self.product.discount_percent,0)
        self.product.old_price=self.product.price;self.assertEqual(self.product.discount_percent,0)
    def test_percentage_badge_cannot_be_created_manually(self):
        from .models import Badge
        with self.assertRaises(ValidationError):Badge(name='−23%').full_clean()


    def test_product_sku_generated_and_stable(self):
        first=Product.objects.create(name='Авто 1',category=self.category,brand=self.brand,price=100)
        second=Product.objects.create(name='Авто 2',category=self.category,brand=self.brand,price=100)
        self.assertRegex(first.sku,r'^SH-\d{4,}$')
        self.assertNotEqual(first.sku,second.sku)
        original=first.sku;first.price=200;first.save();first.refresh_from_db()
        self.assertEqual(first.sku,original)
        second_sku=second.sku;second.delete()
        third=Product.objects.create(name='Авто 3',category=self.category,brand=self.brand,price=100)
        self.assertNotEqual(third.sku,second_sku)
    def test_product_sku_skips_imported_numbers(self):
        Product.objects.create(name='Импорт',sku='SH-0001',category=self.category,brand=self.brand,price=100)
        new=Product.objects.create(name='Авто',category=self.category,brand=self.brand,price=100)
        self.assertEqual(new.sku,'SH-0002')

class ProductProfileTests(TestCase):
    def test_inheritance_and_category_override(self):
        root=Category.objects.create(name='Одежда',slug='clothing',product_type='clothing')
        child=Category.objects.create(name='Футболки',slug='shirts',parent=root)
        self.assertEqual(child.effective_type,'clothing')
        child.product_type='accessories'
        self.assertEqual(child.effective_type,'accessories')

    def test_clothing_sizes_exclude_foot_measurement(self):
        category=Category.objects.create(name='Одежда',slug='clothing',product_type='clothing')
        category=Category.objects.create(name='Футболки',slug='shirts',parent=category)
        product=Product.objects.create(name='Футболка',category=category,brand=Brand.objects.create(name='Test'),price=1000,composition='100% хлопок',size_system='INT')
        ProductSize.objects.create(product=product,label='M',quantity=1,foot_length_cm='26.5',chest_cm=100,length_cm=70)
        data=self.client.get(f'/api/v1/products/{product.pk}/').json()
        self.assertEqual(data['productType'],'clothing')
        self.assertEqual(data['composition'],'100% хлопок')
        self.assertIsNone(data['variants'][0]['foot_length_cm'])
        self.assertIsNone(data['sizeMeasurements']['M'])
        self.assertEqual(float(data['variants'][0]['chest_cm']),100)

    def test_shoes_exclude_garment_measurements(self):
        category=Category.objects.create(name='Обувь',slug='shoes',product_type='shoes')
        category=Category.objects.create(name='Кеды',slug='casual',parent=category)
        product=Product.objects.create(name='Кеды',category=category,brand=Brand.objects.create(name='Test'),price=1000)
        ProductSize.objects.create(product=product,label='42',quantity=1,foot_length_cm='26.5',chest_cm=100)
        data=self.client.get(f'/api/v1/products/{product.pk}/').json()
        self.assertIsNone(data['variants'][0]['chest_cm'])
        self.assertEqual(float(data['variants'][0]['foot_length_cm']),26.5)

    def test_admin_profile_endpoint_requires_staff_permission(self):
        category=Category.objects.create(name='Одежда',slug='clothing',product_type='clothing')
        url='/admin/shop/product/category-profiles/'
        self.assertEqual(self.client.get(url).status_code,302)
        user=get_user_model().objects.create_superuser('profile-admin','','test-password')
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).json()[str(category.pk)],'clothing')
