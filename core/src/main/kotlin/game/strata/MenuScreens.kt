package game.strata

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Input
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.utils.viewport.FitViewport

abstract class MenuScreen(protected val game: StrataGame) : com.badlogic.gdx.ScreenAdapter() {
    protected val view = FitViewport(Const.VIEW_W, Const.VIEW_H)
    protected val batch: SpriteBatch get() = game.batch
    protected val assets: Assets get() = game.assets
    protected val font get() = assets.pixelFont
    private val tmp = Vector2()

    override fun show() {
        view.update(Gdx.graphics.width, Gdx.graphics.height, true)
    }

    override fun resize(width: Int, height: Int) {
        if (width <= 0 || height <= 0) return
        view.update(width, height, true)
    }

    override fun render(delta: Float) {
        view.apply()
        batch.projectionMatrix = view.camera.combined
        batch.begin()
        draw(delta)
        batch.end()
    }

    abstract fun draw(delta: Float)

    protected fun hit(rect: Rectangle): Boolean {
        if (Gdx.input.justTouched()) {
            tmp.set(Gdx.input.x.toFloat(), Gdx.input.y.toFloat())
            view.unproject(tmp)
            return rect.contains(tmp)
        }
        return false
    }

    protected fun keyEnter(): Boolean =
        Gdx.input.isKeyJustPressed(Input.Keys.ENTER) || Gdx.input.isKeyJustPressed(Input.Keys.SPACE)
}

class TitleScreen(game: StrataGame) : MenuScreen(game) {
    private val items = listOf("PLAY", "ERA SELECT", "HOW TO PLAY", "CREDITS")
    private var sel = 0
    private val buttons = List(4) { i -> Rectangle(28f, 118f - i * 26f, 180f, 22f) }

    override fun show() {
        super.show()
        game.audio.playMusic("title")
    }

    override fun draw(delta: Float) {
        batch.draw(assets.titleBg, 0f, 0f, Const.VIEW_W, Const.VIEW_H)
        batch.setColor(0f, 0f, 0f, 0.35f)
        batch.draw(game.white, 0f, 0f, Const.VIEW_W, Const.VIEW_H)
        batch.setColor(Color.WHITE)
        batch.draw(assets.logo, 16f, 188f, 260f, 68f)
        batch.draw(assets.portrait, 300f, 20f, 170f, 210f)
        font.draw(batch, "ROOK  TIME-ARCHAEOLOGIST", 20f, 176f, 1, Color.valueOf("42E3F4"))

        if (Gdx.input.isKeyJustPressed(Input.Keys.DOWN) || Gdx.input.isKeyJustPressed(Input.Keys.S)) {
            sel = (sel + 1) % items.size
            game.audio.playSfx("ui")
        }
        if (Gdx.input.isKeyJustPressed(Input.Keys.UP) || Gdx.input.isKeyJustPressed(Input.Keys.W)) {
            sel = (sel + items.size - 1) % items.size
            game.audio.playSfx("ui")
        }
        items.forEachIndexed { i, label ->
            val r = buttons[i]
            val on = sel == i
            batch.setColor(if (on) Color.valueOf("1A3040") else Color.valueOf("101018"))
            batch.draw(game.white, r.x, r.y, r.width, r.height)
            batch.setColor(if (on) Color.valueOf("42E3F4") else Color.valueOf("6A6A78"))
            batch.draw(game.white, r.x, r.y, 3f, r.height)
            batch.setColor(Color.WHITE)
            font.draw(batch, label, r.x + 12f, r.y + 7f, 1, if (on) Color.valueOf("F2F2F8") else Color.valueOf("B0B0C0"))
            if (hit(r)) {
                sel = i
                choose()
            }
        }
        if (keyEnter()) choose()
        font.draw(batch, "V${Const.VERSION}", Const.VIEW_W - 50f, 8f, 1, Color.valueOf("888898"))
        font.draw(batch, "ARROWS / TOUCH", 20f, 8f, 1, Color.valueOf("888898"))
    }

    private fun choose() {
        game.audio.playSfx("ui")
        when (sel) {
            0 -> game.startEra(Era.PRE)
            1 -> game.showEraSelect()
            2 -> game.showHowTo()
            3 -> game.showCredits()
        }
    }
}

class EraSelectScreen(game: StrataGame) : MenuScreen(game) {
    private var sel = 0

