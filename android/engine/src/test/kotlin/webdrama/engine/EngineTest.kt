package webdrama.engine

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class EngineTest {
    private val repoRoot = File(System.getProperty("repoRoot"))
    private val renderer = Renderer { path -> File(repoRoot, "templates/$path").readText() }
    private val parityDir = File(javaClass.getResource("/parity/cases.json")!!.toURI()).parentFile

    @Test
    fun matchesPythonRendererForEveryStepAndCase() {
        val cases = Json.parseToJsonElement(File(parityDir, "cases.json").readText()) as JsonArray
        var checked = 0
        for (case in cases) {
            val obj = case.jsonObject
            val name = obj["name"]!!.jsonPrimitive.content
            fun map(key: String) = (obj[key] as JsonObject).mapValues { it.value.jsonPrimitive.content }
            for (step in renderer.manifest.allSteps) {
                val expected = File(parityDir, "${name}__${step.id}.md").readText()
                assertEquals(expected, renderer.render(step.id, map("values"), map("inputs")), "$name / ${step.id}")
                checked++
            }
        }
        assertEquals(cases.size * renderer.manifest.allSteps.size, checked)
    }

    @Test
    fun everyOptionRenders() {
        for (step in renderer.manifest.allSteps) for (v in renderer.manifest.variables) for (o in v.options) {
            val text = renderer.render(step.id, mapOf(v.id to o.value))
            assertFalse("{{" in text)
        }
    }

    @Test
    fun drawsStoryCombinations() {
        val m = renderer.manifest
        assertEquals(listOf("job", "trope", "twist", "genre"), m.draw)
        var current = m.defaultValues()
        repeat(500) {
            val picked = StoryDraw.draw(m, current, kotlin.random.Random(it))
            assertEquals(m.draw, picked.keys.toList())
            assertEquals(4, picked.values.toSet().size)
            assertFalse("auto" in picked.values || "unusual_world" in picked.values)
            assertTrue(picked.any { (k, v) -> current[k] != v })
            assertEquals(3, StoryDraw.summary(m, picked).split(" + ").size - 1)
            renderer.render("concept", picked)
            current = current + picked
        }
    }

    @Test
    fun invalidValuesThrow() {
        assertFailsWith<RenderError> { renderer.render("concept", mapOf("genre" to "nope")) }
        assertFailsWith<RenderError> { renderer.render("script", mapOf("episodes" to "3", "episode_no" to "5")) }
        assertFailsWith<RenderError> { renderer.render("nope") }
    }

    @Test
    fun splitsShotsLikeDesktop() {
        val text = """
            Intro
            ```
            ### SHOT 1 — S#1 (8s)
            Shot: close-up
            Avoid: face distortion
            ```
            **SHOT 2 — S#1 (8s)**
            Shot: wide
            Avoid: morphing
            EDIT: add caption "3일 전"

            | table |
            Total shots: 2
        """.trimIndent()
        val shots = ShotSplitter.split(text)
        assertEquals(listOf(1, 2), shots.map { it.number })
        assertEquals("SHOT 1 — S#1 (8s)", shots[0].title)
        assertEquals("Shot: close-up\nAvoid: face distortion", shots[0].body)
        assertTrue("EDIT:" in shots[1].body)
        assertFalse("Total" in shots[1].body)
        assertEquals("Shot: wide\nAvoid: morphing", shots[1].prompt)
        assertTrue(ShotSplitter.split("").isEmpty())
    }

    @Test
    fun readsDesktopSessionFiles() {
        val desktop = """{"version": 1, "values": {"genre": "thriller", "episodes": 8}, "inputs": {"series_bible": "B"}, "veo_output": "V"}"""
        val s = Session.fromJson(desktop)
        assertEquals("8", s.values["episodes"])
        assertEquals("B", s.inputs["series_bible"])
        assertEquals(s, Session.fromJson(s.toJson()))
        assertFailsWith<IllegalArgumentException> { Session.fromJson("[]") }
    }

    @Test
    fun splitsShotsLikePythonForEverySample() {
        val cases = Json.parseToJsonElement(File(parityDir, "shots.json").readText()) as JsonArray
        for (case in cases) {
            val obj = case.jsonObject
            val name = obj["name"]!!.jsonPrimitive.content
            val shots = ShotSplitter.split(obj["text"]!!.jsonPrimitive.content)
            val expected = obj["shots"] as JsonArray
            assertEquals(expected.size, shots.size, "$name: 컷 수")
            for ((i, e) in expected.withIndex()) {
                val o = e.jsonObject
                assertEquals(o["number"]!!.jsonPrimitive.content.toInt(), shots[i].number, "$name #$i number")
                assertEquals(o["title"]!!.jsonPrimitive.content, shots[i].title, "$name #$i title")
                assertEquals(o["body"]!!.jsonPrimitive.content, shots[i].body, "$name #$i body")
                assertEquals(o["prompt"]!!.jsonPrimitive.content, shots[i].prompt, "$name #$i prompt")
            }
            val problems = (obj["problems"] as JsonArray).map { it.jsonPrimitive.content }
            assertEquals(problems, ShotSplitter.numberingProblems(shots), "$name: 번호 경고")
        }
        assertTrue(cases.size >= 8)
    }

    @Test
    fun summaryLinesAfterShotListAreNotShots() {
        // 리뷰 H1 재현: 편집 노트의 'SHOT 3~5' 줄이 가짜 컷을 만들고 표 행이 2번 컷에 섞이던 문제
        val text = "### SHOT 1 — S#1 (8s)\nAction: walk\nAvoid: x\n\n### SHOT 2 — S#1 (8s)\nAction: run\nAvoid: y\n\n| 컷 | 길이 |\nSHOT 3~5 요약: 카페 장면"
        val shots = ShotSplitter.split(text)
        assertEquals(listOf(1, 2), shots.map { it.number })
        assertFalse("|" in shots[1].body)
        assertEquals("Action: run\nAvoid: y", shots[1].prompt)
    }

    @Test
    fun sessionSkipsNullsAndKeepsDoneShots() {
        val s = Session.fromJson("""{"values": {"genre": null, "episodes": 8, "flag": true, "x": [1]}, "inputs": {"trend_report": null, "a": "A"}, "veo_output": null, "done_shots": [3, 1, "2", 3]}""")
        assertEquals(mapOf("episodes" to "8"), s.values)
        assertEquals(mapOf("a" to "A"), s.inputs)
        assertEquals("", s.veoOutput)
        assertEquals(listOf(1, 3), s.doneShots)
        assertEquals(s, Session.fromJson(s.toJson()))
        assertEquals(emptyMap(), Session.fromJson("""{"values": {}}""").inputs)
        assertFailsWith<IllegalArgumentException> { Session.fromJson("""{"values": 5}""") }
        assertFailsWith<IllegalArgumentException> { Session.fromJson("""{"values": {}, "inputs": "x"}""") }
        // 값이 비어 있어도 'values' 키가 남아야 데스크톱 앱이 읽을 수 있음
        assertTrue("\"values\"" in Session().toJson())
    }

    @Test
    fun cachedSourceReadsEachFileOnce() {
        val reads = mutableMapOf<String, Int>()
        val source = TemplateSource { path ->
            reads[path] = (reads[path] ?: 0) + 1
            File(repoRoot, "templates/$path").readText()
        }.cached()
        val r = Renderer(source)
        repeat(3) { r.render("veo") }
        assertTrue(reads.values.all { it == 1 }, reads.toString())
    }
}
