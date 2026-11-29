from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0012_order_delivery_tracking'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='order',
            options={'verbose_name': 'Order', 'verbose_name_plural': 'Orders'},
        ),
        migrations.CreateModel(
            name='PlacedOrder',
            fields=[],
            options={
                'verbose_name': 'Order',
                'verbose_name_plural': 'Orders',
                'proxy': True,
                'indexes': [],
                'constraints': [],
            },
            bases=('hii.order',),
        ),
        migrations.CreateModel(
            name='OfferUsage',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('offer_code', models.CharField(choices=[('happy_hours', 'Happy Hours'), ('free_delivery', 'Free Delivery')], max_length=30)),
                ('activation_count', models.PositiveIntegerField(default=0)),
                ('last_activated_at', models.DateTimeField(blank=True, null=True)),
                ('cooldown_until', models.DateTimeField(blank=True, null=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='offer_usages', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Offer Usage',
                'verbose_name_plural': 'Offer Usage',
                'unique_together': {('user', 'offer_code')},
            },
        ),
    ]
