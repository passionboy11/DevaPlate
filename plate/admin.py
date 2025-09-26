# plate/admin.py
from django.contrib import admin
from .models import PlatePrediction

@admin.register(PlatePrediction)
class PlatePredictionAdmin(admin.ModelAdmin):
    list_display = ("user", "predicted_text", "image", "created_at")
    search_fields = ("user__username", "predicted_text")
    list_filter = ("created_at",)
