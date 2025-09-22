from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token


class Command(BaseCommand):
    help = 'Generate API tokens for test users'

    def handle(self, *args, **options):
        """Generate tokens for all users."""
        users = User.objects.all()
        
        if not users.exists():
            self.stdout.write(
                self.style.WARNING('No users found. Run populate_users first.')
            )
            return

        for user in users:
            token, created = Token.objects.get_or_create(user=user)
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Created token for {user.username}: {token.key}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'⚠️  Token already exists for {user.username}: {token.key}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'\n🎉 Token generation complete!')
        )
        self.stdout.write(
            self.style.SUCCESS(f'📝 Use these tokens in Postman with header: Authorization: Token <key>')
        )
