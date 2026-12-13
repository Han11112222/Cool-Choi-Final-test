# 쿨초이 3학년 시험 대비 (coolchoi-grade3-exam)

국어·사회·과학 5지선다 문제집. 과목·난이도별 20문항(5점씩 100점), 총 180문항.

## 파일
- `app.py` 화면 / `bank_korean.py`, `bank_social.py`, `bank_science.py` 문제은행
- `photo_quiz.py` 사진으로 새 문제 만들기 / `requirements.txt`

## 배포 (Streamlit Community Cloud)
1. GitHub 저장소에 위 파일을 모두 올립니다. (교재 사진은 올리지 않습니다.)
2. https://share.streamlit.io 에서 Create app → 저장소 선택 → Main file path: `app.py`
3. 사진 기능을 쓰려면 앱 Settings → Secrets 에 아래 두 줄을 넣습니다.

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
APP_PASSWORD = "원하는 비밀번호"
```

- API 키는 GitHub에 올리지 마세요. 키는 https://console.anthropic.com 에서 만들며 사용한 만큼 요금이 나옵니다.
- Secrets를 설정하지 않아도 기본 문제집은 그대로 동작합니다.

## 내 PC에서 실행
    pip install -r requirements.txt
    streamlit run app.py

## 주의
AI가 사진으로 만든 문제는 정답이 틀릴 수 있으니 부모님이 한 번 확인해 주세요.
