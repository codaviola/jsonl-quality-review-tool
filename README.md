# Human-in-the-loop JSONL Validator

AI 학습용 가공 JSONL에서 구조 오류와 수작업 검수 후보를 찾아주는 범용 품질관리 도구입니다.

이 도구는 데이터를 자동으로 수정하지 않습니다. 줄 번호, 레코드 ID, 필드 경로, 오류 근거와 주변 문맥을 제공하고 최종 수정 여부는 검수자가 원본과 대조해 판단합니다.

> 공개 저장소에는 실제 고객사 데이터, 스키마, 필드명, 고정 명세와 검수 프로필을 포함하지 않습니다. 모든 예제와 프로필은 포트폴리오를 위해 처음부터 만든 가상 자료입니다.

## 만들게 된 이유

AI 학습용 데이터는 JSON 문법만 유효하다고 품질이 보장되지 않습니다. 중첩 문자열의 불필요한 개행, 이미지 태그로 분절된 문장, 비어 있으면 안 되는 목록, 특정 작업 모드에서 비워야 하는 값처럼 사람의 문맥 판단이 필요한 항목이 존재합니다.

대량 JSONL에서 사람이 모든 필드를 직접 찾는 시간을 줄이기 위해 명백한 오류와 의심 위치를 먼저 좁혀주는 검수 보조 도구로 설계했습니다.

## 검수 흐름

```text
JSONL 입력
  -> 줄 단위 JSON 및 중첩 문자열 검사
  -> 공개 가능한 사용자 프로필 규칙 검사
  -> Kiwi/정규식 기반 태그 문장 분절 분석
  -> 줄 번호 + 레코드 ID + 필드 + 근거 출력
  -> 검수자가 원본과 대조해 수작업 수정
```

## 기본 탐지 항목

- JSON 파싱 오류
- 레코드 내부 BOM 문자
- 비정상적인 `]]]` 패턴
- 중첩 문자열 끝 개행
- 반복 슬래시 `////`
- 개행 직후 큰따옴표

딕셔너리와 배열 안의 문자열을 재귀적으로 순회하므로 최상위 필드에만 제한되지 않습니다.

## 이미지 태그로 분절된 문장 검수

문장 안에 있던 이미지가 가공 과정에서 별도 줄의 태그로 배치되면 다음처럼 문장이 분절될 수 있습니다.

검수 대상:

```text
이것은
<tag_demo_01>
모양입니다.
```

검수자가 원본과 대조한 뒤 정리할 수 있는 형태:

```text
이것은 <tag_demo_01> 모양입니다.
```

태그 이미지 자체가 문장의 의미 성분입니다. 도구는 새 단어를 추가하거나 태그를 자동 이동하지 않고, `\n<tag_...>\n` 주변의 형태소와 연결 표현을 분석해 한 줄 배치를 검토할 후보만 표시합니다.

완결된 문장 뒤에 독립 이미지가 배치된 다음 사례는 정상으로 간주합니다.

```text
설명이 끝났습니다.
<tag_demo_02>
다음 설명입니다.
```

## 설정 파일 기반 사용자 규칙

비공개 운영 스키마를 코드에 넣지 않도록, 공개본은 JSON 프로필로 범용 규칙을 정의합니다. `examples/synthetic_profile.json`은 완전히 새로 만든 가상 스키마용 예제입니다.

지원하는 프로필 규칙:

- 지정 경로의 목록이 비어 있는지 검사
- 특정 모드에서 딕셔너리 value가 모두 빈 문자열인지 검사
- 지정 딕셔너리에서 key와 value가 같은지 검사
- 컬렉션 항목의 유형별 허용 값을 검사

가상 예시:

```json
{
  "record_id_field": "record_id",
  "non_empty_list_paths": ["review.page_refs"],
  "empty_map_values_when": [
    {
      "path": "review.options",
      "when": {"path": "review.mode", "equals": "visual_choice"}
    }
  ],
  "key_value_must_differ_paths": ["review.labels"]
}
```

실제 업무용 프로필은 저장소 밖에서 관리해야 합니다.

## 설치

Python 3.10 이상을 권장합니다.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate

pip install -e .
```

기본 설치에는 외부 패키지가 필요하지 않으며, Kiwi 없이 기본 검사와 정규식 폴백을 실행할 수 있습니다. 형태소 분석을 함께 사용하려면 선택 의존성을 설치하세요.

```bash
pip install -e ".[kiwi]"
```

## 실행

범용 검사:

```bash
python jsonl_all_checker.py examples/valid_sample.jsonl --no-kiwi
```

가상 프로필 포함 검사:

```bash
python jsonl_all_checker.py examples/invalid_sample.jsonl \
  --profile examples/synthetic_profile.json \
  --no-kiwi
```

JSON 리포트 저장:

```bash
python -m jsonl_validator input.jsonl \
  --profile path/to/your_public_profile.json \
  --output reports/result.json
```

종료 코드는 이상 없음 `0`, 검수 항목 발견 `1`, 실행 실패 `2`입니다.

## 프로젝트 구조

```text
jsonl_all_checker.py          설치 전에도 실행 가능한 진입점
src/jsonl_validator/
├── cli.py                    CLI와 리포트 출력
├── models.py                 검사 결과 데이터 모델
├── profile_rules.py          설정 기반 범용 규칙
├── tag_analysis.py           Kiwi/정규식 태그 분석
└── validator.py              전체 검사 통합
tests/                        자동 테스트
examples/                     가상 JSONL과 가상 프로필
```

## 테스트

프로젝트를 `pip install -e .`로 설치한 가상환경에서 실행합니다.

```bash
python -m unittest discover -s tests -v
```

## 설계 원칙

- 입력 파일을 수정하지 않습니다.
- 자동 수정 대신 검수 후보와 판단 근거를 제공합니다.
- 검사 로직과 출력 로직을 분리합니다.
- 비공개 스키마와 운영 프로필은 공개 코드 밖에서 관리합니다.
- 공개 예제는 실제 데이터를 변형하지 않고 처음부터 새로 작성합니다.

## 한계

- 형태소 및 정규식 검사는 오탐과 미탐이 발생할 수 있습니다.
- 원본 문서나 이미지와 의미가 일치하는지는 자동으로 판단하지 않습니다.
- 태그를 한 줄로 합칠지는 반드시 원본과 대조해 사람이 결정해야 합니다.
- 프로필 규칙은 공개 가능한 스키마에만 사용해야 합니다.
