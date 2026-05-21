from django.db import models
from django.contrib.auth.models import User

class DiseaseDetection(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    image = models.ImageField(upload_to='uploads/')
    plant_name = models.CharField(max_length=100, blank=True)
    disease_name = models.CharField(max_length=200, blank=True)
    confidence = models.FloatField(default=0.0)
    is_healthy = models.BooleanField(default=False)
    recommendations = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.plant_name} - {self.disease_name} ({self.confidence:.1f}%)"

    class Meta:
        ordering = ['-created_at']