from django.db import migrations, models


def seed_nonveg_items(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    items = [
        {
            'name': 'Butter Chicken',
            'description': 'Tender chicken cooked in a rich buttery tomato gravy with aromatic spices.',
            'price': 280,
            'category': 'nonveg',
        },
        {
            'name': 'Chicken Biryani',
            'description': 'Fragrant basmati rice layered with spiced chicken and slow-cooked for deep flavor.',
            'price': 260,
            'category': 'nonveg',
        },
        {
            'name': 'Chicken Tandoori',
            'description': 'Smoky tandoori chicken marinated with yogurt, chili, and classic Indian herbs.',
            'price': 320,
            'category': 'nonveg',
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
        ('hii', '0008_order_user'),
    ]

    operations = [
        migrations.AlterField(
            model_name='menuitem',
            name='category',
            field=models.CharField(
                choices=[
                    ('appetizer', 'Appetizer'),
                    ('main', 'Main Course'),
                    ('nonveg', 'Non Veg'),
                    ('dessert', 'Dessert'),
                    ('drink', 'Drink'),
                    ('soup', 'Soup'),
                    ('desi', 'Desi'),
                ],
                max_length=20,
            ),
        ),
        migrations.RunPython(seed_nonveg_items, migrations.RunPython.noop),
    ]
