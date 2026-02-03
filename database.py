import sqlite3
from datetime import datetime
from config import Config

def get_db():
    """데이터베이스 연결 반환"""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """데이터베이스 초기화 - 테이블 생성"""
    conn = get_db()
    cursor = conn.cursor()

    # 프로젝트 테이블
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            industry TEXT NOT NULL DEFAULT 'business',
            description TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 프롬프트 테이블
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS prompts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            content TEXT NOT NULL,
            version INTEGER DEFAULT 1,
            is_active INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 생성된 글 테이블
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            keyword TEXT NOT NULL,
            title TEXT,
            content TEXT,
            seo_analysis TEXT,
            rating TEXT,
            feedback TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    ''')

    # 생성된 이미지 테이블
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article_id INTEGER,
            image_url TEXT,
            prompt TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (article_id) REFERENCES articles(id)
        )
    ''')

    # 피드백 테이블
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS feedbacks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article_id INTEGER,
            rating TEXT NOT NULL,
            comment TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (article_id) REFERENCES articles(id)
        )
    ''')

    # 기본 프롬프트 삽입
    cursor.execute('SELECT COUNT(*) FROM prompts')
    if cursor.fetchone()[0] == 0:
        default_prompts = [
            ('common', 'SEO 규칙', '''# SEO 블로그 글쓰기 규칙

## 기본 원칙
1. 키워드는 제목, 첫 문단, 중간, 마지막 문단에 자연스럽게 배치
2. 소제목(H2, H3)에 키워드 변형 포함
3. 이미지 alt 태그에 키워드 포함
4. 글 길이: 최소 1500자 이상

## 구조
- 도입부: 공감 유도 + 키워드 언급
- 본문: 3~5개 소제목으로 구분
- 결론: CTA(Call to Action) 포함'''),

            ('common', '블로그 스타일 가이드', '''# 블로그 스타일 가이드

## 톤앤매너
- 친근하고 전문적인 어조
- "~입니다", "~해요" 혼용 가능
- 독자를 "여러분" 또는 직접 호칭

## 포맷팅
- 중요 내용은 **굵게** 처리
- 체크 포인트는 빨간색 강조
- 적절한 이모지 사용 (과하지 않게)

## 가독성
- 한 문단 3~4문장
- 문장 길이 40자 이내 권장
- 줄바꿈 적극 활용'''),

            ('medical', '의료 블로그 가이드', '''# 의료 블로그 작성 가이드

## 필수 포함 요소
- 의료법 준수 문구
- 개인차 안내 문구
- 부작용 가능성 언급

## 주의사항
- 과장 광고 금지
- 전후 사진 사용 시 동의 필수
- 가격 직접 언급 지양

## 마무리
- 상담 유도 CTA
- 병원 정보 간략히'''),

            ('business', '비즈니스 블로그 가이드', '''# 비즈니스 블로그 작성 가이드

## 목적
- 브랜드 인지도 향상
- 전문성 어필
- 리드 생성

## 구성 요소
- 문제 제기 → 해결책 제시
- 사례/후기 포함
- 명확한 CTA

## 키워드 전략
- 롱테일 키워드 활용
- 지역명 + 서비스명 조합
- 질문형 키워드 공략'''),
        ]

        for category, name, content in default_prompts:
            cursor.execute(
                'INSERT INTO prompts (category, name, content) VALUES (?, ?, ?)',
                (category, name, content)
            )

    conn.commit()
    conn.close()
    print("Database initialized successfully!")

# 프로젝트 CRUD
def create_project(name, industry='business', description=''):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO projects (name, industry, description) VALUES (?, ?, ?)',
        (name, industry, description)
    )
    conn.commit()
    project_id = cursor.lastrowid
    conn.close()
    return project_id

def get_projects():
    conn = get_db()
    projects = conn.execute('SELECT * FROM projects ORDER BY created_at DESC').fetchall()
    conn.close()
    return [dict(p) for p in projects]

def get_project(project_id):
    conn = get_db()
    project = conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone()
    conn.close()
    return dict(project) if project else None

# 프롬프트 CRUD
def get_prompts(category=None):
    conn = get_db()
    if category:
        prompts = conn.execute(
            'SELECT * FROM prompts WHERE category = ? AND is_active = 1',
            (category,)
        ).fetchall()
    else:
        prompts = conn.execute('SELECT * FROM prompts WHERE is_active = 1').fetchall()
    conn.close()
    return [dict(p) for p in prompts]

def update_prompt(prompt_id, content):
    conn = get_db()
    cursor = conn.cursor()
    # 버전 증가
    cursor.execute(
        '''UPDATE prompts
           SET content = ?, version = version + 1, updated_at = ?
           WHERE id = ?''',
        (content, datetime.now(), prompt_id)
    )
    conn.commit()
    conn.close()

# 글 CRUD
def save_article(project_id, keyword, title, content, seo_analysis=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''INSERT INTO articles (project_id, keyword, title, content, seo_analysis)
           VALUES (?, ?, ?, ?, ?)''',
        (project_id, keyword, title, content, seo_analysis)
    )
    conn.commit()
    article_id = cursor.lastrowid
    conn.close()
    return article_id

def get_articles(project_id=None):
    conn = get_db()
    if project_id:
        articles = conn.execute(
            'SELECT * FROM articles WHERE project_id = ? ORDER BY created_at DESC',
            (project_id,)
        ).fetchall()
    else:
        articles = conn.execute('SELECT * FROM articles ORDER BY created_at DESC').fetchall()
    conn.close()
    return [dict(a) for a in articles]

def get_articles_paginated(project_id=None, page=1, per_page=10):
    """페이지네이션이 적용된 글 목록 조회"""
    conn = get_db()
    offset = (page - 1) * per_page

    # 전체 개수 조회
    if project_id:
        total = conn.execute(
            'SELECT COUNT(*) FROM articles WHERE project_id = ?',
            (project_id,)
        ).fetchone()[0]
        articles = conn.execute(
            '''SELECT id, project_id, keyword, title, created_at
               FROM articles WHERE project_id = ?
               ORDER BY created_at DESC
               LIMIT ? OFFSET ?''',
            (project_id, per_page, offset)
        ).fetchall()
    else:
        total = conn.execute('SELECT COUNT(*) FROM articles').fetchone()[0]
        articles = conn.execute(
            '''SELECT id, project_id, keyword, title, created_at
               FROM articles
               ORDER BY created_at DESC
               LIMIT ? OFFSET ?''',
            (per_page, offset)
        ).fetchall()

    conn.close()

    total_pages = (total + per_page - 1) // per_page  # 올림 계산

    return {
        'articles': [dict(a) for a in articles],
        'page': page,
        'per_page': per_page,
        'total': total,
        'total_pages': total_pages,
        'has_prev': page > 1,
        'has_next': page < total_pages
    }

def update_article_feedback(article_id, rating, feedback):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        'UPDATE articles SET rating = ?, feedback = ? WHERE id = ?',
        (rating, feedback, article_id)
    )
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
