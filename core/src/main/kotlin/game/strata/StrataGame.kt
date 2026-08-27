package game.strata

import com.badlogic.gdx.Game
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Screen
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.PixmapIO
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.utils.ScreenUtils
import java.nio.ByteBuffer

class StrataGame(
    private val captureShots: Boolean = false,
    private val initialRoomId: String? = null,
) : Game() {
    lateinit var batch: SpriteBatch
        private set
    lateinit var assets: Assets
        private set
    lateinit var audio: AudioBus
        private set
    lateinit var save: SaveStore
        private set
    lateinit var renderer: Renderer
        private set
    lateinit var white: Texture
        private set

    private var shotStep = 0
    private var shotWait = 0f
    private val shotDir by lazy { Gdx.files.local("../screenshots") }

    override fun create() {
        batch = SpriteBatch()
        assets = Assets()
        audio = AudioBus(assets)
        save = SaveStore()
        white = assets.whitePixel()
        renderer = Renderer(assets, white)
        val start = initialRoomId?.let { id -> Rooms.all.firstOrNull { it.id == id } }
        if (start != null) startRoom(start) else showTitle()
        if (captureShots) {
            shotDir.mkdirs()
        }
    }

    fun showTitle() {
        audio.stopMusic()
        setScreen(TitleScreen(this))
    }

    fun showEraSelect() = setScreen(EraSelectScreen(this))
    fun showHowTo() = setScreen(HowToScreen(this))
    fun showCredits() = setScreen(CreditsScreen(this))

    fun startEra(era: Era) {
        val room = Rooms.byEra(era).first()
        setScreen(PlayScreen(this, room))
    }

    fun startRoom(room: RoomDef) {
        setScreen(PlayScreen(this, room))
    }

    override fun render() {
        ScreenUtils.clear(0.03f, 0.02f, 0.04f, 1f, true)
        super.render()
        if (captureShots) updateShots(Gdx.graphics.deltaTime)
    }

    private fun updateShots(dt: Float) {
        shotWait += dt
        if (shotWait < 0.45f) return
        when (shotStep) {
            0 -> {
                savePng("title.png")
                val pre = Rooms.all.first { it.id == "pre1" }
                startRoom(pre)
                shotStep = 1
                shotWait = 0f
            }
            1 -> {
                savePng("prehistoric.png")
                val fut = Rooms.all.first { it.id == "fut1" }
                startRoom(fut)
                shotStep = 2
                shotWait = 0f
            }
            2 -> {
                savePng("future.png")
                Gdx.app.exit()
            }
        }
    }

    private fun savePng(name: String) {
        val w = Gdx.graphics.width
        val h = Gdx.graphics.height
        val pixels = ScreenUtils.getFrameBufferPixels(0, 0, w, h, true)
        val pm = Pixmap(w, h, Pixmap.Format.RGBA8888)
        val bb: ByteBuffer = pm.pixels
        bb.clear()
        bb.put(pixels)
        bb.flip()
        PixmapIO.writePNG(shotDir.child(name), pm)
        pm.dispose()
        Gdx.app.log("Strata", "wrote screenshot $name")
    }

    override fun dispose() {
        screen?.dispose()
        batch.dispose()
        assets.dispose()
    }

    override fun setScreen(screen: Screen?) {
        this.screen?.dispose()
        super.setScreen(screen)
    }
}
