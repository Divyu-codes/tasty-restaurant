from django.db import migrations


def seed_main_course_pizzas(apps, schema_editor):
    MenuItem = apps.get_model('hii', 'MenuItem')
    items = [
        {
            'name': 'Farmhouse Pizza',
            'description': 'Loaded farmhouse pizza with onion, capsicum, tomato, and melted cheese.',
            'price': 249,
            'category': 'main',
        },
        {
            'name': 'Cheese Burst Pizza',
            'description': 'Rich cheese burst pizza with a gooey center and herby crust.',
            'price': 289,
            'category': 'main',
        },
        {
            'name': 'Veggie Supreme Pizza',
            'description': 'A colorful pizza topped with fresh vegetables, olives, and extra cheese.',
            'price': 269,
            'category': 'main',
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
        ('hii', '0009_add_nonveg_items'),
    ]

    operations = [
        migrations.RunPython(seed_main_course_pizzas, migrations.RunPython.noop),
    ]
