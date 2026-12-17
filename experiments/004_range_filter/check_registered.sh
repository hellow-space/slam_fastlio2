#!/usr/bin/env bash
# Supplemental geometry check. Read saved poses/clouds without starting ROS nodes.
set -eo pipefail
cd "$(dirname "$0")/../.."
D=$PWD/experiments/004_range_filter
tmp=$(mktemp -d);trap 'unlink "$tmp/check.cpp"; if test -f "$tmp/check"; then unlink "$tmp/check"; fi; rmdir "$tmp"' EXIT
cd ws_livox/src/FAST-LIVO2-master
cat > "$tmp/check.cpp" <<'EOF'
#include "range_filter.hpp"
#include <pcl/filters/voxel_grid.h>
#include <pcl/point_types.h>
#include <iostream>
#include <cassert>
#include <cstdio>
using P=pcl::PointXYZINormal;
using Cloud=pcl::PointCloud<P>;
int main() {
  fast_livo::RangeFilter filter{true,15,0.5};
  pcl::VoxelGrid<P> grid;
  grid.setLeafSize(0.15f,0.15f,0.15f);
  unsigned n=0,frames=0,near=0,before=0,after=0,input=0;
  while (fread(&n,4,1,stdin)==1) {
    Cloud::Ptr dense(new Cloud);
    dense->resize(n);
    for(auto &p:*dense) { float v[3];assert(fread(v,sizeof(float),3,stdin)==3);p.x=v[0];p.y=v[1];p.z=v[2]; }
    grid.setInputCloud(dense);
    Cloud c;grid.filter(c);
    for(unsigned j=0;j<c.size();++j)c[j].intensity=j;
    auto orig=c;
    filter.apply(c); ++frames; input+=dense->size();before+=orig.size();after+=c.size();
    unsigned k=0;
    for(unsigned j=0;j<orig.size();++j) {
      const auto &p=orig[j];
      if(k<c.size() && c[k].intensity==j){
        assert(p.x==c[k].x && p.y==c[k].y && p.z==c[k].z);
        ++k;
      } else assert(double(p.x)*p.x+double(p.y)*p.y+double(p.z)*p.z>=225.);
      if (double(p.x)*p.x+double(p.y)*p.y+double(p.z)*p.z<225.) ++near;
    }
    assert(k==c.size() && c.width==k && c.height==1);
  }
  assert(frames==139);
  std::cout << "Offline reconstruction from 2026-12-16 15:28:16 registered clouds, PCL VoxelGrid 0.15 m, not raw replay\n"
            << "frames="<<frames<<" dense="<<input<<" candidates="<<before<<" kept="<<after<<" near="<<near<<" near_dropped=0\n"
            << "mean_before="<<double(before)/frames<<" mean_after="<<double(after)/frames<<" reduction_percent="<<100.*(before-after)/before<<"\n";
}
EOF
c++ -std=c++17 -O3 -mcpu=native -ffast-math -Iinclude -isystem /usr/include/eigen3 -isystem /usr/include/pcl-1.12 "$tmp/check.cpp" -lpcl_filters -lpcl_common -o "$tmp/check"
(
source /opt/ros/humble/setup.bash
OPENBLAS_NUM_THREADS=1 python3 -B - <<'PY'
import sys, struct
from pathlib import Path
import sqlite3, numpy as np,yaml
from rclpy.serialization import deserialize_message
from nav_msgs.msg import Odometry
from sensor_msgs.msg import PointCloud2
from scipy.spatial.transform import Rotation
f=next(Path('/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/bags/nav_elevation/nav_height_obstacle_2026-12-16_15-28-16').glob('*.db3'))
db=sqlite3.connect(f.as_uri()+'?mode=ro&immutable=1',uri=True)
def msgs(name,typ):
 for d, in db.execute('select data from messages where topic_id=(select id from topics where name=?) order by timestamp',(name,)):
  m=deserialize_message(d,typ)
  assert m.header.frame_id=='camera_init'
  yield m.header.stamp.sec*10**9+m.header.stamp.nanosec,m
od=list(msgs('/aft_mapped_to_init',Odometry))
t=np.array([i for i,_ in od])
cal=yaml.safe_load(open('config/nav_test.yaml'))['/**']['ros__parameters']['extrin_calib']
assert np.allclose(np.array(cal['extrinsic_R']).reshape(3,3),np.eye(3))
dd=[]
for tc,m in msgs('/cloud_registered',PointCloud2):
 j=np.argmin(abs(t-tc)); dd.append((j,(tc-t[j])*1e-6))
 pose=od[j][1].pose.pose; p=pose.position;q=pose.orientation
 R=Rotation.from_quat([q.x,q.y,q.z,q.w]).as_matrix()
 assert [field.offset for field in m.fields[:3]]==[0,4,8] and not m.is_bigendian and m.height==1
 xyz=np.ndarray((m.width,3),dtype='<f4',buffer=m.data,strides=(m.point_step,4))
 x=(xyz-[p.x,p.y,p.z])@R-cal['extrinsic_T']
 assert np.isfinite(x).all()
 sys.stdout.buffer.write(struct.pack('<I',len(x))+x.astype('<f4').tobytes())
assert len(od)==len(dd)==139 and [i for i,j in dd]==list(range(len(od)))
PY
) | "$tmp/check" | tee "$D/registered_cloud_check.log"
date