    override fun draw(delta: Float) {
        batch.draw(assets.titleBg, 0f, 0f, Const.VIEW_W, Const.VIEW_H)
        batch.setColor(0f, 0f, 0f, 0.55f)
        batch.draw(game.white, 0f, 0f, Const.VIEW_W, Const.VIEW_H)
        batch.setColor(Color.WHITE)
        font.drawCentered(batch, "CHOOSE AN ERA", Const.VIEW_W / 2f, 248f, 2, Color.valueOf("42E3F4"))
        if (Gdx.input.isKeyJustPressed(Input.Keys.RIGHT) || Gdx.input.isKeyJustPressed(Input.Keys.D)) {
            sel = (sel + 1) % Era.entries.size
            game.audio.playSfx("ui")
        }
        if (Gdx.input.isKeyJustPressed(Input.Keys.LEFT) || Gdx.input.isKeyJustPressed(Input.Keys.A)) {
            sel = (sel + Era.entries.size - 1) % Era.entries.size
            game.audio.playSfx("ui")
        }
        if (Gdx.input.isKeyJustPressed(Input.Keys.DOWN) || Gdx.input.isKeyJustPressed(Input.Keys.S)) {
            sel = (sel + 3) % Era.entries.size
            game.audio.playSfx("ui")
        }
        if (Gdx.input.isKeyJustPressed(Input.Keys.UP) || Gdx.input.isKeyJustPressed(Input.Keys.W)) {
            sel = (sel + Era.entries.size - 3) % Era.entries.size
            game.audio.playSfx("ui")
        }
        Era.entries.forEachIndexed { i, era ->
            val col = i % 3
            val row = i / 3
            val x = 28f + col * 150f
            val y = 132f - row * 90f
            val r = Rectangle(x, y, 140f, 78f)
            val unlocked = game.save.isEraUnlocked(era)
            val on = sel == i
            batch.setColor(if (unlocked) Color.valueOf("142028") else Color.valueOf("101010"))
            batch.draw(game.white, r.x, r.y, r.width, r.height)
            batch.setColor(
                when {
                    on -> Color.valueOf("D49D35")
                    unlocked -> Color.valueOf("42E3F4")
                    else -> Color.valueOf("44444C")
                },
            )
            batch.draw(game.white, r.x, r.y, r.width, 1.5f)
            batch.setColor(Color.WHITE)
            if (unlocked) {
                batch.draw(assets.eraThumb(era), x + 22f, y + 22f, 96f, 56f)
            }
            font.drawCentered(
                batch,
                if (unlocked) era.displayName.uppercase() else "LOCKED",
                x + 70f,
                y + 6f,
                1,
                if (unlocked) Color.WHITE else Color.GRAY,
            )
            if (unlocked && hit(r)) {
                game.audio.playSfx("ui")
                game.startEra(era)
            }
        }
        if (keyEnter() && game.save.isEraUnlocked(Era.fromIndex(sel))) {
            game.audio.playSfx("ui")
            game.startEra(Era.fromIndex(sel))
        }
        val back = Rectangle(8f, 8f, 70f, 18f)
        font.draw(batch, "ESC BACK", 12f, 12f, 1, Color.valueOf("42E3F4"))
        if (Gdx.input.isKeyJustPressed(Input.Keys.ESCAPE) || hit(back)) game.showTitle()
    }
}

class HowToScreen(game: StrataGame) : MenuScreen(game) {
    override fun draw(delta: Float) {
        batch.setColor(Color.valueOf("0C0A10"))
        batch.draw(game.white, 0f, 0f, Const.VIEW_W, Const.VIEW_H)
        batch.setColor(Color.WHITE)
        font.drawCentered(batch, "HOW TO PLAY", Const.VIEW_W / 2f, 248f, 2, Color.valueOf("42E3F4"))
        val lines = listOf(
            "YOU ARE ROOK, A TIME-ARCHAEOLOGIST.",
            "EACH ROOM IS A SINGLE SCREEN FROM AN ERA.",
            "COLLECT EVERY RELIC. THE TIME-GATE OPENS.",
            "REACH THE GATE TO CLEAR THE ROOM.",
            "HAZARDS AND PATROLS ARE ONE-HIT KILLS.",
            "LAVA, SPIKES AND LASERS ALL KILL ON TOUCH.",
            "LASERS ALSO FLASH AND SHOW STRIPES, NOT JUST COLOR.",
            "TOUCH: LEFT/RIGHT PADS AND JUMP. KEYS: A/D OR ARROWS, SPACE.",
            "THREE LIVES. DEATH RESTARTS THE ROOM. GAME OVER RETURNS HERE.",
            "CLEAR AN ERA TO UNLOCK THE NEXT.",
        )
        lines.forEachIndexed { i, s ->
            font.draw(batch, s, 24f, 220f - i * 16f, 1, Color.valueOf("E8E8F0"))
        }
        font.draw(batch, "ESC / TOUCH TO RETURN", 24f, 16f, 1, Color.valueOf("42E3F4"))
        if (Gdx.input.isKeyJustPressed(Input.Keys.ESCAPE) || Gdx.input.justTouched()) game.showTitle()
    }
}

class CreditsScreen(game: StrataGame) : MenuScreen(game) {
    override fun draw(delta: Float) {
        batch.setColor(Color.valueOf("0C0A10"))
        batch.draw(game.white, 0f, 0f, Const.VIEW_W, Const.VIEW_H)
        batch.setColor(Color.WHITE)
        font.drawCentered(batch, "CREDITS", Const.VIEW_W / 2f, 248f, 2, Color.valueOf("D49D35"))
        val lines = listOf(
            "STRATA",
            "AN ORIGINAL COLLECT-AND-ESCAPE PLATFORMER",
            "CREATED FOR VITO CARESIMO",
            "",
            "HERO: ROOK THE TIME-ARCHAEOLOGIST",
            "ORIGINAL ROOMS, TILES, MUSIC AND SFX",
            "NO ADS, NO TRACKING, NO IN-APP PURCHASES",
            "",
            "LIBGDX  /  KOTLIN  /  ANDROID",
            "VERSION ${Const.VERSION}",
        )
        lines.forEachIndexed { i, s ->
            font.drawCentered(batch, s, Const.VIEW_W / 2f, 210f - i * 16f, 1, Color.valueOf("E8E8F0"))
        }
        font.drawCentered(batch, "ESC / TOUCH TO RETURN", Const.VIEW_W / 2f, 16f, 1, Color.valueOf("42E3F4"))
        if (Gdx.input.isKeyJustPressed(Input.Keys.ESCAPE) || Gdx.input.justTouched()) game.showTitle()
    }
}
