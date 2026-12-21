package webdrama.engine

data class Shot(val number: Int, val title: String, val body: String) {
    /** Veo에 붙여넣을 본문 (EDIT 편집 메모 제외). */
    val prompt: String
        get() = body.lines().filterNot { it.trim().uppercase().startsWith("EDIT:") }.joinToString("\n").trim()
}

/** desktop/core.py 의 split_shots 와 같은 규칙. */
object ShotSplitter {
    private val HEADER = Regex("""^\s*#{0,4}\s*\**\s*SHOT\s*(\d+)\b.*$""", setOf(RegexOption.IGNORE_CASE, RegexOption.MULTILINE))

    fun split(text: String): List<Shot> {
        val matches = HEADER.findAll(text).toList()
        return matches.mapIndexed { i, m ->
            val end = if (i + 1 < matches.size) matches[i + 1].range.first else text.length
            val chunk = text.substring(m.range.last + 1, end)
            var body = chunk.lines().filterNot { it.trim().startsWith("```") }.joinToString("\n").trim()
            if (i == matches.lastIndex) body = cutTrailer(body)
            val title = m.value.trim().trimStart('#', '*', ' ').trimEnd('*', ' ')
            Shot(m.groupValues[1].toInt(), title, body)
        }
    }

    private fun cutTrailer(body: String): String {
        val lines = body.lines()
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
}
