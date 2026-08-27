package game.strata

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.audio.Music
import com.badlogic.gdx.audio.Sound
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.utils.Disposable

class Assets : Disposable {
    val rook: Texture = tex("sprites/rook.png")
    val tiles: Texture = tex("sprites/tiles.png")
    val relics: Texture = tex("sprites/relics.png")
    val gate: Texture = tex("sprites/gate.png")
    val enemies: Texture = tex("sprites/enemies.png")
    val sauropod: Texture = tex("sprites/sauropod.png")
    val ui: Texture = tex("sprites/ui.png")
    val fontTex: Texture = tex("sprites/font.png")
    val thumbs: Texture = tex("sprites/era_thumbs.png")
    val titleBg: Texture = tex("sprites/title_bg.png")
    val portrait: Texture = tex("sprites/portrait.png")
    val logo: Texture = tex("sprites/logo.png")
    val mover: Texture = tex("sprites/mover.png")
    val fontChars: String = Gdx.files.internal("sprites/font.txt").readString().trim()
    val pixelFont = PixelFont(fontTex, fontChars)

    val sfxJump = sfx("sfx/jump.wav")
    val sfxCollect = sfx("sfx/collect.wav")
    val sfxDeath = sfx("sfx/death.wav")
    val sfxGate = sfx("sfx/gate.wav")
    val sfxLand = sfx("sfx/land.wav")
    val sfxUi = sfx("sfx/ui.wav")
    val sfxCrumble = sfx("sfx/crumble.wav")

    private val music = HashMap<String, Music>()
    private val textures = mutableListOf(
        rook, tiles, relics, gate, enemies, sauropod, ui, fontTex, thumbs, titleBg, portrait, logo, mover,
    )
    private val sounds = listOf(sfxJump, sfxCollect, sfxDeath, sfxGate, sfxLand, sfxUi, sfxCrumble)

    fun rookFrame(i: Int): TextureRegion = TextureRegion(rook, i * 32, 0, 32, 48)

    fun tile(era: Era, kind: Int, frame: Int): TextureRegion {
        val y = era.index * 64 + (frame % 4) * 16
        return TextureRegion(tiles, kind * 16, y, 16, 16)
    }

    fun relic(era: Era, frame: Int): TextureRegion {
        return TextureRegion(relics, era.index * 64 + (frame % 4) * 16, 0, 16, 16)
    }

    fun gateFrame(active: Boolean, frame: Int): TextureRegion {
        val i = (if (active) 4 else 0) + frame % 4
        return TextureRegion(gate, i * 32, 0, 32, 32)
    }

    fun enemy(kind: String, frame: Int): TextureRegion {
        val row = ENEMY_ROWS[kind] ?: 0
        return TextureRegion(enemies, (frame % 4) * 24, row * 16, 24, 16)
    }

    fun eraThumb(era: Era): TextureRegion = TextureRegion(thumbs, era.index * 96, 0, 96, 56)

    fun heart(full: Boolean): TextureRegion = TextureRegion(ui, if (full) 160 else 176, 0, 16, 16)

    fun music(name: String): Music {
        return music.getOrPut(name) {
            Gdx.audio.newMusic(Gdx.files.internal("music/$name.wav")).apply {
                isLooping = true
                volume = 0.32f
            }
        }
    }

    fun whitePixel(): Texture {
        val p = Pixmap(1, 1, Pixmap.Format.RGBA8888)
        p.setColor(1f, 1f, 1f, 1f)
        p.fill()
        val t = Texture(p)
        p.dispose()
        t.setFilter(Texture.TextureFilter.Nearest, Texture.TextureFilter.Nearest)
        textures += t
        return t
    }

    override fun dispose() {
        textures.forEach { it.dispose() }
        sounds.forEach { it.dispose() }
        music.values.forEach { it.dispose() }
        pixelFont.dispose()
    }

    companion object {
        val ENEMY_ROWS = mapOf(
            "raptor" to 0, "ptero" to 1, "scarab" to 2, "snake" to 3,
            "ghost" to 4, "guard" to 5, "cog" to 6, "spark" to 7,
            "rat" to 8, "pigeon" to 9, "drone" to 10, "crawler" to 11,
        )
        val GROUND = mapOf(
            Era.PRE to "raptor", Era.ANC to "scarab", Era.MED to "guard",
            Era.IND to "cog", Era.NOW to "rat", Era.FUT to "crawler",
        )
        val FLY = mapOf(
            Era.PRE to "ptero", Era.ANC to "snake", Era.MED to "ghost",
            Era.IND to "spark", Era.NOW to "pigeon", Era.FUT to "drone",
        )

        private fun tex(path: String): Texture {
            val t = Texture(Gdx.files.internal(path))
            t.setFilter(Texture.TextureFilter.Nearest, Texture.TextureFilter.Nearest)
            t.setWrap(Texture.TextureWrap.ClampToEdge, Texture.TextureWrap.ClampToEdge)
            return t
        }

        private fun sfx(path: String): Sound = Gdx.audio.newSound(Gdx.files.internal(path))
    }
}
