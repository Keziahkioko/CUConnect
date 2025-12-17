# myapp/forms.py
from django import forms
from .models import Member

class MemberLookupForm(forms.Form):
    # These fields must match the fields used in the Member model for the lookup
    email = forms.EmailField(
        label='Registration Email',
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    phone_number = forms.CharField(
        label='Phone Number (07... or 01...)',
        max_length=15,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

class MemberRegistrationForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['name', 'email', 'phone_number', 'gender', 'year_of_study', 'residence_area']

        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '07XXXXXXXX'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'year_of_study': forms.Select(attrs={'class': 'form-select'}),
            'residence_area': forms.Select(attrs={'class': 'form-select'}),
        }

        labels = {
            'year_of_study': 'Year of Study',
            'residence_area': 'Where do you reside?'
        }