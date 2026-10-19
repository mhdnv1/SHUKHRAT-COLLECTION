from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase,TestCase,override_settings
from .media_optimization import optimize_upload
from .models import Category,Brand,Product,ProductMedia

class OptimizationTests(SimpleTestCase):
    def test_large_photo_is_resized_and_smaller(self):
        buffer=BytesIO();Image.new('RGB',(3200,2400),'white').save(buffer,'PNG')
        source=SimpleUploadedFile('photo.png',buffer.getvalue())
        result=optimize_upload(source)
        self.assertTrue(result.name.endswith('.webp'))
        self.assertLess(result.size,source.size)
        with Image.open(result) as image:self.assertEqual(image.size,(2000,1500))
    def test_animation_is_preserved(self):
        buffer=BytesIO();Image.new('RGB',(20,20),'red').save(buffer,'GIF',save_all=True,append_images=[Image.new('RGB',(20,20),'blue')])
        source=SimpleUploadedFile('animation.gif',buffer.getvalue())
        self.assertIs(optimize_upload(source),source)
    def test_missing_encoder_preserves_video(self):
        source=SimpleUploadedFile('video.mp4',b'original')
        with patch('shop.media_optimization.shutil.which',return_value=None):self.assertIs(optimize_upload(source,'video'),source)
        self.assertEqual(source.read(),b'original')

class MediaSaveTests(TestCase):
    def test_upload_is_optimized_once_on_save(self):
        category=Category.objects.create(name='Test',slug='test')
        product=Product.objects.create(name='Test',category=category,brand=Brand.objects.create(name='Test'),price=100)
        buffer=BytesIO();Image.new('RGB',(3000,2000),'white').save(buffer,'PNG')
        with TemporaryDirectory() as directory,override_settings(MEDIA_ROOT=directory):
            media=ProductMedia.objects.create(product=product,file=SimpleUploadedFile('photo.png',buffer.getvalue()))
            self.assertTrue(media.file.name.endswith('.webp'))
            self.assertTrue(Path(media.file.path).exists())
            with patch('shop.media_optimization.optimize_upload') as optimize:
                media.alt='Updated';media.save();optimize.assert_not_called()
