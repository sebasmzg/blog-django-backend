from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from drf_spectacular.utils import extend_schema, OpenApiParameter
from likes.pagination import LikePagination
from likes.models import Like
from likes.serializers import LikeSerializer
from posts.models import Post


class LikeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Like API.

    Allows retrieving likes for posts the user has read access to.
    Supports filtering and pagination.
    """
    serializer_class = LikeSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = LikePagination
    
    @extend_schema(
        summary="List likes",
        description=(
            "Retrieve a paginated list of likes.\n\n"
            "**Filtering:**\n"
            "- `?post=<post_id>` → Likes for a specific post\n"
            "- `?user=<user_id>` → Likes created by a specific user\n\n"
            "**Access control:**\n"
            "- Only likes on posts the user can read are returned"
        ),
        parameters=[
            OpenApiParameter(
                name="post",
                description="Filter likes by post ID",
                required=False,
                type=int,
            ),
            OpenApiParameter(
                name="user",
                description="Filter likes by user ID",
                required=False,
                type=int,
            ),
            OpenApiParameter(
                name="page",
                description="Page number (pagination)",
                required=False,
                type=int,
            ),
        ],
        tags=["Likes"],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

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
