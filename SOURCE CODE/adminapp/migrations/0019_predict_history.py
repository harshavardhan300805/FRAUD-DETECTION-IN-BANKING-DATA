from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('adminapp', '0018_predict_amount')]
    operations = [
        migrations.AddField('predict', 'user_id', models.IntegerField(null=True)),
        migrations.AddField('predict', 'probability', models.FloatField(null=True)),
        migrations.AddField('predict', 'created_at', models.DateTimeField(auto_now_add=True, null=True)),
    ]
