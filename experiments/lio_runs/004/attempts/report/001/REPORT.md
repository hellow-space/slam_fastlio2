# FAST-LIVO2 offline A/B report

**RETEST**

- Outdoor high-load mean ≤80 ms **PASS**
- Outdoor high-load p95 ≤80 ms **PASS**
- Repeatability **unverified**
- Bag input hashes **verified by pipeline**
- Absolute trajectory accuracy **missing** (independent ground truth unavailable).
- At 10 Hz the expected input interval is 100 ms. Mean processing time does not predict output rate.
- The 197 ms historical measurement and the 145 ms observation use different conditions.
- State age uses the successful scan end. The odometry header and the corresponding camera_init → aft_mapped TF retain the node clock and matching poses.

## Evidence and decision

- outdoor pair 1: initialization IMU acceptance fingerprints differ
- outdoor pair 2: initialization IMU acceptance fingerprints differ
- outdoor: baseline initialization differs between repeats
- outdoor pair 1: paired_pose_max_m (paired) exceeds the frozen regression limit
- outdoor pair 1: paired_quaternion_component_max (paired) exceeds the frozen regression limit
- outdoor pair 2: paired_pose_max_m (paired) exceeds the frozen regression limit
- outdoor pair 2: paired_quaternion_component_max (paired) exceeds the frozen regression limit

## outdoor pair 1

| Window | Variant | Mean ms | p50 ms | p95 ms | Max ms | >80 ms | >100 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| all_after_5s | baseline | 44.635735672 | 35.692510000 | 70.929769000 | 98.768593000 | 9/1188 (0.76%) | 0/1188 (0.00%) |
| all_after_5s | candidate | 42.273023172 | 34.994910000 | 65.123567000 | 98.054364000 | 9/1188 (0.76%) | 0/1188 (0.00%) |
| high_load_40_100s | baseline | 57.554497658 | 64.490085000 | 72.267738000 | 98.768593000 | 9/600 (1.50%) | 0/600 (0.00%) |
| high_load_40_100s | candidate | 53.429674763 | 59.650313000 | 66.937440000 | 98.054364000 | 9/600 (1.50%) | 0/600 (0.00%) |

- baseline startup IMU status -2 count 7, first accepted raw stamp 1794745573.3904438, first 16 accepted stamps SHA-256 `24f3bb72b815e95d144801043a04b150dd2b6fab81a40a9f7606efcf1b332a63`.
- candidate startup IMU status -2 count 8, first accepted raw stamp 1794745573.3930185, first 16 accepted stamps SHA-256 `a88556e9d1817f8d95111cc8f09c00c5d2090c65f59d41799e1aac18502e1fe7`.

Per-window state age, steady-mapped age, output interval, queues and paired pose difference are in metrics.csv and comparison.json. The comparison also records TF parity, raw scan audits and evaluator hashes.

## outdoor pair 2

| Window | Variant | Mean ms | p50 ms | p95 ms | Max ms | >80 ms | >100 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| all_after_5s | baseline | 45.058925971 | 36.161097000 | 70.395543000 | 91.506276000 | 7/1188 (0.59%) | 0/1188 (0.00%) |
| all_after_5s | candidate | 42.195789104 | 35.098687000 | 65.488184000 | 97.053848000 | 6/1188 (0.51%) | 0/1188 (0.00%) |
| high_load_40_100s | baseline | 57.330605687 | 64.305631000 | 73.172487000 | 91.506276000 | 7/600 (1.17%) | 0/600 (0.00%) |
| high_load_40_100s | candidate | 53.414416675 | 59.582480000 | 67.589723000 | 97.053848000 | 6/600 (1.00%) | 0/600 (0.00%) |

- baseline startup IMU status -2 count 6, first accepted raw stamp 1794745573.3851538, first 16 accepted stamps SHA-256 `788b1d27d5850a33da1a99859df26cfbe418e9f5235f2c106061ce1aecdac99c`.
- candidate startup IMU status -2 count 8, first accepted raw stamp 1794745573.3930185, first 16 accepted stamps SHA-256 `a88556e9d1817f8d95111cc8f09c00c5d2090c65f59d41799e1aac18502e1fe7`.

Per-window state age, steady-mapped age, output interval, queues and paired pose difference are in metrics.csv and comparison.json. The comparison also records TF parity, raw scan audits and evaluator hashes.

