package webdrama.app.ui

import android.content.Context
import android.content.Intent
import android.widget.Toast
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.filled.Casino
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.ContentPaste
import androidx.compose.material.icons.filled.Movie
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Terminal
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MenuAnchorType
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.compose.foundation.isSystemInDarkTheme
import webdrama.app.MainViewModel
import webdrama.engine.Variable

private val Purple = Color(0xFF3D2C8D)

@Composable
fun AppRoot(vm: MainViewModel = viewModel()) {
    val colors = if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme(primary = Purple)
    MaterialTheme(colorScheme = colors) { MainScaffold(vm) }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MainScaffold(vm: MainViewModel) {
    var tab by rememberSaveable { mutableIntStateOf(1) }
    var menuOpen by remember { mutableStateOf(false) }
    var confirmNew by remember { mutableStateOf(false) }
    val context = LocalContext.current

    // 자동 저장본을 못 읽었거나 저장에 실패했을 때 한 번 알림
    val notice = vm.notice
    LaunchedEffect(notice) {
        if (notice != null) {
            Toast.makeText(context, notice, Toast.LENGTH_LONG).show()
            vm.clearNotice()
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("웹드라마 프롬프트") },
                actions = {
                    IconButton(onClick = { menuOpen = true }) { Icon(Icons.Default.MoreVert, "메뉴") }
                    DropdownMenu(expanded = menuOpen, onDismissRequest = { menuOpen = false }) {
                        DropdownMenuItem(text = { Text("새 작업") }, onClick = { menuOpen = false; confirmNew = true })
                        DropdownMenuItem(text = { Text("작업 내보내기 (PC 앱 호환 .json)") }, onClick = {
                            menuOpen = false
                            share(context, vm.exportJson(), "웹드라마 작업 파일")
                        })
                    }
                },
            )
        },
        bottomBar = {
            NavigationBar {
                NavigationBarItem(tab == 0, { tab = 0 }, { Icon(Icons.Default.Tune, null) }, label = { Text("작품 조건") })
                NavigationBarItem(tab == 1, { tab = 1 }, { Icon(Icons.Default.Terminal, null) }, label = { Text("프롬프트") })
                NavigationBarItem(tab == 2, { tab = 2 }, { Icon(Icons.Default.Movie, null) }, label = { Text("Veo 컷") })
            }
        },
    ) { padding ->
        val mod = Modifier.padding(padding).fillMaxSize().imePadding()
        when (tab) {
            0 -> ConditionsScreen(vm, mod)
            1 -> PromptScreen(vm, mod)
            else -> VeoScreen(vm, mod)
        }
    }

    if (confirmNew) {
        AlertDialog(
            onDismissRequest = { confirmNew = false },
            title = { Text("새 작업") },
            text = { Text("지금 내용을 지우고 새로 시작할까요?") },
            confirmButton = { TextButton(onClick = { vm.newSession(); confirmNew = false }) { Text("지우고 시작") } },
            dismissButton = { TextButton(onClick = { confirmNew = false }) { Text("취소") } },
        )
    }
}

// ---------------- 작품 조건 ----------------

