package game.strata

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import kotlin.math.abs
import kotlin.math.sin

class Renderer(private val assets: Assets, private val white: Texture) {
    private val tmp = Color()

    fun drawWorld(batch: SpriteBatch, world: RoomWorld, lives: Int, showTouch: Boolean) {
        val era = world.room.era
        drawBackdrop(batch, era)
        val frame = ((world.time * 8f).toInt())

        var dinoDrawn = false
        for (r in 0 until Const.ROWS) {
            for (c in 0 until Const.COLS) {
                val ch = world.room.cell(c, r)
                val x = c * Const.TILE
                val y = world.tileBottom(r)
                when (ch) {
                    '#' -> {
                        val above = if (r > 0) world.room.cell(c, r - 1) else '#'
                        val kind = if (above == '.' || above == 'S' || above == 'F' || above == 'T' || above == 'R' || above == '1' || above == '2' || above == 'G' || above == 'm') 1 else 0
                        batch.draw(assets.tile(era, kind, frame), x, y, Const.TILE, Const.TILE)
                    }
                    'B' -> batch.draw(assets.tile(era, 11, frame), x, y, Const.TILE, Const.TILE)
                    'P' -> batch.draw(assets.tile(era, 14, frame), x, y, Const.TILE, Const.TILE)
                    '_' -> batch.draw(assets.tile(era, 4, frame), x, y + 10f, Const.TILE, 6f)
                    '>' -> batch.draw(assets.tile(era, 6, frame), x, y, Const.TILE, Const.TILE)
                    '<' -> batch.draw(assets.tile(era, 7, frame), x, y, Const.TILE, Const.TILE)
                    'X' -> {
                        val cr = world.crumbles[pack(c, r)]
                        if (cr == null || !cr.gone) {
                            val shake = if (cr != null && cr.shake > 0f) ((world.time * 40f).toInt() % 2) * 1f else 0f
                            batch.draw(assets.tile(era, 8, frame), x + shake, y, Const.TILE, Const.TILE)
                        }
                    }
                    '~' -> batch.draw(assets.tile(era, 5, frame), x, y, Const.TILE, Const.TILE)
                    '^' -> batch.draw(assets.tile(era, 13, frame), x, y, Const.TILE, Const.TILE)
                    'L', 'l' -> {
                        val on = ch == 'L' || world.laserOn()
                        if (on) {
                            batch.draw(assets.tile(era, 5, frame), x, y + 4f, Const.TILE, 8f)
                            // chevron already in tile; extra white ticks for accessibility
                            batch.color = Color.WHITE
                            batch.draw(white, x + 2f, y + 6f, 3f, 2f)
                            batch.color = Color.WHITE
                        } else {
                            batch.setColor(1f, 1f, 1f, 0.25f)
                            batch.draw(white, x, y + 7f, Const.TILE, 2f)
                            batch.setColor(Color.WHITE)
                        }
                    }
                    '|', '/' -> {
                        val on = ch == '|' || world.laserOn()
                        if (on) batch.draw(assets.tile(era, 5, (frame + 2) % 4), x + 4f, y, 8f, Const.TILE)
                    }
                    'T' -> {
                        batch.draw(assets.tile(era, 10, frame), x, y, Const.TILE, Const.TILE)
                    }
                    'F' -> batch.draw(assets.tile(era, 9, frame), x, y, Const.TILE, Const.TILE)
                    'D' -> {
                        if (!dinoDrawn) {
                            batch.draw(assets.sauropod, x - 8f, y - 8f, 112f, 32f)
                            dinoDrawn = true
                        }
                    }
                    'G' -> {
                        val gf = (world.time * 6f).toInt()
                        batch.draw(assets.gateFrame(world.gateOpen, gf), x - 8f, y - 4f, 32f, 32f)
                    }
                }
            }
        }

        for (m in world.movers) {
            batch.draw(assets.mover, m.x, m.y, m.w, m.h)
        }
        for (rel in world.relics) {
            if (rel.taken) continue
            val bob = sin(world.time * 4f) * 2f
            batch.draw(assets.relic(era, frame), rel.x, rel.y + bob, 16f, 16f)
        }
        for (e in world.enemies) {
            val flip = e.vx < 0f
            val fr = assets.enemy(e.kind, (world.time * 8f).toInt())
            if (flip) {
                batch.draw(fr, e.x + 16f, e.y, -16f, 16f)
            } else {
                batch.draw(fr, e.x - 4f, e.y, 24f, 16f)
            }
        }
        drawRook(batch, world)
        drawHud(batch, world, lives)
        if (showTouch) drawTouch(batch)
        if (world.state == PlayState.DEAD) {
            batch.setColor(0.8f, 0.1f, 0.1f, 0.25f)
            batch.draw(white, 0f, 0f, Const.VIEW_W, Const.VIEW_H)
            batch.setColor(Color.WHITE)
        }
        if (world.gateOpen) {
            assets.pixelFont.draw(batch, "GATE OPEN", 190f, Const.VIEW_H - 12f, 1, Color.valueOf("42E3F4"))
        }
    }

