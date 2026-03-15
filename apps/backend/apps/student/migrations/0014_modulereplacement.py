from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0045_alter_modulebucket_ss_semester_and_more"),
        ("rules", "0024_remove_message_template"),
        ("student", "0013_studentprofile_avg_cp_per_semester"),
    ]

    operations = [
        migrations.CreateModel(
            name="ModuleReplacement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("transfer_exam_state", models.BooleanField(default=True, help_text="Whether exam attempts/state should be transferred to the new module.")),
                ("irreversible", models.BooleanField(default=False, help_text="If true, this replacement should not be reversed.")),
                ("is_active", models.BooleanField(default=True, help_text="Marks the currently active replacement for the student.")),
                ("notes", models.TextField(blank=True, default="")),
                ("from_bucket", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="replacements_from", to="catalog.pobucket")),
                ("from_module", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="replacements_from", to="catalog.module")),
                ("po_version", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="module_replacements", to="catalog.poversion")),
                ("rule", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="module_replacements", to="rules.examrule")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="module_replacements", to="student.studentprofile")),
                ("to_bucket", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="replacements_to", to="catalog.pobucket")),
                ("to_module", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="replacements_to", to="catalog.module")),
            ],
            options={
                "indexes": [
                    models.Index(fields=["student", "is_active"], name="student_mo_student_1142f8_idx"),
                    models.Index(fields=["student", "from_module"], name="student_mo_student_7457c1_idx"),
                    models.Index(fields=["student", "to_module"], name="student_mo_student_f0a14d_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(condition=models.Q(("is_active", True)), fields=("student", "from_module"), name="uniq_active_replacement_per_module"),
                ],
            },
        ),
    ]
