from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("rules", "0023_examrule_message_templates"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="examrule",
            name="message_template",
        ),
    ]
