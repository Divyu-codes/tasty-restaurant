from django.db import migrations


def update_prices(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    updated_prices = {
        'Tomato Soup': 90,
        'Sweet Corn Soup': 95,
        'Hot and Sour Soup': 99,
        'Dal Chawal': 110,
        'Kadhi Chawal': 120,
        'Aloo Naan': 85,
    }

    for name, price in updated_prices.items():
        MenuItem.objects.filter(name=name).update(price=price)


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0005_add_soup_desi_items'),
    ]

    operations = [
        migrations.RunPython(update_prices, migrations.RunPython.noop),
    ]
