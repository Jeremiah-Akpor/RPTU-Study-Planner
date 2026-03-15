from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("student", "0015_rename_student_mo_student_1142f8_idx_student_mod_student_9d1fba_idx_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="StudentCalendarImport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("filename", models.CharField(blank=True, default="", max_length=255)),
                ("content_hash", models.CharField(blank=True, default="", max_length=64)),
                ("content", models.TextField(blank=True, default="")),
                ("events", models.JSONField(blank=True, default=list)),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="calendar_imports", to="student.studentprofile")),
            ],
        ),
        migrations.AddIndex(
            model_name="studentcalendarimport",
            index=models.Index(fields=["student", "created_at"], name="student_cal_student_9d1da8_idx"),
        ),
    ]
