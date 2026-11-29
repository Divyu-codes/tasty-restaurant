from django.db import migrations


def seed_more_desserts(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    items = [
        {
            'name': 'Black Forest Cake',
            'description': 'Soft chocolate sponge layered with whipped cream and cherries.',
            'price': 180,
            'category': 'dessert',
        },
        {
            'name': 'Red Velvet Cake',
            'description': 'Moist red velvet cake with a smooth cream cheese finish.',
            'price': 190,
            'category': 'dessert',
        },
        {
            'name': 'Butterscotch Cake',
            'description': 'Classic butterscotch cake topped with caramel crunch and cream.',
            'price': 175,
            'category': 'dessert',
        },
        {
            'name': 'Chocolate Pastry',
            'description': 'Rich chocolate pastry with soft layers and a creamy topping.',
            'price': 95,
            'category': 'dessert',
        },
        {
            'name': 'Pineapple Pastry',
            'description': 'Light pineapple pastry with fluffy sponge and fresh cream.',
            'price': 90,
            'category': 'dessert',
        },
    ]

    for item in items:
        MenuItem.objects.update_or_create(
            name=item['name'],
            defaults={
                'description': item['description'],
                'price': item['price'],
                'category': item['category'],
                'available': True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0014_order_approval_status'),
    ]

    operations = [
        migrations.RunPython(seed_more_desserts, migrations.RunPython.noop),
    ]
