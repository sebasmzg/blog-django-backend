from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from likes.pagination import LikePagination
from likes.models import Like
from likes.serializers import LikeSerializer
from posts.models import Post


class LikeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LikeSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = LikePagination

    def get_queryset(self):
        user = self.request.user
        qs = Like.objects.select_related("user", "post")

        post_id = self.request.query_params.get("post")
        user_id = self.request.query_params.get("user")

        if post_id:
            qs = qs.filter(post_id=post_id)
        if user_id:
            qs = qs.filter(user_id=user_id)

        if user.is_superuser:
            return qs

        readable_post_ids = [
            post.id for post in Post.objects.all() if post.can_read(user)
        ]

        return qs.filter(post_id__in=readable_post_ids)
