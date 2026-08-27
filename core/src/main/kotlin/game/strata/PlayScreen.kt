package game.strata

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Input
import com.badlogic.gdx.ScreenAdapter
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.utils.viewport.FitViewport

class PlayScreen(
    private val game: StrataGame,
    start: RoomDef,
) : ScreenAdapter() {
    private val view = FitViewport(Const.VIEW_W, Const.VIEW_H)
    private val ui = FitViewport(Const.VIEW_W, Const.VIEW_H)
    private val input = GameInput()
    private val renderer = game.renderer
    private val batch: SpriteBatch get() = game.batch

    private var room = start
    private var world = RoomWorld(start, game.audio)
    private var lives = Const.START_LIVES
    private var paused = false
    private var banner = 0f
    private var bannerText = ""

    override fun show() {
        view.update(Gdx.graphics.width, Gdx.graphics.height, true)
        ui.update(Gdx.graphics.width, Gdx.graphics.height, true)
        game.audio.playMusic(room.era.music)
        Gdx.input.inputProcessor = null
    }

    override fun resize(width: Int, height: Int) {
        if (width <= 0 || height <= 0) return
        view.update(width, height, true)
        ui.update(width, height, true)
    }

    override fun render(delta: Float) {
        if (Gdx.input.isKeyJustPressed(Input.Keys.ESCAPE) || Gdx.input.isKeyJustPressed(Input.Keys.P)) {
            paused = !paused
        }
        if (paused) {
            draw()
            batch.begin()
            batch.projectionMatrix = ui.camera.combined
            game.assets.pixelFont.drawCentered(batch, "PAUSED", Const.VIEW_W / 2f, 150f, 2, Color.WHITE)
            game.assets.pixelFont.drawCentered(batch, "ESC RESUME   BACKSPACE TITLE", Const.VIEW_W / 2f, 120f, 1, Color.valueOf("42E3F4"))
            batch.end()
            if (Gdx.input.isKeyJustPressed(Input.Keys.BACKSPACE)) game.showTitle()
            return
        }

        input.poll(ui)
        val prev = world.state
        world.update(delta, input)
        if (prev == PlayState.PLAYING && world.state == PlayState.DEAD) {
            lives -= 1
            if (lives <= 0) {
                world.state = PlayState.GAME_OVER
            }
        }
        if (world.state == PlayState.CLEARED && world.clearTimer > 0.85f) {
            val next = Rooms.next(room.id)!!
            load(next)
        }
        if (world.state == PlayState.ERA_CLEAR && world.clearTimer > 1.1f) {
            val nextEra = Era.fromIndex(room.era.index + 1)
            game.save.unlockEra(nextEra)
            val next = Rooms.next(room.id)
            if (next != null) {
                bannerText = "${room.era.displayName.uppercase()} CLEARED"
                load(next)
            } else {
                game.showTitle()
                return
            }
        }
        if (world.state == PlayState.GAME_OVER && world.clearTimer > 1.2f) {
            game.showTitle()
            return
        }
        if (banner > 0f) {
            banner -= delta
            if (banner <= 0f) bannerText = ""
        }
        draw()
    }

    private fun load(next: RoomDef) {
        room = next
        world = RoomWorld(next, game.audio)
        game.audio.playMusic(room.era.music)
        banner = 1.4f
        if (bannerText.isEmpty()) bannerText = room.name.uppercase()
    }

    private fun draw() {
        view.apply()
        batch.projectionMatrix = view.camera.combined
        batch.begin()
        renderer.drawWorld(batch, world, lives, showTouch = true)
        when (world.state) {
            PlayState.CLEARED -> game.assets.pixelFont.drawCentered(batch, "ROOM CLEAR", Const.VIEW_W / 2f, 140f, 2, Color.valueOf("42E3F4"))
            PlayState.ERA_CLEAR -> game.assets.pixelFont.drawCentered(batch, "ERA CLEAR", Const.VIEW_W / 2f, 140f, 2, Color.valueOf("D49D35"))
            PlayState.GAME_OVER -> game.assets.pixelFont.drawCentered(batch, "GAME OVER", Const.VIEW_W / 2f, 140f, 2, Color.valueOf("E05050"))
            else -> Unit
        }
        if (banner > 0f) {
            game.assets.pixelFont.drawCentered(batch, bannerText, Const.VIEW_W / 2f, 160f, 1, Color.WHITE)
        }
        batch.end()
    }
}
