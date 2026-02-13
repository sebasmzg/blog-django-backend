from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import NotFound
from rest_framework.mixins import ListModelMixin, CreateModelMixin, DestroyModelMixin
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    OpenApiResponse,
)
from .pagination import CommentPagination
from .models import Comment
from .serializers import CommentSerializer
from .permissions import CanDeleteComment, CanViewComment, CanCommentOnPost
from posts.models import Post


class PostCommentViewSet(
    ListModelMixin,
    CreateModelMixin,
    DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """
    Post-specific comments endpoint.

    - GET    /api/posts/{post_id}/comments/                  → List comments
    - POST   /api/posts/{post_id}/comments/                  → Create comment
    - DELETE  /api/posts/{post_id}/comments/{comment_id}/     → Delete comment
    """

    serializer_class = CommentSerializer
    pagination_class = CommentPagination
    lookup_field = "pk"
    lookup_url_kwarg = "comment_id"

    def get_permissions(self):
        if self.action == "create":
            return [CanCommentOnPost()]
        if self.action == "destroy":
            return [IsAuthenticated(), CanDeleteComment()]
        return [CanViewComment()]

    def get_queryset(self):
        post_id = self.kwargs["post_id"]
        return Comment.objects.filter(post_id=post_id).select_related("user", "post")

    @extend_schema(
        summary="List comments for a post",
        description=(
            "Retrieve a paginated list of comments for a specific post.\n\n"
            "**Access control:**\n"
            "- User must have read access to the post\n"
            "- Returns 404 if the post does not exist or the user cannot read it\n\n"
            "**Pagination:**\n"
            "- 10 comments per page"
        ),
        parameters=[
            OpenApiParameter(
                name="post_id",
                description="ID of the post",
                required=True,
                type=int,
                location=OpenApiParameter.PATH,
            ),
            OpenApiParameter(
                name="page",
                description="Page number (pagination)",
                required=False,
                type=int,
            ),
        ],
        responses={
            200: CommentSerializer(many=True),
            404: OpenApiResponse(description="Post not found or access denied"),
        },
        tags=["Comments"],
    )
    def list(self, request, post_id=None, **kwargs):
        self._get_post_or_404(post_id)

        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Create a comment on a post",
        description=(
            "Create a new comment on a specific post.\n\n"
            "**Requirements:**\n"
            "- User must be authenticated\n"
            "- User must have read access to the post\n\n"
            "**Side effects:**\n"
            "- Increments the `comments_count` field on the post"
        ),
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                },
                "required": ["content"],
            }
        },
        responses={
            201: CommentSerializer,
            401: OpenApiResponse(description="Authentication required"),
            404: OpenApiResponse(description="Post not found or access denied"),
        },
        tags=["Comments"],
    )
    def create(self, request, post_id=None, **kwargs):
        post = self._get_post_or_404(post_id)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        serializer.save(user=request.user, post=post)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Delete a comment on a post",
        description=(
            "Delete a specific comment from a post.\n\n"
            "**Permissions:**\n"
            "- Comment owner can delete their own comment\n"
            "- Superuser can delete any comment\n\n"
            "**Requirements:**\n"
            "- User must have read access to the post\n\n"
            "**Side effects:**\n"
            "- Decrements the `comments_count` field on the post"
        ),
        parameters=[
            OpenApiParameter(
                name="post_id",
                description="ID of the post",
                required=True,
                type=int,
                location=OpenApiParameter.PATH,
            ),
            OpenApiParameter(
                name="comment_id",
                description="ID of the comment to delete",
                required=True,
                type=int,
                location=OpenApiParameter.PATH,
            ),
        ],
        responses={
            204: OpenApiResponse(description="Comment deleted"),
            404: OpenApiResponse(description="Post or comment not found"),
        },
        tags=["Comments"],
    )
    def destroy(self, request, post_id=None, comment_id=None, **kwargs):
        post = self._get_post_or_404(post_id)

        try:
            comment = Comment.objects.get(pk=comment_id, post=post)
        except Comment.DoesNotExist:
            raise NotFound("Comment not found.")

        if not request.user.is_superuser and comment.user != request.user:
            raise NotFound("Comment not found.")

        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _get_post_or_404(self, post_id):
        try:
            post = Post.objects.get(pk=post_id)
        except Post.DoesNotExist:
            raise NotFound("Post not found.")

        if not post.can_read(self.request.user):
            raise NotFound("Post not found.")

        return post
