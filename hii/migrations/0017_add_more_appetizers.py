from django.db import migrations


def seed_more_appetizers(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    items = [
        {
            'name': 'Cheese Garlic Bread',
            'description': 'Toasted garlic bread topped with melted cheese and herbs.',
            'price': 135,
            'category': 'appetizer',
        },
        {
            'name': 'Crispy Corn',
            'description': 'Golden fried crispy corn tossed with onion, capsicum, and spices.',
            'price': 145,
            'category': 'appetizer',
        },
        {
            'name': 'Hara Bhara Kabab',
            'description': 'Soft spinach and peas kababs served with chutney.',
            'price': 155,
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
        ('hii', '0016_update_cake_prices'),
    ]

    operations = [
        migrations.RunPython(seed_more_appetizers, migrations.RunPython.noop),
    ]
