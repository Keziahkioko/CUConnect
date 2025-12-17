from django.apps import AppConfig


class MyappConfig(AppConfig):
    name = 'myapp'

    def ready(self):
        import myapp.signals

        # Ensure the "Group Leaders" auth group exists so admins can assign users to it.
        # Wrapped in try/except to avoid issues during migrations or when auth isn't ready.
        try:
            from django.contrib.auth.models import Group as AuthGroup
            AuthGroup.objects.get_or_create(name='Group Leaders')
        except Exception:
            # If something goes wrong (migrations, auth not ready), ignore at startup.
            pass
