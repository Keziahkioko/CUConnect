# myapp/admin.py
from django.contrib import admin
from django.contrib.auth.models import User  # Required for linking leader_user
from django.db.models import F
from .models import ResidenceArea, Group, Member, PaymentTransaction

# Define the user group name for easy checking
GROUP_LEADER_GROUP = 'Group Leaders'


# --- Custom Filter Class for Group Capacity ---
class IsFullFilter(admin.SimpleListFilter):
    title = 'Group Capacity Status'
    parameter_name = 'is_full_status'

    def lookups(self, request, model_admin):
        """Returns a list of tuples: (Value, Display Name)"""
        return [
            ('full', 'Capacity Reached (Full)'),
            ('open', 'Has Open Slots (Open)'),
        ]

    def queryset(self, request, queryset):
        """Returns the filtered queryset based on the value selected."""
        if self.value() == 'full':
            # Filter groups where current_count >= max_capacity
            return queryset.filter(current_count__gte=F('max_capacity'))
        if self.value() == 'open':
            # Filter groups where current_count < max_capacity
            return queryset.filter(current_count__lt=F('max_capacity'))
        return queryset


# --- Admin Registrations ---

admin.site.register(ResidenceArea)


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'residence_area', 'current_count', 'max_capacity',  'is_full', 'leader_user')
    list_filter = ('residence_area', IsFullFilter)
    search_fields = ('name',)
    readonly_fields = ('current_count',)

    fieldsets = (
        (None, {'fields': ('name', 'residence_area', 'max_capacity')}),
        ('Group Leadership', {'fields': ('leader_contact', 'leader_user')}),
    )

    # 🔑 SECURITY: Restrict data visible to Group Leaders
    def get_queryset(self, request):
        qs = super().get_queryset(request)

        # Superusers and general staff see everything
        if request.user.is_superuser or not request.user.groups.filter(name=GROUP_LEADER_GROUP).exists():
            return qs

            # Group Leaders only see the groups linked to their user account
        return qs.filter(leader_user=request.user)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'residence_area', 'gender', 'assigned_group', 'guide_purchased_status',
                    'date_registered')
    list_filter = ('assigned_group', 'residence_area', 'gender', 'year_of_study', 'guide_purchased')
    search_fields = ('name', 'email')

    # 🔑 SECURITY: Restrict data visible to Group Leaders
    def get_queryset(self, request):
        qs = super().get_queryset(request)

        # Superusers and general staff see everything
        if request.user.is_superuser or not request.user.groups.filter(name=GROUP_LEADER_GROUP).exists():
            return qs

            # Group Leaders only see members assigned to groups they lead
        return qs.filter(assigned_group__leader_user=request.user)

    def guide_purchased_status(self, obj):
        return obj.guide_purchased

    guide_purchased_status.short_description = 'Guide Paid'
    guide_purchased_status.boolean = True

    fieldsets = (
        (None, {'fields': ('name', 'email', 'phone_number', 'assigned_group')}),
        ('Demographics & Location', {'fields': ('gender', 'year_of_study', 'residence_area')}),
        ('Payment Status', {'fields': ('guide_purchased',)}),
    )


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ('member', 'amount', 'transaction_code', 'status', 'date_initiated')
    list_filter = ('status', 'amount')
    search_fields = ('member__name', 'transaction_code')
    readonly_fields = ('date_initiated', 'date_completed')