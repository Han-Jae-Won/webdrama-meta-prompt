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
        assertEquals(14, checked)
    }

    @Test
    fun everyOptionRenders() {
        for (step in renderer.manifest.allSteps) for (v in renderer.manifest.variables) for (o in v.options) {
            val text = renderer.render(step.id, mapOf(v.id to o.value))
            assertFalse("{{" in text)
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
}
