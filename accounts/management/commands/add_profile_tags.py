from django.core.management.base import BaseCommand
from accounts.models import Profile, Tag, ProfileTag


class Command(BaseCommand):
    help = 'Add appropriate tags to existing profiles'

    def handle(self, *args, **options):
        """Add tags to existing profiles based on their names and purposes."""
        
        # Get all tags
        work_tag = Tag.objects.get(name='work')
        social_tag = Tag.objects.get(name='social')
        dating_tag = Tag.objects.get(name='dating')
        business_tag = Tag.objects.get(name='business')
        education_tag = Tag.objects.get(name='education')
        technology_tag = Tag.objects.get(name='technology')
        creative_tag = Tag.objects.get(name='creative')
        fitness_tag = Tag.objects.get(name='fitness')
        travel_tag = Tag.objects.get(name='travel')
        food_tag = Tag.objects.get(name='food')
        
        # Define profile-tag mappings based on profile names and purposes
        profile_tag_mappings = {
            # Profile ID: [list of tag names]
            1: ['work', 'business'],  # Professional Profile (Alice Wang)
            2: ['social'],  # Personal Profile (AliceWang) - will use social as closest
            3: ['work', 'business'],  # Work Profile (bob@Work)
            4: ['creative', 'business'],  # Freelancer Profile (Charlie The Freelancer)
            5: ['dating', 'social'],  # Profile for Dating (AliceWang_Dating)
            7: ['work', 'business'],  # Alice Work Profile (alice_work)
            8: ['work', 'business'],  # Bob Work Profile (bob_work)
            10: ['work', 'business'],  # work profile3 (vanessa@work)
            11: ['social'],  # first profile (collin_born) - will use social as closest
        }
        
        # Tag name to tag object mapping
        tag_mapping = {
            'work': work_tag,
            'social': social_tag,
            'dating': dating_tag,
            'business': business_tag,
            'education': education_tag,
            'technology': technology_tag,
            'creative': creative_tag,
            'fitness': fitness_tag,
            'travel': travel_tag,
            'food': food_tag,
        }
        
        created_count = 0
        
        for profile_id, tag_names in profile_tag_mappings.items():
            try:
                profile = Profile.objects.get(id=profile_id)
                self.stdout.write(f"\nProcessing profile: {profile.name} ({profile.username})")
                
                for tag_name in tag_names:
                    if tag_name in tag_mapping:
                        tag = tag_mapping[tag_name]
                        
                        # Check if profile-tag relationship already exists
                        if not ProfileTag.objects.filter(profile=profile, tag=tag).exists():
                            ProfileTag.objects.create(profile=profile, tag=tag)
                            created_count += 1
                            self.stdout.write(
                                self.style.SUCCESS(f'  ✅ Added tag "{tag.name}" to profile "{profile.name}"')
                            )
                        else:
                            self.stdout.write(
                                self.style.WARNING(f'  ⚠️  Profile "{profile.name}" already has tag "{tag.name}"')
                            )
                    else:
                        self.stdout.write(
                            self.style.ERROR(f'  ❌ Tag "{tag_name}" not found')
                        )
                        
            except Profile.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'  ❌ Profile with ID {profile_id} not found')
                )
        
        # Add some additional creative combinations
        self.stdout.write(f"\n🎨 Adding some creative tag combinations...")
        
        # Add technology tag to work profiles
        work_profiles = Profile.objects.filter(
            id__in=[1, 3, 7, 8, 10]  # Professional, Work, Alice Work, Bob Work, work profile3
        )
        for profile in work_profiles:
            if not ProfileTag.objects.filter(profile=profile, tag=technology_tag).exists():
                ProfileTag.objects.create(profile=profile, tag=technology_tag)
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  ✅ Added "technology" tag to "{profile.name}"')
                )
        
        # Add creative tag to freelancer
        freelancer = Profile.objects.get(id=4)
        if not ProfileTag.objects.filter(profile=freelancer, tag=creative_tag).exists():
            ProfileTag.objects.create(profile=freelancer, tag=creative_tag)
            created_count += 1
            self.stdout.write(
                self.style.SUCCESS(f'  ✅ Added "creative" tag to "{freelancer.name}"')
            )
        
        # Add fitness tag to personal profiles
        personal_profiles = Profile.objects.filter(id__in=[2, 11])  # Personal, first profile
        for profile in personal_profiles:
            if not ProfileTag.objects.filter(profile=profile, tag=fitness_tag).exists():
                ProfileTag.objects.create(profile=profile, tag=fitness_tag)
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  ✅ Added "fitness" tag to "{profile.name}"')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'\n🎉 Successfully created {created_count} new profile-tag relationships!')
        )
        
        # Show summary
        self.stdout.write(f"\n📊 Summary of profile tags:")
        for profile in Profile.objects.all():
            tags = ProfileTag.objects.filter(profile=profile).select_related('tag')
            tag_names = [pt.tag.name for pt in tags]
            self.stdout.write(f"  {profile.name}: {', '.join(tag_names) if tag_names else 'No tags'}")
