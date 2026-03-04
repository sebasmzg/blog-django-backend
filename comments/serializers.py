from rest_framework import serializers
from .models import Comment
from posts.models import Post
from users.serializers import UserSerializer


class CommentSerializer(serializers.ModelSerializer):

    user = UserSerializer(read_only=True)
    
    post = serializers.PrimaryKeyRelatedField(
        queryset=Post.objects.all(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Comment
        fields = [
            "id",
            "user",
            "post",
            "post_id",
            "content",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        request = self.context.get("request")
        validated_data["user"] = request.user
        return super().create(validated_data)
