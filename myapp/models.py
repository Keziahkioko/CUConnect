# myapp/models.py
from django.db import models
from django.db.models import Count
from django.contrib.auth.models import User
from django.utils import timezone
class ResidenceArea(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Residence Areas"


class Payment(models.Model):
    # Link to the User/Member who is paying (assuming your members are linked to the built-in User model)
    member = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='payments', null=True, blank=True)

    # Safaricom unique IDs (used to match the response in the callback)
    checkout_request_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    merchant_request_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    mpesa_receipt_number = models.CharField(max_length=20, null=True, blank=True)

    # Transaction details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    phone_number = models.CharField(max_length=15)

    # Status tracking (The field that sets "Guide Paid" to Yes)
    is_paid = models.BooleanField(default=False)
    date_initiated = models.DateTimeField(default=timezone.now)
    date_paid = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Payment for {self.user.username} - Paid: {self.is_paid}"

# myapp/models.py - UPDATED Group Model
class Group(models.Model):
    name = models.CharField(max_length=100, unique=True)
    residence_area = models.ForeignKey(
        ResidenceArea,
        on_delete=models.CASCADE,
        related_name='groups',
        help_text="The primary residence area for this group."
    )
    max_capacity = models.IntegerField(default=15)
    # leader_name = models.CharField(max_length=100, blank=True, null=True)
    leader_contact = models.CharField(max_length=100, blank=True, null=True)
    leader_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_groups',
        help_text="The Django User account of the Group Leader."
    )

    # Database Field: This field's value will be maintained by the Signal
    current_count = models.IntegerField(default=0, editable=False)

    @property
    def is_full(self):
        return self.current_count >= self.max_capacity

    # REQUIRED: Function to Recalculate Count (Used by the Signal)
    def recalculate_count(self):
        # Count only members explicitly assigned to this group
        count = self.members.filter(assigned_group=self).count()
        if self.current_count != count:
            self.current_count = count
            self.save(update_fields=['current_count'])

    def __str__(self):
        return f"{self.name} ({self.residence_area.name}) - {self.current_count}/{self.max_capacity}"


class Member(models.Model):
    GENDER_CHOICES = [('M', 'Male'), ('F', 'Female'), ('O', 'Other')]
    YEAR_CHOICES = [
        ('1', 'Year 1'), ('2', 'Year 2'), ('3', 'Year 3'),
        ('4', 'Year 4+'), ('5', 'Alumni/Other')
    ]

    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, help_text="Used for M-Pesa STK push (e.g., 07XXXXXXXX)")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    year_of_study = models.CharField(max_length=1, choices=YEAR_CHOICES)
    residence_area = models.ForeignKey(ResidenceArea, on_delete=models.PROTECT)

    assigned_group = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='members',
    )

    guide_purchased = models.BooleanField(default=False)
    date_registered = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - Group: {self.assigned_group.name if self.assigned_group else 'Unassigned'}"


class PaymentTransaction(models.Model):
    member = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='payment_transactions', null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_code = models.CharField(max_length=50, blank=True, null=True, unique=True)
    status = models.CharField(max_length=20, default='PENDING')
    date_initiated = models.DateTimeField(auto_now_add=True)
    date_completed = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"Txn for {self.member.name} - {self.status}"

    class Meta:
        verbose_name_plural = "Payment Transactions"