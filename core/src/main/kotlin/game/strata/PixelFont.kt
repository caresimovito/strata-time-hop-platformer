package game.strata

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.utils.Disposable

class PixelFont(tex: Texture, private val chars: String) : Disposable {
    private val regions: Array<TextureRegion?> = Array(128) { null }
    private val cw = 6
    private val ch = 8

    init {
        chars.forEachIndexed { i, c ->
            val col = i % 16
            val row = i / 16
            val code = c.code
            if (code in 0 until 128) {
                regions[code] = TextureRegion(tex, col * cw, row * ch, 5, 7)
            }
        }
    }

    fun width(text: String, scale: Int = 1): Int = text.length * 6 * scale

    fun draw(batch: SpriteBatch, text: String, x: Float, y: Float, scale: Int = 1, color: Color = Color.WHITE) {
        val old = batch.packedColor
        batch.color = color
        var cx = x
        for (ch in text.uppercase()) {
            val r = if (ch.code < 128) regions[ch.code] else null
            if (r != null) {
                batch.draw(r, cx, y, 5f * scale, 7f * scale)
            }
            cx += 6f * scale
        }
        batch.setPackedColor(old)
    }

    fun drawCentered(batch: SpriteBatch, text: String, cx: Float, y: Float, scale: Int = 1, color: Color = Color.WHITE) {
        draw(batch, text, cx - width(text, scale) / 2f, y, scale, color)
    }

    override fun dispose() = Unit
}
