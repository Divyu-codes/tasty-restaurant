from django.db import migrations, models


def seed_menu_items(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    items = [
        {
            'name': 'Tomato Soup',
            'description': 'Fresh tomato soup with herbs and a light creamy finish.',
            'price': 90,
            'category': 'soup',
        },
        {
            'name': 'Sweet Corn Soup',
            'description': 'Comforting sweet corn soup with vegetables and pepper.',
            'price': 95,
            'category': 'soup',
        },
        {
            'name': 'Hot and Sour Soup',
            'description': 'Spicy and tangy soup loaded with vegetables.',
            'price': 99,
            'category': 'soup',
        },
        {
            'name': 'Dal Chawal',
            'description': 'Classic yellow dal served with steamed rice.',
            'price': 110,
            'category': 'desi',
        },
        {
            'name': 'Kadhi Chawal',
            'description': 'Traditional kadhi with rice and a homestyle taste.',
            'price': 120,
            'category': 'desi',
        },
        {
            'name': 'Aloo Naan',
            'description': 'Soft naan stuffed with spiced potato filling.',
            'price': 85,
            'category': 'desi',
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
        ('hii', '0004_realorder_realorderitem'),
    ]

    operations = [
        migrations.AlterField(
            model_name='menuitem',
            name='category',
            field=models.CharField(
                choices=[
                    ('appetizer', 'Appetizer'),
                    ('main', 'Main Course'),
                    ('dessert', 'Dessert'),
                    ('drink', 'Drink'),
                    ('soup', 'Soup'),
                    ('desi', 'Desi'),
                ],
                max_length=20,
            ),
        ),
        migrations.RunPython(seed_menu_items, migrations.RunPython.noop),
    ]
