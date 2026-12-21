package webdrama.engine

/** 템플릿 파일을 읽는 방법 (Android는 assets, JVM 테스트는 파일). */
fun interface TemplateSource {
    fun read(path: String): String
}

/** 한 번 읽은 템플릿은 메모리에 두고 다시 읽지 않습니다 (Android에서 키 입력마다 자산 파일을 읽지 않도록). */
fun TemplateSource.cached(): TemplateSource {
    val cache = java.util.concurrent.ConcurrentHashMap<String, String>()
    return TemplateSource { path -> cache.getOrPut(path) { this@cached.read(path) } }
}

class RenderError(message: String) : IllegalArgumentException(message)

/**
 * tools/render.py 와 같은 규칙으로 프롬프트를 조립합니다.
 * - {{include:경로}}, {{input:아이디}}, {{변수아이디}}
 */
class Renderer(private val source: TemplateSource) {
    val manifest: Manifest = Manifest.parse(source.read("manifest.json"))
    private val variables = manifest.variables.associateBy { it.id }

    fun findStep(stepId: String): Step =
        manifest.allSteps.firstOrNull { it.id == stepId } ?: throw RenderError("없는 단계입니다: $stepId")

    fun render(stepId: String, values: Map<String, String> = emptyMap(), inputs: Map<String, String> = emptyMap()): String {
        val step = findStep(stepId)
        val merged = manifest.defaultValues() + values
        val stepInputs = step.inputs.associateBy { it.id }

        val episodeNo = merged["episode_no"]?.toIntOrNull()
        val episodes = merged["episodes"]?.toIntOrNull()
        if (episodeNo != null && episodes != null && episodeNo > episodes) {
            throw RenderError("이번 회차가 총 회차 수보다 큽니다.")
        }

        fun replace(match: MatchResult, depth: Int): String {
            val kind = match.groupValues[1].removeSuffix(":")
            val key = match.groupValues[2]
            return when (kind) {
                "include" -> {
                    if (depth > 5) throw RenderError("include가 너무 깊게 중첩되었습니다.")
                    PLACEHOLDER.replace(source.read(key).pyStrip()) { replace(it, depth + 1) }
                }
                "input" -> {
                    val spec = stepInputs[key] ?: throw RenderError("manifest에 정의되지 않은 입력입니다: $key")
                    val text = inputs[key].orEmpty().pyStrip()
                    when {
                        text.isNotEmpty() -> text
                        spec.optional -> spec.emptyPrompt ?: "(없음)"
                        else -> "[여기에 '${spec.label}' 내용을 붙여넣으세요]"
                    }
                }
                "" -> {
                    val variable = variables[key] ?: throw RenderError("manifest에 정의되지 않은 변수입니다: $key")
                    variableText(variable, merged[key])
                }
                else -> throw RenderError("알 수 없는 자리표시자 종류입니다: $kind")
            }
        }

        val template = source.read(step.file)
        return PLACEHOLDER.replace(template) { replace(it, 0) }.pyStrip() + "\n"
    }

    private fun variableText(variable: Variable, value: String?): String = when (variable.type) {
        "select" -> variable.options.firstOrNull { it.value == value }?.prompt
            ?: throw RenderError("'${variable.id}'에 없는 옵션입니다: $value")
        "number" -> {
            val num = value?.trim()?.toIntOrNull() ?: throw RenderError("'${variable.id}' 값이 숫자가 아닙니다: $value")
            val lo = variable.min
            val hi = variable.max
            if ((lo != null && num < lo) || (hi != null && num > hi)) {
                throw RenderError("'${variable.id}' 값은 $lo~$hi 사이여야 합니다: $num")
            }
            num.toString()
        }
        else -> value.orEmpty().pyStrip().ifEmpty { variable.emptyPrompt }
    }

    companion object {
        val PLACEHOLDER = Regex("""\{\{\s*([a-zA-Z_]+:)?([^{}\s]+)\s*\}\}""")
    }
}

/** 파이썬 str.strip()과 같게 공백 문자만 앞뒤에서 제거. */
internal fun String.pyStrip(): String = trim { it.isWhitespace() }
