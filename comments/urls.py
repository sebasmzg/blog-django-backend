from django.urls import path
from comments.views import PostCommentViewSet

urlpatterns = [
    path(
        "posts/<int:post_id>/comments/",
        PostCommentViewSet.as_view({"get": "list", "post": "create"}),
        name="post-comments",
    ),
    path(
        "posts/<int:post_id>/comments/<int:comment_id>/",
        PostCommentViewSet.as_view({"delete": "destroy"}),
        name="post-comment-detail",
    ),
]
