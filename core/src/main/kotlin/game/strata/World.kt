package game.strata

import com.badlogic.gdx.math.Rectangle
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

enum class PlayState { PLAYING, DEAD, CLEARED, ERA_CLEAR, GAME_OVER }

class Relic(var x: Float, var y: Float) {
    var taken = false
    val bounds get() = Rectangle(x + 3f, y + 3f, 10f, 10f)
}

class Patrol(
    var x: Float,
    var y: Float,
    var vx: Float,
    val flying: Boolean,
    val kind: String,
) {
    val w = 14f
    val h = 12f
    val bounds get() = Rectangle(x, y, w, h)
}

class Mover(
    val def: MoverDef,
    var x: Float,
    var y: Float,
) {
    var dir = 1f
    val w = def.tilesWide * Const.TILE
    val h = 8f
    val bounds get() = Rectangle(x, y, w, h)
}

class Crumble(val col: Int, val row: Int) {
    var shake = 0f
    var gone = false
    var goneFor = 0f
}

class RoomWorld(val room: RoomDef, private val audio: AudioBus) {
    val player = Player()
    val relics = ArrayList<Relic>()
    val enemies = ArrayList<Patrol>()
    val movers = ArrayList<Mover>()
    val crumbles = HashMap<Long, Crumble>()
    var time = 0f
    var state = PlayState.PLAYING
    var deathTimer = 0f
    var clearTimer = 0f
    var gateOpen = false
    var gatePlayed = false
    var facing = 1
    var anim = 0f
    var grounded = false
    var coyote = 0f
    var jumpBuf = 0f
    var jumpHeld = false
    var wasGrounded = false

    init {
        resetEntities()
    }

    fun resetEntities() {
        relics.clear()
        enemies.clear()
        movers.clear()
        crumbles.clear()
        time = 0f
        gateOpen = false
        gatePlayed = false
        state = PlayState.PLAYING
        deathTimer = 0f
        clearTimer = 0f
        player.vx = 0f
        player.vy = 0f
        for (r in 0 until Const.ROWS) {
            for (c in 0 until Const.COLS) {
                when (val ch = room.cell(c, r)) {
                    'S' -> {
                        player.x = c * Const.TILE + (Const.TILE - Const.PLAYER_W) / 2f
                        player.y = tileBottom(r)
                    }
                    'R' -> relics += Relic(c * Const.TILE, tileBottom(r))
                    '1' -> enemies += Patrol(
                        c * Const.TILE + 1f,
                        tileBottom(r),
                        36f,
                        false,
                        Assets.GROUND[room.era]!!,
                    )
                    '2' -> enemies += Patrol(
                        c * Const.TILE + 1f,
                        tileBottom(r) + 4f,
                        42f,
                        true,
                        Assets.FLY[room.era]!!,
                    )
                    'X' -> crumbles[pack(c, r)] = Crumble(c, r)
                }
            }
        }
        for (m in room.movers) {
            movers += Mover(m, m.col * Const.TILE, tileBottom(m.row) + 8f)
        }
    }

    fun remainingRelics(): Int = relics.count { !it.taken }

    fun update(dt: Float, input: GameInput) {
        val d = min(dt, 1f / 30f)
        time += d
        when (state) {
            PlayState.DEAD -> {
                deathTimer -= d
                if (deathTimer <= 0f) {
                    resetEntities()
                }
                return
            }
            PlayState.CLEARED, PlayState.ERA_CLEAR, PlayState.GAME_OVER -> {
                clearTimer += d
                return
            }
            PlayState.PLAYING -> Unit
        }

        anim += d
        if (input.jumpPressed) jumpBuf = Const.JUMP_BUFFER
        else jumpBuf = max(0f, jumpBuf - d)

        moveMovers(d)
        updateCrumbles(d)
        movePlayer(d, input)
        moveEnemies(d)
        collect()
        checkHazards()
        checkGate()
    }

