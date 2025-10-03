import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
from pymongo import MongoClient, DESCENDING
from bson import ObjectId
from datetime import datetime
import certifi
from services.gemini_service import analyze_post

load_dotenv()

app = Flask(__name__)
CORS(app) 

try:
    MONGO_URI = os.getenv('MONGO_URI')
    MONGO_DB_NAME = os.getenv('MONGO_DB_NAME')
    # Su dung certifi de dam bao ket noi SSL on dinh
    ca = certifi.where()
    client = MongoClient(MONGO_URI, tlsCAFile=ca)
    db = client[MONGO_DB_NAME]
    posts_collection = db.posts
    print(f"MongoDB connected successfully to database '{MONGO_DB_NAME}'!")
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")
    client = None

# --- API ROUTES ---

@app.route('/api/dashboard-data', methods=['GET'])
def get_dashboard_data():
    if not client:
        return jsonify({"message": "Database connection failed"}), 500
    try:
        new_posts_count = posts_collection.count_documents({'status': 'NEW'})
        
        analyzed_posts_cursor = posts_collection.find({'status': 'ANALYZED'}).sort(
            [('leadScore', DESCENDING), ('updatedAt', DESCENDING)]
        )
        
        analyzed_posts = []
        for post in analyzed_posts_cursor:
            post['_id'] = str(post['_id'])
            analyzed_posts.append(post)

        return jsonify({
            'newPostsCount': new_posts_count,
            'posts': analyzed_posts
        })
    except Exception as e:
        return jsonify({"message": f"Error fetching dashboard data: {e}"}), 500

@app.route('/api/process-new', methods=['POST'])
def process_new_posts():
    if not client:
        return jsonify({"message": "Database connection failed"}), 500
    try:
        posts_to_process = list(posts_collection.find({'status': 'NEW'}).limit(10))

        if not posts_to_process:
            return jsonify({'message': 'Không có bài viết mới nào để phân tích.'})

        success_count = 0
        for post in posts_to_process:
            analysis_result = analyze_post(post)
            
            update_fields = {
                'updatedAt': datetime.utcnow()
            }

            if analysis_result:
                update_fields['status'] = 'ANALYZED'
                update_fields['aiAnalysis'] = analysis_result
                update_fields['leadScore'] = analysis_result.get('postAnalysis', {}).get('leadScore', 0)
                success_count += 1
            else:
                update_fields['status'] = 'FAILED'
            
            posts_collection.update_one(
                {'_id': post['_id']},
                {'$set': update_fields}
            )

        return jsonify({'message': f'Đã phân tích xong {success_count}/{len(posts_to_process)} bài viết.'})

    except Exception as e:
        print(f"Error in process_new_posts: {e}")
        return jsonify({'message': 'Lỗi trong quá trình phân tích.'}), 500

@app.route('/api/post/<post_id>', methods=['DELETE'])
def delete_post(post_id):
    if not client:
        return jsonify({"message": "Database connection failed"}), 500
    try:
        result = posts_collection.delete_one({'_id': ObjectId(post_id)})
        if result.deleted_count > 0:
            return jsonify({'message': 'Xóa thành công.'})
        else:
            return jsonify({'message': 'Không tìm thấy bài viết để xóa.'}), 404
    except Exception as e:
        return jsonify({'message': f'Lỗi khi xóa: {e}'}), 500

if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)