# Blog Platform API Documentation

## Table of Contents
- [Overview](#overview)
- [Authentication](#authentication)
- [Permission System](#permission-system)
- [API Endpoints](#api-endpoints)
  - [Authentication Endpoints](#authentication-endpoints)
  - [Posts Endpoints](#posts-endpoints)
  - [Likes Endpoints](#likes-endpoints)
  - [Comments Endpoints](#comments-endpoints)
- [Pagination](#pagination)
- [Error Handling](#error-handling)
- [Setup Instructions](#setup-instructions)
- [Docker Setup](#docker-setup)

---

## Overview

This is a Django REST Framework-based blogging platform with a sophisticated team-based permissions system. The API uses token-based authentication and follows RESTful principles.

**Base URL:** `http://localhost:8000/api/`

**API Documentation:** 
- Swagger UI: `http://localhost:8000/api/docs/`
- ReDoc: `http://localhost:8000/api/redoc/`
- OpenAPI Schema: `http://localhost:8000/api/schema/`

---

## Authentication

The API uses token-based authentication. After registering or logging in, you'll receive an authentication token that must be included in subsequent requests.

### Including the Token

Include the token in the `Authorization` header of your requests:

```
Authorization: Token YOUR_TOKEN_HERE
```

**Example with curl:**
```bash
curl -H "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b" \
     http://localhost:8000/api/posts/
```

**Example with httpie:**
```bash
http GET http://localhost:8000/api/posts/ \
     "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
```

---

## Permission System

Posts have **independent read and write permissions** with a hierarchical structure:

### Permission Levels

1. **Public** (lowest): Non-authenticated users can access
2. **Authenticated**: Any logged-in user can access
3. **Team**: Only users on the author's team can access
4. **Author** (highest): Only the post author can access

### Hierarchical Rules

Permissions flow **upward** through the hierarchy:

- If **Public** has access → ALL levels (Authenticated, Team, Author) have access
- If **Authenticated** has access → Team and Author also have access
- If **Team** has access → Author also has access
- **Author** always has access to their own posts

**Examples:**
- `read_permission: "public"` → Everyone can read (including authenticated, team members, and author)
- `write_permission: "team"` → Only team members and author can edit (NOT public or other authenticated users)
- `write_permission: "author"` → Only the author can edit

### Write Permission Constraints

Write permissions are limited to:
- `"author"` - Only the post author can edit/delete
- `"team"` - Team members and author can edit/delete

**Note:** Users on the "Default Team" cannot use `"team"` permissions. They must use `"author"` for write permissions and `"public"` or `"authenticated"` for read permissions.

### Superuser Bypass

Django superusers (`is_superuser=True`) bypass ALL permission checks and can read/edit any post.

### Security Note

When a user lacks permission to view a post, the API returns **404 Not Found** (not 403 Forbidden) to prevent information disclosure.

---

## API Endpoints

### Authentication Endpoints

#### 1. Register a New User

**Endpoint:** `POST /api/register/`

**Authentication Required:** No

**Description:** Create a new user account. Users are automatically assigned to the "Default Team".

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "first_name": "John",
  "last_name": "Doe"
}
```

**Required Fields:**
- `email` (string, unique)
- `password` (string, must meet Django password validation requirements)

**Optional Fields:**
- `first_name` (string)
- `last_name` (string)

**Success Response (201 Created):**
```json
{
  "id": 1,
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe"
}
```

**Error Response (400 Bad Request):**
```json
{
  "email": ["A user with that email already exists."]
}
```

**curl Example:**
```bash
curl -X POST http://localhost:8000/api/register/ \
     -H "Content-Type: application/json" \
     -d '{
       "email": "user@example.com",
       "password": "SecurePassword123!",
       "first_name": "John",
       "last_name": "Doe"
     }'
```

---

#### 2. Login

**Endpoint:** `POST /api/login/`

**Authentication Required:** No

**Description:** Authenticate and receive an authentication token. Use email as username.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

**Success Response (200 OK):**
```json
{
  "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "team": {
      "id": 1,
      "name": "Default",
      "description": "Default team for new users",
      "created_at": "2025-01-01T10:00:00Z",
      "updated_at": "2025-01-01T10:00:00Z"
    },
    "date_joined": "2025-01-15T09:30:00Z",
    "is_superuser": false,
    "is_staff": false
  }
}
```

**Error Response (400 Bad Request):**
```json
{
  "non_field_errors": ["Unable to log in with provided credentials."]
}
```

**curl Example:**
```bash
curl -X POST http://localhost:8000/api/login/ \
     -H "Content-Type: application/json" \
     -d '{
       "email": "user@example.com",
       "password": "SecurePassword123!"
     }'
```

---

#### 3. Logout

**Endpoint:** `POST /api/logout/`

**Authentication Required:** Yes

**Description:** Invalidate the current authentication token.

**Request Headers:**
```
Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
```

**Success Response (200 OK):**
```json
{
  "detail": "Successfully logged out."
}
```

**curl Example:**
```bash
curl -X POST http://localhost:8000/api/logout/ \
     -H "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
```

---

### Posts Endpoints

#### 1. List Posts

**Endpoint:** `GET /api/posts/`

**Authentication Required:** No (but affects visible posts)

**Description:** List all posts the user has permission to read. Results are paginated (10 posts per page).

**Query Parameters:**
- `page` (integer, optional): Page number (default: 1)

**Success Response (200 OK):**
```json
{
  "count": 42,
  "next": "http://localhost:8000/api/posts/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "My First Blog Post",
      "content": "This is the full content of my blog post...",
      "excerpt": "This is the full content of my blog post. It contains lots of information about various topics. The excerpt is automatically generated from the first 200 characters...",
      "author": {
        "id": 1,
        "email": "author@example.com",
        "first_name": "Jane",
        "last_name": "Smith",
        "team": {
          "id": 2,
          "name": "Engineering",
          "description": "Engineering team",
          "created_at": "2025-01-01T10:00:00Z",
          "updated_at": "2025-01-01T10:00:00Z"
        },
        "date_joined": "2025-01-10T08:00:00Z",
        "is_superuser": false,
        "is_staff": false
      },
      "read_permission": "public",
      "write_permission": "author",
      "likes_count": 15,
      "comments_count": 8,
      "created_at": "2025-01-18T14:30:00Z",
      "updated_at": "2025-01-18T14:30:00Z"
    }
  ]
}
```

**Permission Filtering:**
- **Unauthenticated users:** See only posts with `read_permission: "public"`
- **Authenticated users:** See posts with `read_permission` of `"public"`, `"authenticated"`, `"team"` (if on same team), or `"author"` (if they're the author)
- **Superusers:** See ALL posts

**curl Example:**
```bash
# Without authentication (public posts only)
curl http://localhost:8000/api/posts/

# With authentication (more posts visible)
curl -H "Authorization: Token YOUR_TOKEN" \
     http://localhost:8000/api/posts/?page=2
```

---

#### 2. Create Post

**Endpoint:** `POST /api/posts/`

**Authentication Required:** Yes

**Description:** Create a new blog post.

**Request Headers:**
```
Authorization: Token YOUR_TOKEN
Content-Type: application/json
```

**Request Body:**
```json
{
  "title": "My New Blog Post",
  "content": "This is the content of my new blog post. It can be as long as needed and will automatically have an excerpt generated from the first 200 characters.",
  "read_permission": "public",
  "write_permission": "author"
}
```

**Required Fields:**
- `title` (string, max 200 characters)
- `content` (string)

**Optional Fields:**
- `read_permission` (string: `"public"`, `"authenticated"`, `"team"`, `"author"`, default: `"public"`)
- `write_permission` (string: `"author"`, `"team"`, default: `"author"`)

**Important Validation:**
- Users on "Default Team" cannot use `"team"` permission levels
- Excerpt is auto-generated from first 200 characters of content
- Author is automatically set to the authenticated user

**Success Response (201 Created):**
```json
{
  "id": 5,
  "title": "My New Blog Post",
  "content": "This is the content of my new blog post. It can be as long as needed and will automatically have an excerpt generated from the first 200 characters.",
  "excerpt": "This is the content of my new blog post. It can be as long as needed and will automatically have an excerpt generated from the first 200 characters.",
  "author": {
    "id": 2,
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "team": {
      "id": 1,
      "name": "Default",
      "description": "Default team for new users",
      "created_at": "2025-01-01T10:00:00Z",
      "updated_at": "2025-01-01T10:00:00Z"
    },
    "date_joined": "2025-01-15T09:30:00Z",
    "is_superuser": false,
    "is_staff": false
  },
  "read_permission": "public",
  "write_permission": "author",
  "likes_count": 0,
  "comments_count": 0,
  "created_at": "2025-01-19T10:15:00Z",
  "updated_at": "2025-01-19T10:15:00Z"
}
```

**Error Response (400 Bad Request):**
```json
{
  "write_permission": [
    "Users on the Default Team cannot use 'team' write permissions. Please use 'author' permission."
  ]
}
```

**curl Example:**
```bash
curl -X POST http://localhost:8000/api/posts/ \
     -H "Authorization: Token YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "My New Blog Post",
       "content": "This is the content...",
       "read_permission": "public",
       "write_permission": "author"
     }'
```

---

#### 3. Get Post Detail

**Endpoint:** `GET /api/posts/{id}/`

**Authentication Required:** Depends on post's `read_permission`

**Description:** Retrieve details of a specific post.

**Success Response (200 OK):**
```json
{
  "id": 1,
  "title": "My First Blog Post",
  "content": "Full content here...",
  "excerpt": "Full content here. This is automatically truncated to 200 characters...",
  "author": {
    "id": 1,
    "email": "author@example.com",
    "first_name": "Jane",
    "last_name": "Smith",
    "team": {
      "id": 2,
      "name": "Engineering",
      "description": "Engineering team",
      "created_at": "2025-01-01T10:00:00Z",
      "updated_at": "2025-01-01T10:00:00Z"
    },
    "date_joined": "2025-01-10T08:00:00Z",
    "is_superuser": false,
    "is_staff": false
  },
  "read_permission": "public",
  "write_permission": "author",
  "likes_count": 15,
  "comments_count": 8,
  "created_at": "2025-01-18T14:30:00Z",
  "updated_at": "2025-01-18T14:30:00Z"
}
```

**Error Response (404 Not Found):**
```json
{
  "detail": "Not found."
}
```

**Note:** Returns 404 (not 403) if user lacks permission to read the post (security through obscurity).

**curl Example:**
```bash
curl http://localhost:8000/api/posts/1/

# With authentication
curl -H "Authorization: Token YOUR_TOKEN" \
     http://localhost:8000/api/posts/1/
```

---

#### 4. Update Post

**Endpoint:** `PUT /api/posts/{id}/` or `PATCH /api/posts/{id}/`

**Authentication Required:** Yes

**Description:** Update an existing post. User must have write permission.

**Request Headers:**
```
Authorization: Token YOUR_TOKEN
Content-Type: application/json
```

**Request Body (PUT - all fields required):**
```json
{
  "title": "Updated Title",
  "content": "Updated content...",
  "read_permission": "authenticated",
  "write_permission": "author"
}
```

**Request Body (PATCH - partial update):**
```json
{
  "title": "Updated Title"
}
```

**Success Response (200 OK):**
```json
{
  "id": 1,
  "title": "Updated Title",
  "content": "Updated content...",
  "excerpt": "Updated content. This excerpt is auto-generated...",
  "author": {...},
  "read_permission": "authenticated",
  "write_permission": "author",
  "likes_count": 15,
  "comments_count": 8,
  "created_at": "2025-01-18T14:30:00Z",
  "updated_at": "2025-01-19T11:20:00Z"
}
```

**Error Response (404 Not Found):**
```json
{
  "detail": "Not found."
}
```

**Permission Requirements:**
- Post's `write_permission: "author"` → Only author can edit
- Post's `write_permission: "team"` → Team members and author can edit
- Superusers can always edit

**curl Example:**
```bash
# Full update (PUT)
curl -X PUT http://localhost:8000/api/posts/1/ \
     -H "Authorization: Token YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "Updated Title",
       "content": "Updated content...",
       "read_permission": "authenticated",
       "write_permission": "author"
     }'

# Partial update (PATCH)
curl -X PATCH http://localhost:8000/api/posts/1/ \
     -H "Authorization: Token YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"title": "Updated Title"}'
```

---

#### 5. Delete Post

**Endpoint:** `DELETE /api/posts/{id}/`

**Authentication Required:** Yes

**Description:** Delete a post. User must have write permission. All associated likes and comments are also deleted (CASCADE).

**Request Headers:**
```
Authorization: Token YOUR_TOKEN
```

**Success Response (204 No Content):**
```
(Empty response body)
```

**Error Response (404 Not Found):**
```json
{
  "detail": "Not found."
}
```

**curl Example:**
```bash
curl -X DELETE http://localhost:8000/api/posts/1/ \
     -H "Authorization: Token YOUR_TOKEN"
```

---

### Likes Endpoints

#### 1. Toggle Like on Post

**Endpoint:** `POST /api/posts/{post_id}/like/`

**Authentication Required:** Yes

**Description:** Toggle like on a post. If not liked, adds a like. If already liked, removes the like. User must have read permission for the post.

**Request Headers:**
```
Authorization: Token YOUR_TOKEN
```

**Success Response (200 OK - Like Added):**
```json
{
  "detail": "Post liked successfully.",
  "liked": true,
  "likes_count": 16
}
```

**Success Response (200 OK - Like Removed):**
```json
{
  "detail": "Post unliked successfully.",
  "liked": false,
  "likes_count": 15
}
```

**Error Response (404 Not Found):**
```json
{
  "detail": "Not found."
}
```

**Note:** User must have read permission for the post to like it.

**curl Example:**
```bash
curl -X POST http://localhost:8000/api/posts/1/like/ \
     -H "Authorization: Token YOUR_TOKEN"
```

---

#### 2. List Likes for a Post

**Endpoint:** `GET /api/likes/?post={post_id}`

**Authentication Required:** No (if post is readable)

**Description:** List all likes for a specific post. Paginated at 20 likes per page.

**Query Parameters:**
- `post` (integer, required): ID of the post
- `page` (integer, optional): Page number (default: 1)

**Success Response (200 OK):**
```json
{
  "count": 35,
  "next": "http://localhost:8000/api/likes/?post=1&page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "user": {
        "id": 3,
        "email": "user1@example.com",
        "first_name": "Alice",
        "last_name": "Johnson",
        "team": {...},
        "date_joined": "2025-01-12T10:00:00Z",
        "is_superuser": false,
        "is_staff": false
      },
      "post": 1,
      "created_at": "2025-01-18T15:20:00Z"
    },
    {
      "id": 2,
      "user": {
        "id": 4,
        "email": "user2@example.com",
        "first_name": "Bob",
        "last_name": "Williams",
        "team": {...},
        "date_joined": "2025-01-13T11:00:00Z",
        "is_superuser": false,
        "is_staff": false
      },
      "post": 1,
      "created_at": "2025-01-18T16:45:00Z"
    }
  ]
}
```

**Error Response (400 Bad Request):**
```json
{
  "error": "post parameter is required"
}
```

**curl Example:**
```bash
curl http://localhost:8000/api/likes/?post=1

