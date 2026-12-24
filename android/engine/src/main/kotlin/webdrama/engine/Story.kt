package webdrama.engine

import kotlin.random.Random

/** 이야기 뽑기. desktop/core.py 의 draw_story, story_summary 와 같은 규칙. */
object StoryDraw {
    /**
     * manifest의 draw에 적힌 조건들을 무작위로 골라 {변수: 옵션값}으로 돌려줍니다.
     * draw가 false인 옵션은 빼고, 같은 값(복수극 + 복수)이 두 번 나오거나 current와 똑같은 조합이 나오지 않게 합니다.
     */
    fun draw(manifest: Manifest, current: Map<String, String> = emptyMap(), random: Random = Random): Map<String, String> {
        val variables = manifest.variables.associateBy { it.id }
        while (true) {
            val picked = linkedMapOf<String, String>()
            for (id in manifest.draw) {
                val pool = variables.getValue(id).options.filter { it.draw && it.value !in picked.values }
                picked[id] = pool.random(random).value
            }
            if (picked.isEmpty() || picked.any { (k, v) -> current[k] != v }) return picked
        }
    }

    /** 뽑은 조합을 "장례지도사 + 계약 관계 + 형식 실험: 페이크 다큐 + 로맨스"처럼 한 줄로. */
    fun summary(manifest: Manifest, values: Map<String, String>): String {
        val variables = manifest.variables.associateBy { it.id }
        return manifest.draw.mapNotNull { id ->
            variables.getValue(id).options.firstOrNull { it.value == values[id] }?.label
        }.joinToString(" + ")
    }
}
