from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("student", "0006_alter_studentprofile_onboarding_progress"),
    ]

    operations = [
        migrations.AddField(
            model_name="studentprofile",
            name="current_semester",
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="Current semester number for the student.",
            ),
        ),
        migrations.AddField(
            model_name="studentprofile",
            name="target_semesters",
            field=models.PositiveSmallIntegerField(
                blank=True,
                help_text="Target number of semesters to complete the program.",
                null=True,
                default=6,
            ),
        ),
    ]
