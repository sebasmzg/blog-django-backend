from rest_framework import serializers
from posts.models import Post
from likes.models import Like
from django.contrib.auth import get_user_model

User = get_user_model()


class NestedUserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ("id", "email")
        read_only_fields = ("id", "email")


class NestedPostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = ("id", "title")
        read_only_fields = ("id", "title")


class LikeSerializer(serializers.ModelSerializer):
    user = NestedUserSerializer(read_only=True)
    post = NestedPostSerializer(read_only=True)

    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source="user", write_only=True, required=False
    )
    post_id = serializers.PrimaryKeyRelatedField(
        queryset=Post.objects.all(),
        source="post",
        write_only=True,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from posts.models import Post
        self.fields['post_id'].queryset = Post.objects.all()
    
    class Meta:
        model = Like
        fields = (
            "id", 
            "user", 
            "post", 
            'user_id',
            'post_id',
            "created_at")
            
        read_only_fields = ("id", "created_at")
        

    def validate(self, attrs):
        user = attrs.get("user")
        post = attrs.get("post")

        if self.instance is None:
            if user and post:
                if Like.objects.filter(user=user, post=post).exists():
                    raise serializers.ValidationError(
                        "This user has already liked this post."
                    )
        return attrs
    