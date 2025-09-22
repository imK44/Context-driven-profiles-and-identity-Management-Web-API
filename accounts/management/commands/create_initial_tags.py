from django.core.management.base import BaseCommand
from accounts.models import Tag


class Command(BaseCommand):
    help = 'Create initial public tags for the system'

    def handle(self, *args, **options):
        """Create initial public tags."""
        
        initial_tags = [
            {'name': 'work', 'description': 'Professional and work-related profiles'},
            {'name': 'social', 'description': 'Social and personal profiles'},
            {'name': 'dating', 'description': 'Dating and relationship profiles'},
            {'name': 'business', 'description': 'Business and entrepreneurship profiles'},
            {'name': 'education', 'description': 'Educational and academic profiles'},
            {'name': 'technology', 'description': 'Technology and IT related profiles'},
            {'name': 'creative', 'description': 'Creative and artistic profiles'},
            {'name': 'fitness', 'description': 'Fitness and health related profiles'},
            {'name': 'travel', 'description': 'Travel and adventure profiles'},
            {'name': 'food', 'description': 'Food and culinary related profiles'},
        ]
        
        created_count = 0
        for tag_data in initial_tags:
            tag, created = Tag.objects.get_or_create(
                name=tag_data['name'],
                defaults={
                    'description': tag_data['description'],
                    'tag_type': 'public'
                }
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created tag: {tag.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Tag already exists: {tag.name}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} new tags')
        )