    private fun movePlayer(dt: Float, input: GameInput) {
        val wish = when {
            input.left && !input.right -> -1
            input.right && !input.left -> 1
            else -> 0
        }
        if (wish != 0) facing = wish

        val accel = if (grounded) Const.ACCEL_GROUND else Const.ACCEL_AIR
        if (wish != 0) {
            player.vx += wish * accel * dt
            player.vx = player.vx.coerceIn(-Const.MOVE_SPEED, Const.MOVE_SPEED)
        } else {
            val fr = if (grounded) Const.FRICTION else Const.AIR_FRICTION
            val s = abs(player.vx)
            val ns = max(0f, s - fr * dt)
            player.vx = if (s > 0f) player.vx / s * ns else 0f
        }

        // conveyor
        if (grounded) {
            val feet = standingChar()
            if (feet == '>') player.vx += Const.CONVEYOR
            if (feet == '<') player.vx -= Const.CONVEYOR
        }

        player.vy += Const.GRAVITY * dt
        if (player.vy < Const.MAX_FALL) player.vy = Const.MAX_FALL

        if (grounded) coyote = Const.COYOTE else coyote = max(0f, coyote - dt)

        val canJump = grounded || coyote > 0f
        if (jumpBuf > 0f && canJump) {
            player.vy = Const.JUMP_VEL
            grounded = false
            coyote = 0f
            jumpBuf = 0f
            jumpHeld = true
            audio.playSfx("jump")
        }
        if (jumpHeld && !input.jumpHeld && player.vy > 0f) {
            player.vy *= Const.JUMP_CUT
            jumpHeld = false
        }
        if (!input.jumpHeld) jumpHeld = false

        val rider = riderDelta()
        player.x += rider
        moveAxis(player.vx * dt, 0f)
        wasGrounded = grounded
        grounded = false
        moveAxis(0f, player.vy * dt)
        if (grounded && !wasGrounded && player.vy <= 0f) {
            audio.playSfx("land")
        }

        // crumble stand
        if (grounded) {
            val (c, r) = feetCell()
            val cr = crumbles[pack(c, r)]
            if (cr != null && !cr.gone) {
                cr.shake += dt
                if (cr.shake > 0.28f) {
                    cr.gone = true
                    cr.goneFor = 0f
                    audio.playSfx("crumble")
                }
            }
        }
    }

    private fun moveAxis(dx: Float, dy: Float) {
        player.x += dx
        player.y += dy
        val x0 = (player.x / Const.TILE).toInt() - 1
        val x1 = ((player.x + Const.PLAYER_W) / Const.TILE).toInt() + 1
        val y0 = (player.y / Const.TILE).toInt() - 1
        val y1 = ((player.y + Const.PLAYER_H) / Const.TILE).toInt() + 1
        for (ty in y0..y1) {
            for (tx in x0..x1) {
                val ch = worldChar(tx, ty)
                val plat = ch == '_'
                val solid = isCollidable(ch, tx, ty)
                if (!solid && !plat) continue
                val tb = Rectangle(tx * Const.TILE, ty * Const.TILE, Const.TILE, Const.TILE)
                if (!overlap(player.bounds, tb)) continue
                if (plat) {
                    if (dy <= 0f && player.y + Const.PLAYER_H * 0.35f >= tb.y + tb.height - 4f &&
                        player.y <= tb.y + tb.height
                    ) {
                        player.y = tb.y + tb.height
                        player.vy = 0f
                        grounded = true
                    }
                    continue
                }
                if (dx > 0f) {
                    player.x = tb.x - Const.PLAYER_W
                    player.vx = 0f
                } else if (dx < 0f) {
                    player.x = tb.x + tb.width
                    player.vx = 0f
                }
                if (dy > 0f) {
                    player.y = tb.y - Const.PLAYER_H
                    player.vy = 0f
                } else if (dy < 0f) {
                    player.y = tb.y + tb.height
                    player.vy = 0f
                    grounded = true
                }
            }
        }
        // movers as one-way
        if (dy <= 0f) {
            for (m in movers) {
                val b = m.bounds
                if (player.x + Const.PLAYER_W > b.x + 2f && player.x < b.x + b.width - 2f) {
                    val py = player.y
                    if (py <= b.y + b.height && py >= b.y + b.height - 8f) {
                        player.y = b.y + b.height
                        player.vy = 0f
                        grounded = true
                    }
                }
            }
        }
        player.x = player.x.coerceIn(0f, Const.WORLD_W - Const.PLAYER_W)
        if (player.y < -8f) kill()
    }

    private fun moveMovers(dt: Float) {
        for (m in movers) {
            val minX = m.def.min * Const.TILE
            val maxX = m.def.max * Const.TILE
            m.x += m.dir * m.def.speed * dt
            if (m.x < minX) {
                m.x = minX
                m.dir = 1f
            }
            if (m.x > maxX) {
                m.x = maxX
                m.dir = -1f
            }
        }
    }

    private fun riderDelta(): Float {
        if (!grounded) return 0f
        for (m in movers) {
            val b = m.bounds
            if (player.x + Const.PLAYER_W > b.x && player.x < b.x + b.width &&
                abs(player.y - (b.y + b.height)) < 3f
            ) {
                return m.dir * m.def.speed * (1f / 60f)
            }
        }
        return 0f
    }

    private fun updateCrumbles(dt: Float) {
        for (c in crumbles.values) {
            if (c.gone) {
                c.goneFor += dt
                if (c.goneFor > 2.2f) {
                    c.gone = false
                    c.shake = 0f
                    c.goneFor = 0f
                }
            }
        }
    }

