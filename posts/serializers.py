from rest_framework import serializers
from posts.models import Post
from users.serializers import UserSerializer


class PostSerializer(serializers.ModelSerializer):

    author = UserSerializer(read_only=True)
    excerpt = serializers.CharField(read_only=True)
    likes_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    is_liked = serializers.BooleanField(read_only=True)

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "content",
            "excerpt",
            "author",
            "read_permission",
            "write_permission",
            "likes_count",
            "comments_count",
            "is_liked",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "excerpt",
            "author",
            "likes_count",
            "comments_count",
            "is_liked",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "read_permission": {"required": False, "default": "public"},
            "write_permission": {"required": False, "default": "author"},
        }

    def get_likes_count(self, obj):
        return obj.likes_count

    def get_comments_count(self, obj):
        return obj.comments_count

    def validate_read_permission(self, value):
        valid_permissions = [choice[0] for choice in Post.PERMISSION_LEVELS]
        if value not in valid_permissions:
            raise serializers.ValidationError("Invalid read permission level.")

        if value == "team":
            request = self.context.get("request")
            if request and hasattr(request, "user"):
                user = request.user
                if user.team and user.team.name == "Default":
                    raise serializers.ValidationError(
                        "Users on the Default Team cannot use 'team' read permissions. "
                        "Please use 'author' or permission."
                    )
        return value
    
    def validate_write_permission(self, value):
        valid_permissions = ['author', 'team', 'authenticated']
        if value not in valid_permissions:
            raise serializers.ValidationError("Invalid write permission level. Must be 'author', 'team', or 'authenticated'.")

        if value == "team":
            request = self.context.get("request")
            if request and hasattr(request, "user"):
                user = request.user
                if user.team and user.team.name == "Default":
                    raise serializers.ValidationError(
                        "Users on the Default Team cannot use 'team' write permissions. "
                        "Please use 'author' permission."
                    )
        return value
    
    def validate(self, attrs):
        if self.instance:
            request = self.context.get("request")
            if request and hasattr(request, "user"):
                user = request.user
                if 'read_permission' in attrs and attrs['read_permission'] == 'team':
                    if user.team and user.team.name == "Default":
                        raise serializers.ValidationError(
                            "Users on the Default Team cannot set 'team' read permissions. "
                            "Please use 'public' or 'authenticated' permission."
                        )
                        
                if 'write_permission' in attrs and attrs['write_permission'] == 'team':
                    if user.team and user.team.name == "Default":
                        raise serializers.ValidationError(
                            "Users on the Default Team cannot set 'team' write permissions. "
                            "Please use 'author' permission."
                        )    
        return attrs
    
    def create(self, validated_data):
        request = self.context.get("request")
        validated_data["author"] = request.user
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        validated_data.pop('author', None)
        return super().update(instance, validated_data)
