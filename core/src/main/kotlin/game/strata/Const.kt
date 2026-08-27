package game.strata

object Const {
    const val VIEW_W = 480f
    const val VIEW_H = 270f
    const val TILE = 16f
    const val COLS = 30
    const val ROWS = 16
    const val WORLD_W = TILE * COLS
    const val WORLD_H = TILE * ROWS
    const val START_LIVES = 3

    const val GRAVITY = -2200f
    const val MAX_FALL = -520f
    const val JUMP_VEL = 430f
    const val JUMP_CUT = 0.42f
    const val MOVE_SPEED = 158f
    const val ACCEL_GROUND = 1800f
    const val ACCEL_AIR = 1100f
    const val FRICTION = 1600f
    const val AIR_FRICTION = 280f
    const val COYOTE = 0.09f
    const val JUMP_BUFFER = 0.12f
    const val CONVEYOR = 70f

    const val PLAYER_W = 10f
    const val PLAYER_H = 18f

    const val PACKAGE = "game.strata.android"
    const val VERSION = "1.0.0"
}
