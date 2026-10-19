from django.test import TestCase,override_settings,RequestFactory
from django.http import HttpResponse
from django.core.files.uploadedfile import SimpleUploadedFile
from .middleware import CloudUploadGuard

class DeploymentTests(TestCase):
    def test_collected_assets_include_store_images(self):
        from django.contrib.staticfiles import finders
        self.assertIsNotNone(finders.find('assets/brand/sh-bag-symbol.png'))
    @override_settings(IS_VERCEL=True,MEDIA_STORAGE='local')
    def test_upload_without_cloud_storage_is_explained(self):
        request=RequestFactory().post('/admin/shop/product/add/',{'file':SimpleUploadedFile('x.txt',b'test')})
        result=CloudUploadGuard(lambda r:HttpResponse('OK'))(request)
        self.assertEqual(result.status_code,400)
    @override_settings(IS_VERCEL=True,MEDIA_STORAGE='local')
    def test_product_edits_without_uploads_still_work(self):
        request=RequestFactory().post('/admin/shop/product/add/',{'name':'Test'},format='multipart')
        self.assertEqual(CloudUploadGuard(lambda r:HttpResponse('OK'))(request).status_code,200)
    @override_settings(IS_VERCEL=True,MEDIA_STORAGE='s3')
    def test_request_limit_is_checked_before_processing_file(self):
        request=RequestFactory().post('/admin/shop/product/add/',{'file':SimpleUploadedFile('x.txt',b'test')})
        request.META['CONTENT_LENGTH']='5000000'
        self.assertEqual(CloudUploadGuard(lambda r:HttpResponse('OK'))(request).status_code,413)
