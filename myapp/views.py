import json
from django.contrib.auth.models import User
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import views as auth_views
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator

# Your App Imports
from .forms import MemberRegistrationForm, MemberLookupForm
from .allocation import allocate_member
from .models import Member, Group, Payment
from .mpesa_api import initiate_stk_push


# --- PUBLIC VIEWS ---

def index(request):
    return render(request, 'myapp/index.html')


def member_lookup(request):
    if request.method == 'POST':
        form = MemberLookupForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            phone = form.cleaned_data['phone_number']
            try:
                member = Member.objects.get(Q(email__iexact=email) & Q(phone_number=phone))
                return redirect(reverse('myapp:confirmation') + f'?member_id={member.id}')
            except Member.DoesNotExist:
                form.add_error(None, "Could not find a member with those details.")
    else:
        form = MemberLookupForm()
    return render(request, 'myapp/member_lookup.html', {'form': form})


def register_member(request):
    """
    Handles member registration and group allocation.
    Does NOT trigger M-Pesa.
    """
    if request.method == 'POST':
        form = MemberRegistrationForm(request.POST)
        if form.is_valid():
            new_member = form.save()
            allocate_member(new_member)
            # Send them straight to the confirmation page to pay
            return redirect(reverse('myapp:confirmation') + f'?member_id={new_member.id}')
    else:
        form = MemberRegistrationForm()
    return render(request, 'myapp/registration_form.html', {'form': form})


def confirmation_view(request):
    member_id = request.GET.get('member_id')
    member = get_object_or_404(Member.objects.select_related('assigned_group'), pk=member_id)

    leader_name = "an assigned guide"
    group = member.assigned_group
    if group and group.leader_user:
        leader_name = group.leader_user.get_full_name() or group.leader_user.username

    # Check if a successful payment exists for this member
    has_paid = Payment.objects.filter(phone_number=member.phone_number, is_paid=True).exists()

    context = {
        'member': member,
        'allocated': group is not None,
        'group': group,
        'leader_name': leader_name,
        'purchase_amount': 10,
        'has_paid': has_paid or getattr(member, 'has_paid_guide', False)
    }
    return render(request, 'myapp/confirmation.html', context)


# --- M-PESA LOGIC VIEWS ---

@require_POST
def initiate_payment(request):
    """Triggered by the button on the confirmation page."""
    member_id = request.POST.get('member_id')
    member = get_object_or_404(Member, id=member_id)

    phone_number = member.phone_number
    amount = 1  # Sandbox test amount
    account_ref = f"MEM_{member.id}"

    stk_response = initiate_stk_push(
        phone_number=phone_number,
        amount=amount,
        account_reference=account_ref,
        transaction_desc="Bible Study Guide"
    )

    if stk_response.get('ResponseCode') == '0':
        Payment.objects.create(
            member =member,  # Ensure Payment model ForeignKey points to Member
            phone_number=phone_number,
            amount=amount,
            checkout_request_id=stk_response.get('CheckoutRequestID'),
            merchant_request_id=stk_response.get('MerchantRequestID'),
            is_paid=False
        )
        messages.success(request, "Please check your phone for the M-Pesa prompt!")
    else:
        messages.error(request, "Failed to trigger M-Pesa. Please check your phone number.")

    return redirect(reverse('myapp:confirmation') + f'?member_id={member.id}')


@csrf_exempt
def mpesa_callback(request):
    """Callback listener for Safaricom results."""
    if request.method == 'POST':
        stk_data = json.loads(request.body)
        result_code = stk_data['Body']['stkCallback']['ResultCode']
        checkout_id = stk_data['Body']['stkCallback']['CheckoutRequestID']

        if result_code == 0:
            try:
                payment = Payment.objects.get(checkout_request_id=checkout_id)
                payment.is_paid = True

                # Extract Receipt
                meta_data = stk_data['Body']['stkCallback'].get('CallbackMetadata', {}).get('Item', [])
                for item in meta_data:
                    if item.get('Name') == 'MpesaReceiptNumber':
                        payment.mpesa_receipt_number = item.get('Value')
                payment.save()

                # Update the Member record
                member = payment.member  # Assuming payment.user is a ForeignKey to Member
                if member:
                    member.has_paid_guide = True
                    member.save()
            except Payment.DoesNotExist:
                pass

        return JsonResponse({"ResultCode": 0, "ResultDesc": "Success"})
    return JsonResponse({"Error": "Invalid Request"}, status=400)


# --- DASHBOARDS & STAFF VIEWS ---

class StaffPasswordResetView(auth_views.PasswordResetView):
    # (Existing logic you provided)
    pass


def is_group_leader(user):
    return user.groups.filter(name='Group Leaders').exists()


@login_required(login_url='myapp:staff_login')
def main_dashboard_redirect(request):
    if is_group_leader(request.user):
        return redirect('myapp:leader_dashboard')
    return redirect('myapp:staff_dashboard')


@login_required(login_url='myapp:staff_login')
def staff_dashboard(request):
    members = Member.objects.all().order_by('-date_registered')
    context = {
        'members': members,
        'groups': Group.objects.all(),
        'unassigned_count': members.filter(assigned_group__isnull=True).count(),
        'total_members': members.count(),
    }
    return render(request, 'myapp/staff_dashboard.html', context)


@login_required(login_url='myapp:staff_login')
@user_passes_test(is_group_leader, redirect_field_name=None)
def leader_dashboard(request):
    led_groups = request.user.led_groups.all()
    group_members = Member.objects.filter(assigned_group__in=led_groups).order_by('name')
    return render(request, 'myapp/leader_dashboard.html', {'group_members': group_members})