    private fun moveEnemies(dt: Float) {
        for (e in enemies) {
            if (e.flying) {
                e.x += e.vx * dt
                val next = if (e.vx > 0) e.x + e.w + 2f else e.x - 2f
                val col = (next / Const.TILE).toInt()
                val row = Const.ROWS - 1 - (e.y / Const.TILE).toInt()
                if (isCollidable(worldChar(col, (e.y / Const.TILE).toInt()), col, (e.y / Const.TILE).toInt()) ||
                    col <= 0 || col >= Const.COLS - 1
                ) {
                    e.vx = -e.vx
                }
            } else {
                e.x += e.vx * dt
                val footX = if (e.vx > 0) e.x + e.w + 1f else e.x - 1f
                val col = (footX / Const.TILE).toInt()
                val row = (e.y / Const.TILE).toInt()
                val ahead = worldChar(col, row)
                val below = worldChar(col, row - 1)
                if (isCollidable(ahead, col, row) || (!isCollidable(below, col, row - 1) && below != '_')) {
                    e.vx = -e.vx
                }
            }
            if (overlap(player.bounds, e.bounds)) kill()
        }
    }

    private fun collect() {
        for (r in relics) {
            if (!r.taken && overlap(player.bounds, r.bounds)) {
                r.taken = true
                audio.playSfx("collect")
            }
        }
        if (!gateOpen && remainingRelics() == 0) {
            gateOpen = true
            if (!gatePlayed) {
                audio.playSfx("gate")
                gatePlayed = true
            }
        }
    }

    private fun checkHazards() {
        val x0 = (player.x / Const.TILE).toInt()
        val x1 = ((player.x + Const.PLAYER_W - 1) / Const.TILE).toInt()
        val y0 = (player.y / Const.TILE).toInt()
        val y1 = ((player.y + Const.PLAYER_H - 1) / Const.TILE).toInt()
        for (ty in y0..y1) for (tx in x0..x1) {
            if (isHazard(worldChar(tx, ty))) kill()
        }
    }

    private fun checkGate() {
        if (!gateOpen) return
        for (r in 0 until Const.ROWS) {
            for (c in 0 until Const.COLS) {
                if (room.cell(c, r) != 'G') continue
                val gb = Rectangle(c * Const.TILE - 4f, tileBottom(r) - 4f, 24f, 28f)
                if (overlap(player.bounds, gb)) {
                    val next = Rooms.next(room.id)
                    state = if (next == null || next.era != room.era) PlayState.ERA_CLEAR else PlayState.CLEARED
                    clearTimer = 0f
                }
            }
        }
    }

    fun kill() {
        if (state != PlayState.PLAYING) return
        state = PlayState.DEAD
        deathTimer = 0.85f
        audio.playSfx("death")
    }

    fun isCollidable(ch: Char, col: Int, rowFromBottom: Int): Boolean {
        val mapRow = Const.ROWS - 1 - rowFromBottom
        return when (ch) {
            '#', 'D', 'B' -> true
            '>', '<' -> true
            'X' -> {
                val cr = crumbles[pack(col, mapRow)]
                cr == null || !cr.gone
            }
            else -> false
        }
    }

    fun isHazard(ch: Char): Boolean = when (ch) {
        '~', '^' -> true
        'L', '|' -> true
        'l', '/' -> laserOn()
        else -> false
    }

    fun laserOn(): Boolean = (time % 1.65f) < 1.0f

    fun worldChar(col: Int, rowFromBottom: Int): Char {
        val mapRow = Const.ROWS - 1 - rowFromBottom
        if (col !in 0 until Const.COLS || mapRow !in 0 until Const.ROWS) return '#'
        return room.cell(col, mapRow)
    }

    fun tileBottom(mapRow: Int): Float = (Const.ROWS - 1 - mapRow) * Const.TILE

    fun standingChar(): Char {
        val (c, rBottom) = feetCellBottom()
        return worldChar(c, rBottom)
    }

    private fun feetCell(): Pair<Int, Int> {
        val c = ((player.x + Const.PLAYER_W / 2f) / Const.TILE).toInt()
        val rb = ((player.y - 1f) / Const.TILE).toInt()
        val mapRow = Const.ROWS - 1 - rb
        return c to mapRow
    }

    private fun feetCellBottom(): Pair<Int, Int> {
        val c = ((player.x + Const.PLAYER_W / 2f) / Const.TILE).toInt()
        val rb = ((player.y - 1f) / Const.TILE).toInt()
        return c to rb
    }

    private fun overlap(a: Rectangle, b: Rectangle): Boolean =
        a.x < b.x + b.width && a.x + a.width > b.x && a.y < b.y + b.height && a.y + a.height > b.y

    private fun pack(c: Int, r: Int): Long = (c.toLong() shl 16) or (r.toLong() and 0xffff)

    class Player {
        var x = 0f
        var y = 0f
        var vx = 0f
        var vy = 0f
        val bounds get() = Rectangle(x, y, Const.PLAYER_W, Const.PLAYER_H)
    }
}
