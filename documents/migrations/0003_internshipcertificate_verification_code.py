import secrets
from django.db import migrations, models


def backfill_verification_codes(apps, schema_editor):
    InternshipCertificate = apps.get_model('documents', 'InternshipCertificate')
    used_codes = set(
        InternshipCertificate.objects.exclude(verification_code__isnull=True)
        .exclude(verification_code='')
        .values_list('verification_code', flat=True)
    )
    for cert in InternshipCertificate.objects.all():
        if cert.verification_code:
            continue
        year = cert.issue_date.year if cert.issue_date else 2026
        code = f"LMT-INT-{year}-{secrets.token_hex(3).upper()}"
        while code in used_codes:
            code = f"LMT-INT-{year}-{secrets.token_hex(4).upper()}"
        used_codes.add(code)
        cert.verification_code = code
        cert.save(update_fields=['verification_code'])


class Migration(migrations.Migration):

    dependencies = [
        ('documents', '0002_remove_company_logo_svg_company_logo_image_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='internshipcertificate',
            name='verification_code',
            field=models.CharField(
                blank=True,
                help_text='Auto-generated unique reference ID for employer verification',
                max_length=32,
                null=True,
            ),
        ),
        migrations.RunPython(backfill_verification_codes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='internshipcertificate',
            name='verification_code',
            field=models.CharField(
                blank=True,
                help_text='Auto-generated unique reference ID for employer verification',
                max_length=32,
                unique=True,
            ),
        ),
    ]
