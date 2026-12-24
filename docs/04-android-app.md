# 4단계: Android 앱 (Kotlin + Jetpack Compose)

PC 앱과 같은 일을 휴대폰에서 합니다. API 키 없이 프롬프트만 만들고, 복사하거나 [공유] 버튼으로 Claude 앱에 바로 보냅니다.

![Android 화면](images/android-screens.png)

## 설치
1. 프로젝트 파일의 `webdrama-meta-prompt-1.1.apk`를 휴대폰으로 옮깁니다.
2. 파일을 열고, "출처를 알 수 없는 앱 설치"를 허용한 뒤 설치합니다.
   (개인 설치용으로 디버그 키로 서명되어 있어서 Play 프로텍트 경고가 뜰 수 있습니다)
3. 서명 키가 다른 이전 버전이 있으면 "앱이 설치되지 않음"이 나옵니다. 이전 앱을 지우고 설치하세요. 지우면 저장된 작업도 사라지니 먼저 메뉴(⋮) → 작업 내보내기로 옮겨 두세요.

## 화면
- **작품 조건**: 장르·타깃·톤·화면비·회차·트로프·비트는 방식·낯선 직업·아이디어·Veo 대사 언어. [이야기 뽑기]로 직업·트로프·비트는 방식·장르를 무작위로 섞고, [이전으로]로 되돌립니다
- **프롬프트**: 위쪽 탭에서 단계를 고르고, 이전 단계에서 Claude가 준 답을 붙여넣으면(📋 버튼으로 클립보드에서 바로 붙여넣기) 프롬프트가 완성됩니다. [복사] 또는 [공유] 후 [다음 →]
- **Veo 컷**: Claude가 준 컷 목록 전체를 붙여넣고 [컷 나누기] → [복사하고 다음 컷]으로 Veo에 하나씩. 완료 표시는 자동 저장되고, 원문을 고치면 [컷 나누기]를 다시 눌러야 복사할 수 있습니다
- 메뉴(⋮): 새 작업, 작업 내보내기(PC 앱과 같은 `.json` 형식)
- 작업 내용은 자동 저장됩니다.

## 구조
```
android/
  engine/   순수 Kotlin 프롬프트 엔진 (Python tools/render.py 이식)
            테스트: Python이 만든 기준 결과와 20건 모두 글자 단위로 일치
  app/      Compose 화면. 저장소 루트의 templates/ 폴더를 그대로 앱 자산으로 씀
```
템플릿을 고치면 PC 앱과 Android 앱에 동시에 반영됩니다. 고친 뒤에는 `python tools/make_parity.py`로 기준 결과를 다시 만들어 주세요.

## 빌드
Android Studio에서 `android/` 폴더를 열거나:
```
cd android
./gradlew assembleRelease          # app/build/outputs/apk/release/app-release.apk
./gradlew testDebugUnitTest        # 화면 테스트 (Robolectric, 스크린샷은 app/build/screenshots)
cd engine && ../gradlew test       # 엔진 테스트 (Python과 결과 일치)
```
