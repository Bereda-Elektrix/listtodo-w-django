from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from email_validator import validate_email as verify_email, EmailNotValidError

User = get_user_model()

class SignupForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email",) 

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].label = "Email Address"
        self.fields["password1"].label = "Password"
        self.fields["password2"].label = "Repeat password"
        
        for name in ("email", "password1", "password2"):
            self.fields[name].help_text = ""

    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            validation = verify_email(email, check_deliverability=True)
            return validation.email
        except EmailNotValidError as e:
            raise ValidationError(f"Invalid email: {str(e)}")