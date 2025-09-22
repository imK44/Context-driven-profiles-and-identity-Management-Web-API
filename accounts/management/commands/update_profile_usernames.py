from django.core.management.base import BaseCommand
from accounts.models import Profile


class Command(BaseCommand):
    help = 'Update existing profiles with unique usernames'

    def handle(self, *args, **options):
        self.stdout.write('Updating profile usernames...')
        
        # Get all profiles and update them with unique usernames
        profiles = Profile.objects.all()
        
        for i, profile in enumerate(profiles):
            # Create unique username based on profile name and ID
            username = f"{profile.name.lower().replace(' ', '_')}_{profile.id}"
            profile.username = username
            profile.save()
            
            self.stdout.write(
                self.style.SUCCESS(f'Updated profile "{profile.name}" with username "{username}"')
            )
        
        self.stdout.write(
            self.style.SUCCESS(f'Updated {profiles.count()} profiles with unique usernames')
        )
