package webdrama.app

import android.app.Application
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.util.AtomicFile
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import webdrama.engine.Renderer
import webdrama.engine.Session
import webdrama.engine.Shot
import webdrama.engine.ShotSplitter
import webdrama.engine.Step
import webdrama.engine.StoryDraw
import webdrama.engine.TemplateSource
import webdrama.engine.cached
import java.io.File
import java.io.FileNotFoundException
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.atomic.AtomicReference

/** 화면 상태와 자동 저장을 담당합니다. 프롬프트 조립은 engine 모듈이 합니다. */
class MainViewModel(app: Application) : AndroidViewModel(app) {
    // 템플릿은 처음 한 번만 자산에서 읽고 메모리에 둡니다 (키 입력마다 디스크를 읽지 않도록)
    val renderer = Renderer(TemplateSource { path ->
        app.assets.open(path).bufferedReader(Charsets.UTF_8).use { it.readText() }
    }.cached())
    val steps: List<Step> = renderer.manifest.allSteps
    private val autosaveFile = File(app.filesDir, "autosave.json")
    private val autosave = AtomicFile(autosaveFile)
    private val saveLock = Any()
    private val pendingSave = AtomicReference<Session?>(null)
    private var saveJob: Job? = null
    private var saveFailed = false

    /** 한 번 보여 줄 알림 (자동 저장본을 못 읽었거나 저장에 실패했을 때). */
    var notice by mutableStateOf<String?>(null)
        private set

    var session by mutableStateOf(loadAutosave())
        private set
    var stepIndex by mutableStateOf(0)
    var shots by mutableStateOf(ShotSplitter.split(session.veoOutput))
        private set
    /** 지금 컷 목록을 만든 원문. 원문이 바뀌면 컷 목록은 '오래됨'. */
    private var splitSource by mutableStateOf(session.veoOutput)
    var shotProblems by mutableStateOf(ShotSplitter.numberingProblems(shots))
        private set
    var shotIndex by mutableStateOf(0)

    val currentStep: Step get() = steps[stepIndex]

    /** 지금 단계의 완성 프롬프트, 실패하면 오류. 조건·입력·단계가 바뀔 때만 다시 만듭니다. */
    val prompt: Result<String> by derivedStateOf {
        try {
            Result.success(renderer.render(currentStep.id, session.values, session.inputs))
        } catch (e: Exception) {
            // RenderError뿐 아니라 자산 파일 읽기 오류도 화면에 문구로 보여 주고 앱은 계속 동작
            Result.failure(e)
        }
    }

    val missingInputs: List<String>
        get() = currentStep.inputs.filter { !it.optional && session.inputs[it.id].isNullOrBlank() }.map { it.label }

    /** 원문을 고친 뒤 아직 [컷 나누기]를 다시 누르지 않았으면 true. 이때는 컷 복사를 막습니다. */
    val shotsStale: Boolean get() = shots.isNotEmpty() && session.veoOutput != splitSource

    /** 완료로 표시한 컷 번호 (작업 파일에 저장되어 앱을 다시 열어도 남음). */
    val doneNumbers: Set<Int> get() = session.doneShots.toSet()
    val doneCount: Int get() = doneNumbers.let { done -> shots.count { it.number in done } }

    fun value(id: String): String = session.values[id] ?: ""

    /** 방금 뽑은 조합. 조건을 직접 고치면 지웁니다. */
    var drawn by mutableStateOf("")
        private set

    fun setValue(id: String, value: String) {
        drawn = ""
        session = session.copy(values = session.values + (id to value))
        scheduleSave()
    }

    private var drawHistory by mutableStateOf<List<Map<String, String>>>(emptyList())
    val canUndoDraw: Boolean get() = drawHistory.isNotEmpty()

    /** 이야기 뽑기: 직업·트로프·비트는 방식·장르만 무작위로 바꾸고 나머지 조건은 그대로 둡니다. */
    fun drawStory() {
        drawHistory = drawHistory + renderer.manifest.draw.associateWith { value(it) }
        setDrawn(StoryDraw.draw(renderer.manifest, session.values))
    }

    /** 뽑기 전 조합으로 되돌립니다. */
    fun undoDraw() {
        val previous = drawHistory.lastOrNull() ?: return
        drawHistory = drawHistory.dropLast(1)
        setDrawn(previous)
    }

    private fun setDrawn(picked: Map<String, String>) {
        session = session.copy(values = session.values + picked)
        drawn = StoryDraw.summary(renderer.manifest, picked)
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
        val text = session.veoOutput
        // 다른 원문으로 새로 나누면 예전 완료 표시는 지웁니다
        if (text != splitSource) session = session.copy(doneShots = emptyList())
        splitSource = text
        shots = ShotSplitter.split(text)
        shotProblems = ShotSplitter.numberingProblems(shots)
        shotIndex = 0
        scheduleSave()
        return shots.size
    }

