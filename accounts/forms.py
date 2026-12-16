from django import forms
from django.contrib.auth import get_user_model, password_validation

User = get_user_model()


class RegistrationForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput,
    )
    password2 = forms.CharField(
        label='Confirm password',
        strip=False,
        widget=forms.PasswordInput,
    )
    role = forms.ChoiceField(
        choices=(
            (User.Role.CUSTOMER, 'Customer'),
            (User.Role.VENDOR, 'Vendor'),
        ),
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'age', 'phone', 'role')
        widgets = {
            'age': forms.NumberInput(attrs={'min': 13}),
        }

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            self.add_error('password2', 'The passwords do not match.')
        if password1:
            password_validation.validate_password(password1, self.instance)
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.set_password(self.cleaned_data['password1'])
        if user.role != User.Role.VENDOR:
            user.vendor_approved = False
        if commit:
            user.save()
        return user
