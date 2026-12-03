from django import forms

from .services import ROLE_NAMES


class RoleForm(forms.Form):
    role = forms.ChoiceField(
        label="Nuevo rol",
        choices=tuple(ROLE_NAMES.items()),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
