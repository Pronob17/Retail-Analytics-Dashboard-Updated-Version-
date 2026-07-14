from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user

from ..extensions import (
    db,
    Post,
    limiter
)

# Setting up the logging in post file
import logging
logger = logging.getLogger(__name__)

# Initializing the Blueprint with a URL prefix to keep the API
# structure modular.
post_bp = Blueprint('posts', __name__)


@post_bp.route('/', methods=['GET'])
@limiter.limit("5 per hour")
def get_posts():
    """
    Retrieves all blog posts from the database ordered by newest first.
    :return: 'response' JSON list of post objects
    """
    logger.info('Request to get all the posts received.')
    posts = Post.query.order_by(Post.created.desc()).all()
    return jsonify([{
            "id": p.id,
            "title": p.title,
            "body": p.body,
            "created": p.created.isoformat(),
            "author_id": p.author_id,
            "author": p.author.username if p.author else "Unknown"
        } for p in posts]), 200


@post_bp.route('/', methods=['POST'])
@jwt_required()
@limiter.limit("5 per hour")
def create_post():
    """
    Creates a new post and binds it to the authenticated user.
    :return: 'response' JSON object confirming creation
    """
    logger.info(
        f'Request to create post received by user: {current_user.username}')
    data = request.get_json() or {}
    title = data.get('title')
    body = data.get('body')

    if not title or not body:
        return jsonify({"error": "title and body required"}), 400

    # creating the new post to the database syntax of Post
    new_post = Post(
        title=title,
        body=body,
        author=current_user         # <-- thanks to user_lookup_loader
    )
    # appending to the database
    db.session.add(new_post)
    # performing the final commit i.e. saving it to the database
    db.session.commit()

    return jsonify({
        "message": "Post created",
        "post_id": new_post.id,
        "title": title
    }), 201


@post_bp.route('/<int:post_id>', methods=['GET'])
@limiter.limit("5 per hour")
def get_post(post_id):
    """
    Fetches a single post by its Primary Key.
    :return: 'response' JSON object of the specific post
    """
    logger.info(f'Request to get post: {post_id} received.')
    post = Post.query.get_or_404(post_id)
    return jsonify({
        "id": post.id,
        "title": post.title,
        "body": post.body,
        "created": post.created.isoformat(),
        "author_id": post.author_id,
        "author": post.author.username if post.author else "Unknown"
    }), 200


@post_bp.route('/<int:post_id>', methods=['PUT'])
@jwt_required()
@limiter.limit("5 per hour")
def update_post(post_id):
    """
    Performs a partial update on a post after verifying authorship.
    :return: 'response' JSON object with updated fields
    """
    logger.info(f'''Request to update post received by user:
                    {current_user.username} on post: {post_id}''')
    post = Post.query.get_or_404(post_id)

    # Security check: only the author can modify the post
    if post.author_id != current_user.id:
        logger.warning('User not authorised to update the post.')
        return jsonify({
            "error": "You are not authorized to update this post"
        }), 403

    data = request.get_json() or {}

    # If no meaningful data is sent → return early
    if not data:
        logger.warning('No update data provided (title or body expected)')
        return jsonify({
            "error": "No update data provided (title or body expected)"
        }), 400

    # Only update fields that were actually sent in the request
    updated = False

    if 'title' in data and data['title'] is not None:
        if isinstance(data['title'], str) and len(data['title'].strip()) > 0:
            post.title = data['title'].strip()
            updated = True
        else:
            return jsonify({"error": "Title must be a non-empty string"}), 400

    if 'body' in data and data['body'] is not None:
        if isinstance(data['body'], str) and len(data['body'].strip()) > 0:
            post.body = data['body'].strip()
            updated = True
        else:
            return jsonify({"error": "Body must be a non-empty string"}), 400

    # If nothing was actually changed → inform client
    if not updated:
        return jsonify({
            "message": "No changes were made (empty or invalid fields)",
            "post_id": post_id
        }), 200

    db.session.commit()

    return jsonify({
        "message": "Post updated successfully",
        "post_id": post.id,
        "title": post.title,
        "body": post.body[:120] + "..." if len(post.body) > 120 else post.body,
        # note: created, not updated – unless you add updated_at column
        "updated_at": post.created.isoformat()
    }), 200


@post_bp.route('/<int:post_id>', methods=['DELETE'])
@jwt_required()
@limiter.limit("5 per hour")
def delete_post(post_id):
    """
    Removes a post from the database after verifying ownership.
    :return: 'response' JSON object confirming deletion
    """
    post = Post.query.get_or_404(post_id)

    # Only the author of the post can delete it
    if post.author_id != current_user.id:
        return jsonify({
            "error": "You are not authorized to delete this post"
        }), 403

    db.session.delete(post)
    db.session.commit()

    return jsonify({
        "message": "Post deleted successfully",
        "post_id": post_id
    }), 200


# In blog.py (or create my.py / user.py blueprint later)
@post_bp.route('/my', methods=['GET'])
@jwt_required()
@limiter.limit("5 per hour")
def get_my_posts():
    """
    Filters the posts to only show those belonging to the logged-in user.
    :return: 'response' JSON list of personal posts
    """
    # Filter by author_id == current_user.id
    posts = Post.query.filter_by(
        author_id=current_user.id
        ).order_by(Post.created.desc()).all()

    return jsonify([{
        "id": p.id,
        "title": p.title,
        "body": p.body,
        "created": p.created.isoformat(),
        "author_id": p.author_id,
        "author": p.author.username if p.author else "Unknown"
    } for p in posts]), 200