# With authentication
curl -H "Authorization: Token YOUR_TOKEN" \
     "http://localhost:8000/api/likes/?post=1&page=2"
```

---

### Comments Endpoints

#### 1. List Comments for a Post

**Endpoint:** `GET /api/posts/{post_id}/comments/`

**Authentication Required:** No (if post is readable)

**Description:** List all comments for a specific post. Paginated at 10 comments per page.

**Query Parameters:**
- `page` (integer, optional): Page number (default: 1)

**Success Response (200 OK):**
```json
{
  "count": 23,
  "next": "http://localhost:8000/api/posts/1/comments/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "user": {
        "id": 3,
        "email": "user1@example.com",
        "first_name": "Alice",
        "last_name": "Johnson",
        "team": {...},
        "date_joined": "2025-01-12T10:00:00Z",
        "is_superuser": false,
        "is_staff": false
      },
      "post": 1,
      "content": "Great post! Very informative.",
      "created_at": "2025-01-18T15:30:00Z",
      "updated_at": "2025-01-18T15:30:00Z"
    }
  ]
}
```

**Error Response (404 Not Found):**
```json
{
  "detail": "Post not found or you don't have permission to view it."
}
```

**curl Example:**
```bash
curl http://localhost:8000/api/posts/1/comments/

# With pagination
curl http://localhost:8000/api/posts/1/comments/?page=2
```

---

#### 2. Add Comment to Post

**Endpoint:** `POST /api/posts/{post_id}/comments/`

**Authentication Required:** Yes

**Description:** Add a comment to a post. User must have read permission for the post.

**Request Headers:**
```
Authorization: Token YOUR_TOKEN
Content-Type: application/json
```

**Request Body:**
```json
{
  "content": "This is my comment on the post."
}
```

**Required Fields:**
- `content` (string)

**Success Response (201 Created):**
```json
{
  "id": 15,
  "user": {
    "id": 2,
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "team": {...},
    "date_joined": "2025-01-15T09:30:00Z",
    "is_superuser": false,
    "is_staff": false
  },
  "post": 1,
  "content": "This is my comment on the post.",
  "created_at": "2025-01-19T12:00:00Z",
  "updated_at": "2025-01-19T12:00:00Z"
}
```

**Error Response (404 Not Found):**
```json
{
  "detail": "Post not found or you don't have permission to view it."
}
```

**curl Example:**
```bash
curl -X POST http://localhost:8000/api/posts/1/comments/ \
     -H "Authorization: Token YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"content": "This is my comment on the post."}'
