# 05 · Local performance

Measured three sequential requests against the real Python service over loopback using `scripts/performance.py`. The test source was a synthetic two-second 854×480 video with AAC audio. Output was 360p H.264/AAC.

| Run | Upload, probe, thumbnail | Convert and verify | Transfer result |
|---|---:|---:|---:|
| 1 | 200.4 ms | 396.3 ms | 2.1 ms |
| 2 | 204.8 ms | 641.5 ms | 2.2 ms |
| 3 | 175.6 ms | 386.0 ms | 2.2 ms |
| Median | 200.4 ms | 396.3 ms | 2.2 ms |

The source was 296,721 bytes and each output was 148,092 bytes.

| Static build assets | Files | Uncompressed | Gzip |
|---|---:|---:|---:|
| Homepage HTML | 1 | 13,569 B | 3,757 B |
| All exported stylesheet bundles | 1 | 11,721 B | 3,484 B |
| All exported JavaScript bundles | 12 | 613,561 B | 190,092 B |

Totals include all exported chunks. The homepage does not necessarily load every chunk. These are short, local samples. Production throughput, concurrency under sustained load, mobile network latency and cloud egress remain unmeasured.
