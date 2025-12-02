from django import forms
from .models import CodeSubmission

class CodeSubmissionForm(forms.ModelForm):
    class Meta:
        model = CodeSubmission
        fields = ['title', 'code']
        widgets = {
            'title': forms.Select(attrs={'class': 'form-control'}),
            'code': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 12
            }),
        }

class ContactForm(forms.Form):
    name = forms.CharField(
        label='お名前',
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
        })
    )
    email = forms.EmailField(
        label='メールアドレス',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
        })
    )
    message = forms.CharField(
        label='お問い合わせ内容',
        widget=forms.Textarea(attrs={
            'rows': 5,
            'class': 'form-control',
        })
    )