```

---

#### 3. Delete Comment

**Endpoint:** `DELETE /api/comments/{id}/`

**Authentication Required:** Yes

**Description:** Delete a comment. Only the comment author or a superuser can delete a comment.

**Request Headers:**
```
Authorization: Token YOUR_TOKEN
```

**Success Response (204 No Content):**
```
(Empty response body)
```

**Error Response (404 Not Found):**
```json
{
  "detail": "Not found."
}
```

**Error Response (403 Forbidden):**
```json
{
  "detail": "You do not have permission to delete this comment."
}
```

**curl Example:**
```bash
curl -X DELETE http://localhost:8000/api/comments/15/ \
     -H "Authorization: Token YOUR_TOKEN"
```

---

## Pagination

All list endpoints are paginated with the following structure:

### Pagination Limits
- **Posts:** 10 per page
- **Likes:** 20 per page
- **Comments:** 10 per page

### Pagination Response Format
```json
{
  "count": 42,              // Total number of items
  "next": "http://...",      // URL to next page (null if last page)
  "previous": "http://...",  // URL to previous page (null if first page)
  "results": [...]           // Array of items for current page
}
```

### Accessing Pages
Use the `page` query parameter:
```
GET /api/posts/?page=2
GET /api/likes/?post=1&page=3
GET /api/posts/1/comments/?page=2
```

---

## Error Handling

### HTTP Status Codes

- **200 OK:** Successful GET/PUT/PATCH request
- **201 Created:** Successful POST request (resource created)
- **204 No Content:** Successful DELETE request
- **400 Bad Request:** Validation error or malformed request
- **401 Unauthorized:** Authentication required but not provided
- **403 Forbidden:** Authenticated but lacks permission
- **404 Not Found:** Resource not found OR user lacks read permission (for security)
- **500 Internal Server Error:** Server error

### Error Response Format

**Validation Errors (400):**
```json
{
  "field_name": ["Error message"],
  "another_field": ["Another error message"]
}
```

**General Errors:**
```json
{
  "detail": "Error message"
}
```

**Multiple Field Errors:**
```json
{
  "email": ["A user with that email already exists."],
  "password": [
    "This password is too short. It must contain at least 8 characters.",
    "This password is too common."
  ]
}
```

---

## Setup Instructions

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- pip and virtualenv

### Installation Steps

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd blog-platform-backend
   ```

