package webdrama.engine

data class Shot(val number: Int, val title: String, val body: String) {
    /** Veo에 붙여넣을 본문 (EDIT 편집 메모 제외). */
    val prompt: String
        get() = body.split("\n").filterNot { it.trim().uppercase().startsWith("EDIT:") }.joinToString("\n").trim()
}

/**
 * desktop/core.py 의 split_shots 와 같은 규칙. 양쪽 결과는 parity/shots.json 으로 비교합니다.
 *
 * - 머리줄: 줄 맨 앞에 # 또는 ** 가 있고, 숫자 뒤에는 줄 끝·대시·괄호만 (제목(#)이면 콜론도).
 *   그래서 편집 노트의 'SHOT 3~5 요약', '- SHOT 3: 음악' 같은 줄은 컷이 아닙니다.
 * - '=== END OF SHOTS ===' 뒤는 보지 않습니다.
 * - 모든 컷에서 Avoid 줄과 이어지는 EDIT 메모 뒤의 내용(표·요약)을 잘라냅니다.
 */
object ShotSplitter {
    private val HEADER = Regex("""[ \t]*(#{1,4}[ \t]*\**|\*\*)[ \t]*SHOT[ \t]*([0-9]{1,6})[ \t]*\**[ \t]*(.*)""", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
    private const val DASHES = "—–-"
    private const val END_MARKER = "END OF SHOTS"

    private fun lines(text: String) = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    private fun startsWithDigit(s: String): Boolean {
        val t = s.trimStart(' ', '\t')
        return t.isNotEmpty() && t[0] in '0'..'9'
    }

    private fun header(line: String): MatchResult? {
        val m = HEADER.matchEntire(line) ?: return null
        val rest = m.groupValues[3]
        return when {
            rest.isEmpty() || rest.startsWith("(") -> m
            rest[0] in DASHES -> if (startsWithDigit(rest.substring(1))) null else m
            rest[0] == ':' && m.groupValues[1].startsWith("#") -> if (startsWithDigit(rest.substring(1))) null else m
            else -> null
        }
    }

    private fun isEndMarker(line: String) = line.trim().trim('=').trim().uppercase() == END_MARKER

    fun split(text: String): List<Shot> {
        var all = lines(text)
        val end = all.indexOfFirst(::isEndMarker)
        if (end >= 0) all = all.subList(0, end)

        val shots = mutableListOf<Shot>()
        var number = -1
        var title = ""
        val body = mutableListOf<String>()
        fun finish() {
            if (number < 0) return
            val kept = body.filterNot { it.trim().startsWith("```") }.joinToString("\n").trim()
            shots += Shot(number, title, cutTrailer(kept))
        }
        for (line in all) {
            val m = header(line)
            if (m != null) {
                finish()
                number = m.groupValues[2].toInt()
                title = line.trim().trimStart('#', '*', ' ').trimEnd('*', ' ')
                body.clear()
            } else if (number >= 0) {
                body += line
            }
        }
        finish()
        return shots
    }

    private fun cutTrailer(body: String): String {
        val lines = body.split("\n")
        val idx = lines.indexOfFirst { it.trim().lowercase().startsWith("avoid:") }
        if (idx < 0) return body
        val keep = lines.subList(0, idx + 1).toMutableList()
        for (extra in lines.drop(idx + 1)) {
            when {
                extra.trim().uppercase().startsWith("EDIT:") -> keep += extra
                extra.isNotBlank() -> break
            }
        }
        return keep.joinToString("\n").trim()
    }

    /** 컷 번호가 중복되거나 건너뛰거나 거꾸로 가면 알려 줄 문장. */
    fun numberingProblems(shots: List<Shot>): List<String> {
        val problems = mutableListOf<String>()
        val seen = mutableSetOf<Int>()
        val dup = mutableListOf<Int>()
        for (s in shots) {
            if (s.number in seen && s.number !in dup) dup += s.number
            seen += s.number
        }
        if (dup.isNotEmpty()) problems += "컷 번호가 중복됩니다: " + dup.joinToString(", ")
        for ((a, b) in shots.zipWithNext()) {
            when {
                b.number < a.number -> problems += "컷 번호가 거꾸로 갑니다: ${a.number} 다음 ${b.number}"
                b.number > a.number + 1 -> problems += "컷 번호가 건너뜁니다: ${a.number} 다음 ${b.number}"
            }
        }
        return problems
    }
}
