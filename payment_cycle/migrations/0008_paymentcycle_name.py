from django.db import migrations, models
from django.db.models import F


def backfill_names_from_codes(apps, schema_editor):
    # Existing cycles were only identified by code and dates; reuse the code as
    # their name so pickers and tasks have a label until users rename them.
    PaymentCycle = apps.get_model('payment_cycle', 'PaymentCycle')
    PaymentCycle.objects.filter(name__isnull=True).update(name=F('code'))


class Migration(migrations.Migration):

    dependencies = [
        ('payment_cycle', '0007_paymentcyclemutation'),
    ]

    operations = [
        migrations.AddField(
            model_name='historicalpaymentcycle',
            name='name',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AddField(
            model_name='paymentcycle',
            name='name',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.RunPython(backfill_names_from_codes, migrations.RunPython.noop),
    ]
