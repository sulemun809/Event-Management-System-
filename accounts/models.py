from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.exceptions import ValidationError


class SocietyMember(AbstractUser):
    class Role(models.TextChoices):
        SOCIETY_MEMBER = "society_member", "Society Member"
        HOD = "hod", "HOD"
        EWING = "ewing", "E-Wing Member"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.SOCIETY_MEMBER)
    department = models.ForeignKey(
        "accounts.Department", on_delete=models.PROTECT,
        related_name="society_members", null=True, blank=True,
    )

    def __str__(self):
        return self.username


class HOD(models.Model):
    user = models.OneToOneField(
        "accounts.SocietyMember", on_delete=models.CASCADE,
        related_name="hod_profile", limit_choices_to={"role": SocietyMember.Role.HOD},
    )
    name = models.CharField(max_length=70)

    def clean(self):
        if self.user_id and self.user.role != SocietyMember.Role.HOD:
            raise ValidationError({"user": "The linked account must have the HOD role."})

    def __str__(self):
        return self.name


class Department(models.Model):
    name = models.CharField(max_length=50, unique=True)
    hod = models.OneToOneField(HOD, on_delete=models.PROTECT, related_name="department")

    def __str__(self):
        return self.name


class EwingMember(models.Model):
    user = models.OneToOneField(
        "accounts.SocietyMember", on_delete=models.CASCADE,
        related_name="ewing_profile", limit_choices_to={"role": SocietyMember.Role.EWING},
    )
    display_name = models.CharField(max_length=70)

    def clean(self):
        if self.user_id and self.user.role != SocietyMember.Role.EWING:
            raise ValidationError({"user": "The linked account must have the E-Wing Member role."})

    def __str__(self):
        return self.display_name
