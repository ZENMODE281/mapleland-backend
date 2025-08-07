import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory
from flask_cors import CORS
from src.models.user import db
from src.models.post import Post, Reply, Report
from src.routes.user import user_bp
from src.routes.posts import posts_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'

# Enable CORS for all routes
CORS(app)

app.register_blueprint(user_bp, url_prefix='/api')
app.register_blueprint(posts_bp, url_prefix='/api')

# uncomment if you need to use database
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
with app.app_context():
    db.create_all()
    
    # Add sample data if database is empty
    if Post.query.count() == 0:
        sample_posts = [
            Post(
                title="Best way to winterize my car in Alberta?",
                content="I'm new to Alberta and this will be my first winter here. What are the essential steps to prepare my car for the harsh winter conditions? I've heard about block heaters but not sure what else I need.",
                excerpt="I'm new to Alberta and this will be my first winter here. What are the essential steps to prepare my car for the harsh winter conditions?",
                author="Sarah_Calgary",
                category="Transportation",
                likes=15
            ),
            Post(
                title="Healthcare wait times in Ontario - any tips?",
                content="I've been waiting 6 months for a specialist appointment. Are there any legitimate ways to speed up the process or alternative options I should consider?",
                excerpt="I've been waiting 6 months for a specialist appointment. Are there any legitimate ways to speed up the process?",
                author="Mike_Toronto",
                category="Health",
                status="in-progress",
                likes=23
            ),
            Post(
                title="Remote work tax implications in BC",
                content="I work remotely for a company based in Ontario but live in BC. How does this affect my tax situation? Should I be claiming home office expenses?",
                excerpt="I work remotely for a company based in Ontario but live in BC. How does this affect my tax situation?",
                author="Alex_Vancouver",
                category="Legal",
                status="solved",
                likes=31
            )
        ]
        
        for post in sample_posts:
            db.session.add(post)
        
        db.session.commit()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
