from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("add_staff", "0002_alter_staff_franchise"),
    ]

    operations = [
        migrations.AlterField(
            model_name="staff",
            name="name",
            field=models.CharField(max_length=100),
        ),
    ]
