"""업로드한 교재 사진으로 새 문제 20개를 만드는 모듈 (Claude API)."""
import base64
import io
import json

import anthropic
from PIL import Image, ImageOps

DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_PHOTOS = 10
QUESTION_COUNT = 20

LEVEL_GUIDE = {
    "기본": "사진에 나온 개념과 낱말의 뜻을 바로 확인하는 쉬운 문제",
    "응용": "배운 개념을 생활 속 새로운 상황이나 예시에 적용하는 문제",
    "심화": "두 가지 이상의 개념을 연결하거나, 비교·추론하거나, ㄱㄴㄷ 중 모두 고르는 문제",
}

_ITEM = {
    "type": "object",
    "properties": {
        "unit": {"type": "string", "description": "단원 또는 주제 이름"},
        "passage": {"type": "string", "description": "문제를 풀 때 읽어야 하는 지문. 필요 없으면 빈 문자열"},
        "question": {"type": "string"},
        "answer": {"type": "string", "description": "정답 선택지 내용"},
        "wrong": {"type": "array", "items": {"type": "string"}, "description": "오답 선택지 정확히 4개"},
        "explanation": {"type": "string", "description": "정답을 찾는 풀이과정"},
        "concept": {"type": "string", "description": "관련 개념 설명"},
    },
    "required": ["unit", "passage", "question", "answer", "wrong", "explanation", "concept"],
    "additionalProperties": False,
}

SCHEMA = {
    "type": "object",
    "properties": {"questions": {"type": "array", "items": _ITEM}},
    "required": ["questions"],
    "additionalProperties": False,
}


def _image_block(data: bytes) -> dict:
    """사진 방향을 바로잡고 크기를 줄여 API 형식으로 바꾼다."""
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    image.thumbnail((1600, 1600))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": "image/jpeg",
            "data": base64.standard_b64encode(buffer.getvalue()).decode("ascii"),
        },
    }


def _clean(items: list) -> list:
    """선택지가 서로 다른 5개인 문제만 남긴다."""
    result, seen = [], set()
    for item in items:
        choices = [item["answer"].strip()] + [w.strip() for w in item["wrong"]]
        question = item["question"].strip()
        if len(choices) != 5 or len(set(choices)) != 5 or not all(choices) or question in seen:
            continue
        seen.add(question)
        result.append(
            {
                "unit": item["unit"].strip(),
                "passage": item.get("passage", "").strip(),
                "question": question,
                "answer": choices[0],
                "wrong": choices[1:],
                "explanation": item["explanation"].strip(),
                "concept": item["concept"].strip(),
            }
        )
    return result


def generate_questions(api_key: str, photos: list, subject: str, level: str,
                       model: str = DEFAULT_MODEL) -> list:
    """photos: 이미지 파일의 bytes 목록. 검증을 통과한 문제 20개를 돌려준다."""
    if not photos:
        raise ValueError("사진을 한 장 이상 올려 주세요.")
    if len(photos) > MAX_PHOTOS:
        raise ValueError(f"사진은 한 번에 {MAX_PHOTOS}장까지 올릴 수 있어요.")

    prompt = (
        f"위 사진은 초등학교 3학년 {subject} 교재입니다. 사진에 실제로 나온 내용만 범위로 하여 "
        f"'{level}' 수준의 시험 예상문제를 {QUESTION_COUNT + 2}개 만들어 주세요.\n"
        f"- 수준: {LEVEL_GUIDE[level]}\n"
        "- 5지선다형: 정답 1개와 오답 4개. 정답은 반드시 하나만 성립해야 합니다.\n"
        "- 선택지 안에 번호를 붙이지 말고, '위의 모두' 같은 선택지는 쓰지 마세요.\n"
        "- 교재 문장을 그대로 베끼지 말고 응용해서 새로 만드세요.\n"
        "- 국어는 초등 3학년 수준의 새 지문(시, 이야기, 설명하는 글, 대화)을 직접 지어 passage에 넣고, "
        "지문 하나에 3~4문제를 연달아 내세요. 같은 지문의 문제는 passage를 똑같이 쓰세요.\n"
        "- 교재나 다른 작품의 지문은 옮겨 적지 마세요.\n"
        "- 지문 없이 풀 수 있는 문제의 passage는 빈 문자열입니다.\n"
        "- 그림을 봐야만 풀 수 있는 문제는 만들지 마세요.\n"
        "- 초등학교 3학년이 이해할 수 있는 쉬운 우리말로 쓰세요.\n"
        "- explanation은 풀이과정, concept은 관련 개념 설명입니다."
    )
    content = [_image_block(p) for p in photos] + [{"type": "text", "text": prompt}]

    client = anthropic.Anthropic(api_key=api_key)
    with client.messages.stream(
        model=model,
        max_tokens=32000,
        messages=[{"role": "user", "content": content}],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
    ) as stream:
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        raise RuntimeError("AI가 이 사진으로는 문제를 만들지 못했어요. 다른 사진을 올려 주세요.")
    if message.stop_reason == "max_tokens":
        raise RuntimeError("응답이 너무 길어 중간에 끊겼어요. 사진 수를 줄여 다시 시도해 주세요.")

    text = "".join(block.text for block in message.content if block.type == "text")
    questions = _clean(json.loads(text)["questions"])
    if len(questions) < QUESTION_COUNT:
        raise RuntimeError(f"쓸 수 있는 문제가 {len(questions)}개뿐이에요. 다시 시도해 주세요.")
    return questions[:QUESTION_COUNT]
