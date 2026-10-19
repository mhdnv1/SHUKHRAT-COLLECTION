from django.db import migrations

def remove_percentage_badges(apps,schema_editor):
    Badge=apps.get_model('shop','Badge')
    Product=apps.get_model('shop','Product')
    badges=Badge.objects.using(schema_editor.connection.alias).filter(name__contains='%')
    Product.objects.using(schema_editor.connection.alias).filter(badge__in=badges).update(badge=None)
    badges.delete()

class Migration(migrations.Migration):
    dependencies=[('shop','0005_badge_catalog')]
    operations=[migrations.RunPython(remove_percentage_badges,migrations.RunPython.noop)]
