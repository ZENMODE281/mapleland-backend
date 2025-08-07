from flask import Blueprint, request, jsonify
from src.models.post import db, Post, Reply, Report
from datetime import datetime

posts_bp = Blueprint('posts', __name__)

@posts_bp.route('/posts', methods=['GET'])
def get_posts():
    """Get all posts with optional filtering"""
    try:
        status_filter = request.args.get('status', 'all')
        category_filter = request.args.get('category', 'all')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        query = Post.query
        
        if status_filter != 'all':
            query = query.filter(Post.status == status_filter)
        
        if category_filter != 'all':
            query = query.filter(Post.category == category_filter)
        
        # Order by creation date (newest first)
        query = query.order_by(Post.created_at.desc())
        
        # Paginate results
        posts = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        return jsonify({
            'posts': [post.to_dict() for post in posts.items],
            'total': posts.total,
            'pages': posts.pages,
            'current_page': page,
            'has_next': posts.has_next,
            'has_prev': posts.has_prev
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/posts', methods=['POST'])
def create_post():
    """Create a new post"""
    try:
        data = request.get_json()
        
        if not data or not all(k in data for k in ('title', 'content', 'author', 'category')):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Generate excerpt from content
        excerpt = data['content'][:200] + '...' if len(data['content']) > 200 else data['content']
        
        post = Post(
            title=data['title'],
            content=data['content'],
            excerpt=excerpt,
            author=data['author'],
            category=data['category']
        )
        
        db.session.add(post)
        db.session.commit()
        
        return jsonify(post.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/posts/<int:post_id>', methods=['GET'])
def get_post(post_id):
    """Get a specific post with its replies"""
    try:
        post = Post.query.get_or_404(post_id)
        replies = Reply.query.filter_by(post_id=post_id).order_by(Reply.created_at.asc()).all()
        
        post_data = post.to_dict()
        post_data['replies_list'] = [reply.to_dict() for reply in replies]
        
        return jsonify(post_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/posts/<int:post_id>/replies', methods=['POST'])
def create_reply(post_id):
    """Create a reply to a post"""
    try:
        post = Post.query.get_or_404(post_id)
        data = request.get_json()
        
        if not data or not all(k in data for k in ('content', 'author')):
            return jsonify({'error': 'Missing required fields'}), 400
        
        reply = Reply(
            content=data['content'],
            author=data['author'],
            post_id=post_id,
            is_solution=data.get('is_solution', False)
        )
        
        db.session.add(reply)
        
        # If this reply is marked as a solution, update post status
        if reply.is_solution:
            post.status = 'solved'
        
        db.session.commit()
        
        return jsonify(reply.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/posts/<int:post_id>/like', methods=['POST'])
def like_post(post_id):
    """Like a post"""
    try:
        post = Post.query.get_or_404(post_id)
        post.likes += 1
        db.session.commit()
        
        return jsonify({'likes': post.likes})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/replies/<int:reply_id>/like', methods=['POST'])
def like_reply(reply_id):
    """Like a reply"""
    try:
        reply = Reply.query.get_or_404(reply_id)
        reply.likes += 1
        db.session.commit()
        
        return jsonify({'likes': reply.likes})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/posts/<int:post_id>/status', methods=['PUT'])
def update_post_status(post_id):
    """Update post status"""
    try:
        post = Post.query.get_or_404(post_id)
        data = request.get_json()
        
        if not data or 'status' not in data:
            return jsonify({'error': 'Missing status field'}), 400
        
        if data['status'] not in ['open', 'in-progress', 'solved']:
            return jsonify({'error': 'Invalid status'}), 400
        
        post.status = data['status']
        post.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify(post.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/reports', methods=['POST'])
def create_report():
    """Create a report for a post or reply"""
    try:
        data = request.get_json()
        
        if not data or not all(k in data for k in ('reporter', 'reason')):
            return jsonify({'error': 'Missing required fields'}), 400
        
        if not data.get('post_id') and not data.get('reply_id'):
            return jsonify({'error': 'Must specify either post_id or reply_id'}), 400
        
        report = Report(
            post_id=data.get('post_id'),
            reply_id=data.get('reply_id'),
            reporter=data['reporter'],
            reason=data['reason'],
            description=data.get('description', '')
        )
        
        db.session.add(report)
        db.session.commit()
        
        return jsonify(report.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/categories', methods=['GET'])
def get_categories():
    """Get all categories with post counts"""
    try:
        categories = db.session.query(
            Post.category,
            db.func.count(Post.id).label('count')
        ).group_by(Post.category).all()
        
        category_list = [
            {'name': category, 'count': count}
            for category, count in categories
        ]
        
        return jsonify(category_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@posts_bp.route('/stats', methods=['GET'])
def get_stats():
    """Get community statistics"""
    try:
        total_posts = Post.query.count()
        solved_posts = Post.query.filter_by(status='solved').count()
        total_replies = Reply.query.count()
        
        # Mock member count for now
        total_members = 45678
        
        return jsonify({
            'total_members': total_members,
            'total_posts': total_posts,
            'solved_posts': solved_posts,
            'total_replies': total_replies
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

