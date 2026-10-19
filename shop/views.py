from django.conf import settings
from django.http import FileResponse, Http404
from django.views.decorators.http import require_GET
# Explicit allowlist: never expose source code, environment files, or SQLite.
PUBLIC_FILES = {'index.html','product.html','style.css','products.js','app.js','product.js','recommendations.js','categories.js','catalog-gallery.js','gallery.js','contacts.js','mobile-nav.js','intro.js','api-client.js','order-message.js','assistant-widget.js'}
@require_GET
def storefront(request, filename='index.html'):
    if filename not in PUBLIC_FILES: raise Http404
    path=settings.BASE_DIR/filename
    if not path.is_file(): raise Http404
    content_type='text/html; charset=utf-8' if filename.endswith('.html') else 'text/css; charset=utf-8' if filename.endswith('.css') else 'application/javascript; charset=utf-8'
    return FileResponse(path.open('rb'),content_type=content_type)
