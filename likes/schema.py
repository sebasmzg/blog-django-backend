from drf_spectacular.utils import OpenApiExample, OpenApiResponse


like_toggle_response_schema = {
    "type": "object",
    "properties": {
        "message": {"type": "string"},
        "liked": {"type": "boolean"},
        "likes_count": {"type": "integer"},
    },
}

like_created_response = OpenApiResponse(
    response=like_toggle_response_schema,
    description="Post liked successfully",
    examples=[
        OpenApiExample(
            "Like created",
            value={
                "message": "Post liked successfully",
                "liked": True,
                "likes_count": 12,
            },
        )
    ],
)

like_deleted_response = OpenApiResponse(
    response=like_toggle_response_schema,
    description="Post unliked successfully",
    examples=[
        OpenApiExample(
            "Like removed",
            value={
                "message": "Post unliked successfully",
                "liked": False,
                "likes_count": 11,
            },
        )
    ],
)

not_found_response = OpenApiResponse(
    description="Post not found or user has no read permission"
)
