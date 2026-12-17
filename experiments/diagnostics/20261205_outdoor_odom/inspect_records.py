#!/usr/bin/env python3
"""Read existing bags/CSVs only; reuse established parsers, not a benchmark evaluator.

Run after sourcing ROS Humble and ws_livox/install/setup.bash. No ROS node,
replay, runtime changes or acceptance claims. JSON goes to stdout.
"""
import bisect
from collections import Counter
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sqlite3

from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

ROOT = Path('/home/nvidia/wsnew')
NAV = Path('/home/nvidia/MPPI_3dnavi')
TIMING = Path('/home/nvidia/fastlivo_timing')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


parser_path = NAV / 'docs/analysis/indoor_imu_2026-11-12_210002/analyze.py'
summary_path = ROOT / 'ws_livox/src/FAST-LIVO2-master/scripts/summarize_timing.py'
old = load('existing_bag_analysis', parser_path)
summary = load('existing_timing_summary', summary_path)


def identity(path):
    before = path.stat()
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    after = path.stat()
    assert (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
    return dict(path=str(path), bytes=before.st_size, mtime_ns=before.st_mtime_ns,
                sha256=digest.hexdigest())


def finite_stats(rows, field, scale=1):
    return summary.stats([r[field] * scale for r in rows
                          if math.isfinite(r[field])])


def details(events, frames):
    selected = {name: [r for r in rows if int(r['frame_id']) in frames]
                for name, rows in events.items()}
    cycles = [r for r in selected.get('full_cycle', []) if r['status'] == 1]
    odom = selected.get('odom_publish', [])
    stages = {name: finite_stats(rows, 'duration_ms') for name, rows in selected.items()
              if rows and name not in ('full_cycle', 'odom_publish')}
    cycle_ms = [r['duration_ms'] for r in cycles]
    stage_map = {name: {int(r['frame_id']): r for r in rows}
                 for name, rows in selected.items()}
    peaks = []
    for c in sorted(cycles, key=lambda r: r['duration_ms'], reverse=True)[:5]:
        fid = int(c['frame_id'])
        peaks.append(dict(frame_id=fid, full_cycle_ms=c['duration_ms'],
                          down_points=c['down_points'], iterations=c['iterations'],
                          stages_ms={n: m[fid]['duration_ms'] for n, m in stage_map.items()
                                     if fid in m and n in ('state_estimation', 'process_imu',
                                         'voxel_map_update', 'map_covariance_and_update',
                                         'odom_publish', 'spin', 'sync', 'post_map_publications')}))
    return dict(frames=len(cycles), full_cycle_ms=summary.stats(cycle_ms),
                over80=sum(x > 80 for x in cycle_ms), over100=sum(x > 100 for x in cycle_ms),
                odom_publish_ms=finite_stats(odom, 'duration_ms'),
                state_age_ms=summary.stats([1000*(r['ros_s']-r['scan_end_s']) for r in odom]),
                first_last_age_ms=[odom[i]['age_s']*1000 for i in (0, -1)] if odom else [],
                lidar_queue=finite_stats(cycles, 'lidar_q'),
                sync_before_lidar_queue=finite_stats(selected.get('sync_before', []), 'lidar_q'),
                down_points=finite_stats(cycles, 'down_points'),
                effective_points=finite_stats(cycles, 'effective_points'),
                iterations=finite_stats(cycles, 'iterations'), stages_ms=stages,
                duration_units={n: ('sum_ms_per_wait_window' if n in ('wait_spin', 'wait_sync', 'wait_sleep')
                                   else 'ms_per_record') for n in stages},
                wait_reason_counts=dict(Counter({str(int(r['status'])): sum(
                    s['count'] for s in selected.get('wait_reason', []) if s['status'] == r['status'])
                    for r in selected.get('wait_reason', [])})), slowest=peaks)


def inspect_bag(label, bagdir, csvpath):
    dbs = sorted(bagdir.glob('*.db3'))
    assert len(dbs) == 1
    con = sqlite3.connect(dbs[0].as_uri()+'?mode=ro', uri=True)
    check = con.execute('PRAGMA quick_check').fetchall()
    assert check == [('ok',)]
    topics = dict((n, (i, t)) for i, n, t in con.execute('SELECT id,name,type FROM topics'))
    counts = dict(con.execute('SELECT t.name,count(*) FROM messages m JOIN topics t ON t.id=m.topic_id GROUP BY t.name'))
    lo, hi = con.execute('SELECT min(timestamp)*1e-9,max(timestamp)*1e-9 FROM messages').fetchone()
    events = old.timing(csvpath)
    out = dict(bag=identity(dbs[0]), csv=identity(csvpath), quick_check='ok',
               bag_start_s=lo, bag_end_s=hi, duration_s=hi-lo, topic_counts=counts,
               streams={}, matching={}, warning_templates={}, tf_creations=len(events.get('tf_broadcaster_create', [])))
    matches = {}
    for name, event in [('/aft_mapped_to_init', 'odom_publish'), ('/livox/imu', 'imu_callback'),
                        ('/livox/lidar', 'lidar_callback')]:
        tid, typ = topics[name]
        cls = get_message(typ)
        callbacks = sorted(events[event], key=lambda r: r['raw_stamp_s'])
        stamps = [r['raw_stamp_s'] for r in callbacks]
        pairs, rows, errors = [], [], []
        for k, (ns, raw) in enumerate(con.execute('SELECT timestamp,data FROM messages WHERE topic_id=? ORDER BY timestamp,id', (tid,))):
            if name == '/livox/lidar':
                row = old.custom(raw)
                if k < 3:
                    message = deserialize_message(raw, cls)
                    assert abs(old.stamp(message.header.stamp)-row['header']) < 1e-6
                    assert len(message.points) == row['points']
                    assert abs(max(p.offset_time for p in message.points)*1e-9-row['span']) < 1e-12
            else:
                message = deserialize_message(raw, cls)
                row = dict(header=old.stamp(message.header.stamp))
            row['arrival'] = ns*1e-9
            rows.append(row)
            idx = bisect.bisect_left(stamps, row['header'])
            opts = [j for j in (idx-1, idx) if 0 <= j < len(stamps)]
            j = min(opts, key=lambda j: abs(stamps[j]-row['header']))
            error = abs(stamps[j]-row['header'])
            if error <= 2e-6:
                pairs.append(callbacks[j])
                errors.append(error*1e6)
        out['streams'][name] = old.stream_summary(rows)
        out['matching'][name] = dict(matched=len(pairs), messages=len(rows),
                                     max_error_us=max(errors, default=None),
                                     callback_age_ms=finite_stats(pairs, 'header_age_s', 1000),
                                     statuses=dict(Counter(int(r['status']) for r in pairs)))
        if name == '/livox/lidar':
            out['streams'][name]['recorder_scan_end_age_ms'] = summary.stats([
                (r['arrival']-r['header']-r['span'])*1000 for r in rows])
        matches[event] = pairs
    if '/rosout' in topics:
        tid, typ = topics['/rosout']
        cls = get_message(typ)
        warnings = Counter()
        for (raw,) in con.execute('SELECT data FROM messages WHERE topic_id=?', (tid,)):
            m = deserialize_message(raw, cls)
            if m.level >= 30:
                warnings[(m.name, m.msg.split(':')[0])] += 1
        out['warning_templates'] = {str(k): v for k,v in warnings.most_common(12)}
    con.close()
    frames = {int(r['frame_id']) for r in matches['odom_publish']}
    out['matched_frames'] = details(events, frames)
    # Publication-time windows, not source-scan A/B benchmark windows.
    out['publication_windows'] = {}
    for a in range(0, math.ceil(hi-lo), 30):
        fids = {int(r['frame_id']) for r in matches['odom_publish'] if lo+a <= r['ros_s'] < lo+a+30}
        out['publication_windows'][f'{a}-{a+30}s'] = details(events, fids)
    return out


def main():
    cases = {
        '174645': ('nav_elevation_timing_2026-11-23_17-46-45', 'session_20261123_174350.xF7B2a/run_1795427034681921634_39694/events.csv'),
        '175449': ('nav_elevation_timing_2026-11-23_17-54-49', 'session_20261123_175350.WB7q8F/run_1795427635216454120_45922/events.csv'),
    }
    output = dict(method='Existing parser and nearest-rank statistics; read-only historical diagnosis, not A/B acceptance.',
                  analysis_script=identity(Path(__file__)), parser=identity(parser_path), summarizer=identity(summary_path), cases={})
    for label, (bag, csv) in cases.items():
        output['cases'][label] = inspect_bag(label, NAV/'nav_experiment_toolkit/bags/nav_elevation'/bag, TIMING/csv)
    replay = TIMING/'replays/replay_optimized_latestbag_20261124_01/timing/run_1795517749021432267_68450/events.csv'
    events = old.timing(replay)
    fids = {int(r['frame_id']) for r in events['full_cycle'] if r['status'] == 1}
    output['replay'] = dict(csv=identity(replay), frames=details(events, fids),
                            limitation='Isolated historical replay, no full navigation stack; sim clock freezes after EOF.')
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
