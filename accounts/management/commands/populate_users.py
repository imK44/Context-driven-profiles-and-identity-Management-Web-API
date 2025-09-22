from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import Profile


class Command(BaseCommand):
    help = 'Populate database with test users and profiles'

    def handle(self, *args, **options):
        self.stdout.write('Creating test users...')
        
        # Create test users
        users_data = [
            {
                'username': 'alice',
                'email': 'alice@example.com',
                'first_name': 'Alice',
                'last_name': 'Johnson',
                'password': 'testpass123'
            },
            {
                'username': 'bob',
                'email': 'bob@example.com',
                'first_name': 'Bob',
                'last_name': 'Smith',
                'password': 'testpass123'
            },
            {
                'username': 'charlie',
                'email': 'charlie@example.com',
                'first_name': 'Charlie',
                'last_name': 'Brown',
                'password': 'testpass123'
            }
        ]
        
        created_users = []
        
        for user_data in users_data:
            username = user_data['username']
            
            # Check if user already exists
            if User.objects.filter(username=username).exists():
                self.stdout.write(
                    self.style.WARNING(f'User {username} already exists, skipping...')
                )
                user = User.objects.get(username=username)
            else:
                # Create user
                user = User.objects.create_user(
                    username=user_data['username'],
                    email=user_data['email'],
                    password=user_data['password'],
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name']
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created user: {username}')
                )
            
            created_users.append(user)
        
        # Create some sample profiles for each user
        self.stdout.write('Creating sample profiles...')
        
        profile_data = {
            'alice': [
                {
                    'name': 'Professional Profile',
                    'custom_attributes': {
                        'bio': 'Software Engineer at TechCorp',
                        'phone': '+1-555-0101',
                        'skills': ['Python', 'Django', 'React'],
                        'experience': '5 years',
                        'location': 'San Francisco, CA'
                    }
                },
                {
                    'name': 'Personal Profile',
                    'custom_attributes': {
                        'bio': 'Love hiking and photography',
                        'hobbies': ['Photography', 'Hiking', 'Reading'],
                        'location': 'Bay Area, CA'
                    }
                }
            ],
            'bob': [
                {
                    'name': 'Work Profile',
                    'custom_attributes': {
                        'bio': 'Product Manager at StartupXYZ',
                        'phone': '+1-555-0102',
                        'skills': ['Product Management', 'Analytics', 'Strategy'],
                        'experience': '3 years',
                        'location': 'Austin, TX'
                    }
                }
            ],
            'charlie': [
                {
                    'name': 'Freelancer Profile',
                    'custom_attributes': {
                        'bio': 'Freelance Designer & Developer',
                        'phone': '+1-555-0103',
                        'skills': ['UI/UX Design', 'Frontend Development', 'Branding'],
                        'experience': '7 years',
                        'location': 'Remote',
                        'website': 'https://charliedesigns.com'
                    }
                }
            ]
        }
        
        for user in created_users:
            if user.username in profile_data:
                for profile_info in profile_data[user.username]:
                    # Check if profile already exists
                    if Profile.objects.filter(owner=user, name=profile_info['name']).exists():
                        self.stdout.write(
                            self.style.WARNING(f'Profile "{profile_info["name"]}" for {user.username} already exists, skipping...')
                        )
                    else:
                        profile = Profile.objects.create(
                            owner=user,
                            name=profile_info['name'],
                            custom_attributes=profile_info['custom_attributes']
                        )
                        self.stdout.write(
                            self.style.SUCCESS(f'Created profile "{profile.name}" for {user.username}')
                        )
        
        self.stdout.write(
            self.style.SUCCESS('\nTest data created successfully!')
        )
        self.stdout.write('You can now test the API with these users:')
        for user in created_users:
            self.stdout.write(f'  - Username: {user.username}, Password: testpass123')