    private fun drawRook(batch: SpriteBatch, world: RoomWorld) {
        val p = world.player
        val frame = when {
            world.state == PlayState.DEAD -> 7
            !world.grounded && p.vy > 40f -> 6
            !world.grounded -> 7
            abs(p.vx) > 20f -> 2 + ((world.anim * 10f).toInt() % 4)
            else -> (world.anim * 4f).toInt() % 2
        }
        val region = assets.rookFrame(frame)
        val dw = 32f
        val dh = 48f
        val dx = p.x + Const.PLAYER_W / 2f - 16f
        val dy = p.y - 6f
        if (world.facing < 0) {
            batch.draw(region, dx + dw, dy, -dw, dh)
        } else {
            batch.draw(region, dx, dy, dw, dh)
        }
    }

    private fun drawHud(batch: SpriteBatch, world: RoomWorld, lives: Int) {
        batch.setColor(0f, 0f, 0f, 0.45f)
        batch.draw(white, 0f, Const.WORLD_H, Const.VIEW_W, Const.VIEW_H - Const.WORLD_H)
        batch.setColor(Color.WHITE)
        val font = assets.pixelFont
        font.draw(batch, world.room.era.displayName.uppercase(), 8f, Const.VIEW_H - 12f, 1, Color.valueOf("E8D5A3"))
        font.draw(batch, world.room.name.uppercase(), 8f, Const.VIEW_H - 22f, 1, Color.WHITE)
        for (i in 0 until Const.START_LIVES) {
            batch.draw(assets.heart(i < lives), Const.VIEW_W - 18f - i * 16f, Const.VIEW_H - 16f, 14f, 14f)
        }
        val left = world.remainingRelics()
        font.draw(batch, "RELICS $left", 200f, Const.VIEW_H - 22f, 1, Color.valueOf("FFD056"))
    }

    private fun drawTouch(batch: SpriteBatch) {
        batch.setColor(1f, 1f, 1f, 0.85f)
        batch.draw(assets.ui, 10f, 8f, 52f, 52f, 56, 4, 40, 40, false, false)
        batch.draw(assets.ui, 68f, 8f, 52f, 52f, 104, 4, 40, 40, false, false)
        batch.draw(assets.ui, Const.VIEW_W - 70f, 8f, 60f, 60f, 0, 0, 48, 48, false, false)
        batch.setColor(Color.WHITE)
        val font = assets.pixelFont
        font.drawCentered(batch, "A", 36f, 28f, 1, Color.valueOf("42E3F4"))
        font.drawCentered(batch, "D", 94f, 28f, 1, Color.valueOf("42E3F4"))
        font.drawCentered(batch, "JUMP", Const.VIEW_W - 40f, 32f, 1, Color.valueOf("42E3F4"))
    }

    private fun drawBackdrop(batch: SpriteBatch, era: Era) {
        val top = when (era) {
            Era.PRE -> Color.valueOf("2A1810")
            Era.ANC -> Color.valueOf("C49648")
            Era.MED -> Color.valueOf("1C1A24")
            Era.IND -> Color.valueOf("1A1816")
            Era.NOW -> Color.valueOf("0C1020")
            Era.FUT -> Color.valueOf("10081C")
        }
        val bot = when (era) {
            Era.PRE -> Color.valueOf("6A2810")
            Era.ANC -> Color.valueOf("8A5A28")
            Era.MED -> Color.valueOf("3A2A28")
            Era.IND -> Color.valueOf("3A3020")
            Era.NOW -> Color.valueOf("243050")
            Era.FUT -> Color.valueOf("241040")
        }
        val steps = 16
        for (i in 0 until steps) {
            val t = i / (steps - 1f)
            tmp.set(top).lerp(bot, t)
            batch.color = tmp
            val y = Const.WORLD_H * (1f - (i + 1f) / steps)
            batch.draw(white, 0f, y, Const.VIEW_W, Const.WORLD_H / steps + 1f)
        }
        batch.color = Color.WHITE
        // silhouettes
        batch.setColor(0f, 0f, 0f, 0.22f)
        when (era) {
            Era.PRE -> {
                batch.draw(white, 20f, 40f, 80f, 90f)
                batch.draw(white, 360f, 50f, 70f, 110f)
            }
            Era.FUT -> {
                for (i in 0 until 8) {
                    batch.draw(white, 30f + i * 56f, 30f, 18f, 80f + (i * 17) % 70)
                }
            }
            Era.NOW -> {
                for (i in 0 until 6) batch.draw(white, 40f + i * 70f, 20f, 36f, 60f + i * 8f)
            }
            else -> Unit
        }
        batch.setColor(Color.WHITE)
    }

    fun drawMenuPanel(batch: SpriteBatch, x: Float, y: Float, w: Float, h: Float) {
        batch.setColor(0f, 0f, 0f, 0.62f)
        batch.draw(white, x, y, w, h)
        batch.setColor(Color.valueOf("42E3F4"))
        batch.draw(white, x, y, w, 1.5f)
        batch.draw(white, x, y + h - 1.5f, w, 1.5f)
        batch.draw(white, x, y, 1.5f, h)
        batch.draw(white, x + w - 1.5f, y, 1.5f, h)
        batch.setColor(Color.WHITE)
    }

    private fun pack(c: Int, r: Int): Long = (c.toLong() shl 16) or (r.toLong() and 0xffff)
}
