from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0020_customerlogin'),
        ('hii', '0021_alter_order_payment_method'),
    ]

    operations = [
        migrations.CreateModel(
            name='DeliveryPartner',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('phone', models.CharField(max_length=20)),
                ('vehicle', models.CharField(choices=[('Bike', 'Bike'), ('Scooter', 'Scooter'), ('Car', 'Car')], default='Bike', max_length=30)),
                ('default_status', models.CharField(default='Delivery partner has been assigned.', max_length=100)),
                ('default_delivery_minutes', models.PositiveIntegerField(default=30)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'verbose_name': 'Delivery Partner',
                'verbose_name_plural': 'Delivery Partners',
                'ordering': ('name',),
            },
        ),
        migrations.AddField(
            model_name='order',
            name='delivery_partner',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='orders', to='hii.deliverypartner'),
        ),
    ]
