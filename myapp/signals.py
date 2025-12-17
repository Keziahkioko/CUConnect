# myapp/signals.py
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Member, Group


@receiver(post_save, sender=Member)
def update_group_count_on_save(sender, instance, created, **kwargs):
    # 1. Recalculate the NEW group's count if one is assigned
    if instance.assigned_group:
        instance.assigned_group.recalculate_count()

    # 2. Check if the group assignment changed to handle the OLD group
    if not created and instance.pk:
        try:
            # Get the previous state of the member from the database
            old_member = sender.objects.get(pk=instance.pk)

            # If the group changed (or was removed), recalculate the OLD group's count
            if old_member.assigned_group and old_member.assigned_group != instance.assigned_group:
                old_member.assigned_group.recalculate_count()
        except sender.DoesNotExist:
            pass


@receiver(post_delete, sender=Member)
def update_group_count_on_delete(sender, instance, **kwargs):
    if instance.assigned_group:
        instance.assigned_group.recalculate_count()