from django.core.management.base import BaseCommand
from accounts.models import Profile


class Command(BaseCommand):
    help = 'Populate missing public_id values for existing profiles.'

    def handle(self, *args, **options):
        missing = Profile.objects.filter(public_id__isnull=True)
        count = missing.count()
        if count == 0:
            self.stdout.write(self.style.SUCCESS('All profiles already have public_id.'))
            return
        updated = 0
        for profile in missing.iterator():
            # save() will auto-generate a unique public_id
            profile.save(update_fields=['public_id'])
            updated += 1
        self.stdout.write(self.style.SUCCESS(f'Backfilled public_id for {updated} profiles.'))


