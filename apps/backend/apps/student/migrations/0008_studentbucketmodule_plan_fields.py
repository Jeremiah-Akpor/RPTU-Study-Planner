from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("student", "0007_studentprofile_semester_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="studentbucketmodule",
            name="status",
            field=models.CharField(
                choices=[("planned", "Planned"), ("passed", "Passed"), ("failed", "Failed")],
                default="planned",
                max_length=16,
            ),
        ),
        migrations.AddField(
            model_name="studentbucketmodule",
            name="semester",
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="Target semester number (1..N) in the student's plan.",
            ),
        ),
        migrations.AddField(
            model_name="studentbucketmodule",
            name="notes",
            field=models.TextField(blank=True, default=""),
        ),
    ]
