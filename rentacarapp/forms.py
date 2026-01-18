from django import forms
from .models import Car

class CarForm(forms.ModelForm):
    class Meta:
        model = Car
        fields = '__all__'
        widgets = {
            'plate_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '34 ABC 123'
            }),
            'brand': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Toyota'
            }),
            'model': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Corolla'
            }),
            'year': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '2023'
            }),
            'gear': forms.Select(attrs={
                'class': 'form-control'
            }),
            'rent_per_day': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '500.00'
            }),
            'image': forms.TextInput(attrs={ 
                'class': 'form-control',
                'placeholder': 'https://example.com/car-image.jpg'
            }),
            'is_available': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'plate_number': 'Plaka Numarası',
            'brand': 'Marka',
            'model': 'Model',
            'year': 'Yıl',
            'gear': 'Vites',
            'rent_per_day': 'Günlük Kira Ücreti (TL)',
            'image': 'Araç Görsel URL',
            'is_available': 'Müsait Mi?',
        }