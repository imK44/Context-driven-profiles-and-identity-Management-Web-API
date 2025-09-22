from rest_framework import serializers
from django.contrib.auth.models import User
from django.db.models import Q
from .models import Profile, Connection, AttributeVisibility, InformationRequest, Tag, ProfileTag, TagRequest


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password', 'password_confirm']
    
    def validate(self, attrs):
        """Validate that passwords match."""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match.")
        return attrs
    
    def create(self, validated_data):
        """Create a new user."""
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    """Serializer for the current user's basic information."""
    
    profile_count = serializers.SerializerMethodField()
    total_connections = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined', 'profile_count', 'total_connections']
        read_only_fields = ['id', 'date_joined', 'profile_count', 'total_connections']
    
    def get_profile_count(self, obj):
        """Get the number of profiles for this user."""
        return obj.profiles.count()
    
    def get_total_connections(self, obj):
        """Get the total number of connections across all profiles for this user."""
        total = 0
        for profile in obj.profiles.all():
            total += Connection.objects.filter(
                Q(from_profile=profile) | Q(to_profile=profile)
            ).count()
        return total


class ProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for user profiles with custom attributes.
    
    Profiles represent different personas or contexts for a user,
    each with their own custom attributes and visibility settings.
    """
    
    tags = serializers.SerializerMethodField()
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    
    class Meta:
        model = Profile
        fields = ['id', 'public_id', 'name', 'username', 'owner_username', 'custom_attributes', 'tags', 'created_at', 'updated_at']
        read_only_fields = ['id', 'public_id', 'owner_username', 'created_at', 'updated_at']
        
        # Field documentation for API docs
        extra_kwargs = {
            'id': {'help_text': 'Internal unique identifier for the profile'},
            'public_id': {'help_text': 'Public unique identifier for the profile (used in API requests)'},
            'name': {'help_text': 'Display name for the profile (must be unique per user)'},
            'username': {'help_text': 'Unique username for the profile (used for @mentions)'},
            'custom_attributes': {'help_text': 'JSON object containing custom profile data (e.g., {"phone": "123-456-7890", "skills": ["Python", "Django"]})'},
            'created_at': {'help_text': 'Timestamp when the profile was created'},
            'updated_at': {'help_text': 'Timestamp when the profile was last updated'},
        }
    
    def validate_name(self, value):
        """Ensure profile name is unique for the user."""
        user = self.context['request'].user
        
        # Check if this is an update (instance exists)
        if self.instance:
            # Exclude current instance from uniqueness check
            if Profile.objects.filter(owner=user, name=value).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError("You already have a profile with this name.")
        else:
            # This is a create operation
            if Profile.objects.filter(owner=user, name=value).exists():
                raise serializers.ValidationError("You already have a profile with this name.")
        
        return value
    
    def validate_username(self, value):
        """Ensure profile username is unique globally."""
        # Check if this is an update (instance exists)
        if self.instance:
            # Exclude current instance from uniqueness check
            if Profile.objects.filter(username=value).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError("A profile with this username already exists.")
        else:
            # This is a create operation
            if Profile.objects.filter(username=value).exists():
                raise serializers.ValidationError("A profile with this username already exists.")
        
        return value
    
    def validate(self, attrs):
        """Additional validation for the profile."""
        return attrs
    
    def get_tags(self, obj):
        """Get the tags associated with this profile."""
        profile_tags = ProfileTag.objects.filter(profile=obj).select_related('tag')
        return [
            {
                'id': pt.id,  # Use ProfileTag ID for deletion
                'tag_id': pt.tag.id,  # Keep Tag ID for reference
                'name': pt.tag.name,
                'description': pt.tag.description,
                'tag_type': pt.tag.tag_type,
                'added_at': pt.added_at
            }
            for pt in profile_tags
        ]
    
    def update(self, instance, validated_data):
        """Custom update to replace custom_attributes instead of merging them."""
        # Handle custom_attributes replacement
        if 'custom_attributes' in validated_data:
            # Replace custom_attributes completely (don't merge)
            # This allows for proper deletion of attributes
            pass  # Just use the provided custom_attributes as-is
        
        # Call parent update method
        return super().update(instance, validated_data)


class ProfileSearchSerializer(serializers.ModelSerializer):
    """Serializer for public profile search (limited data)."""
    
    connection_status = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()
    
    class Meta:
        model = Profile
        fields = ['id', 'public_id', 'name', 'username', 'connection_status', 'tags']
        read_only_fields = ['id', 'public_id', 'name', 'username', 'connection_status', 'tags']
    
    def get_connection_status(self, obj):
        """Determine connection status between current profile and searched profile."""
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            return 'unconnected'
        
        # Get the current profile from the URL parameter
        profile_id = self.context.get('profile_id')
        if not profile_id:
            return 'unconnected'
        
        try:
            current_profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return 'unconnected'
        
        # Check if there's a connection between the profiles
        connection = Connection.objects.filter(
            Q(from_profile=current_profile, to_profile=obj) |
            Q(from_profile=obj, to_profile=current_profile)
        ).first()
        
        if not connection:
            return 'unconnected'
        
        # Return connection status
        return connection.status
    
    def get_tags(self, obj):
        """Get tags associated with this profile."""
        return [tag.tag.name for tag in obj.profile_tags.all()]


class ConnectionSerializer(serializers.ModelSerializer):
    """Serializer for profile-to-profile connections."""
    
    from_profile_name = serializers.CharField(source='from_profile.name', read_only=True)
    from_profile_username = serializers.CharField(source='from_profile.username', read_only=True)
    from_profile_public_id = serializers.CharField(source='from_profile.public_id', read_only=True)
    to_profile_name = serializers.CharField(source='to_profile.name', read_only=True)
    to_profile_username = serializers.CharField(source='to_profile.username', read_only=True)
    to_profile_public_id = serializers.CharField(source='to_profile.public_id', read_only=True)
    
    class Meta:
        model = Connection
        fields = [
            'id', 'from_profile', 'to_profile', 'status', 'created_at', 'updated_at',
            'from_profile_name', 'from_profile_username', 'from_profile_public_id',
            'to_profile_name', 'to_profile_username', 'to_profile_public_id'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'from_profile']
    
    def validate_to_profile(self, value):
        """Ensure user can't connect to their own profile."""
        request = self.context['request']
        if value.owner == request.user:
            raise serializers.ValidationError("You cannot connect to your own profile.")
        return value
    
    def validate(self, attrs):
        """Additional validation for connections."""
        from_profile = attrs.get('from_profile')
        to_profile = attrs.get('to_profile')
        
        # Check if connection already exists
        if Connection.objects.filter(
            from_profile=from_profile,
            to_profile=to_profile
        ).exists():
            raise serializers.ValidationError("Connection already exists between these profiles.")
        
        return attrs


