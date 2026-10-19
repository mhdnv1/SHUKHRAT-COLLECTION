from django.db import migrations, models
import django.db.models.deletion

def copy_badges(apps,schema_editor):
    Product=apps.get_model('shop','Product');Badge=apps.get_model('shop','Badge')
    db=schema_editor.connection.alias
    for product in Product.objects.using(db).exclude(badge_text='').iterator():
        badge,_=Badge.objects.using(db).get_or_create(name=product.badge_text)
        Product.objects.using(db).filter(pk=product.pk).update(badge_id=badge.pk)

def restore_text(apps,schema_editor):
    Product=apps.get_model('shop','Product')
    for product in Product.objects.using(schema_editor.connection.alias).select_related('badge').all():
        product.badge_text=product.badge.name if product.badge else ''
        product.save(update_fields=['badge_text'])

class Migration(migrations.Migration):
    dependencies=[('shop','0004_publicationsettings_publication')]
    operations=[
        migrations.CreateModel(name='Badge',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('position',models.PositiveIntegerField(default=0,help_text='Меньшее число показывается раньше.',verbose_name='Порядок')),('is_active',models.BooleanField(default=True,verbose_name='Опубликовано')),('name',models.CharField(max_length=50,unique=True,verbose_name='Текст плашки'))],options={'verbose_name':'Плашка товара','verbose_name_plural':'Плашки товаров','ordering':['position','pk']}),
        migrations.RenameField(model_name='product',old_name='badge',new_name='badge_text'),
        migrations.AddField(model_name='product',name='badge',field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name='products',to='shop.badge',verbose_name='Плашка на карточке',help_text='Выберите готовую плашку. Новые варианты добавляются в разделе «Плашки товаров».')),
        migrations.RunPython(copy_badges,restore_text),
        migrations.RemoveField(model_name='product',name='badge_text'),
    ]