2. **Create and activate virtual environment:**
   ```bash
   # Windows
   python -m venv blog_env
   blog_env\Scripts\activate

   # Linux/Mac
   python3 -m venv blog_env
   source blog_env/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   cd blog_project
   pip install -r requirements.txt
   ```

4. **Configure PostgreSQL:**
   
   Create a PostgreSQL database:
   ```sql
   CREATE DATABASE blog_platform;
   CREATE USER blog_user WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE blog_platform TO blog_user;
   ```

5. **Configure environment variables:**
   
   Copy the example file and fill in your values:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` with your database credentials. See [`.env.example`](.env.example) for the full list of required variables.

   | Variable | Required | Default | Description |
   |----------|----------|---------|-------------|
   | `SECRET_KEY` | No | Dev key provided | Django secret key |
   | `DEBUG` | No | `False` | Django debug mode |
   | `ALLOWED_HOSTS` | No | `localhost,127.0.0.1` | Comma-separated allowed hosts |
   | `DB_NAME` | No | `blog_db` | PostgreSQL database name |
   | `DB_USER` | No | `blog_admin` | PostgreSQL username |
   | `DB_PASSWORD` | **Yes** | — | PostgreSQL password |
   | `DB_HOST` | No | `localhost` | Database host |
   | `DB_PORT` | No | `5432` | Database port |

6. **Run migrations:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

7. **Create a superuser (admin):**
   ```bash
   python manage.py createsuperuser
   ```

8. **Run the development server:**
   ```bash
   python manage.py runserver
   ```

9. **Access the API:**
   - API Base: `http://localhost:8000/api/`
   - Swagger Docs: `http://localhost:8000/api/docs/`
   - Admin Panel: `http://localhost:8000/admin/`

