from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
from config import Config
from database import init_db, get_db, get_projects, create_project, get_prompts, save_article, get_articles, update_article_feedback

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

# 데이터베이스 초기화
with app.app_context():
    init_db()

# ============ 페이지 라우트 ============

@app.route('/')
def index():
    """메인 페이지"""
    projects = get_projects()
    prompts = get_prompts()
    return render_template('index.html', projects=projects, prompts=prompts)

@app.route('/project/<int:project_id>')
def project_detail(project_id):
    """프로젝트 상세 페이지"""
    from database import get_project
    project = get_project(project_id)
    articles = get_articles(project_id)
    prompts = get_prompts()
    return render_template('index.html',
                         project=project,
                         articles=articles,
                         prompts=prompts,
                         projects=get_projects())

# ============ API 라우트 ============

@app.route('/api/projects', methods=['GET', 'POST'])
def api_projects():
    """프로젝트 목록/생성 API"""
    if request.method == 'POST':
        data = request.json
        project_id = create_project(
            name=data.get('name'),
            industry=data.get('industry', 'business'),
            description=data.get('description', '')
        )
        return jsonify({'success': True, 'project_id': project_id})
    else:
        projects = get_projects()
        return jsonify(projects)

@app.route('/api/prompts', methods=['GET'])
def api_prompts():
    """프롬프트 목록 API"""
    category = request.args.get('category')
    prompts = get_prompts(category)
    return jsonify(prompts)

@app.route('/api/analyze/seo', methods=['POST'])
def api_analyze_seo():
    """SEO 키워드 분석 API"""
    data = request.json
    keyword = data.get('keyword')
    count = data.get('count', Config.DEFAULT_ANALYZE_COUNT)

    if not keyword:
        return jsonify({'error': '키워드를 입력해주세요.'}), 400

    # SEO 분석 수행
    from utils.seo_analyzer import analyze_keyword
    result = analyze_keyword(keyword, count)

    return jsonify(result)

@app.route('/api/analyze/competitors', methods=['POST'])
def api_analyze_competitors():
    """상위노출 블로그 분석 API"""
    data = request.json
    keyword = data.get('keyword')
    count = data.get('count', Config.DEFAULT_ANALYZE_COUNT)

    if not keyword:
        return jsonify({'error': '키워드를 입력해주세요.'}), 400

    # 상위 블로그 분석
    from utils.blog_crawler import analyze_top_blogs
    result = analyze_top_blogs(keyword, count)

    return jsonify(result)

@app.route('/api/generate/article', methods=['POST'])
def api_generate_article():
    """AI 원고 생성 API"""
    data = request.json
    keyword = data.get('keyword')
    project_id = data.get('project_id')
    industry = data.get('industry', 'business')
    seo_data = data.get('seo_data', {})
    custom_prompt = data.get('custom_prompt', '')

    if not keyword:
        return jsonify({'error': '키워드를 입력해주세요.'}), 400

    # Claude API로 원고 생성
    from utils.article_generator import generate_article
    result = generate_article(keyword, industry, seo_data, custom_prompt)

    if result.get('success'):
        # DB에 저장
        article_id = save_article(
            project_id=project_id,
            keyword=keyword,
            title=result.get('title'),
            content=result.get('content'),
            seo_analysis=json.dumps(seo_data, ensure_ascii=False)
        )
        result['article_id'] = article_id

    return jsonify(result)

@app.route('/api/generate/images', methods=['POST'])
def api_generate_images():
    """AI 이미지 생성 API"""
    data = request.json
    article_content = data.get('content')
    count = data.get('count', Config.DEFAULT_IMAGE_COUNT)
    quality = data.get('quality', Config.DEFAULT_IMAGE_QUALITY)

    if not article_content:
        return jsonify({'error': '글 내용을 입력해주세요.'}), 400

    # FLUX로 이미지 생성
    from utils.image_generator import generate_images
    result = generate_images(article_content, count, quality)

    return jsonify(result)

@app.route('/api/feedback', methods=['POST'])
def api_feedback():
    """피드백 저장 API"""
    data = request.json
    article_id = data.get('article_id')
    rating = data.get('rating')  # 'good' or 'bad'
    comment = data.get('comment', '')

    if not article_id or not rating:
        return jsonify({'error': '필수 정보가 누락되었습니다.'}), 400

    update_article_feedback(article_id, rating, comment)
    return jsonify({'success': True})

@app.route('/api/articles', methods=['GET'])
def api_articles():
    """생성된 글 목록 API (페이지네이션 지원)"""
    project_id = request.args.get('project_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # per_page 최대값 제한
    per_page = min(per_page, 50)

    from database import get_articles_paginated
    result = get_articles_paginated(project_id, page, per_page)
    return jsonify(result)

@app.route('/api/articles/<int:article_id>', methods=['GET'])
def api_article_detail(article_id):
    """글 상세 조회 API"""
    conn = get_db()
    article = conn.execute(
        'SELECT * FROM articles WHERE id = ?',
        (article_id,)
    ).fetchone()
    conn.close()

    if article:
        return jsonify(dict(article))
    else:
        return jsonify({'error': '글을 찾을 수 없습니다.'}), 404

# ============ 에러 핸들러 ============

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3000, debug=True)
