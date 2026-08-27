package game.strata

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Input
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.utils.viewport.Viewport

class GameInput {
    val leftBtn = Rectangle(10f, 8f, 52f, 52f)
    val rightBtn = Rectangle(68f, 8f, 52f, 52f)
    val jumpBtn = Rectangle(Const.VIEW_W - 70f, 8f, 60f, 60f)

    var left = false
        private set
    var right = false
        private set
    var jumpHeld = false
        private set
    var jumpPressed = false
        private set

    private var jumpWas = false

    fun poll(ui: Viewport) {
        var l = Gdx.input.isKeyPressed(Input.Keys.A) || Gdx.input.isKeyPressed(Input.Keys.LEFT)
        var r = Gdx.input.isKeyPressed(Input.Keys.D) || Gdx.input.isKeyPressed(Input.Keys.RIGHT)
        var j = Gdx.input.isKeyPressed(Input.Keys.SPACE) ||
            Gdx.input.isKeyPressed(Input.Keys.W) ||
            Gdx.input.isKeyPressed(Input.Keys.UP) ||
            Gdx.input.isKeyPressed(Input.Keys.Z)

        val tmp = Vector2()
        for (i in 0 until 3) {
            if (!Gdx.input.isTouched(i)) continue
            tmp.set(Gdx.input.getX(i).toFloat(), Gdx.input.getY(i).toFloat())
            ui.unproject(tmp)
            if (leftBtn.contains(tmp)) l = true
            if (rightBtn.contains(tmp)) r = true
            if (jumpBtn.contains(tmp)) j = true
        }

        left = l
        right = r
        jumpHeld = j
        jumpPressed = j && !jumpWas
        jumpWas = j
    }

    fun uiPressed(ui: Viewport, rect: Rectangle): Boolean {
        if (Gdx.input.justTouched()) {
            val tmp = Vector2(Gdx.input.x.toFloat(), Gdx.input.y.toFloat())
            ui.unproject(tmp)
            if (rect.contains(tmp)) return true
        }
        return false
    }
}
