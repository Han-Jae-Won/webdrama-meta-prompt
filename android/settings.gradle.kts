pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "WebdramaMetaPrompt"
include(":app")
// 프롬프트 조립 엔진 (순수 Kotlin, Python 렌더러와 결과 일치 테스트 포함)
includeBuild("engine")
