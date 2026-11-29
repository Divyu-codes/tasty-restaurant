from django.db import migrations


def seed_appetizer_burgers(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    items = [
        {
            'name': 'Veg Burger',
            'description': 'Crispy veg patty burger with lettuce, tomato, and creamy sauce.',
            'price': 149,
            'category': 'appetizer',
        },
        {
            'name': 'Cheese Burger',
            'description': 'Loaded burger with a cheesy veg patty, fresh veggies, and signature mayo.',
            'price': 169,
            'category': 'appetizer',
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
        ('hii', '0017_add_more_appetizers'),
    ]

    operations = [
        migrations.RunPython(seed_appetizer_burgers, migrations.RunPython.noop),
    ]