### Running Tests

Run the test suite with pytest:
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov

# Run specific test file
pytest users/tests/test_api.py

# Run with verbose output
pytest -v
```

---

## Docker Setup

This project includes Docker configuration for containerized development and deployment.

### Prerequisites
- Docker Desktop (Windows/Mac) or Docker Engine (Linux)
- Docker Compose v2+

### Project Architecture

| Container | Service | Port | Description |
|-----------|---------|------|-------------|
| `blog-api` | Django Backend | 8000 | REST API application |
| `blog-db` | PostgreSQL 15 | 5433 | Database server |

### Quick Start with Docker

1. **Navigate to project directory:**
   ```bash
   cd blog_project
   ```

2. **Build and start containers:**
   ```bash
   docker compose -f docker_compose.yml up -d --build
   ```

3. **Run database migrations:**
   ```bash
   docker compose -f docker_compose.yml exec web python manage.py migrate
   ```

4. **Create a superuser:**
   ```bash
   docker compose -f docker_compose.yml exec web python manage.py createsuperuser
   ```

5. **Access the application:**
   - API Base: `http://localhost:8000/api/`
   - Swagger Docs: `http://localhost:8000/api/docs/`
   - Admin Panel: `http://localhost:8000/admin/`

### Docker Commands Reference

