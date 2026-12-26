"""Add StudentProfile and move InternshipRequest.student from the user to the profile.

Existing requests are kept: every user who owns a request gets a profile first.
"""
from decimal import Decimal

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def link_profiles(apps, schema_editor):
    InternshipRequest = apps.get_model('internships', 'InternshipRequest')
    StudentProfile = apps.get_model('internships', 'StudentProfile')
    for item in InternshipRequest.objects.select_related('student'):
        user = item.student
        profile, _ = StudentProfile.objects.get_or_create(
            user=user,
            defaults={
                'student_id': user.student_id or f'USER{user.pk}',
                # Lab 6 stored no GPA; this is a placeholder to be corrected later.
                'gpa': Decimal('2.00'),
                'major': user.faculty or 'Undeclared',
            },
        )
        item.profile = profile
        item.save(update_fields=['profile'])


class Migration(migrations.Migration):

    dependencies = [
        ('internships', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='StudentProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('student_id', models.CharField(max_length=20, unique=True)),
                ('gpa', models.DecimalField(decimal_places=2, max_digits=3)),
                ('major', models.CharField(max_length=100)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='student_profile', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddField(
            model_name='internshiprequest',
            name='profile',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='+', to='internships.studentprofile'),
        ),
        migrations.RunPython(link_profiles, migrations.RunPython.noop),
        migrations.RemoveField(model_name='internshiprequest', name='student'),
        migrations.RenameField(model_name='internshiprequest', old_name='profile', new_name='student'),
        migrations.AlterField(
            model_name='internshiprequest',
            name='student',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='internship_requests', to='internships.studentprofile'),
        ),
        migrations.AlterField(
            model_name='internshiprequest',
            name='company_name',
            field=models.CharField(max_length=150),
        ),
        migrations.AlterField(
            model_name='internshiprequest',
            name='status',
            field=models.CharField(choices=[('PENDING', 'Pending Approval'), ('APPROVED', 'Approved'), ('REJECTED', 'Rejected')], default='PENDING', max_length=20),
        ),
    ]
