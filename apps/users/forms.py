from django import forms
from django.contrib.auth.forms import UserCreationForm

from apps.accounts.models import User

PROFILE_FIELDS = ("username", "first_name", "last_name", "email")


class CreateUserForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = PROFILE_FIELDS


class EditUserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = PROFILE_FIELDS

    def clean_username(self):
        username = User.normalize_username(self.cleaned_data["username"])
        if User.objects.filter(username__iexact=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe una cuenta con ese nombre de usuario.", code="unique")
        return username


class AccountStatusForm(forms.Form):
    action = forms.ChoiceField(choices=(("activate", "Activar"), ("deactivate", "Desactivar")))
