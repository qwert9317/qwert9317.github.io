# SNS 게시 파이프라인

민준이 한 일(Notion Worklog, second-brain `50 Drafts`)을 블로그·LinkedIn·X·Instagram 게시물로 바꾸는 흐름.
Jekyll은 `_`로 시작하는 이 폴더를 사이트에 올리지 않는다.

```
Notion Worklog (게시물 후보 ✓) ─┐
second-brain/50 Drafts ────────┴─▶ 초안 에이전트 (주 1회) ─▶ PR: _posts/ 블로그 글 + _social/ 게시물 파일
                                                               │  민준 검토·수정, status: approved, 머지
                                                               ▼
                                     Deploy site (블로그 게시) ─▶ Social posts to Buffer ─▶ Buffer ─▶ LinkedIn / X / Instagram
```

- 검토 지점은 두 곳: PR 머지, 그리고 Buffer (`BUFFER_MODE=draft`이면 Buffer에 초안으로만 들어가고 민준이 Buffer에서 게시를 누른다).
- `BUFFER_MODE=queue`로 바꾸면 머지가 곧 예약 게시다 (`publish_at` 있으면 그 시각, 없으면 Buffer 대기열 다음 칸).
- 한 파일·한 채널은 한 번만 보낸다. 보낸 기록은 `_social/.sent.json`. 다시 보내려면 그 항목을 지운다.

## 설정 (한 번)

저장소 Settings → Secrets and variables → Actions

| 종류     | 이름                       | 값                                                     |
| -------- | -------------------------- | ------------------------------------------------------ |
| Secret   | `BUFFER_API_KEY`           | Buffer → Settings → API 에서 만든 키                   |
| Variable | `BUFFER_CHANNEL_LINKEDIN`  | Buffer 채널 id (채널 화면 주소 `/channels/<id>/` 부분) |
| Variable | `BUFFER_CHANNEL_X`         | 위와 같음                                              |
| Variable | `BUFFER_CHANNEL_INSTAGRAM` | 위와 같음                                              |
| Variable | `BUFFER_MODE`              | `draft` (기본) 또는 `queue`                            |

확인: Actions → Social posts to Buffer → Run workflow (dry run 체크)로 보낼 내용만 출력해 본다.

## 초안 에이전트 규칙

주 1회 (토요일) 실행하는 Claude 세션이 따른다.

1. 입력: Notion Worklog 중 `게시물 후보`가 체크된 행, second-brain `50 Drafts`의 `stage: 주장` 이상 원고. 이미 `_social/`에 같은 `source`가 있으면 건너뛴다.
2. 민준이 쓴 "주장 한 문장"이 없으면 게시물을 만들지 않는다. 대신 PR 본문에 "주장 한 문장 필요" 목록으로 남긴다. 주장 문장은 고치지 않는다.
3. 사실만 쓴다. Worklog·원본에 없는 숫자, 확정되지 않은 결과, 팀원 이름, 동아리·스누라이프 내부 정보(코드, 운영 수치, 내부 주소)는 넣지 않는다.
4. 채널별 형식
   - 블로그 (`_posts/YYYY-MM-DD-slug.md`): 원본 글. 한국어 또는 영어, 문제 → 한 일 → 결과 → 배운 것. `published: false`로 두고 민준이 머지 전 `true`로 바꾼다.
   - LinkedIn: 영어, 첫 두 줄에 결과. 대상 독자는 로보틱스 연구실 교수·대학원생. 주 1회.
   - X: 영어, 280자 이하, 주 3회까지 (하나의 블로그 글을 2–3개로 나눠도 됨).
   - Instagram: 이미지 필수 (`assets/img/social/`). 이미지가 없으면 Instagram 칸은 비운다.
5. 같은 주의 Notion Content DB에 채널별 행을 만들거나 고친다: `제목`, `채널`, `단계`=초안, `한 줄 주장`, `게시 예정일`. 머지 후 `게시 URL`, `단계`=게시는 다음 실행 때 채운다.
6. 결과는 브랜치 하나와 PR 하나. `status`는 항상 `draft`로 만든다. `approved`로 바꾸는 것은 민준만 한다.
