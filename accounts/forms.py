from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import SocietyMember, Department


class SocietyMemberSignupForm(UserCreationForm):
    email = forms.EmailField()
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    department = forms.ModelChoiceField(queryset=Department.objects.all())

    class Meta(UserCreationForm.Meta):
        model = SocietyMember
        fields = ("username", "first_name", "last_name", "email", "department")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.department = self.cleaned_data["department"]
        user.role = SocietyMember.Role.SOCIETY_MEMBER
        if commit:
            user.save()
        return user
