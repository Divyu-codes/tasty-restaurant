from django.db import migrations


def seed_delivery_partners(apps, schema_editor):
    DeliveryPartner = apps.get_model('hii', 'DeliveryPartner')

    partners = [
        {
            'name': 'Rohit Kumar',
            'phone': '9876512001',
            'vehicle': 'Bike',
            'default_status': 'Rider is on the way.',
            'default_delivery_minutes': 25,
            'is_active': True,
        },
        {
            'name': 'Aman Verma',
            'phone': '9876512002',
            'vehicle': 'Scooter',
            'default_status': 'Delivery partner has picked up the order.',
            'default_delivery_minutes': 30,
            'is_active': True,
        },
    ]

    for partner in partners:
        DeliveryPartner.objects.update_or_create(
            phone=partner['phone'],
            defaults=partner,
        )


def unseed_delivery_partners(apps, schema_editor):
    DeliveryPartner = apps.get_model('hii', 'DeliveryPartner')
    DeliveryPartner.objects.filter(phone__in=['9876512001', '9876512002']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0022_deliverypartner_order_delivery_partner'),
    ]

    operations = [
        migrations.RunPython(seed_delivery_partners, unseed_delivery_partners),
    ]
