from django.db import migrations, models
import django.db.models.deletion


def set_team_snapshot_from_author(apps, schema_editor):
    Post = apps.get_model("posts", "Post")

    for post in Post.objects.select_related("author", "author__team").all().iterator():
        author = post.author
        team_id = getattr(author, "team_id", None)
        if team_id and post.team_id is None:
            post.team_id = team_id
            post.save(update_fields=["team"])


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0001_initial"),
        ("posts", "0002_alter_post_options_alter_post_comments_count_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="post",
            name="team",
            field=models.ForeignKey(
                blank=True,
                help_text="Team snapshot associated to this post.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="posts",
                to="users.team",
            ),
        ),
        migrations.RunPython(
            set_team_snapshot_from_author,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
