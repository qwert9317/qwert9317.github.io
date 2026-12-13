# SNS 게시 파이프라인

민준이 한 일(Notion Worklog, second-brain `50 Drafts`)을 블로그·LinkedIn·X·Instagram 게시물로 바꾸는 흐름.
Jekyll은 `_`로 시작하는 이 폴더를 사이트에 올리지 않는다.

```
Notion Worklog (게시물 후보 ✓) ─┐
second-brain/50 Drafts ────────┴─▶ 초안 에이전트 ─▶ 게시물마다 PR 1개 (_posts/ 블로그 글 + _social/ 게시물 파일 + 이미지)
                                                    │
                    ┌───────────────────────────────┴───────────────────────────────┐
              sns:auto (약 95%)                                              sns:review (약 5%)
   사전 보고 → 9시간 안에 hold 라벨·PR 닫기 없으면                          민준이 직접 머지해야 게시
   Social auto-publish 가 자동 머지                                                │
                    └───────────────────────────────┬───────────────────────────────┘
                                                    ▼
                        Deploy site (블로그 게시) ─▶ Social posts to Buffer ─▶ Buffer 대기열 ─▶ LinkedIn / X / Instagram
```

- 자동 게시를 막으려면: PR에 `hold` 라벨을 붙이거나 PR을 닫는다. Buffer 대기열에 들어간 뒤에도 Buffer 앱에서 지울 수 있다.
- 자동 머지 직전에 `bin/social_guard.py`가 한 번 더 검사한다. `_social/`·`_posts/`·`assets/img/social/` 밖의 파일, `risk: auto`가 아닌 파일, 이메일·전화번호·IP·주민번호 형식, `SNS_REVIEW_KEYWORDS`에 있는 단어가 하나라도 있으면 `sns:review`로 바꾸고 멈춘다.
- 대기 시간은 저장소 변수 `SNS_DELAY_HOURS` (기본 9). Buffer 전송 방식은 `BUFFER_MODE` (기본 `queue` = Buffer 게시 시간대에 맞춰 자동 게시, `draft` = Buffer 초안).
- 한 파일·한 채널은 한 번만 보낸다. 보낸 기록은 `_social/.sent.json`. 다시 보내려면 그 항목을 지운다. `status: hold`인 파일은 머지돼도 보내지 않는다.

## 설정 (한 번)

저장소 Settings → Secrets and variables → Actions

| 종류     | 이름                       | 값                                                     |
| -------- | -------------------------- | ------------------------------------------------------ |
| Secret   | `BUFFER_API_KEY`           | Buffer → Settings → API 에서 만든 키                   |
| Variable | `BUFFER_CHANNEL_LINKEDIN`  | Buffer 채널 id (채널 화면 주소 `/channels/<id>/` 부분) |
| Variable | `BUFFER_CHANNEL_X`         | 위와 같음                                              |
| Variable | `BUFFER_CHANNEL_INSTAGRAM` | 위와 같음                                              |
| Variable | `BUFFER_MODE`              | `queue` (기본) 또는 `draft`                            |
| Variable | `SNS_DELAY_HOURS`          | 자동 게시 전 대기 시간 (기본 9)                        |
| Secret   | `SNS_REVIEW_KEYWORDS`      | 쉼표로 구분한 승인 필요 단어 (팀원 이름, 내부 주소 등) |

Buffer 앱에서 채널별 게시 시간대(예: 평일 08:30)를 정해 둔다. 확인: Actions → Social posts to Buffer → Run workflow (dry run 체크)로 보낼 내용만 출력해 본다.

## 초안 에이전트 규칙

매일 저녁 실행하는 Claude 세션이 따른다.

1. 입력: Notion Worklog 중 `게시물 후보`가 체크된 행, second-brain `50 Drafts`의 `stage: 주장` 이상 원고. 이미 `_social/`에 같은 `source`가 있으면 건너뛴다.
2. 주장 문장: Worklog `게시 주장` 칸이나 원고의 "주장 한 문장"에 민준이 쓴 문장이 있으면 그대로 쓰고 고치지 않는다.
3. 사실만 쓴다. Worklog·원본에 없는 숫자는 넣지 않는다.
4. 위험도 분류. 아래 중 하나라도 해당하거나 애매하면 `risk: review`, 라벨 `sns:review`, `risk_reasons`에 이유를 적는다. 나머지는 `risk: auto`, 라벨 `sns:auto`.
   - 다른 사람의 실명·얼굴·연락처, 팀원 이름
   - 스누라이프·동아리·회사 내부 정보 (코드, 운영 수치, 사용자 데이터, 보안, 내부 주소·화면)
   - 확정·발표되지 않은 결과, 선발·수상 발표 전 내용
   - 지원·합격·탈락, 건강·가족·돈 같은 개인사
   - 교수님·기관·회사·다른 사람에 대한 평가나 비판, 정치·논쟁적 의견
   - 실시간 위치·일정
   - 새 채널의 첫 게시물
5. 채널별 형식
   - 블로그 (`_posts/YYYY-MM-DD-slug.md`): 원본 글. 문제 → 한 일 → 결과 → 배운 것.
   - LinkedIn: 영어, 첫 두 줄에 결과. 독자는 로보틱스 연구실 교수·대학원생. 주 1회.
   - X: 영어, 280자 이하, 주 3회까지.
   - Instagram: 이미지 필수 (`assets/img/social/`). 이미지가 없으면 Instagram 칸은 비운다.
6. 게시물마다 브랜치와 PR 하나. `status: approved`, 담당자 qwert9317. PR 본문 첫 줄에 `자동 게시 예정: <PR 생성 + 9시간, KST>` 또는 `승인 필요: <이유>`.
7. 사전 보고: 만든 PR 목록(제목, 채널, auto/review, 자동 게시 시각, 막는 방법)을 Jarvis 스레드와 다음 브리핑에 남긴다.
8. Notion Content DB에 채널별 행을 만든다: `제목`, `채널`, `단계`=최종(auto) 또는 비판(review), `한 줄 주장`, `게시 예정일`. 게시된 뒤 `게시 URL`, `단계`=게시는 다음 실행 때 채운다.
