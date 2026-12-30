package io.github.madmin27.housecaretaker.mind

import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import org.json.JSONObject

/** The Claude API. [key] returns the owner's key; it is never logged. */
class Claude(private val key: () -> String?) : Brain {
    override suspend fun ask(request: JSONObject): JSONObject {
        val k = key() ?: throw BrainException(Trouble.KEY, "no key")
        var wait = 2000L
        repeat(3) { n ->
            val (code, body) = try { post(k, request) } catch (e: IOException) { if (n == 2) throw BrainException(Trouble.NETWORK, e.javaClass.simpleName); 0 to "" }
            when (code) {
                200 -> return JSONObject(body)
                401, 403 -> throw BrainException(Trouble.KEY, "refused: $code")
                0, 429, 500, 502, 503, 504, 529 -> if (n == 2) throw BrainException(Trouble.BUSY, "busy: $code")
                else -> throw BrainException(Trouble.OTHER, "$code ${runCatching { JSONObject(body).getJSONObject("error").getString("message") }.getOrDefault("")}".take(300))
            }
            delay(wait); wait *= 3
        }
        throw BrainException(Trouble.BUSY, "busy")
    }

    private suspend fun post(k: String, request: JSONObject): Pair<Int, String> = withContext(Dispatchers.IO) {
        val c = URL("https://api.anthropic.com/v1/messages").openConnection() as HttpURLConnection
        try {
            c.requestMethod = "POST"; c.connectTimeout = 10_000; c.readTimeout = 90_000; c.doOutput = true
            c.setRequestProperty("content-type", "application/json"); c.setRequestProperty("anthropic-version", "2023-06-01"); c.setRequestProperty("x-api-key", k)
            c.outputStream.use { it.write(request.toString().toByteArray()) }
            val code = c.responseCode
            code to ((if (code < 400) c.inputStream else c.errorStream)?.use { it.readBytes().decodeToString() } ?: "")
        } finally { c.disconnect() }
    }
}
