# myapp/allocation.py - COMPLETE AND FINAL VERSION
from .models import Member, Group
from django.db.models import F, Count, Q


def allocate_member(member: Member):
    """
    Allocates a member based ONLY on their Residence Area if capacity is available.
    If capacity is reached, the member is left UNASSIGNED.
    """

    # 1. Look for non-full groups using the current_count DB field
    available_groups = Group.objects.filter(
        residence_area=member.residence_area
    ).filter(
        current_count__lt=F('max_capacity')
    ).order_by('current_count')

    best_group = None

    if available_groups.exists():
        # 2. Refine by Gender Balance (prioritize groups with fewer of this member's gender)
        gender_matches = available_groups.annotate(
            same_gender_count=Count(
                'members',
                filter=Q(members__gender=member.gender)
            )
        ).order_by('same_gender_count', 'current_count')

        best_group = gender_matches.first()


    # 3. Assign and Save (Signal will update the counts automatically)
    if best_group:
        member.assigned_group = best_group
        member.save()

        # The Signal in myapp/signals.py will now trigger best_group.recalculate_count()
        # This ensures the counter is accurate after the public registration saves the member.

        return True, best_group
    else:
        member.save()
        return False, None