import uuid
from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    ROLE_ANNOTATOR = "annotator"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [(ROLE_ANNOTATOR, "Annotator"), (ROLE_ADMIN, "Admin")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ANNOTATOR)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    def __str__(self):
        return f"{self.user.username} ({self.role})"