    /** 지금 컷을 완료로 표시하고 (원하면) 다음 컷으로 이동. 복사할 본문을 돌려줍니다. 원문이 바뀌었으면 null. */
    fun takeShot(advance: Boolean): Shot? {
        if (shotsStale) return null
        val shot = shots.getOrNull(shotIndex) ?: return null
        setDone(shot.number, true)
        if (advance && shotIndex + 1 < shots.size) shotIndex += 1
        return shot
    }

    fun toggleDone(number: Int) = setDone(number, number !in doneNumbers)

    private fun setDone(number: Int, done: Boolean) {
        val now = doneNumbers
        if ((number in now) == done) return
        session = session.copy(doneShots = (if (done) now + number else now - number).sorted())
        scheduleSave()
    }

    fun newSession() {
        session = Session(values = renderer.manifest.defaultValues())
        shots = emptyList()
        splitSource = ""
        shotProblems = emptyList()
        shotIndex = 0
        stepIndex = 0
        drawn = ""
        drawHistory = emptyList()
        scheduleSave()
    }

    fun clearNotice() {
        notice = null
    }

    private fun loadAutosave(): Session {
        val defaults = renderer.manifest.defaultValues()
        val text = try {
            autosave.readFully().toString(Charsets.UTF_8)
        } catch (e: FileNotFoundException) {
            return Session(values = defaults)  // 처음 실행
        } catch (e: Exception) {
            return broken(defaults, e)
        }
        val loaded = try {
            Session.fromJson(text)
        } catch (e: Exception) {
            return broken(defaults, e)
        }
        // 템플릿에 새 변수가 생겼거나 옵션이 사라졌으면 기본값으로 채웁니다
        val values = defaults.mapValues { (id, def) ->
            val v = loaded.values[id] ?: return@mapValues def
            val variable = renderer.manifest.variables.first { it.id == id }
            if (variable.type == "select" && variable.options.none { it.value == v }) def else v
        }
        return loaded.copy(values = values)
    }

    /** 읽지 못한 자동 저장본을 덮어쓰지 않도록 이름을 바꿔 보관하고 새 작업으로 시작합니다. */
    private fun broken(defaults: Map<String, String>, error: Exception): Session {
        val stamp = SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())
        var target = File(autosaveFile.parentFile, "autosave.broken-$stamp.json")
        var n = 1
        while (target.exists()) target = File(autosaveFile.parentFile, "autosave.broken-$stamp-${n++}.json")
        notice = if (autosaveFile.renameTo(target)) {
            "자동 저장본을 읽지 못해 ${target.name}(으)로 따로 보관했습니다. 새 작업으로 시작합니다."
        } else {
            "자동 저장본을 읽지 못해 새 작업으로 시작합니다. (${error.message})"
        }
        return Session(values = defaults)
    }

    private fun scheduleSave() {
        pendingSave.set(session)
        saveJob?.cancel()
        saveJob = viewModelScope.launch(Dispatchers.IO) {
            delay(800)
            writePendingSave()
        }
    }

    /** 기다리는 자동 저장이 있으면 지금 바로 씁니다 (화면을 떠나거나 앱이 끝날 때). */
    fun flushSave() {
        saveJob?.cancel()
        writePendingSave()
    }

    private fun writePendingSave() {
        synchronized(saveLock) { writeLocked() }
    }

    private fun writeLocked() {
        val snapshot = pendingSave.getAndSet(null) ?: return
        // 임시 파일에 다 쓴 뒤 바꿔 끼워, 쓰는 도중 앱이 죽어도 이전 저장본이 남습니다
        val out = try {
            autosave.startWrite()
        } catch (e: Exception) {
            saveFailedOnce(snapshot, e)
            return
        }
        try {
            out.write(snapshot.toJson().toByteArray(Charsets.UTF_8))
            autosave.finishWrite(out)
            saveFailed = false
        } catch (e: Exception) {
            autosave.failWrite(out)
            saveFailedOnce(snapshot, e)
        }
    }

    private fun saveFailedOnce(snapshot: Session, e: Exception) {
        pendingSave.compareAndSet(null, snapshot)  // 다음 저장 때 다시 시도
        if (!saveFailed) notice = "자동 저장에 실패했습니다: ${e.message}"
        saveFailed = true
    }

    override fun onCleared() {
        flushSave()
        super.onCleared()
    }

    fun exportJson(): String = session.toJson()
}
