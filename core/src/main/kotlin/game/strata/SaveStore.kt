package game.strata

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Preferences
import java.io.File

class SaveStore {
    private val prefs: Preferences = loadPrefs()

    var furthestEra: Int
        get() = prefs.getInteger("furthestEra", 0)
        set(value) {
            prefs.putInteger("furthestEra", value.coerceAtLeast(furthestEra))
            prefs.flush()
        }

    fun isEraUnlocked(era: Era): Boolean = era.index <= furthestEra

    fun unlockEra(era: Era) {
        if (era.index > furthestEra) furthestEra = era.index
    }

    private fun loadPrefs(): Preferences {
        return try {
            Gdx.app.getPreferences("game.strata.save")
        } catch (t: Throwable) {
            try {
                File(System.getProperty("user.home"), ".prefs/game.strata.save").delete()
            } catch (_: Exception) {
                // ignore
            }
            Gdx.app.getPreferences("game.strata.save")
        }
    }
}
