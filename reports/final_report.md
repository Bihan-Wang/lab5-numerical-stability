# wav2vec Precision Reduction Analysis

## Method

We extracted word-level wav2vec representations by mean-pooling frame-level hidden states. Distances were computed with cosine distance. The float64 representation was used as the numerical reference, then the same representations were converted to float32, float16, and an 8-bit global symmetric quantisation.

## Results

| precision | storage MB | distance time s | mean intra | mean inter | inter/intra |
|---|---:|---:|---:|---:|---:|
| float64 | 4.325 | 0.0493 | 0.2104 | 0.2685 | 1.2762 |
| float32 | 3.698 | 0.0249 | 0.2104 | 0.2685 | 1.2762 |
| float16 | 1.845 | 0.0211 | 0.2104 | 0.2685 | 1.2762 |
| int8 | 0.734 | 0.0935 | 0.2108 | 0.2689 | 1.2755 |

## Interpretation

The distance structure is highly stable across precision levels. In float64, the mean intra-speaker distance is 0.2104 and the mean inter-speaker distance is 0.2685, giving an inter/intra ratio of 1.2762. The float32 result is numerically identical at the reported precision. Float16 introduces only a very small average absolute error relative to float64, while preserving the same inter/intra ordering and essentially the same ratio. The int8 quantised representation produces a larger perturbation, but the effect remains small: the ratio changes from 1.2762 to 1.2755, and inter-speaker distances remain clearly larger on average than intra-speaker distances.

## Conclusion

For this corpus subset and this wav2vec representation, reducing numerical precision mostly perturbs the distance values without fundamentally altering the geometry relevant to the speaker-variability question. The scientific conclusion is preserved: repeated productions by the same speaker are closer than productions of the same lexical item by different speakers. Float32 and float16 appear acceptable for this analysis, with float16 giving a substantial storage reduction and no meaningful change in the reported structure. The int8 quantisation is much more compact, but it introduces the largest error and should be used more cautiously, especially if downstream analyses depend on fine-grained nearest-neighbour rankings rather than aggregate intra/inter-speaker comparisons.

From an efficiency perspective, lower precision reduces storage from 4.325 MB in float64 to 1.845 MB in float16 and 0.734 MB in int8. Computation time is also competitive for float32 and float16, though int8 is not automatically fastest here because distances are computed after dequantising to floating point. Overall, low precision is acceptable for large-scale speech processing when the goal is robust aggregate analysis or deployment with limited memory, but the quantisation scheme should be validated whenever the task depends on small distance differences.
