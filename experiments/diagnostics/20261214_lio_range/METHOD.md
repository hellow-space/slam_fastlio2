# 原始点三维距离统计的计算记录

以下为本轮在工作区根目录使用的临时分析代码，按四份 SQLite 只读输入执行。先载入 ROS 2 Humble 和 ws_livox 的 setup.bash 以导入消息定义，未启动节点。输出逐包合并为 [range_stats.json](range_stats.json)。复用原有 CustomMsg 元信息、CSV 和百分位统计，仅补充 XYZ、线号、体素重心和按距离聚合，未修改验收器。时间性能结论取既有 A/B 报告，不能用这个近似点云统计替代回放。

```python
import sys,sqlite3,struct,math,json,hashlib,importlib.util
from pathlib import Path
import numpy as np
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
root=Path('/home/nvidia/fastlivo_timing')
nav=Path('/home/nvidia/MPPI_3dnavi')
spec=importlib.util.spec_from_file_location('prior',nav/'docs/analysis/indoor_imu_2026-11-12_210002/analyze.py')
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
cls=get_message('livox_ros_driver2/msg/CustomMsg')
cuts=np.array([5,6,8,10,12,15,18,20,25,30,35,40,50,60,70])
def imap(pat):
    ev=prior.timing(next(Path('.').glob(pat)) if not pat.startswith('/') else next(Path('/').glob(pat[1:])))
    fr={r['frame_id']:r for r in ev['full_cycle'] if r['status']==1}
    st={r['frame_id']:r['duration_ms'] for r in ev['state_estimation']}
    return {r['lidar_front_s']:(fr[r['frame_id']],st[r['frame_id']]) for r in ev['sync_before'] if r['frame_id'] in fr}
def data(db,pat):
    con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
    t0=con.execute("select min(timestamp) from messages").fetchone()[0]*1e-9
    tid,typ=con.execute("select id,type from topics where name='/livox/lidar'").fetchone()
    assert typ=='livox_ros_driver2/msg/CustomMsg'
    matched=imap(pat) if pat else {}
    count=0
    for (raw,) in con.execute("select data from messages where topic_id=? order by timestamp,id",(tid,)):
        d=prior.custom(raw); n=d['points']
        assert raw[:2]==bytes([0,1])
        off=4+((12+struct.unpack_from('<I',raw,12)[0]+7)//8)*8+20
        xyz=np.ndarray((n,3),'<f4',buffer=raw,offset=off+4,strides=(20,4))
        line=np.ndarray((n,),np.uint8,buffer=raw,offset=off+18,strides=(20,))
        if count in [0,50,220]:
            obj=deserialize_message(raw,cls)
            assert prior.stamp(obj.header.stamp)==d['header']
            assert np.array_equal(xyz,[[p.x,p.y,p.z] for p in obj.points])
            assert np.array_equal(line,[p.line for p in obj.points])
        count+=1
        assert np.isfinite(xyz).all()
        r2=(xyz*xyz).sum(axis=1)
        ok=(line<4)&(r2>=.4**2)
        r=np.sqrt(r2[ok]);xyz=xyz[ok]
        q=np.floor(xyz*(np.float32(1)/np.float32(.15))).astype(np.int64)
        assert np.abs(q).max()<32768
        key=(q[:,0]*65536+q[:,1])*65536+q[:,2]
        idx=np.argsort(key);k=key[idx];starts=np.r_[0,1+np.flatnonzero(np.diff(k))]
        centers=np.add.reduceat(xyz[idx],starts,axis=0,dtype=np.float64)/np.diff(np.r_[starts,len(k)])[:,None]
        rad=np.sqrt((centers**2).sum(axis=1))
        cycle,state=({},0)
        if matched:
            nearest=min(matched,key=lambda k:abs(k-d['header']))
            if abs(nearest-d['header'])<2e-6:
                cycle,state=matched.pop(nearest)
                assert cycle['input_points']==len(r)
        coarse=[]
        for z in [10,15,20]:
            keys=key[idx[starts]][rad>=z]
            x=q[idx[starts]][rad>=z]//2
            coarse.append(len(keys)-len(np.unique((x[:,0]*65536+x[:,1])*65536+x[:,2])))
        t=cycle.get('scan_end_s',d['header']+d['span'])-t0
        yield (t,len(r),len(rad),np.histogram(r,np.r_[0,cuts,np.inf])[0],np.histogram(rad,np.r_[0,cuts,np.inf])[0],r.max(),np.percentile(r,99),cycle.get('down_points',0),cycle.get('duration_ms',0),state,cycle.get('input_points',0),cycle.get('iterations',0),cycle.get('effective_points',0),r[-1],n,coarse)
    assert not matched
    con.close()
def summary(rows):
    t,n,v,b,c,m,p,a,f,s,inp,it,eff,last,raw,coarse=map(np.array,zip(*rows))
    out=dict(frames=len(n),raw=raw.mean(),kept=n.mean(),mean_occupied=v.mean(),max_m=m.max().item(),median_frame_max_m=float(np.median(m)),median_frame_p99_m=float(np.median(p)),raw_kept_bins=b.sum(axis=0).tolist(),voxel_bins=c.sum(axis=0).tolist(),end_point_above_m={str(z):int((last>z).sum()) for z in [10,15,20,25,30]},removed_pct={str(z):[round(float(100*ar[:,i+1:].sum()/ar.sum()),2) for ar in (b,c)] for i,z in enumerate(cuts)})
    out['merge_2x_pct_10_15_20']=(100*coarse.sum(axis=0)/v.sum()).tolist()
    j=f>0
    if j.any():
        out['replay']=dict(n=int(j.sum()),actual_down=a[j].mean(),mae_proxy=float(np.mean(np.abs(v[j]-a[j]))),mean_cycle=f[j].mean(),mean_state=s[j].mean(),p95_cycle=prior.stats(f[j])['p95'],over100=int((f[j]>100).sum()),iterations=it[j].mean(),effective=eff[j].mean(),equal_input=int((inp[j]==n[j]).sum()))
    return out
files=[('indoor',root/'imu_debug_20261112_210002',None),('outdoor',root/'outdoor_bags/handheld_20261115_202612','experiments/lio_runs/003/attempts/replay-candidate_outdoor_r1/001/replay/timing/*/events.csv'),('control',nav/'nav_experiment_toolkit/bags/nav_elevation/nav_elevation_timing_2026-11-23_17-46-45',None),('fault',nav/'nav_experiment_toolkit/bags/nav_elevation/nav_elevation_timing_2026-11-23_17-54-49',str(root/'replays/replay_optimized_latestbag_20261124_01/timing/*/events.csv'))]
for name,directory,pat in files:
    db=next(directory.glob('*.db3'))
    rows=list(data(db,pat))
    o={'db':str(db),'cuts_m':cuts.tolist(),'all':summary(rows)}
    if pat:
        o['after5']=summary([r for r in rows if r[0]>=5 and r[8]>0])
        o['gt80']=summary([r for r in rows if r[8]>80])
        o['gt100']=summary([r for r in rows if r[8]>100])
        o['dense']=summary([r for r in rows if r[7]>=10000])
        o['windows']={str(i):summary([r for r in rows if i<=r[0]<i+10 and r[8]>0]) for i in range(0,int(rows[-1][0]),10)}
    if name=='outdoor':o['high']=summary([r for r in rows if 40<=r[0]<100 and r[8]>0])
    print(json.dumps({name:o}),flush=True)
```
