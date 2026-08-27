package game.strata

class AudioBus(private val assets: Assets) {
    private var current: String? = null

    fun playSfx(name: String) {
        val s = when (name) {
            "jump" -> assets.sfxJump
            "collect" -> assets.sfxCollect
            "death" -> assets.sfxDeath
            "gate" -> assets.sfxGate
            "land" -> assets.sfxLand
            "ui" -> assets.sfxUi
            "crumble" -> assets.sfxCrumble
            else -> null
        }
        s?.play(0.7f)
    }

    fun playMusic(name: String) {
        if (current == name) return
        current?.let { assets.music(it).stop() }
        current = name
        assets.music(name).play()
    }

    fun stopMusic() {
        current?.let { assets.music(it).stop() }
        current = null
    }
}