@Composable
private fun ConditionsScreen(vm: MainViewModel, modifier: Modifier) {
    Column(modifier.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("고른 조건은 모든 단계의 프롬프트에 들어갑니다.", style = MaterialTheme.typography.bodyMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = vm::drawStory, modifier = Modifier.weight(1f)) {
                Icon(Icons.Default.Casino, null); Spacer(Modifier.padding(4.dp)); Text("이야기 뽑기")
            }
            OutlinedButton(onClick = vm::undoDraw, enabled = vm.canUndoDraw) { Text("이전으로") }
        }
        Text(
            vm.drawn.ifEmpty { "낯선 직업, 트로프, 비트는 방식, 장르를 무작위로 섞습니다." },
            style = if (vm.drawn.isEmpty()) MaterialTheme.typography.bodySmall else MaterialTheme.typography.titleSmall,
        )
        for (variable in vm.renderer.manifest.variables) {
            when (variable.type) {
                "select" -> SelectField(variable, vm.value(variable.id)) { vm.setValue(variable.id, it) }
                "number" -> NumberField(variable, vm.value(variable.id)) { vm.setValue(variable.id, it) }
                else -> OutlinedTextField(
                    value = vm.value(variable.id),
                    onValueChange = { vm.setValue(variable.id, it) },
                    label = { Text(variable.label) },
                    placeholder = { Text("비워 두면 Claude가 알아서 정합니다.") },
                    minLines = 3,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SelectField(variable: Variable, value: String, onChange: (String) -> Unit) {
    var expanded by remember { mutableStateOf(false) }
    val selected = variable.options.firstOrNull { it.value == value } ?: variable.options.first()
    ExposedDropdownMenuBox(expanded = expanded, onExpandedChange = { expanded = it }) {
        OutlinedTextField(
            value = selected.label,
            onValueChange = {},
            readOnly = true,
            label = { Text(variable.label) },
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded) },
            modifier = Modifier.fillMaxWidth().menuAnchor(MenuAnchorType.PrimaryNotEditable),
        )
        ExposedDropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
            for (opt in variable.options) {
                DropdownMenuItem(text = { Text(opt.label) }, onClick = { onChange(opt.value); expanded = false })
            }
        }
    }
}

@Composable
private fun NumberField(variable: Variable, value: String, onChange: (String) -> Unit) {
    val num = value.toIntOrNull()
    val lo = variable.min ?: 0
    val hi = variable.max ?: 999
    Row(verticalAlignment = Alignment.CenterVertically) {
        OutlinedTextField(
            value = value,
            onValueChange = { text -> onChange(text.filter(Char::isDigit).take(3)) },
            label = { Text(variable.label) },
            isError = num == null || num !in lo..hi,
            supportingText = { Text("$lo~$hi") },
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
            singleLine = true,
            modifier = Modifier.weight(1f),
        )
        OutlinedButton(onClick = { onChange(((num ?: lo) - 1).coerceIn(lo, hi).toString()) }, Modifier.padding(start = 8.dp)) { Text("−") }
        OutlinedButton(onClick = { onChange(((num ?: lo) + 1).coerceIn(lo, hi).toString()) }, Modifier.padding(start = 4.dp)) { Text("+") }
    }
}

// ---------------- 단계별 프롬프트 ----------------

@Composable
private fun PromptScreen(vm: MainViewModel, modifier: Modifier) {
    val clipboard = LocalClipboardManager.current
    val context = LocalContext.current
    val step = vm.currentStep
    val prompt = vm.prompt

    Column(modifier) {
        ScrollableTabRow(selectedTabIndex = vm.stepIndex, edgePadding = 8.dp) {
            vm.steps.forEachIndexed { i, s ->
                Tab(selected = i == vm.stepIndex, onClick = { vm.stepIndex = i },
                    text = { Text(if (i == 0) "올인원" else s.title) })
            }
        }
        Column(Modifier.padding(start = 16.dp, end = 16.dp, top = 12.dp)) {
            Text(step.title, style = MaterialTheme.typography.titleMedium)
            Text(step.description, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {

            for (input in step.inputs) {
                OutlinedTextField(
                    value = vm.input(input.id),
                    onValueChange = { vm.setInput(input.id, it) },
                    label = { Text(input.label + if (input.optional) " (선택)" else "") },
                    placeholder = { Text(input.hint ?: "Claude가 준 답을 붙여넣으세요.") },
                    minLines = 3,
                    maxLines = 8,
                    trailingIcon = {
                        IconButton(onClick = { clipboard.getText()?.let { vm.setInput(input.id, it.text) } }) {
                            Icon(Icons.Default.ContentPaste, "클립보드에서 붙여넣기")
                        }
                    },
                    modifier = Modifier.fillMaxWidth(),
                )
            }

            Text("완성된 프롬프트", style = MaterialTheme.typography.labelLarge)
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
                SelectionContainer {
                    Text(
                        prompt.getOrElse { "프롬프트를 만들 수 없습니다.\n\n${it.message}" },
                        fontSize = 13.sp,
                        lineHeight = 19.sp,
                        modifier = Modifier.padding(12.dp).heightIn(min = 120.dp),
                    )
                }
            }
            val missing = vm.missingInputs
            val count = prompt.getOrNull()?.length ?: 0
            Text(
                "%,d자".format(count) + if (missing.isNotEmpty()) " · 아직 비어 있음: ${missing.joinToString()}" else "",
                style = MaterialTheme.typography.bodySmall,
            )
        }
        Row(Modifier.fillMaxWidth().padding(12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = {
                prompt.getOrNull()?.let {
                    clipboard.setText(AnnotatedString(it))
                    toast(context, "복사했습니다. Claude에 붙여넣으세요.")
                }
            }, enabled = prompt.isSuccess, modifier = Modifier.weight(1f)) {
                Icon(Icons.Default.ContentCopy, null); Spacer(Modifier.padding(4.dp)); Text("복사")
            }
            OutlinedButton(onClick = { prompt.getOrNull()?.let { share(context, it, step.title) } }, enabled = prompt.isSuccess) {
                Icon(Icons.Default.Share, "Claude 앱으로 공유")
            }
            OutlinedButton(onClick = { vm.stepIndex += 1 }, enabled = vm.stepIndex < vm.steps.lastIndex) {
                Text("다음"); Icon(Icons.AutoMirrored.Filled.ArrowForward, null)
            }
        }
    }
}

// ---------------- Veo 컷 도우미 ----------------

@Composable
private fun VeoScreen(vm: MainViewModel, modifier: Modifier) {
    val clipboard = LocalClipboardManager.current
    val context = LocalContext.current
    val shots = vm.shots

    Column(modifier.padding(horizontal = 16.dp)) {
        OutlinedTextField(
            value = vm.session.veoOutput,
            onValueChange = vm::setVeoOutput,
            label = { Text("Claude가 준 컷 목록 (2·6·7단계 답 전체)") },
            minLines = 3,
            maxLines = 5,
            trailingIcon = {
                IconButton(onClick = { clipboard.getText()?.let { vm.setVeoOutput(it.text) } }) {
                    Icon(Icons.Default.ContentPaste, "클립보드에서 붙여넣기")
                }
            },
            modifier = Modifier.fillMaxWidth().padding(top = 12.dp),
        )
        Row(Modifier.fillMaxWidth().padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(if (shots.isEmpty()) "" else "완료 ${vm.doneCount} / ${shots.size}컷", Modifier.weight(1f))
            Button(onClick = {
                if (vm.splitShots() == 0) toast(context, "'### SHOT 1' 같은 컷 머리줄을 찾지 못했습니다.")
            }) { Text("컷 나누기") }
        }
        if (vm.shotsStale) {
            Text("원문이 바뀌었습니다. [컷 나누기]를 다시 눌러야 새 컷을 복사할 수 있습니다.",
                color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }
        if (vm.shotProblems.isNotEmpty()) {
            Text("확인해 주세요: " + vm.shotProblems.take(3).joinToString(" · "),
                color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.bodySmall)
        }

        val current = shots.getOrNull(vm.shotIndex)
        if (current != null) {
            Card(Modifier.fillMaxWidth().heightIn(max = 260.dp)) {
                Column(Modifier.verticalScroll(rememberScrollState()).padding(12.dp)) {
                    Text(current.title, style = MaterialTheme.typography.titleSmall)
                    SelectionContainer { Text(current.body, fontSize = 13.sp) }
                }
            }
            Row(Modifier.fillMaxWidth().padding(vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = {
                    vm.takeShot(advance = false)?.let { clipboard.setText(AnnotatedString(it.prompt)); toast(context, "${it.title} 복사") }
                }, enabled = !vm.shotsStale) { Text("이 컷 복사") }
                Button(onClick = {
                    vm.takeShot(advance = true)?.let { clipboard.setText(AnnotatedString(it.prompt)); toast(context, "${it.title} 복사, Veo에 붙여넣으세요") }
                }, enabled = !vm.shotsStale, modifier = Modifier.weight(1f)) { Text("복사하고 다음 컷") }
            }
        }

        LazyColumn(Modifier.weight(1f), contentPadding = PaddingValues(bottom = 8.dp)) {
            itemsIndexed(shots) { i, shot ->
                Row(
                    Modifier.fillMaxWidth().clickable { vm.shotIndex = i }.padding(vertical = 2.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Checkbox(checked = shot.number in vm.doneNumbers, onCheckedChange = { vm.toggleDone(shot.number) })
                    Text(
                        shot.title,
                        color = if (i == vm.shotIndex) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }
        }
    }
}

private fun toast(context: Context, text: String) = Toast.makeText(context, text, Toast.LENGTH_SHORT).show()

private fun share(context: Context, text: String, title: String) {
    val intent = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_TEXT, text)
        putExtra(Intent.EXTRA_SUBJECT, title)
    }
    context.startActivity(Intent.createChooser(intent, title))
}
