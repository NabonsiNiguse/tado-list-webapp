from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('myp', '0001_initial'),  # <- replace with your last real migration
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='is_recurring',
            field=models.BooleanField(default=False),
        ),
    ]
