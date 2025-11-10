from django.contrib.auth.forms import UserCreationForm


class SignupForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Username"
        self.fields["password1"].label = "Password"
        self.fields["password2"].label = "Repeat password"
        # Remove verbose helptexts for a cleaner look
        for name in ("username", "password1", "password2"):
            self.fields[name].help_text = ""
