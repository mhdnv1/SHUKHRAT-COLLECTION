import json
import io
import os
from unittest.mock import patch
from django.test import TestCase
from django.core.cache import cache
from .models import AssistantSettings,KnowledgeArticle,Category,Product,Brand,ProductSize
class AssistantTests(TestCase):
    def setUp(self):
        cache.clear()
        self.config=AssistantSettings.objects.create()
        self.article=KnowledgeArticle.objects.create(title='Доставка',keywords='достав,отправ',answer='Срок уточняется у продавца.')
        root=Category.objects.create(name='Обувь',slug='shoes',product_type='shoes')
        child=Category.objects.create(name='Кеды',slug='sneakers',parent=root)
        self.product=Product.objects.create(name='Пара',brand=Brand.objects.create(name='Nike'),category=child,price=5000)
        ProductSize.objects.create(product=self.product,label='42',foot_length_cm=26.5,quantity=2)
    def ask(self,**payload):return self.client.post('/api/v1/assistant/chat/',payload,content_type='application/json')
    def test_no_key_uses_knowledge_and_no_external_request(self):
        with patch('shop.assistant.urlopen') as send:
            result=self.ask(message='Как работает доставка?').json()
            self.assertEqual(result['mode'],'knowledge');self.assertIn('Срок уточняется',result['answer']);send.assert_not_called()
    def test_live_price_and_stock_bypass_model(self):
        self.config.use_dify=True;self.config.save()
        with patch.dict(os.environ,{'DIFY_API_KEY':'secret'}),patch('shop.assistant.urlopen') as send:
            result=self.ask(message='Какая цена и наличие?',product_id=self.product.pk).json()
            self.assertEqual(result['mode'],'catalog');self.assertIn('5000',result['answer']);self.assertIn('42 EU',result['answer']);send.assert_not_called()
            self.product.variants.update(quantity=0)
            self.assertIn('нет в наличии',self.ask(message='Наличие?',product_id=self.product.pk).json()['answer'])
    def test_hidden_product_and_hidden_article_not_returned(self):
        self.product.is_active=False;self.product.save();self.article.is_active=False;self.article.save()
        result=self.ask(message='Доставка и цена Nike',product_id=self.product.pk).json()
        self.assertEqual(result['products'],[]);self.assertNotIn(self.article.answer,result['answer'])
    def test_dify_receives_public_context_and_key_stays_private(self):
        self.config.use_dify=True;self.config.save()
        response=io.BytesIO(json.dumps({'answer':'Вот условия доставки.'}).encode())
        with patch.dict(os.environ,{'DIFY_API_KEY':'app-test-secret'}),patch('shop.assistant.urlopen',return_value=response) as send:
            result=self.ask(message='Расскажи про доставку',visitor='visitor_test_123').json()
            self.assertEqual(result['mode'],'ai')
            payload=json.loads(send.call_args.args[0].data)
            self.assertIn(self.article.answer,payload['inputs']['shop_context'])
            self.assertEqual(payload['query'],'Расскажи про доставку')
            self.assertNotIn('app-test-secret',str(result))
            self.assertNotIn('app-test-secret',self.client.get('/api/v1/assistant/config/').content.decode())
    def test_provider_failure_falls_back(self):
        self.config.use_dify=True;self.config.save()
        with patch.dict(os.environ,{'DIFY_API_KEY':'secret'}),patch('shop.assistant.urlopen',side_effect=TimeoutError):
            result=self.ask(message='Доставка').json();self.assertEqual(result['mode'],'knowledge');self.assertIn(self.article.answer,result['answer'])
    def test_disabled_and_validation(self):
        self.assertEqual(self.ask(message='').status_code,400)
        self.assertEqual(self.ask(message='x'*1501).status_code,400)
        self.config.enabled=False;self.config.save()
        self.assertFalse(self.client.get('/api/v1/assistant/config/').json()['enabled'])
        self.assertEqual(self.ask(message='Привет').status_code,404)
    def test_rate_limit(self):
        for _ in range(10):self.assertEqual(self.ask(message='Привет').status_code,200)
        self.assertEqual(self.ask(message='Привет').status_code,429)

    def test_agent_stream_is_assembled(self):
        self.config.use_dify=True;self.config.save()
        response=io.BytesIO(('data: '+json.dumps({'event':'agent_message','answer':'Доставка '})+'\n\n'+'data: '+json.dumps({'event':'agent_message','answer':'по России.'})+'\n\n'+'data: '+json.dumps({'event':'message','answer':'Доставка по России.'})+'\n\n'+'data: '+json.dumps({'event':'message_end'})+'\n\n').encode())
        response.headers={'Content-Type':'text/event-stream'}
        with patch.dict(os.environ,{'DIFY_API_KEY':'app-test-secret'}),patch('shop.assistant.urlopen',return_value=response):
            result=self.ask(message='Расскажи про доставку').json()
            self.assertEqual(result['mode'],'ai')
            self.assertEqual(result['answer'],'Доставка по России.')
