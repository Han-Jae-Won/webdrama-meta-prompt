package webdrama.app

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi")
class AppUiTest {
    @get:Rule
    val rule = createAndroidComposeRule<MainActivity>()

    private val shotsDir = System.getProperty("user.dir") + "/build/screenshots"

    @Test
    fun walksThroughAllScreens() {
        // 시작 화면: 올인원 마스터 프롬프트
        rule.onNodeWithText("올인원 마스터 프롬프트").assertIsDisplayed()
        rule.onRoot().captureRoboImage("$shotsDir/1-prompt-master.png")
        rule.onAllNodesWithText("제작팀", substring = true).onFirst().assertExists()

        // 기획안 단계로 이동해 트렌드 리포트를 넣으면 프롬프트에 반영
        rule.onNodeWithText("1. 기획안 3개 받기").performClick()
        rule.onNode(hasSetTextAction() and hasText("0단계 결과", substring = true)).performTextInput("트렌드 메모 XYZ")
        rule.waitForIdle()
        assertTrue(rule.onAllNodesWithText("트렌드 메모 XYZ", substring = true).fetchSemanticsNodes().size >= 2)
        rule.onRoot().captureRoboImage("$shotsDir/2-prompt-concept.png")

        // 작품 조건 화면
        rule.onNodeWithText("작품 조건").performClick()
        rule.onNodeWithText("타깃 시청자").assertIsDisplayed()
        rule.onNodeWithText("이전으로").assertIsNotEnabled()
        rule.onNodeWithText("이야기 뽑기").performClick()
        val vm = androidx.lifecycle.ViewModelProvider(rule.activity)[MainViewModel::class.java]
        assertTrue(vm.value("job") != "auto" && vm.value("trope") != "auto")
        rule.onNodeWithText(vm.drawn).assertIsDisplayed()
        rule.onRoot().captureRoboImage("$shotsDir/3-conditions.png")
        rule.onNodeWithText("이전으로").performClick()
        assertTrue(vm.value("job") == "auto" && vm.value("genre") == "auto")

        // Veo 컷 도우미
        rule.onNodeWithText("Veo 컷").performClick()
        rule.onNode(hasSetTextAction()).performTextInput(
            "### SHOT 1 — S#1 (8s)\nShot: close-up\nAvoid: x\n\n### SHOT 2 — S#1 (8s)\nShot: wide\nAvoid: y\n"
        )
        rule.onNodeWithText("컷 나누기").performClick()
        rule.onNodeWithText("완료 0 / 2컷").assertIsDisplayed()
        rule.onNodeWithText("복사하고 다음 컷").performClick()
        rule.onNodeWithText("완료 1 / 2컷").assertIsDisplayed()
        rule.onRoot().captureRoboImage("$shotsDir/4-veo.png")
    }
}
