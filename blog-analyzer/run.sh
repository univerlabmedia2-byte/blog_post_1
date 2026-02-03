#!/bin/bash

# 블로그 분석 AI 실행 스크립트

echo "=========================================="
echo "  블로그 분석 AI v2.0"
echo "=========================================="
echo ""

# 가상환경 확인 및 생성
if [ ! -d "venv" ]; then
    echo "가상환경 생성 중..."
    python3 -m venv venv
fi

# 가상환경 활성화
source venv/bin/activate

# 패키지 설치
echo "패키지 설치 중..."
pip install -r requirements.txt -q

# .env 파일 확인
if [ ! -f ".env" ]; then
    echo ""
    echo "⚠️  .env 파일이 없습니다!"
    echo "   .env.example을 복사하여 .env 파일을 생성하고"
    echo "   API 키를 설정해주세요."
    echo ""
    echo "   cp .env.example .env"
    echo "   nano .env"
    echo ""
    exit 1
fi

# 데이터베이스 초기화
echo "데이터베이스 초기화 중..."
python database.py

# 서버 실행
echo ""
echo "=========================================="
echo "  서버 시작: http://localhost:8080"
echo "=========================================="
echo ""

python app.py
