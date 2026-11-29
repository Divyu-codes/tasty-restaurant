from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hii', '0018_add_appetizer_burgers'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='payment_method',
            field=models.CharField(
                choices=[
                    ('cod', 'Cash on Delivery'),
                    ('card', 'Card'),
                    ('upi', 'UPI'),
                ],
                default='cod',
                max_length=20,
            ),
        ),
    ]
