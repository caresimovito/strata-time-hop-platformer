package game.strata.lwjgl3

import com.badlogic.gdx.backends.lwjgl3.Lwjgl3Application
import com.badlogic.gdx.backends.lwjgl3.Lwjgl3ApplicationConfiguration
import game.strata.StrataGame

object Lwjgl3Launcher {
    @JvmStatic
    fun main(args: Array<String>) {
        val shot = args.any { it == "--shot" || it.startsWith("--shot=") }
        val roomId = args.firstOrNull { it.startsWith("--room=") }?.substringAfter("=")
        val config = Lwjgl3ApplicationConfiguration().apply {
            setTitle("Strata")
            // Logical 480x270, scaled 2x landscape window.
            setWindowedMode(960, 540)
            setResizable(true)
            useVsync(true)
            setForegroundFPS(60)
            setWindowIcon("sprites/rook.png")
            setWindowPosition(40, 40)
        }
        Lwjgl3Application(
            StrataGame(captureShots = shot, initialRoomId = roomId),
            config,
        )
    }
}
