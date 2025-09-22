from django.db import models
from django.conf import settings
import secrets
import string


class Profile(models.Model):
    """A relationship-specific profile owned by a user.
    
    Uses custom_attributes for flexible profile data.
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profiles',
    )
    name = models.CharField(max_length=150)  # User's internal categorization
    # Public, non-sequential identifier for external lookups/search
    public_id = models.CharField(max_length=12, unique=True, null=True, blank=True, db_index=True)
    username = models.CharField(max_length=50, unique=True)  # Public, searchable identifier
    
    # Custom attributes as JSON for maximum flexibility
    custom_attributes = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['username']),  # For searching profiles by username
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['owner', 'name'],
                name='unique_profile_name_per_owner',
            ),
        ]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.name} (owner_id={self.owner_id})"

    @staticmethod
    def _generate_public_id(length: int = 10) -> str:
        alphabet = string.ascii_uppercase + string.digits + string.ascii_lowercase
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    def save(self, *args, **kwargs):
        # Auto-generate public_id if missing; ensure uniqueness
        if not self.public_id:
            candidate = self._generate_public_id()
            # Retry until unique (extremely low collision probability)
            while Profile.objects.filter(public_id=candidate).exists():
                candidate = self._generate_public_id()
            self.public_id = candidate
        super().save(*args, **kwargs)


class Connection(models.Model):
    """A profile-to-profile connection with a simple status.

    Connections are directional for now (from_profile -> to_profile). We can
    model mutual agreements at the application level by creating/approving a
    single row with status connected.
    """

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONNECTED = 'connected', 'Connected'
        REJECTED = 'rejected', 'Rejected'
        BLOCKED = 'blocked', 'Blocked'

    from_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='outgoing_connections',
    )
    to_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='incoming_connections',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['from_profile', 'to_profile']),
            models.Index(fields=['status']),
        ]
        constraints = [
            models.CheckConstraint(
                check=~models.Q(from_profile=models.F('to_profile')),
                name='prevent_self_connection',
            ),
            models.UniqueConstraint(
                fields=['from_profile', 'to_profile'],
                name='unique_connection_pair',
            ),
        ]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.from_profile_id} -> {self.to_profile_id} ({self.status})"


class AttributeVisibility(models.Model):
    """Controls which profiles can see specific attributes of a profile."""
    
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='attribute_visibility_rules',
    )
    viewer_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='viewed_attribute_visibility_rules',
    )
    attribute_name = models.CharField(max_length=100)  # "phone", "email", "skills", etc.
    is_visible = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['profile', 'viewer_profile']),
            models.Index(fields=['attribute_name']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'viewer_profile', 'attribute_name'],
                name='unique_attribute_visibility_rule',
            ),
        ]

    def __str__(self) -> str:  # pragma: no cover
        visibility = "visible" if self.is_visible else "hidden"
        return f"{self.profile.name}.{self.attribute_name} -> {self.viewer_profile.name} ({visibility})"


class InformationRequest(models.Model):
    """System for requesting information between profiles (connected or not)."""
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('denied', 'Denied'),
    ]
    
    TEMPLATE_CHOICES = [
        ('custom', 'Custom Request'),
        ('job_application', 'Job Application'),
        ('project_collaboration', 'Project Collaboration'),
        ('business_inquiry', 'Business Inquiry'),
        ('networking', 'Networking'),
    ]
    
    requester_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='sent_information_requests',
    )
    receiver_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='received_information_requests',
    )
    template = models.CharField(
        max_length=50,
        choices=TEMPLATE_CHOICES,
        default='custom',
    )
    message = models.TextField(blank=True, help_text="Optional message explaining the request")
    requested_attribute = models.CharField(max_length=100, help_text="Attribute being requested (e.g., 'phone', 'email', 'skills')")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
    )
    response_data = models.JSONField(
        null=True, 
        blank=True, 
        help_text="The information shared in response to the request"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['receiver_profile', 'status']),
            models.Index(fields=['requester_profile', 'status']),
            models.Index(fields=['template']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['requester_profile', 'receiver_profile', 'requested_attribute'],
                condition=models.Q(status='active'),
                name='unique_active_information_request',
            ),
        ]
    
    def __str__(self) -> str:  # pragma: no cover
        return f"{self.requester_profile.name} -> {self.receiver_profile.name}: {self.requested_attribute} ({self.status})"


class Tag(models.Model):
    """Tags for categorizing profiles. Can be public (system-wide) or private (user-owned)."""
    
    class TagType(models.TextChoices):
        PUBLIC = 'public', 'Public'
        PRIVATE = 'private', 'Private'
    
    name = models.CharField(max_length=50, unique=True, db_index=True)
    description = models.TextField(blank=True, help_text="Optional description of the tag")
    tag_type = models.CharField(
        max_length=10,
        choices=TagType.choices,
        default=TagType.PUBLIC,
        db_index=True
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='owned_tags',
        help_text="Owner of private tags. Null for public tags."
    )
    created_by_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='created_tags',
        help_text="Profile that created this tag. Null for public tags."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['tag_type']),
            models.Index(fields=['owner']),
            models.Index(fields=['name', 'tag_type']),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(tag_type='public', owner__isnull=True) |
                    models.Q(tag_type='private', owner__isnull=False)
                ),
                name='public_tags_no_owner_private_tags_have_owner',
            ),
        ]
    
    def __str__(self) -> str:  # pragma: no cover
        return f"{self.name} ({self.tag_type})"
    
    def is_public(self) -> bool:
        """Check if this is a public tag."""
        return self.tag_type == self.TagType.PUBLIC
    
    def is_private(self) -> bool:
        """Check if this is a private tag."""
        return self.tag_type == self.TagType.PRIVATE


class ProfileTag(models.Model):
    """Many-to-many relationship between profiles and tags."""
    
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='profile_tags',
    )
    tag = models.ForeignKey(
        Tag,
        on_delete=models.CASCADE,
        related_name='profile_tags',
    )
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['profile']),
            models.Index(fields=['tag']),
            models.Index(fields=['added_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'tag'],
                name='unique_profile_tag_pair',
            ),
        ]
    
    def __str__(self) -> str:  # pragma: no cover
        return f"{self.profile.name} - {self.tag.name}"


class TagRequest(models.Model):
    """Requests to add private tags to profiles (requires approval)."""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
    
    requester_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='tag_requests_made',
        help_text="Profile making the request"
    )
    target_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='tag_requests_received',
        help_text="Profile being tagged"
    )
    tag = models.ForeignKey(
        Tag,
        on_delete=models.CASCADE,
        related_name='tag_requests',
        help_text="Tag being requested"
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True
    )
    message = models.TextField(
        blank=True,
        help_text="Optional message explaining why this tag should be added"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['requester_profile']),
            models.Index(fields=['target_profile']),
            models.Index(fields=['tag']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['requester_profile', 'target_profile', 'tag'],
                name='unique_tag_request',
            ),
        ]
    
    def __str__(self) -> str:  # pragma: no cover
        return f"{self.requester_profile.name} → {self.target_profile.name}: {self.tag.name} ({self.status})"

