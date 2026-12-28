import django.core.validators
import django.db.models.functions.text
from django.db import migrations, models

import accounts.models


def clean_existing_users(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    emails, phones = {}, {}
    for user in User.objects.all():
        user.email = (user.email or "").strip().lower()
        user.phone = accounts.models.normalize_phone(user.phone)
        if user.role == "messenger admin":
            user.role = "messenger"
        for value, seen in ((user.email, emails), (user.phone, phones)):
            if value is None:
                continue
            if value in seen:
                raise RuntimeError(
                    f"Users '{seen[value]}' and '{user.username}' share an email "
                    "or phone number. Change one, then run migrate again."
                )
            seen[value] = user.username
        user.save(update_fields=["email", "phone", "role"])


class Migration(migrations.Migration):
    dependencies = [("accounts", "0004_delete_logintoken")]

    operations = [
        migrations.RunPython(clean_existing_users, migrations.RunPython.noop),
        migrations.AlterModelManagers(
            name="user", managers=[("objects", accounts.models.UserManager())]
        ),
        migrations.AlterField(
            model_name="user",
            name="phone",
            field=models.CharField(
                blank=True,
                max_length=20,
                null=True,
                validators=[
                    django.core.validators.RegexValidator(
                        "^\\+?\\d{8,15}$", "Enter a phone number with 8 to 15 digits."
                    )
                ],
            ),
        ),
        migrations.AlterField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[
                    ("customer", "Customer"),
                    ("technician", "Technician"),
                    ("admin", "Admin"),
                    ("messenger", "Messenger admin"),
                ],
                default="customer",
                max_length=20,
            ),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                django.db.models.functions.text.Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message="An account with this email already exists.",
            ),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                fields=("phone",),
                name="accounts_user_phone_unique",
                violation_error_message="An account with this phone number already exists.",
            ),
        ),
    ]