| Action | Command |
|--------|--------|
| Start containers | `docker compose -f docker_compose.yml up -d` |
| Stop containers | `docker compose -f docker_compose.yml down` |
| View logs | `docker compose -f docker_compose.yml logs -f` |
| View web logs only | `docker compose -f docker_compose.yml logs -f web` |
| Restart containers | `docker compose -f docker_compose.yml restart` |
| Rebuild containers | `docker compose -f docker_compose.yml build --no-cache` |
| Check status | `docker compose -f docker_compose.yml ps` |
| Stop and remove volumes | `docker compose -f docker_compose.yml down -v` |

### Django Management Commands in Docker

```bash
# Run migrations
docker compose -f docker_compose.yml exec web python manage.py migrate

# Create superuser
docker compose -f docker_compose.yml exec web python manage.py createsuperuser

# Collect static files
docker compose -f docker_compose.yml exec web python manage.py collectstatic

# Open Django shell
docker compose -f docker_compose.yml exec web python manage.py shell

# Run tests
docker compose -f docker_compose.yml exec web pytest

# Run tests with coverage
docker compose -f docker_compose.yml exec web pytest --cov
```

### Database Access

**Connect to PostgreSQL from container:**
```bash
docker compose -f docker_compose.yml exec db psql -U blog_user -d blog_platform
```

**Common psql commands:**
```sql
\dt                    -- List all tables
\d users               -- Describe users table
SELECT * FROM teams;   -- Query teams
\q                     -- Exit psql
```

**Connect from VS Code PostgreSQL extension:**
- Host: `localhost`
- Port: `5433`
- Database: `blog_platform`
- User: `blog_user`
- Password: `blog_password_123`

### Environment Variables

The `docker_compose.yml` configures these environment variables for the `web` service:

| Variable | Default Value | Description |
|----------|---------------|-------------|
| `DEBUG` | `True` | Django debug mode |
| `SECRET_KEY` | `dev-secret-key...` | Django secret key |
| `DB_NAME` | `blog_platform` | PostgreSQL database name |
| `DB_USER` | `blog_user` | PostgreSQL username |
| `DB_PASSWORD` | `blog_password_123` | PostgreSQL password |
| `DB_HOST` | `db` | Database host (container name) |
| `DB_PORT` | `5432` | Database port (internal) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Allowed hosts |

### Production Considerations

For production deployment:

