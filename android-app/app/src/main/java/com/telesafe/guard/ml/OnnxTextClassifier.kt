package com.telesafe.guard.ml

import android.content.Context
import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.nio.LongBuffer

/**
 * Локальный классификатор текста ruBERT->ONNX.
 *
 * Требует в assets:
 * - model.onnx (или model.int8.onnx)
 * - vocab.txt
 * - labels.txt (опционально)
 */
class OnnxTextClassifier(
    context: Context,
    modelAssetName: String = "model.onnx",
    vocabAssetName: String = "vocab.txt",
    private val maxLen: Int = 256,
) {
    private val env = OrtEnvironment.getEnvironment()
    private val session: OrtSession
    private val tokenizer: WordpieceTokenizer

    init {
        // tokenizer
        context.assets.open(vocabAssetName).use { ins ->
            tokenizer = WordpieceTokenizer(ins, doLowerCase = true)
        }
        // model
        val modelBytes = context.assets.open(modelAssetName).use { it.readBytes() }
        session = env.createSession(modelBytes)
    }

    data class Prediction(
        val labelId: Int,
        val probs: FloatArray,
    )

    fun predict(text: String): Prediction {
        val inputIds = tokenizer.encode(text, maxLen)
        val attentionMask = IntArray(maxLen) { if (inputIds[it] != 0) 1 else 0 }
        val tokenTypeIds = IntArray(maxLen) { 0 }

        val shape = longArrayOf(1, maxLen.toLong())
        val idsTensor = onnxTensorLong(shape, inputIds)
        val maskTensor = onnxTensorLong(shape, attentionMask)
        val typeTensor = onnxTensorLong(shape, tokenTypeIds)

        idsTensor.use { ids ->
            maskTensor.use { mask ->
                typeTensor.use { type ->
                    val inputs = mapOf(
                        "input_ids" to ids,
                        "attention_mask" to mask,
                        "token_type_ids" to type,
                    )
                    val outputs = session.run(inputs)
                    outputs.use {
                        val logits = (it[0].value as Array<FloatArray>)[0]
                        val probs = softmax(logits)
                        val best = probs.indices.maxByOrNull { i -> probs[i] } ?: 0
                        return Prediction(best, probs)
                    }
                }
            }
        }
    }

    private fun onnxTensorLong(shape: LongArray, data: IntArray): OnnxTensor {
        val lb = LongBuffer.allocate(data.size)
        for (v in data) lb.put(v.toLong())
        lb.rewind()
        return OnnxTensor.createTensor(env, lb, shape)
    }

    private fun softmax(logits: FloatArray): FloatArray {
        var max = Float.NEGATIVE_INFINITY
        for (v in logits) if (v > max) max = v
        var sum = 0.0
        val exps = FloatArray(logits.size)
        for (i in logits.indices) {
            val e = kotlin.math.exp((logits[i] - max).toDouble()).toFloat()
            exps[i] = e
            sum += e.toDouble()
        }
        for (i in exps.indices) exps[i] = (exps[i] / sum.toFloat())
        return exps
    }
}

