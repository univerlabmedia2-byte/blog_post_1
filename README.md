# 블로그 분석 AI v2.0

네이버 블로그 상위노출을 위한 AI 기반 콘텐츠 분석 및 생성 도구입니다.

## 주요 기능

- **SEO 키워드 분석**: 네이버 상위 3~7위 블로그 자동 크롤링 및 패턴 분석
- **AI 원고 생성**: Claude API 기반 블로그 글 자동 작성
- **AI 이미지 생성**: FLUX 모델 기반 글 내용 맞춤 이미지 생성
- **좋은글/나쁜글 피드백**: 피드백 기반 지속적 품질 개선
- **네이버/워드 복사**: 클릭 한 번으로 복사

## 설치 방법

### 1. 프로젝트 클론/다운로드

```bash
cd blog-analyzer
```

### 2. 환경 설정

```bash
# .env 파일 생성
cp .env.example .env

# .env 파일 편집하여 API 키 입력
nano .env
```

필요한 API 키:
- **ANTHROPIC_API_KEY**: [Anthropic Console](https://console.anthropic.com/)에서 발급
- **REPLICATE_API_KEY**: [Replicate](https://replicate.com/)에서 발급

### 3. 실행

```bash
# 실행 권한 부여
chmod +x run.sh

# 실행
./run.sh
```

또는 수동으로:

```bash
# 가상환경 생성 및 활성화
python3 -m venv venv
source venv/bin/activate

# 패키지 설치
pip install -r requirements.txt

# 데이터베이스 초기화
python database.py

# 서버 실행
python app.py
```

### 4. 접속

브라우저에서 `http://localhost:8080` 접속

## 사용 방법

### 1단계: 프로젝트 생성
- 우상단 "새 프로젝트" 버튼 클릭
- 프로젝트명과 업종(의료/비즈니스) 선택

### 2단계: 키워드 입력
- 좌측 사이드바에서 타겟 키워드 입력
- 분석할 블로그 수 선택 (3~7개 권장)

### 3단계: SEO 분석
- "상위노출 블로그 분석" 버튼 클릭
- 연관 키워드, 자주 사용되는 단어, 상위 블로그 목록 확인

### 4단계: 원고 생성
- "AI 원고 생성" 버튼 클릭
- 생성된 원고 확인 및 편집

### 5단계: 이미지 생성 (선택)
- 이미지 장수와 품질 선택
- "이미지 생성" 버튼 클릭

### 6단계: 복사 및 발행
- "네이버 복사" 또는 "Word 복사" 버튼으로 복사
- 네이버 블로그에 붙여넣기

## 프로젝트 구조

```
blog-analyzer/
├── app.py              # Flask 메인 앱
├── config.py           # 설정
├── database.py         # 데이터베이스 관리
├── requirements.txt    # 의존성
├── run.sh              # 실행 스크립트
├── .env.example        # 환경변수 예시
├── templates/
│   └── index.html      # 메인 UI
├── static/
│   ├── css/
│   ├── js/
│   └── images/
└── utils/
    ├── seo_analyzer.py      # SEO 분석
    ├── blog_crawler.py      # 블로그 크롤링
    ├── article_generator.py # 원고 생성
    └── image_generator.py   # 이미지 생성
```

## 기술 스택

- **Backend**: Python, Flask
- **Frontend**: HTML, Tailwind CSS, Alpine.js
- **AI**: Claude API (Anthropic), FLUX (Replicate)
- **Database**: SQLite

## 라이선스

MIT License