class AttributeVisibilitySerializer(serializers.ModelSerializer):
    """Serializer for managing attribute visibility rules."""
    
    profile_public_id = serializers.CharField(write_only=True)
    viewer_profile_public_id = serializers.CharField(write_only=True)
    profile_name = serializers.CharField(source='profile.name', read_only=True)
    viewer_profile_name = serializers.CharField(source='viewer_profile.name', read_only=True)
    profile_username = serializers.CharField(source='profile.username', read_only=True)
    viewer_profile_username = serializers.CharField(source='viewer_profile.username', read_only=True)
    profile_public_id_display = serializers.CharField(source='profile.public_id', read_only=True)
    viewer_profile_public_id_display = serializers.CharField(source='viewer_profile.public_id', read_only=True)
    
    class Meta:
        model = AttributeVisibility
        fields = [
            'id', 'profile_public_id', 'viewer_profile_public_id', 'attribute_name', 'is_visible', 
            'created_at', 'updated_at', 'profile_name', 'viewer_profile_name',
            'profile_username', 'viewer_profile_username',
            'profile_public_id_display', 'viewer_profile_public_id_display'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate(self, attrs):
        """Validate visibility rule."""
        profile_public_id = attrs.get('profile_public_id')
        viewer_profile_public_id = attrs.get('viewer_profile_public_id')
        attribute_name = attrs.get('attribute_name')
        
        # Get profile objects from public_ids
        try:
            profile = Profile.objects.get(public_id=profile_public_id)
            viewer_profile = Profile.objects.get(public_id=viewer_profile_public_id)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Invalid profile public_id provided.")
        
        # Ensure the profile belongs to the current user
        request = self.context['request']
        if profile.owner != request.user:
            raise serializers.ValidationError("You can only set visibility rules for your own profiles.")
        
        # Ensure viewer profile is not the same as the profile
        if viewer_profile == profile:
            raise serializers.ValidationError("You cannot set visibility rules for the same profile.")
        
        # Check if attribute exists in profile's custom_attributes
        if attribute_name not in (profile.custom_attributes or {}):
            raise serializers.ValidationError(f"Attribute '{attribute_name}' does not exist in this profile.")
        
        # Replace public_id fields with actual objects
        attrs['profile'] = profile
        attrs['viewer_profile'] = viewer_profile
        
        return attrs
    
    def create(self, validated_data):
        """Create visibility rule, removing write-only fields."""
        # Remove write-only fields before creating the model instance
        validated_data.pop('profile_public_id', None)
        validated_data.pop('viewer_profile_public_id', None)
        
        return super().create(validated_data)


class ProfileWithVisibilitySerializer(serializers.ModelSerializer):
    """Serializer for viewing profiles with visibility rules applied."""
    
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    visible_attributes = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()
    
    class Meta:
        model = Profile
        fields = ['id', 'public_id', 'name', 'username', 'owner_username', 'visible_attributes', 'tags', 'created_at']
        read_only_fields = ['id', 'public_id', 'name', 'username', 'owner_username', 'visible_attributes', 'tags', 'created_at']
    
    def to_representation(self, instance):
        """Override to conditionally include fields based on ownership."""
        data = super().to_representation(instance)
        request = self.context.get('request')
        
        # If not the owner, remove owner-specific fields
        if request and hasattr(request, 'user') and instance.owner != request.user:
            # Remove fields that shouldn't be visible to non-owners
            data.pop('id', None)
            data.pop('owner_username', None)
            data.pop('created_at', None)
        
        return data
    
    def get_visible_attributes(self, obj):
        """Return only visible attributes based on connection and visibility rules."""
        request = self.context['request']
        viewer = request.user
        
        # If viewing own profile, show everything
        if obj.owner == viewer:
            return obj.custom_attributes or {}
        
        # Get the viewer's profile that's connected to this profile
        # We need to find which of the viewer's profiles is connected to this profile
        user_profiles = Profile.objects.filter(owner=viewer)
        
        # Find the specific profile connection
        connection = Connection.objects.filter(
            Q(from_profile__in=user_profiles, to_profile=obj, status='connected') |
            Q(from_profile=obj, to_profile__in=user_profiles, status='connected')
        ).first()
        
        if not connection:
            # Not connected - return only public attributes
            return {}
        
        # Determine which profile is the viewer's profile in this connection
        if connection.from_profile.owner == viewer:
            viewer_profile = connection.from_profile
        else:
            viewer_profile = connection.to_profile
        
        # Connected - apply visibility rules
        custom_attributes = obj.custom_attributes or {}
        visible_attributes = {}
        
        for attr_name, attr_value in custom_attributes.items():
            # Check visibility rule for this attribute
            visibility_rule = AttributeVisibility.objects.filter(
                profile=obj,
                viewer_profile=viewer_profile,
                attribute_name=attr_name
            ).first()
            
            # Default to visible if no rule exists
            is_visible = visibility_rule.is_visible if visibility_rule else True
            
            if is_visible:
                visible_attributes[attr_name] = attr_value
        
        return visible_attributes
    
    def get_tags(self, obj):
        """Get tags associated with this profile."""
        return [tag.tag.name for tag in obj.profile_tags.all()]


class InformationRequestSerializer(serializers.ModelSerializer):
    """
    Information request for exchanging data between profiles.
    
    This serializer handles requests for specific attributes from other profiles,
    with support for templates and custom messages. Used for both creating new
    requests and retrieving existing ones.
    """
    
    receiver_profile_public_id = serializers.CharField(
        write_only=True,
        help_text="Public ID of the profile to request information from"
    )
    requester_profile_name = serializers.CharField(
        source='requester_profile.name', 
        read_only=True,
        help_text="Name of the profile making the request"
    )
    requester_profile_username = serializers.CharField(
        source='requester_profile.username', 
        read_only=True,
        help_text="Username of the profile making the request"
    )
    requester_profile_public_id = serializers.CharField(
        source='requester_profile.public_id', 
        read_only=True,
        help_text="Public ID of the profile making the request"
    )
    receiver_profile_name = serializers.CharField(
        source='receiver_profile.name', 
        read_only=True,
        help_text="Name of the profile receiving the request"
    )
    receiver_profile_username = serializers.CharField(
        source='receiver_profile.username', 
        read_only=True,
        help_text="Username of the profile receiving the request"
    )
    receiver_profile_public_id_display = serializers.CharField(
        source='receiver_profile.public_id', 
        read_only=True,
        help_text="Public ID of the profile receiving the request"
    )
    
    class Meta:
        model = InformationRequest
        fields = [
            'id', 'template', 'message', 'requested_attribute', 'status', 'response_data',
            'created_at', 'responded_at', 'receiver_profile_public_id',
            'requester_profile_name', 'requester_profile_username', 'requester_profile_public_id',
            'receiver_profile_name', 'receiver_profile_username', 'receiver_profile_public_id_display'
        ]
        read_only_fields = ['id', 'created_at', 'responded_at', 'requester_profile']
        
        # Field documentation for API docs
        extra_kwargs = {
            'id': {'help_text': 'Unique identifier for the information request'},
            'template': {
                'help_text': 'Template type for the request',
                'choices': ['custom', 'job_application', 'project_collaboration', 'business_inquiry', 'networking']
            },
            'message': {'help_text': 'Optional message explaining the request'},
            'requested_attribute': {'help_text': 'The specific attribute being requested (e.g., phone, email, skills)'},
            'status': {
                'help_text': 'Current status of the request',
                'choices': ['active', 'completed', 'denied']
            },
            'response_data': {'help_text': 'Data provided in response to the request (if any)'},
            'created_at': {'help_text': 'Timestamp when the request was created'},
            'responded_at': {'help_text': 'Timestamp when the request was responded to (if any)'},
        }
    
    def validate(self, attrs):
        """Validate information request."""
        receiver_profile_public_id = attrs.get('receiver_profile_public_id')
        requested_attribute = attrs.get('requested_attribute')
        
        # Get receiver profile from public_id
        try:
            receiver_profile = Profile.objects.get(public_id=receiver_profile_public_id)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Invalid receiver profile public_id provided.")
        
        # Ensure requester and receiver are different profiles
        request = self.context['request']
        requester_profile = Profile.objects.get(id=self.context['profile_id'], owner=request.user)
        
        if receiver_profile == requester_profile:
            raise serializers.ValidationError("You cannot request information from yourself.")
        
        # Check if there's already an active request for this attribute
        existing_request = InformationRequest.objects.filter(
            requester_profile=requester_profile,
            receiver_profile=receiver_profile,
            requested_attribute=requested_attribute,
            status='active'
        ).exists()
        
        if existing_request:
            raise serializers.ValidationError(f"You already have an active request for '{requested_attribute}' from this profile.")
        
        # Replace public_id with actual profile object
        attrs['receiver_profile'] = receiver_profile
        attrs['requester_profile'] = requester_profile
        
        return attrs
    
    def create(self, validated_data):
        """Create information request, removing write-only fields."""
        validated_data.pop('receiver_profile_public_id', None)
        return super().create(validated_data)


class InformationRequestResponseSerializer(serializers.ModelSerializer):
    """Serializer for responding to information requests."""
    
    class Meta:
        model = InformationRequest
        fields = ['status', 'response_data']
    
    def validate(self, attrs):
        """Validate response data."""
        status = attrs.get('status')
        response_data = attrs.get('response_data')
        
        if status == 'completed' and not response_data:
            raise serializers.ValidationError("Response data is required when completing a request.")
        
        if status == 'denied' and response_data:
            raise serializers.ValidationError("Response data should not be provided when denying a request.")
        
        return attrs
    
    def update(self, instance, validated_data):
        """Update request with response."""
        from django.utils import timezone
        
        if validated_data.get('status') in ['completed', 'denied']:
            validated_data['responded_at'] = timezone.now()
        
        return super().update(instance, validated_data)


class TagSerializer(serializers.ModelSerializer):
    """Serializer for tags (both public and private)."""
    
    owner_username = serializers.SerializerMethodField()
    owner_public_id = serializers.SerializerMethodField()
    usage_count = serializers.SerializerMethodField()
    profile_public_id = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = Tag
        fields = ['id', 'name', 'description', 'tag_type', 'owner', 'owner_username', 'owner_public_id', 'profile_public_id', 'usage_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at', 'usage_count', 'owner', 'owner_username', 'owner_public_id']
        
        # Field documentation for API docs
        extra_kwargs = {
            'name': {'help_text': 'Unique name for the tag (e.g., "work", "social", "company-employees")'},
            'description': {'help_text': 'Optional description of what this tag represents'},
            'tag_type': {'help_text': 'Type of tag: "public" (system-wide) or "private" (user-owned)'},
            'profile_public_id': {'help_text': 'Public ID of the profile creating this tag (required for private tags)'},
        }
    
    def get_usage_count(self, obj):
        """Get the number of profiles using this tag."""
        return obj.profile_tags.count()
    
    def get_owner_username(self, obj):
        """Get the profile username that created this tag."""
        if obj.created_by_profile:
            return obj.created_by_profile.username
        return None
    
    def get_owner_public_id(self, obj):
        """Get the profile public_id that created this tag."""
        if obj.created_by_profile:
            return obj.created_by_profile.public_id
        return None
    
    def validate_name(self, value):
        """Validate tag name uniqueness and format."""
        # Check if tag name already exists
        if Tag.objects.filter(name=value).exists():
            raise serializers.ValidationError("A tag with this name already exists.")
        
        # Validate name format (alphanumeric, hyphens, underscores only)
        import re
        if not re.match(r'^[a-zA-Z0-9_-]+$', value):
            raise serializers.ValidationError("Tag name can only contain letters, numbers, hyphens, and underscores.")
        
        return value
    
    def validate(self, attrs):
        """Validate tag creation with strict rules."""
        tag_type = attrs.get('tag_type')
        profile_public_id = attrs.get('profile_public_id')
        request = self.context.get('request')
        
        # Validate public tags
        if tag_type == 'public':
            if profile_public_id:
                raise serializers.ValidationError("Public tags cannot have a profile_public_id.")
            # Public tags have no owner
            attrs['owner'] = None
        
        # Validate private tags
        elif tag_type == 'private':
            if not profile_public_id:
                raise serializers.ValidationError("profile_public_id is required for private tags.")
            
            if not request or not hasattr(request, 'user'):
                raise serializers.ValidationError("Authentication required for private tags.")
            
            # Find the profile by public_id and verify ownership
            try:
                profile = Profile.objects.get(public_id=profile_public_id, owner=request.user)
                # Set the owner to the profile's owner and created_by_profile to the profile
                attrs['owner'] = profile.owner
                attrs['created_by_profile'] = profile
            except Profile.DoesNotExist:
                raise serializers.ValidationError("Invalid profile_public_id or you don't own this profile.")
        
        else:
            raise serializers.ValidationError("tag_type must be either 'public' or 'private'.")
        
        # Remove profile_public_id from validated_data as it's write-only
        attrs.pop('profile_public_id', None)
        
        return attrs
    
    def create(self, validated_data):
        """Create tag with validated data."""
        return super().create(validated_data)


class ProfileTagSerializer(serializers.ModelSerializer):
    """Serializer for profile-tag relationships."""
    
    tag_name = serializers.CharField(source='tag.name', read_only=True)
    tag_description = serializers.CharField(source='tag.description', read_only=True)
    tag_type = serializers.CharField(source='tag.tag_type', read_only=True)
    profile_name = serializers.CharField(source='profile.name', read_only=True)
    profile_username = serializers.CharField(source='profile.username', read_only=True)
    profile_public_id = serializers.CharField(source='profile.public_id', read_only=True)
    tag_name = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = ProfileTag
        fields = ['id', 'profile', 'tag', 'tag_name', 'tag_description', 'tag_type', 'profile_name', 'profile_username', 'profile_public_id', 'tag_name', 'added_at']
        read_only_fields = ['id', 'added_at', 'tag_description', 'tag_type', 'profile_name', 'profile_username', 'profile_public_id', 'profile', 'tag']
        
        # Field documentation for API docs
        extra_kwargs = {
            'tag_name': {'help_text': 'Name of the tag to add to the profile'},
        }
    
    def validate(self, attrs):
        """Validate profile-tag relationship."""
        tag_name = attrs.get('tag_name')
        request = self.context.get('request')
        
        # Find tag by name (for private tags, check if user can access it)
        try:
            if request and hasattr(request, 'user'):
                # User can access public tags and their own private tags
                tag = Tag.objects.filter(
                    Q(tag_type='public') | Q(owner=request.user)
                ).get(name=tag_name)
            else:
                # Fallback to public tags only
                tag = Tag.objects.filter(tag_type='public').get(name=tag_name)
        except Tag.DoesNotExist:
            raise serializers.ValidationError("Tag not found or you don't have permission to use this tag.")
        
        # Replace tag_name with actual tag object
        attrs['tag'] = tag
        attrs.pop('tag_name', None)
        
        return attrs


class TagSearchSerializer(serializers.ModelSerializer):
    """Serializer for tag search and suggestions."""
    
    usage_count = serializers.SerializerMethodField()
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    owner_public_id = serializers.SerializerMethodField()
    
    class Meta:
        model = Tag
        fields = ['id', 'name', 'description', 'tag_type', 'usage_count', 'owner_username', 'owner_public_id']
        read_only_fields = ['id', 'name', 'description', 'tag_type', 'usage_count', 'owner_username', 'owner_public_id']
    
    def get_usage_count(self, obj):
        """Get the number of profiles using this tag."""
        return obj.profile_tags.count()
    
    def get_owner_public_id(self, obj):
        """Get the owner's profile public_id."""
        if obj.owner:
            # Get the first profile owned by this user
            profile = Profile.objects.filter(owner=obj.owner).first()
            return profile.public_id if profile else None
        return None


class TagRequestSerializer(serializers.ModelSerializer):
    """Serializer for tag requests (adding private tags to profiles)."""
    
    # Input fields (what the client sends)
    tag_id = serializers.IntegerField(write_only=True, required=True)
    tag_owner = serializers.CharField(write_only=True, required=True)
    requesting_user = serializers.CharField(write_only=True, required=True)
    
    # Read-only fields (what the client receives)
    requester_profile_name = serializers.CharField(source='requester_profile.name', read_only=True)
    requester_profile_username = serializers.CharField(source='requester_profile.username', read_only=True)
    requester_profile_public_id = serializers.CharField(source='requester_profile.public_id', read_only=True)
    target_profile_name = serializers.CharField(source='target_profile.name', read_only=True)
    target_profile_username = serializers.CharField(source='target_profile.username', read_only=True)
    target_profile_public_id = serializers.CharField(source='target_profile.public_id', read_only=True)
    tag_name = serializers.CharField(source='tag.name', read_only=True)
    tag_description = serializers.CharField(source='tag.description', read_only=True)
    tag_type = serializers.CharField(source='tag.tag_type', read_only=True)
    
    class Meta:
        model = TagRequest
        fields = [
            'id', 'requester_profile', 'target_profile', 'tag', 'status', 'message',
            'created_at', 'updated_at', 'responded_at',
            'requester_profile_name', 'requester_profile_username', 'requester_profile_public_id',
            'target_profile_name', 'target_profile_username', 'target_profile_public_id',
            'tag_name', 'tag_description', 'tag_type',
            'tag_id', 'tag_owner', 'requesting_user'
        ]
        read_only_fields = [
            'id', 'requester_profile', 'target_profile', 'tag', 'status',
            'created_at', 'updated_at', 'responded_at',
            'requester_profile_name', 'requester_profile_username', 'requester_profile_public_id',
            'target_profile_name', 'target_profile_username', 'target_profile_public_id',
            'tag_name', 'tag_description', 'tag_type'
        ]
        
        extra_kwargs = {
            'tag_id': {'help_text': 'ID of the tag being requested'},
            'tag_owner': {'help_text': 'Public ID of the profile that owns the tag'},
            'requesting_user': {'help_text': 'Public ID of the profile making the request'},
        }
    
    def validate(self, attrs):
        """Validate tag request."""
        tag_id = attrs.get('tag_id')
        tag_owner_public_id = attrs.get('tag_owner')
        requesting_user_public_id = attrs.get('requesting_user')
        request = self.context.get('request')
        
        if not request or not hasattr(request, 'user'):
            raise serializers.ValidationError("Authentication required.")
        
        # Get the tag
        try:
            tag = Tag.objects.get(id=tag_id, tag_type='private')
        except Tag.DoesNotExist:
            raise serializers.ValidationError("Private tag not found.")
        
        # Get the tag owner profile
        try:
            tag_owner_profile = Profile.objects.get(public_id=tag_owner_public_id)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Tag owner profile not found.")
        
        # Verify the tag is actually owned by this profile
        if tag.owner != tag_owner_profile.owner:
            raise serializers.ValidationError("Tag is not owned by the specified profile.")
        
        # Get the requesting user profile
        try:
            requesting_profile = Profile.objects.get(public_id=requesting_user_public_id)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Requesting user profile not found.")
        
        # Verify the requesting user owns this profile
        if requesting_profile.owner != request.user:
            raise serializers.ValidationError("You don't own the requesting profile.")
        
        # Check if profile already has this tag
        if ProfileTag.objects.filter(profile=requesting_profile, tag=tag).exists():
            raise serializers.ValidationError("Profile already has this tag.")
        
        # Check if tag request already exists (based on tag ID only)
        if TagRequest.objects.filter(
            requester_profile=requesting_profile,
            tag=tag
        ).exists():
            raise serializers.ValidationError("Tag request already exists.")
        
        # Set the objects
        attrs['requester_profile'] = requesting_profile
        attrs['target_profile'] = tag_owner_profile  # The profile that owns the tag (will approve/reject)
        attrs['tag'] = tag
        attrs['message'] = f"Request to add private tag \"{tag.name}\" to {requesting_profile.name}"
        
        # Remove input fields
        attrs.pop('tag_id', None)
        attrs.pop('tag_owner', None)
        attrs.pop('requesting_user', None)
        
        return attrs


class TagRequestResponseSerializer(serializers.ModelSerializer):
    """Serializer for responding to tag requests."""
    
    class Meta:
        model = TagRequest
        fields = ['status', 'message']
    
    def validate(self, attrs):
        """Validate response."""
        status = attrs.get('status')
        
        if status not in ['approved', 'rejected']:
            raise serializers.ValidationError("Status must be 'approved' or 'rejected'.")
        
        return attrs
    
    def update(self, instance, validated_data):
        """Update tag request with response."""
        from django.utils import timezone
        
        if validated_data.get('status') in ['approved', 'rejected']:
            validated_data['responded_at'] = timezone.now()
            
            # If approved, create the profile-tag relationship
            if validated_data['status'] == 'approved':
                try:
                    ProfileTag.objects.create(
                        profile=instance.requester_profile,
                        tag=instance.tag
                    )
                except Exception as e:
                    # If ProfileTag creation fails, still save the request status
                    # but log the error for debugging
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Failed to create ProfileTag: {e}")
                    # Don't raise the error, just log it
        
        return super().update(instance, validated_data)

