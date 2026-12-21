package webdrama.engine

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.intOrNull

/** 데스크톱 앱의 작업 파일(.json)과 같은 형식. */
@Serializable
data class Session(
    val version: Int = 1,
    val values: Map<String, String> = emptyMap(),
    val inputs: Map<String, String> = emptyMap(),
    @SerialName("veo_output") val veoOutput: String = "",
    /** Veo 컷 도우미에서 완료로 표시한 컷 번호. */
    @SerialName("done_shots") val doneShots: List<Int> = emptyList(),
) {
    fun toJson(): String = json.encodeToString(serializer(), copy(doneShots = doneShots.toSortedSet().toList()))

    companion object {
        private val json = Json { ignoreUnknownKeys = true; prettyPrint = true; isLenient = true; encodeDefaults = true }

        private fun bad(key: String? = null): Nothing =
            throw IllegalArgumentException(if (key == null) "작업 파일 형식이 올바르지 않습니다." else "작업 파일의 '$key' 형식이 올바르지 않습니다.")

        /** 문자열·숫자만 받고, null이나 목록·객체 값은 뺍니다. (desktop/core.py 와 같은 규칙) */
        private fun strMap(element: JsonElement?, key: String): Map<String, String> = when (element) {
            null, JsonNull -> emptyMap()
            is JsonObject -> element.entries.mapNotNull { (k, v) ->
                val p = v as? JsonPrimitive
                if (p == null || p is JsonNull || (!p.isString && p.content in setOf("true", "false"))) null else k to p.content
            }.toMap()
            else -> bad(key)
        }

        /** 데스크톱 파일은 숫자 값을 숫자로 저장하므로 문자열로 바꿔 읽습니다. */
        fun fromJson(text: String): Session {
            val obj = json.parseToJsonElement(text) as? JsonObject ?: bad()
            if ("values" !in obj) bad()
            val veo = obj["veo_output"] as? JsonPrimitive
            val done = (obj["done_shots"] as? JsonArray)
                ?.mapNotNull { (it as? JsonPrimitive)?.takeIf { p -> !p.isString }?.intOrNull }
                ?.toSortedSet()?.toList() ?: emptyList()
            return Session(
                values = strMap(obj["values"], "values"),
                inputs = strMap(obj["inputs"], "inputs"),
                veoOutput = if (veo != null && veo.isString) veo.content else "",
                doneShots = done,
            )
        }
    }
}
