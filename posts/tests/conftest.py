import pytest
from faker import Faker
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.fixture
def create_post(db):
    from posts.models import Post

    def _create_post(
        author,
        title="Test Post",
        content="This is a test post content." * 10,
        read_permission="public",
        write_permission="author",
        **kwargs,
    ):
        return Post.objects.create(
            author=author,
            title=title,
            content=content,
            read_permission=read_permission,
            write_permission=write_permission,
            **kwargs,
        )

    return _create_post


@pytest.fixture
def public_post(create_user, create_post):
    author = create_user(email=Faker().email())
    return create_post(
        author=author,
        title="Public Post",
        read_permission="public",
        write_permission="author",
    )


@pytest.fixture
def authenticated_post(create_user, create_post):
    author = create_user(email=Faker().email())
    return create_post(
        author=author,
        title="Authenticated Post",
        read_permission="authenticated",
        write_permission="author",
    )


@pytest.fixture
def team_post(create_user, create_post, create_team):
    team = create_team(name="Test Team", description="A team for testing.")
    author = create_user(email=Faker().email(), team=team)
    return create_post(
        author=author,
        title="Team Post",
        read_permission="team",
        write_permission="team",
    )


@pytest.fixture
def author_only_post(create_user, create_post):
    author = create_user(email=Faker().email())
    return create_post(
        author=author,
        title="Author Only Post",
        read_permission="author",
        write_permission="author",
    )


@pytest.fixture
def multiple_posts(create_user, create_team, create_post):
    team_a = create_team(name="Team A")
    team_b = create_team(name="Team B")

    public_author = create_user(email="public@test.com")
    auth_author = create_user(email="auth@test.com")
    team_a_author = create_user(email="team_a@test.com", team=team_a)
    team_b_author = create_user(email="team_b@test.com", team=team_b)
    private_author = create_user(email="private@test.com")

    return {
        "public": [
            create_post(
                author=public_author, title=f"Public Post {i}", read_permission="public"
            )
            for i in range(3)
        ],
        "authenticated": [
            create_post(
                author=auth_author,
                title=f"Auth Post {i}",
                read_permission="authenticated",
            )
            for i in range(2)
        ],
        "team_a": [
            create_post(
                author=team_a_author, title=f"Team A Post {i}", read_permission="team"
            )
            for i in range(2)
        ],
        "team_b": [
            create_post(
                author=team_b_author, title=f"Team B Post {i}", read_permission="team"
            )
            for i in range(2)
        ],
        "author_only": [
            create_post(
                author=private_author,
                title=f"Private Post {i}",
                read_permission="author",
            )
            for i in range(1)
        ],
        "authors": {
            "public": public_author,
            "auth": auth_author,
            "team_a": team_a_author,
            "team_b": team_b_author,
            "private": private_author,
        },
    }

@pytest.fixture
def post_with_long_content(create_user, create_post):
    
    author = create_user(email='long_content@test.com')
    long_content = "A" * 500  
    
    return create_post(
        author=author,
        title='Long Content Post',
        content=long_content
    )


@pytest.fixture
def api_client_with_post_access(authenticated_client, create_post):

    post = create_post(
        author=authenticated_client.user,
        title='User Own Post'
    )
    
    return authenticated_client, post

@pytest.fixture
def team_scenario(create_user, create_team, create_post):

    team_a = create_team(name='Engineering')
    team_b = create_team(name='Marketing')
    
    team_a_author = create_user(email='eng_author@test.com', team=team_a)
    team_a_member = create_user(email='eng_member@test.com', team=team_a)
    team_b_author = create_user(email='mkt_author@test.com', team=team_b)
    team_b_member = create_user(email='mkt_member@test.com', team=team_b)
    outsider = create_user(email='outsider@test.com')
    
    team_a_post = create_post(
        author=team_a_author,
        title='Engineering Post',
        read_permission='team',
        write_permission='team'
    )
    team_b_post = create_post(
        author=team_b_author,
        title='Marketing Post',
        read_permission='team',
        write_permission='author'
    )
    
    return {
        'teams': {
            'team_a': team_a,
            'team_b': team_b,
        },
        'users': {
            'team_a_author': team_a_author,
            'team_a_member': team_a_member,
            'team_b_author': team_b_author,
            'team_b_member': team_b_member,
            'outsider': outsider,
        },
        'posts': {
            'team_a_post': team_a_post,
            'team_b_post': team_b_post,
        }
    }