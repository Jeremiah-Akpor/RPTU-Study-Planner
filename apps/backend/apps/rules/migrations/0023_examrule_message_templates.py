from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("rules", "0022_poruleset_required_total_credit_points"),
    ]

    operations = [
        migrations.AddField(
            model_name="examrule",
            name="message_template_de",
            field=models.TextField(
                blank=True,
                default="",
                help_text="User-facing message template (German) when this rule is violated.",
            ),
        ),
        migrations.AddField(
            model_name="examrule",
            name="message_template_en",
            field=models.TextField(
                blank=True,
                default="",
                help_text="User-facing message template (English) when this rule is violated.",
            ),
        ),
    ]

