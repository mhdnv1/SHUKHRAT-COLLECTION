from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Category, Brand, Product, ProductOrderLink, OrderMethod, SiteSettings
class OrderMethodTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        root=Category.objects.create(name='Обувь',slug='shoes',product_type='shoes')
        child=Category.objects.create(name='Кеды',slug='sneakers',parent=root)
        brand=Brand.objects.create(name='Nike')
        cls.product=Product.objects.create(name='Пара',category=child,brand=brand,price=5000)
    def methods(self):return self.client.get(f'/api/v1/products/{self.product.pk}/').json()['orderMethods']
    def test_primary_method_is_selected(self):
        method=OrderMethod.objects.get(slug='telegram');method.url='https://t.me/shop';method.save()
        SiteSettings.objects.create(primary_order_method=method)
        result=self.methods();self.assertEqual(result[0]['slug'],'telegram');self.assertTrue(result[0]['isPrimary']);self.assertEqual(result[0]['url'],method.url)
    def test_arbitrary_platform_and_label(self):
        method=OrderMethod.objects.create(name='VK',slug='vk',button_text='Написать в VK',url='https://vk.com/shop',position=0)
        result=next(item for item in self.methods() if item['slug']=='vk')
        self.assertEqual(result['name'],'VK');self.assertEqual(result['label'],'Написать в VK');self.assertEqual(result['url'],method.url)
    def test_individual_links_do_not_use_common_url(self):
        method=OrderMethod.objects.get(slug='avito');method.url='https://www.avito.ru/shop';method.save()
        self.assertEqual(next(item for item in self.methods() if item['slug']=='avito')['url'],'')
        ProductOrderLink.objects.create(product=self.product,method=method,url='https://www.avito.ru/item/123')
        self.assertEqual(next(item for item in self.methods() if item['slug']=='avito')['url'],'https://www.avito.ru/item/123')
    def test_common_channel_uses_one_url_for_every_product(self):
        method=OrderMethod.objects.get(slug='whatsapp');method.url='https://wa.me/79990000000';method.save()
        with self.assertRaises(ValidationError):ProductOrderLink(product=self.product,method=method,url='https://example.com').full_clean()
        self.assertEqual(next(item for item in self.methods() if item['slug']=='whatsapp')['url'],method.url)
    def test_disabled_primary_falls_back(self):
        method=OrderMethod.objects.get(slug='telegram');SiteSettings.objects.create(primary_order_method=method)
        method.is_active=False;method.save()
        result=self.methods();self.assertNotIn('telegram',[item['slug'] for item in result]);self.assertTrue(result[0]['isPrimary'])
    def test_all_disabled_has_no_buttons(self):
        OrderMethod.objects.update(is_active=False);self.assertEqual(self.methods(),[])
    def test_settings_bootstrap_serializes_primary_fk(self):
        SiteSettings.objects.create(primary_order_method=OrderMethod.objects.first())
        self.assertEqual(self.client.get('/api/v1/bootstrap/').status_code,200)
    def test_admin_inline_and_method_forms(self):
        admin=get_user_model().objects.create_superuser('tester','','test-password')
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse('admin:shop_product_change',args=[self.product.pk])),'Ссылки на товар на площадках')
        self.assertEqual(self.client.get(reverse('admin:shop_ordermethod_changelist')).status_code,200)
