import io
import json
import os
import zipfile
from unittest.mock import patch
from urllib.error import URLError, HTTPError
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Category, Brand, Product, ProductSize, ProductMedia, Publication, PublicationSettings
from .publications import request_publication, process_one, send_telegram, PublicationError

class PublicationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        root=Category.objects.create(name='Обувь',slug='shoes',product_type='shoes')
        category=Category.objects.create(name='Кеды',slug='sneakers',parent=root)
        brand=Brand.objects.create(name='Nike')
        cls.product=Product.objects.create(name='Пара',sku='SH-POST',category=category,brand=brand,price=5000,description='Описание')
        ProductSize.objects.create(product=cls.product,label='42',quantity=2,foot_length_cm='26.5')
        cls.admin=get_user_model().objects.create_superuser('tester','','test-password-only')
    def test_waiting_when_bot_not_configured(self):
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':''}):
            obj,_=request_publication(self.product,'telegram')
            self.assertEqual(obj.status,'waiting');self.assertFalse(process_one())
        self.assertIn('26,5 см',obj.text)
        self.assertNotIn('localhost',obj.text)
    def test_whatsapp_prepares_without_sending(self):
        with patch('shop.publications.urlopen') as network:
            obj,_=request_publication(self.product,'whatsapp')
            self.assertEqual(obj.status,'manual');network.assert_not_called()
    def test_ordinary_save_does_not_duplicate(self):
        obj,_=request_publication(self.product,'telegram');obj.status='sent';obj.message_ids=[123];obj.save()
        self.product.description='Изменено';self.product.save()
        same,created=request_publication(self.product,'telegram')
        self.assertFalse(created);self.assertNotIn('Изменено',same.text);self.assertEqual(same.message_ids,[123])
        same,created=request_publication(self.product,'telegram',repeat=True)
        self.assertTrue(created);self.assertIn('Изменено',same.text)
    def test_in_flight_cannot_be_republished(self):
        obj,_=request_publication(self.product,'telegram');obj.status='sending';obj.save()
        self.assertFalse(request_publication(self.product,'telegram',repeat=True)[1])
    def test_worker_success_and_no_second_send(self):
        PublicationSettings.objects.create(telegram_enabled=True,telegram_chat_id='-100123')
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'123:fake-token'}),patch('shop.publications.send_telegram',return_value=[99]) as send:
            obj,_=request_publication(self.product,'telegram')
            self.assertTrue(process_one());self.assertFalse(process_one());send.assert_called_once()
            obj.refresh_from_db();self.assertEqual(obj.status,'sent');self.assertEqual(obj.message_ids,[99]);self.assertIsNotNone(obj.sent_at)
    def test_worker_timeout_is_not_automatically_retried(self):
        PublicationSettings.objects.create(telegram_enabled=True,telegram_chat_id='-100123')
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'123:fake-token'}),patch('shop.publications.urlopen',side_effect=URLError('timeout')) as send:
            obj,_=request_publication(self.product,'telegram');process_one();obj.refresh_from_db()
            self.assertEqual(obj.status,'uncertain');self.assertFalse(process_one());send.assert_called_once()
    def test_worker_rejects_hidden_product(self):
        PublicationSettings.objects.create(telegram_enabled=True,telegram_chat_id='-100123')
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'123:fake-token'}),patch('shop.publications.send_telegram') as send:
            obj,_=request_publication(self.product,'telegram');self.product.is_active=False;self.product.save();process_one()
            obj.refresh_from_db();self.assertEqual(obj.status,'error');send.assert_not_called()
    def test_caption_limit_and_keeps_avito_link(self):
        self.product.description='Длинное описание '*400
        from .models import OrderMethod, ProductOrderLink
        method=OrderMethod.objects.get(slug='avito')
        ProductOrderLink.objects.create(product=self.product,method=method,url='https://www.avito.ru/item/123')
        ProductMedia.objects.create(product=self.product,url='/assets/shoe3.jpg')
        obj,_=request_publication(self.product,'whatsapp')
        self.assertLessEqual(len(obj.text),1024);self.assertIn('https://www.avito.ru/item/123',obj.text)
    def test_album_is_sent_in_one_request(self):
        obj,_=request_publication(self.product,'telegram');obj.target='-100123';obj.media_snapshot=[{'type':'image','src':'https://example.com/1.jpg'},{'type':'video','src':'https://example.com/2.mp4'}]
        response=io.BytesIO(json.dumps({'ok':True,'result':[{'message_id':1},{'message_id':2}]}).encode())
        with patch('shop.publications.urlopen',return_value=response) as send:
            self.assertEqual(send_telegram(obj,'123:fake-token'),[1,2]);send.assert_called_once()
            request=send.call_args.args[0];self.assertTrue(request.full_url.endswith('/sendMediaGroup'));self.assertIn(b'photo',request.data);self.assertIn(b'video',request.data)
    def test_too_many_files_are_rejected_before_network(self):
        obj,_=request_publication(self.product,'telegram');obj.media_snapshot=[{'type':'image','src':'https://example.com/photo.jpg'}]*11
        with patch('shop.publications.urlopen') as send:
            with self.assertRaises(PublicationError):send_telegram(obj,'123:fake-token')
            send.assert_not_called()
    def test_preview_download_and_manual_confirmation(self):
        obj,_=request_publication(self.product,'whatsapp')
        preview=reverse('admin:shop_publication_preview',args=[obj.pk]);download=reverse('admin:shop_publication_download',args=[obj.pk]);confirm=reverse('admin:shop_publication_confirm',args=[obj.pk])
        self.assertEqual(self.client.get(preview).status_code,302)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(preview),'Скопировать текст')
        response=self.client.get(download)
        with zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content))) as zip:self.assertEqual(zip.read('post.txt').decode(),obj.text)
        self.assertEqual(self.client.get(confirm).status_code,405)
        self.assertEqual(self.client.post(confirm).status_code,302);obj.refresh_from_db();self.assertEqual(obj.status,'sent')
    def test_settings_and_tokens_not_in_public_api(self):
        PublicationSettings.objects.create(telegram_enabled=True,telegram_chat_id='-100PRIVATE')
        self.assertNotIn('-100PRIVATE',self.client.get('/api/v1/bootstrap/').content.decode())
    def test_product_form_controls_visible(self):
        self.client.force_login(self.admin)
        response=self.client.get(reverse('admin:shop_product_change',args=[self.product.pk]))
        for label in ['Опубликовать на сайте','Опубликовать в Telegram-группе','Подготовить для WhatsApp-группы','Повторная публикация']:
            self.assertContains(response,label)
    def test_targeted_dispatch_does_not_send_older_requests(self):
        PublicationSettings.objects.create(telegram_enabled=True,telegram_chat_id='@channel')
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'123:fake-token'}),patch('shop.publications.send_telegram',return_value=[42]) as send:
            older,_=request_publication(self.product,'telegram')
            other=Product.objects.create(name='Other',category=self.product.category,brand=self.product.brand,price=100)
            selected,_=request_publication(other,'telegram')
            self.assertTrue(process_one(publication_id=selected.pk))
            older.refresh_from_db();selected.refresh_from_db()
            self.assertEqual(older.status,'queued');self.assertEqual(selected.status,'sent')
            self.assertEqual(send.call_args.args[0].pk,selected.pk)
            self.assertFalse(process_one(publication_id=selected.pk));send.assert_called_once()
    def test_vercel_admin_dispatch_runs_after_commit(self):
        from types import SimpleNamespace
        from django.test import override_settings,RequestFactory
        from django.contrib.admin.sites import AdminSite
        from .admin import ProductAdmin
        PublicationSettings.objects.create(telegram_enabled=True,telegram_chat_id='@channel')
        model_admin=ProductAdmin(Product,AdminSite())
        form=SimpleNamespace(instance=self.product,cleaned_data={'publish_telegram':True},save_m2m=lambda:None)
        with override_settings(IS_VERCEL=True),patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'123:fake-token'}),patch.object(model_admin,'message_user'),patch('shop.publications.send_telegram',return_value=[42]) as send:
            with self.captureOnCommitCallbacks(execute=True):
                model_admin.save_related(RequestFactory().post('/admin/'),form,[],True)
                send.assert_not_called()
            send.assert_called_once()
            self.assertEqual(Publication.objects.get(product=self.product,channel='telegram').status,'sent')

    def test_vercel_admin_dispatch_resumes_existing_queue_without_duplicate(self):
        from types import SimpleNamespace
        from django.test import override_settings,RequestFactory
        from django.contrib.admin.sites import AdminSite
        from .admin import ProductAdmin
        PublicationSettings.objects.create(telegram_enabled=True,telegram_chat_id='@channel')
        model_admin=ProductAdmin(Product,AdminSite())
        form=SimpleNamespace(instance=self.product,cleaned_data={'publish_telegram':True},save_m2m=lambda:None)
        with override_settings(IS_VERCEL=True),patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'123:fake-token'}),patch.object(model_admin,'message_user'),patch('shop.publications.send_telegram',return_value=[42]) as send:
            existing,_=request_publication(self.product,'telegram')
            with self.captureOnCommitCallbacks(execute=True):model_admin.save_related(RequestFactory().post('/admin/'),form,[],True)
            existing.refresh_from_db();self.assertEqual(existing.status,'sent')
            with self.captureOnCommitCallbacks(execute=True):model_admin.save_related(RequestFactory().post('/admin/'),form,[],True)
            send.assert_called_once()
