import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'apps.config.settings')
django.setup()

from django.contrib.auth.models import User
from apps.accounts.models import UserProfile

# Create admin user
admin_user = User.objects.create_user(
    username='admin',
    password='one',
    is_superuser=True,
    is_staff=True
)
admin_user.save()

# Set admin role
admin_profile = UserProfile.objects.get(user=admin_user)
admin_profile.role = 'admin'
admin_profile.save()

print(f"✓ Created admin user with password 'one'")

# Create user1
user1 = User.objects.create_user(
    username='user1',
    password='one'
)
user1.save()

# Verify user1 profile was auto-created with annotator role
user1_profile = UserProfile.objects.get(user=user1)
print(f"✓ Created user1 with password 'one' (role: {user1_profile.role})")

# List all users
print("\nAll users:")
for u in User.objects.all():
    profile = u.profile if hasattr(u, 'profile') else None
    role = profile.role if profile else 'N/A'
    superuser = "✓ SUPERUSER" if u.is_superuser else ""
    print(f"  - {u.username} (role: {role}) {superuser}")
