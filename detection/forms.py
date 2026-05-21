from django import forms
from .models import DiseaseDetection

class LeafUploadForm(forms.ModelForm):
    class Meta:
        model = DiseaseDetection
        fields = ['image']
        widgets = {
            'image': forms.FileInput(attrs={
                'accept': 'image/*',
                'class': 'file-input',
                'id': 'leaf-image'
            })
        }