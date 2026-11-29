import random

from django.db import migrations, models


def populate_booking_ids(apps, schema_editor):
    Booking = apps.get_model('hii', 'Booking')
    used_booking_ids = set(
        Booking.objects.exclude(booking_id__isnull=True)
        .exclude(booking_id='')
        .values_list('booking_id', flat=True)
    )

    for booking in Booking.objects.filter(booking_id__isnull=True):
        while True:
            booking_id = f'TR{random.randint(1000, 9999)}'
            if booking_id not in used_booking_ids:
                used_booking_ids.add(booking_id)
                booking.booking_id = booking_id
                booking.save(update_fields=['booking_id'])
                break


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0023_seed_delivery_partners'),
    ]

    operations = [
        migrations.AddField(
            model_name='booking',
            name='booking_id',
            field=models.CharField(blank=True, editable=False, max_length=6, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='booking',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('confirmed', 'Confirmed'),
                    ('cancelled', 'Cancelled'),
                    ('completed', 'Completed'),
                ],
                default='pending',
                max_length=20,
            ),
        ),
        migrations.RunPython(populate_booking_ids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='booking',
            name='booking_id',
            field=models.CharField(blank=True, editable=False, max_length=6, unique=True),
        ),
    ]
