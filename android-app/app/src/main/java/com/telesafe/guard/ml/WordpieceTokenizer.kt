package com.telesafe.guard.ml

import java.io.BufferedReader
import java.io.InputStream
import java.io.InputStreamReader
import java.util.Locale

/**
 * Минимальный WordPiece токенайзер для BERT-подобных моделей.
 * Использует vocab.txt (по токену на строку, id = номер строки).
 *
 * Это MVP-реализация: достаточно для ruBERT, если vocab корректный.
 */
class WordpieceTokenizer(
    vocabInputStream: InputStream,
    private val doLowerCase: Boolean = true,
    private val unkToken: String = "[UNK]",
    private val clsToken: String = "[CLS]",
    private val sepToken: String = "[SEP]",
) {
    private val tokenToId: Map<String, Int>
    private val unkId: Int
    val clsId: Int
    val sepId: Int

    init {
        val map = HashMap<String, Int>(50000)
        BufferedReader(InputStreamReader(vocabInputStream, Charsets.UTF_8)).use { br ->
            var idx = 0
            while (true) {
                val line = br.readLine() ?: break
                val tok = line.trim()
                if (tok.isNotEmpty()) {
                    map[tok] = idx
                }
                idx++
            }
        }
        tokenToId = map
        unkId = tokenToId[unkToken] ?: 0
        clsId = tokenToId[clsToken] ?: 101
        sepId = tokenToId[sepToken] ?: 102
    }

    fun encode(text: String, maxLen: Int): IntArray {
        val normalized = normalize(text)
        val tokens = basicTokenize(normalized)
        val wordpieces = ArrayList<String>(maxLen)
        for (t in tokens) {
            wordpieces.addAll(wordpieceTokenize(t))
            if (wordpieces.size >= maxLen - 2) break
        }

        val ids = IntArray(maxLen) { 0 }
        var i = 0
        ids[i++] = clsId
        for (wp in wordpieces) {
            if (i >= maxLen - 1) break
            ids[i++] = tokenToId[wp] ?: unkId
        }
        ids[i] = sepId
        return ids
    }

    private fun normalize(text: String): String {
        var t = text
        if (doLowerCase) t = t.lowercase(Locale.getDefault())
        t = t.replace('ё', 'е')
        return t.trim()
    }

    private fun basicTokenize(text: String): List<String> {
        // Очень простой разбор: слова + цифры + отдельные символы
        val out = ArrayList<String>()
        val sb = StringBuilder()
        fun flush() {
            if (sb.isNotEmpty()) {
                out.add(sb.toString())
                sb.setLength(0)
            }
        }
        for (ch in text) {
            val isWord = ch.isLetterOrDigit() || ch == '_' || ch == '-'
            if (isWord) {
                sb.append(ch)
            } else {
                flush()
                if (!ch.isWhitespace()) out.add(ch.toString())
            }
        }
        flush()
        return out
    }

    private fun wordpieceTokenize(token: String): List<String> {
        if (token.isEmpty()) return emptyList()
        // быстрый путь
        if (tokenToId.containsKey(token)) return listOf(token)

        val chars = token.toCharArray()
        val subTokens = ArrayList<String>()
        var start = 0
        while (start < chars.size) {
            var end = chars.size
            var curSubStr: String? = null
            while (start < end) {
                var substr = String(chars, start, end - start)
                if (start > 0) substr = "##$substr"
                if (tokenToId.containsKey(substr)) {
                    curSubStr = substr
                    break
                }
                end -= 1
            }
            if (curSubStr == null) {
                return listOf(unkToken)
            }
            subTokens.add(curSubStr)
            start = end
        }
        return subTokens
    }
}

