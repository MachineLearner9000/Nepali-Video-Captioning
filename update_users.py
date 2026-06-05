import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'apps.config.settings')
django.setup()

from django.contrib.auth.models import User
from apps.accounts.models import UserProfile

# Update or create Admin user
admin_user, created = User.objects.get_or_create(username='admin')
admin_user.set_password('password')
admin_user.is_superuser = True
admin_user.is_staff = True
admin_user.save()

admin_profile, _ = UserProfile.objects.get_or_create(user=admin_user)
admin_profile.role = 'admin'
admin_profile.save()

# Update or create Regular user
user_obj, created = User.objects.get_or_create(username='user')
user_obj.set_password('password')
user_obj.save()

user_profile, _ = UserProfile.objects.get_or_create(user=user_obj)
user_profile.role = 'annotator'
user_profile.save()

print("Users updated successfully:")
print(" - admin / password (Role: Admin)")
print(" - user / password (Role: Annotator)")
