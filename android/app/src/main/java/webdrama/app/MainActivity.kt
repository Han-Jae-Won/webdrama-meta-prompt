package webdrama.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import webdrama.app.ui.AppRoot

class MainActivity : ComponentActivity() {
    private val vm: MainViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { AppRoot(vm) }
    }

    override fun onStop() {
        // 홈으로 나가거나 화면을 끌 때 기다리던 자동 저장을 바로 씁니다 (마지막 입력 유실 방지)
        vm.flushSave()
        super.onStop()
    }
}
