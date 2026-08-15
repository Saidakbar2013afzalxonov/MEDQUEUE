from django import forms
from medical_records.models import Review

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(choices=[
                (5, "⭐⭐⭐⭐⭐ A'lo (5)"),
                (4, "⭐⭐⭐⭐ Yaxshi (4)"),
                (3, "⭐⭐⭐ O'rtacha (3)"),
                (2, "⭐⭐ Qoniqarsiz (2)"),
                (1, "⭐ Yomon (1)"),
            ], attrs={'class': 'form-select form-select-sm'}),
            'comment': forms.TextInput(attrs={
                'class': 'form-control form-control-sm',
                'placeholder': 'Klinika xizmati haqida fikringiz...',
                'required': True
            })
        }
