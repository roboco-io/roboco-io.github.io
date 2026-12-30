# RealWorld 좋아요 응답 실험
Go 1.27.2, CGO, SQLite 드라이버(go.mod), Python 3, tar, Git으로 실행했다. 다음 명령은 지정 커밋의 backend를 임시 디렉터리에 풀고 테스트한다. Go 모듈 다운로드가 필요할 수 있다.

    git clone https://github.com/Hands-On-Vibe-Coding/realworld-vibe-coding.git
    python3 check.py realworld-vibe-coding

baseline은 원본, split은 취소 응답 작성 직전 같은 사용자가 다시 등록하는 순서를 강제한 실험이다. atomic은 한 SQL로 읽는 실험안이다. mutant는 같은 훅을 두고 기존 조회 코드로 되돌린 대조군이다. FAIL, FAIL, PASS, FAIL이 기대 결과다. 스크립트 종료 코드 0은 실험 재현 성공을 뜻한다. 제품 통과 판정에 쓰지 않는다.

pstack 0.15.51 statechart 실행 파일을 PATH에 두고 빈 출력 경로를 사용한다. 실험 환경은 Java 21.0.4, TLA2TOOLS 환경 변수로 지정한 tla2tools.jar 1.7.4다.

    statechart Favorite.tla --config Favorite.cfg --out split-new
    statechart Atomic.tla --config Favorite.cfg --out atomic-new

첫 모델은 위반이 예상된다. 기존 split/atomic 폴더의 report.md와 chart.mmd에 결과와 Mermaid 원문을 담았다. Done은 종료 후 자기 전이이며 그림에서 생략된다. db는 한 사람의 좋아요 행 수, count와 mine은 응답에 넣을 값이다. sent에서만 불변식을 검사한다. 재등록은 삭제 후 최대 한 번이다. 일반 GET 경로는 Go 테스트에만 포함했다.

## pstack 없이 TLC로 직접 검사하기

이 디렉터리에서 Java와 tla2tools.jar를 사용한다. TLA2TOOLS는 JAR 파일의 절대 경로로 설정한다.

    java -cp "$TLA2TOOLS" tlc2.TLC -config Favorite.cfg Favorite.tla
    java -cp "$TLA2TOOLS" tlc2.TLC -config Favorite.cfg Atomic.tla

첫 명령은 Consistent 위반과 Remove → ReadCount → AddAgain → ReadMine 순서를 출력하며 오류 코드로 종료한다. 두 번째 명령은 별도로 실행한다. 6개 상태에서 위반 없이 끝나야 한다. 이 방식은 Mermaid 그림을 생성하지 않는다.
