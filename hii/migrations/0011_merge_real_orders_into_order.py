from django.db import migrations, models


def migrate_real_orders_into_order(apps, schema_editor):
    Order = apps.get_model('hii', 'Order')
    RealOrder = apps.get_model('hii', 'RealOrder')
    RealOrderItem = apps.get_model('hii', 'RealOrderItem')

    for real_order in RealOrder.objects.all().iterator():
        real_items = RealOrderItem.objects.filter(order_id=real_order.pk)
        order_code = f"ORD-LEGACY-{real_order.pk}"
        for real_item in real_items.iterator():
            Order.objects.create(
                item_id=real_item.menu_item_id,
                user_id=real_order.user_id,
                quantity=real_item.quantity,
                total_price=real_item.total_price,
                order_total=real_order.total_price,
                session_key=real_order.session_key,
                status='placed',
                order_code=order_code,
                delivery_name=real_order.customer_name,
                delivery_email=real_order.customer_email,
                delivery_phone=real_order.customer_phone,
                delivery_address=real_order.customer_address,
                completed=real_order.completed,
                placed_at=real_order.created_at,
            )


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0010_add_main_course_pizzas'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='completed',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='order',
            name='delivery_address',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='order',
            name='delivery_email',
            field=models.EmailField(blank=True, max_length=254),
        ),
        migrations.AddField(
            model_name='order',
            name='delivery_name',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='order',
            name='delivery_phone',
            field=models.CharField(blank=True, max_length=15),
        ),
        migrations.AddField(
            model_name='order',
            name='order_code',
            field=models.CharField(blank=True, db_index=True, max_length=32),
        ),
        migrations.AddField(
            model_name='order',
            name='order_total',
            field=models.FloatField(default=0),
        ),
        migrations.AddField(
            model_name='order',
            name='placed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='order',
            name='status',
            field=models.CharField(choices=[('cart', 'Cart'), ('placed', 'Placed')], db_index=True, default='cart', max_length=20),
        ),
        migrations.RunPython(migrate_real_orders_into_order, migrations.RunPython.noop),
        migrations.DeleteModel(
            name='RealOrderItem',
        ),
        migrations.DeleteModel(
            name='RealOrder',
        ),
    ]
