from django.db import migrations, models


def copy_user_emails_to_staff(apps, schema_editor):
    Staff = apps.get_model("add_staff", "Staff")
    for staff in Staff.objects.select_related("user").iterator():
        if staff.user_id and not staff.email:
            staff.email = staff.user.email
            staff.save(update_fields=["email"])


class Migration(migrations.Migration):

    dependencies = [
        ("add_staff", "0003_alter_staff_name"),
    ]

    operations = [
        migrations.AddField(
            model_name="staff",
            name="email",
            field=models.EmailField(blank=True, max_length=254),
        ),
        migrations.RunPython(copy_user_emails_to_staff, migrations.RunPython.noop),
    ]
