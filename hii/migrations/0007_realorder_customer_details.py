from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0006_update_soup_desi_prices'),
    ]

    operations = [
        migrations.AddField(
            model_name='realorder',
            name='customer_address',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='realorder',
            name='customer_email',
            field=models.EmailField(blank=True, max_length=254),
        ),
        migrations.AddField(
            model_name='realorder',
            name='customer_name',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='realorder',
            name='customer_phone',
            field=models.CharField(blank=True, max_length=15),
        ),
    ]