1. **Change default passwords** in `docker_compose.yml`
2. **Set `DEBUG=False`**
3. **Use a secure `SECRET_KEY`** (generate with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
4. **Configure proper `ALLOWED_HOSTS`**
5. **Use Gunicorn** instead of `runserver` (already configured in Dockerfile)
6. **Add a reverse proxy** (nginx) for production
7. **Enable HTTPS**

### Troubleshooting

**Container won't start:**
```bash
# Check logs for errors
docker compose -f docker_compose.yml logs web
docker compose -f docker_compose.yml logs db
```

**Database connection issues:**
```bash
# Verify db container is healthy
docker compose -f docker_compose.yml ps

# Check if database exists
docker compose -f docker_compose.yml exec db psql -U blog_user -d postgres -c "\l"
```

**Port already in use:**
```bash
# Check what's using port 8000 or 5433
netstat -aon | findstr :8000
netstat -aon | findstr :5433
```

**Reset everything (⚠️ deletes data):**
```bash
docker compose -f docker_compose.yml down -v
docker compose -f docker_compose.yml up -d --build
docker compose -f docker_compose.yml exec web python manage.py migrate
docker compose -f docker_compose.yml exec web python manage.py createsuperuser
```

---

## Example Workflows

### Complete User Registration and Post Creation Flow

**1. Register a new user:**
```bash
curl -X POST http://localhost:8000/api/register/ \
     -H "Content-Type: application/json" \
     -d '{
       "email": "newuser@example.com",
       "password": "SecurePass123!",
       "first_name": "New",
       "last_name": "User"
     }'
```

**2. Login to get token:**
```bash
curl -X POST http://localhost:8000/api/login/ \
     -H "Content-Type: application/json" \
     -d '{
       "email": "newuser@example.com",
       "password": "SecurePass123!"
     }'
```

**Response:**
```json
{
  "token": "abc123def456...",
  "user": {...}
}
```

**3. Create a post:**
```bash
curl -X POST http://localhost:8000/api/posts/ \
     -H "Authorization: Token abc123def456..." \
     -H "Content-Type: application/json" \
     -d '{
       "title": "My First Post",
       "content": "This is my first blog post!",
       "read_permission": "public",
       "write_permission": "author"
     }'
```

**4. Like the post:**
```bash
curl -X POST http://localhost:8000/api/posts/1/like/ \
     -H "Authorization: Token abc123def456..."
```

**5. Add a comment:**
```bash
curl -X POST http://localhost:8000/api/posts/1/comments/ \
     -H "Authorization: Token abc123def456..." \
     -H "Content-Type: application/json" \
     -d '{"content": "Great first post!"}'
```

**6. View the post with likes and comments:**
```bash
curl http://localhost:8000/api/posts/1/
```

---

## Advanced Topics

### Team Management

**Important Notes:**
- Users are automatically assigned to "Default Team" upon registration
- Only Django superusers can reassign users to different teams
- Team reassignment is done through Django Admin Panel (`/admin/`)
- Regular users cannot select or change their team

**To assign a user to a team (superuser only):**
1. Login to admin panel: `http://localhost:8000/admin/`
2. Navigate to Users
3. Select the user to edit
4. Change the "Team" field
5. Save

### Permission Best Practices

**Recommended Permission Combinations:**

- **Public Blog Post:** `read: "public"`, `write: "author"`
- **Team Collaboration:** `read: "team"`, `write: "team"`
- **Private Draft:** `read: "author"`, `write: "author"`
- **Open to Logged-in Users:** `read: "authenticated"`, `write: "author"`

**Default Team Users:**
- Should use `read: "public"` or `"authenticated"`
- Should use `write: "author"` only
- Cannot use `"team"` permission levels

---

## Rate Limiting & Production Considerations

**For Production Deployment:**
- Implement rate limiting (e.g., Django REST Framework throttling)
- Use HTTPS for all API requests
- Set `DEBUG=False` in settings
- Configure proper CORS headers
- Use environment variables for sensitive data
- Implement proper logging and monitoring
- Consider caching for frequently accessed endpoints
- Use a production WSGI server (Gunicorn/uWSGI)
- Configure PostgreSQL connection pooling

---

## Support & Contact

For issues, questions, or contributions, please contact the development team or create an issue in the project repository.

**API Version:** 1.0  
**Last Updated:** February 16, 2026