from decimal import Decimal
from django.test import TestCase
from .pricing import calculate_price
from .models import Product, Category, Brand
from .admin import ProductForm

class PricingTests(TestCase):
    def test_user_example(self):
        result=calculate_price(250,100,100,10,1)
        self.assertEqual(result['price'],Decimal('778'))
        self.assertEqual(result['commission'],Decimal('77.80'))
        self.assertEqual(result['profit'],Decimal('250.20'))
    def test_no_commission_and_invalid_commission(self):
        self.assertEqual(calculate_price(250,100,100,0,1)['price'],700)
        with self.assertRaises(ValueError):calculate_price(250,100,100,100,1)
    def test_form_calculates_without_manual_price_and_save_updates_price(self):
        parent=Category.objects.create(name='Обувь',slug='shoes')
        category=Category.objects.create(name='Кеды',slug='casual',parent=parent)
        brand=Brand.objects.create(name='Test')
        form=ProductForm(data={'name':'Кеды','category':category.pk,'brand':brand.pk,'auto_price':'on','purchase_cost':250,'delivery_cost':100,'promotion_cost':100,'commission_percent':10,'profit_multiplier':1,'gender':'unisex','condition':'new','fit':'normal','size_system':'EU','position':0})
        self.assertTrue(form.is_valid(),form.errors)
        product=form.save()
        self.assertEqual(product.price,778)
        product.purchase_cost=300;product.save(update_fields=['purchase_cost'])
        product.refresh_from_db();self.assertEqual(product.price,889)
        product.auto_price=False;product.price=1234;product.save()
        self.assertEqual(product.price,1234)
        public=self.client.get(f'/api/v1/products/{product.pk}/').json()
        for key in ['purchase_cost','delivery_cost','promotion_cost','profit_multiplier','commission_percent']:self.assertNotIn(key,public)
    def test_admin_old_price_tracks_current_price_with_eighteen_percent_discount(self):
        from .pricing import old_price_for_discount
        from .admin import ProductAdmin
        from django.contrib.admin.sites import AdminSite
        parent=Category.objects.create(name='Обувь',slug='shoes')
        category=Category.objects.create(name='Кеды',slug='casual',parent=parent)
        product=Product(name='Кеды',category=category,brand=Brand.objects.create(name='Test'),price=778,show_discount=True)
        ProductAdmin(Product,AdminSite()).save_model(None,product,None,False)
        self.assertEqual(product.old_price,Decimal('948.79'))
        self.assertEqual(product.discount_percent,18)
        product.price=1000
        ProductAdmin(Product,AdminSite()).save_model(None,product,None,True)
        self.assertEqual(product.old_price,Decimal('1219.52'))
        self.assertEqual(product.discount_percent,18)
        self.assertIsNone(old_price_for_discount(0))

        product.show_discount=False
        ProductAdmin(Product,AdminSite()).save_model(None,product,None,True)
        product.refresh_from_db()
        self.assertIsNone(product.old_price)
        self.assertEqual(product.discount_percent,0)
