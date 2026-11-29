from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0019_order_payment_method'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='payment_upi_id',
            field=models.CharField(blank=True, max_length=120),
        ),
    ]
