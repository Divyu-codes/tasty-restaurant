from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0013_offer_usage_and_proxy_sync'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='approval_status',
            field=models.CharField(
                choices=[('pending', 'Pending'), ('accepted', 'Accepted'), ('rejected', 'Rejected')],
                db_index=True,
                default='pending',
                max_length=20,
            ),
        ),
    ]
