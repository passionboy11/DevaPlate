# plate/models.py
from django.db import models
from django.contrib.auth.models import User

class PlatePrediction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="predictions")
    image = models.ImageField(upload_to="users/%Y/%m/%d/")   # media/users/...
    predicted_text = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    file_path = models.TextField(blank=True)  # store absolute/local path if needed

    def __str__(self):
        return f"{self.user.username} - {self.predicted_text or 'N/A'} - {self.created_at:%Y-%m-%d %H:%M}"
