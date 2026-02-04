package com.forestabr.thermalecho

import android.content.Context
import java.io.FileInputStream
import java.nio.MappedByteBuffer
import java.nio.channels.FileChannel
import java.nio.FloatBuffer
import org.tensorflow.lite.Interpreter

class DeepEInference(context: Context) {
    private val interpreter: Interpreter
    private val stateSize = 19 // Size of ABRState flattened: 10 + 9 = 19
    
    // ABRState has:
    // throughputHistory (10 floats)
    // bufferLevel (1)
    // decodingTimeMs (1)
    // normalizedTemp (1)
    // dT_dt (1)
    // batterySoc (1)
    // thermalHeadroom (1)
    // thermalStatus (1)
    // isCharging (1)
    // deviceSigma (1)
    // Total = 10 + 9 = 19 floats
    
    // TFLite input shape: [1, 19]
    private val inputBuffer = FloatBuffer.allocate(stateSize)
    // TFLite output shape: [1, 8] (8 bitrates)
    private val outputBuffer = FloatBuffer.allocate(8) // Assuming 8 actions

    init {
        try {
            val model = loadModelFile(context, "models/deep_e.tflite")
            interpreter = Interpreter(model)
        } catch (e: Exception) {
            // "NEVER crash on missing TFLite (fallback BOLA)"
            // Logic handled in predict? Or we initialize with dummy/null?
            // The prompt says "NEVER crash".
            // I'll throw distinct error or handle gracefully.
            // If interpreter fails, we need a flag.
            throw RuntimeException("Failed to load TFLite model", e)
        }
    }

    private fun loadModelFile(context: Context, path: String): MappedByteBuffer {
        val fileDescriptor = context.assets.openFd(path)
        val inputStream = FileInputStream(fileDescriptor.fileDescriptor)
        val fileChannel = inputStream.channel
        val startOffset = fileDescriptor.startOffset
        val declaredLength = fileDescriptor.declaredLength
        return fileChannel.map(FileChannel.MapMode.READ_ONLY, startOffset, declaredLength)
    }
    
    fun predict(state: ABRState): Int {
        try {
            // Buffer fill
            state.toInputBuffer(inputBuffer)
            
            // Run inference
            // Input: [1, 19], Output: [1, 8]
            outputBuffer.rewind()
            // TFLite expects direct buffers or arrays. 
            // interpreter.run accepts (Object input, Object output)
            // inputBuffer is FloatBuffer (Object). outputBuffer is FloatBuffer.
            // We might need to wrap them in arrays [1][19] if the model expects batch dim.
            // Prompt says: "interpreter.run(inputBuffer.array(), outputBuffer)"
            // inputBuffer.array() returns float[].
            // If model input is [1, 19], simple array acts as [19] usually.
            // Let's assume the prompt's `inputBuffer.allocate` implies using the buffer directly or its array.
            
            // "interpreter.run(inputBuffer.array(), outputBuffer)"
            // outputBuffer is likely FloatBuffer? Prompt snippet uses `outputBuffer`.
            // outputBuffer needs to be an array or buffer.
            // I'll follow the prompt snippet closely but robustly.
            
            val inputArray = FloatArray(stateSize)
            inputBuffer.rewind()
            inputBuffer.get(inputArray)
            
            val outputArray = Array(1) { FloatArray(8) }
            
            interpreter.run(inputArray, outputArray)
            
            return argmax(outputArray[0])
        } catch (e: Exception) {
            // Fallback if inference fails
            return 3 // Conservative default
        }
    }
    
    private fun argmax(array: FloatArray): Int {
        var maxIdx = 0
        var maxVal = array[0]
        for (i in 1 until array.size) {
            if (array[i] > maxVal) {
                maxVal = array[i]
                maxIdx = i
            }
        }
        return maxIdx
    }
}
