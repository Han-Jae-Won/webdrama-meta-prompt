package webdrama.engine

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.contentOrNull

@Serializable
data class Option(
    val value: String,
    val label: String,
    val prompt: String,
    /** false면 이야기 뽑기에 나오지 않음 (자동 추천 등). */
    val draw: Boolean = true,
)

@Serializable
data class Variable(
    val id: String,
    val label: String,
    val type: String,
    val default: JsonPrimitive = JsonPrimitive(""),
    val options: List<Option> = emptyList(),
    val min: Int? = null,
    val max: Int? = null,
    val multiline: Boolean = false,
    @kotlinx.serialization.SerialName("empty_prompt") val emptyPrompt: String = "",
) {
    val defaultText: String get() = default.contentOrNull ?: ""
}

@Serializable
data class StepInput(
    val id: String,
    val label: String,
    val optional: Boolean = false,
    @kotlinx.serialization.SerialName("empty_prompt") val emptyPrompt: String? = null,
    /** 입력칸에 보여 줄 안내 문구. */
    val hint: String? = null,
)

@Serializable
data class Step(
    val id: String,
    val title: String,
    val target: String = "claude",
    val file: String,
    val description: String,
    val order: Int = -1,
    val inputs: List<StepInput> = emptyList(),
)

@Serializable
data class Manifest(
    val version: Int,
    val name: String,
    val variables: List<Variable>,
    val steps: List<Step>,
    val master: Step,
    /** 이야기 뽑기가 무작위로 고르는 변수 아이디. */
    val draw: List<String> = emptyList(),
) {
    /** 마스터 프롬프트를 맨 앞에 둔 전체 단계 목록. */
    val allSteps: List<Step> get() = listOf(master) + steps.sortedBy { it.order }

    fun defaultValues(): Map<String, String> = variables.associate { it.id to it.defaultText }

    companion object {
        private val json = Json { ignoreUnknownKeys = true }
        fun parse(text: String): Manifest = json.decodeFromString(serializer(), text)
    }
}
