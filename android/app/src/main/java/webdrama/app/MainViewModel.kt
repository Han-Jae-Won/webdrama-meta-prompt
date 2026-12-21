package webdrama.app

import android.app.Application
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import webdrama.engine.RenderError
import webdrama.engine.Renderer
import webdrama.engine.Session
import webdrama.engine.Shot
import webdrama.engine.ShotSplitter
import webdrama.engine.Step
import java.io.File

/** 화면 상태와 자동 저장을 담당합니다. 프롬프트 조립은 engine 모듈이 합니다. */
class MainViewModel(app: Application) : AndroidViewModel(app) {
    val renderer = Renderer { path -> app.assets.open(path).bufferedReader(Charsets.UTF_8).use { it.readText() } }
    val steps: List<Step> = renderer.manifest.allSteps
    private val autosaveFile = File(app.filesDir, "autosave.json")
    private var saveJob: Job? = null

    var session by mutableStateOf(loadAutosave())
        private set
    var stepIndex by mutableStateOf(0)
    var shots by mutableStateOf(ShotSplitter.split(session.veoOutput))
        private set
    var shotIndex by mutableStateOf(0)
    var doneShots by mutableStateOf(setOf<Int>())
        private set

    val currentStep: Step get() = steps[stepIndex]

    /** 지금 단계의 완성 프롬프트, 실패하면 오류 문구. */
    val prompt: Result<String>
        get() = try {
            Result.success(renderer.render(currentStep.id, session.values, session.inputs))
        } catch (e: RenderError) {
            Result.failure(e)
        }

    val missingInputs: List<String>
        get() = currentStep.inputs.filter { !it.optional && session.inputs[it.id].isNullOrBlank() }.map { it.label }

    fun value(id: String): String = session.values[id] ?: ""

    fun setValue(id: String, value: String) {
        session = session.copy(values = session.values + (id to value))
        scheduleSave()
    }

    fun input(id: String): String = session.inputs[id] ?: ""

    fun setInput(id: String, text: String) {
        session = session.copy(inputs = session.inputs + (id to text))
        scheduleSave()
    }

    fun setVeoOutput(text: String) {
        session = session.copy(veoOutput = text)
        scheduleSave()
    }

    fun splitShots(): Int {
        shots = ShotSplitter.split(session.veoOutput)
        shotIndex = 0
        doneShots = emptySet()
        return shots.size
    }

    /** 지금 컷을 완료로 표시하고 (원하면) 다음 컷으로 이동. 복사할 본문을 돌려줍니다. */
    fun takeShot(advance: Boolean): Shot? {
        val shot = shots.getOrNull(shotIndex) ?: return null
        doneShots = doneShots + shotIndex
        if (advance && shotIndex + 1 < shots.size) shotIndex += 1
        return shot
    }

    fun toggleDone(index: Int) {
        doneShots = if (index in doneShots) doneShots - index else doneShots + index
    }

    fun newSession() {
        session = Session(values = renderer.manifest.defaultValues())
        shots = emptyList()
        doneShots = emptySet()
        stepIndex = 0
        scheduleSave()
    }

    private fun loadAutosave(): Session {
        val defaults = renderer.manifest.defaultValues()
        val loaded = runCatching { Session.fromJson(autosaveFile.readText()) }.getOrNull()
            ?: return Session(values = defaults)
        // 템플릿에 새 변수가 생겼거나 옵션이 사라졌으면 기본값으로 채웁니다
        val values = defaults.mapValues { (id, def) ->
            val v = loaded.values[id] ?: return@mapValues def
            val variable = renderer.manifest.variables.first { it.id == id }
            if (variable.type == "select" && variable.options.none { it.value == v }) def else v
        }
        return loaded.copy(values = values)
    }

    private fun scheduleSave() {
        saveJob?.cancel()
        val snapshot = session
        saveJob = viewModelScope.launch(Dispatchers.IO) {
            delay(800)
            runCatching { autosaveFile.writeText(snapshot.toJson()) }
        }
    }

    fun exportJson(): String = session.toJson()
}
