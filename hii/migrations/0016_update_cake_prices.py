from django.db import migrations


def update_cake_prices(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    updated_prices = {
        'Chocolate Cake': 240,
        'Black Forest Cake': 260,
        'Red Velvet Cake': 280,
        'Butterscotch Cake': 250,
    }

    for name, price in updated_prices.items():
        MenuItem.objects.filter(name=name).update(price=price)


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0015_add_more_desserts'),
    ]

    operations = [
        migrations.RunPython(update_cake_prices, migrations.RunPython.noop),
    ]
