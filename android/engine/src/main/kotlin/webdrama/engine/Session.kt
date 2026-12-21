package webdrama.engine

import kotlinx.serialization.Serializable
import kotlinx.serialization.SerialName
import kotlinx.serialization.json.Json

/** 데스크톱 앱의 작업 파일(.json)과 같은 형식. */
@Serializable
data class Session(
    val version: Int = 1,
    val values: Map<String, String> = emptyMap(),
    val inputs: Map<String, String> = emptyMap(),
    @SerialName("veo_output") val veoOutput: String = "",
) {
    fun toJson(): String = json.encodeToString(serializer(), this)

    companion object {
        private val json = Json { ignoreUnknownKeys = true; prettyPrint = true; isLenient = true }

        /** 데스크톱 파일은 숫자 값을 숫자로 저장하므로 문자열로 바꿔 읽습니다. */
        fun fromJson(text: String): Session {
            val root = json.parseToJsonElement(text)
            val obj = root as? kotlinx.serialization.json.JsonObject
                ?: throw IllegalArgumentException("작업 파일 형식이 올바르지 않습니다.")
            if ("values" !in obj) throw IllegalArgumentException("작업 파일 형식이 올바르지 않습니다.")
            fun strMap(key: String) = (obj[key] as? kotlinx.serialization.json.JsonObject)
                ?.mapValues { (it.value as? kotlinx.serialization.json.JsonPrimitive)?.content ?: "" } ?: emptyMap()
            return Session(
                values = strMap("values"),
                inputs = strMap("inputs"),
                veoOutput = (obj["veo_output"] as? kotlinx.serialization.json.JsonPrimitive)?.content ?: "",
            )
        }
    }
}
