#include "range_filter.hpp"
#include <pcl/point_cloud.h>
#include <pcl/point_types.h>
#include <iostream>
#include <limits>
#include <vector>
#include <stdexcept>

using Cloud = pcl::PointCloud<pcl::PointXYZINormal>;

static void add(Cloud &cloud, float x, float y = 0, float z = 0)
{
  pcl::PointXYZINormal p{};
  p.x=x; p.y=y; p.z=z;
  p.intensity = cloud.size();
  p.curvature = 100 + cloud.size();
  cloud.push_back(p);
}

static void check(bool ok)
{
  if (!ok) throw std::runtime_error("range filter invariant failed");
}

static void expect(const fast_livo::RangeFilter &filter, Cloud cloud, const std::vector<int> &ids)
{
  cloud.header.frame_id = "livox_frame";
  const auto height = cloud.height;
  filter.apply(cloud);
  check(cloud.size()==ids.size() && cloud.width==ids.size() && cloud.height==height);
  check(cloud.header.frame_id=="livox_frame");
  for (std::size_t i=0; i<ids.size(); ++i)
    check(cloud[i].intensity==ids[i] && cloud[i].curvature==100+ids[i]);
}

int main()
{
  fast_livo::RangeFilter filter;
  Cloud cloud;
  add(cloud, 15); add(cloud, 16); add(cloud, 14.99f); add(cloud, 18);
  add(cloud, 0, 20); add(cloud, 0, 23); add(cloud, 0, -20);
  add(cloud, 0, 0, 15); add(cloud, 0, 0, 30); add(cloud, 0, 0, -25);
  add(cloud, -20); add(cloud, -30); add(cloud, 1);
  const std::vector<int> all{0,1,2,3,4,5,6,7,8,9,10,11,12};
  expect(filter,cloud,all);
  filter.enabled=true;
  expect(filter,Cloud{},{});
  for (int repeat=0; repeat<3; ++repeat)
    expect(filter,cloud,{0,2,3,4,6,7,9,10,12});
  filter.keep_ratio=1.0;
  expect(filter,cloud,all);
  filter.keep_ratio=0.25;
  expect(filter,cloud,{0,2,4,6,7,9,10,12});
  filter.start_m=31;
  expect(filter,cloud,all);
  for (double bad : {0.,-0.1,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity()})
  {
    filter={true,bad,0.5}; check(!filter.valid()); expect(filter,cloud,all);
    filter={true,15,bad}; check(!filter.valid()); expect(filter,cloud,all);
  }
  filter={true,15,1.1}; check(!filter.valid()); expect(filter,cloud,all);
  Cloud sectors;
  // One point in each of the 36 x 36 sectors per pass, then repeat twice.
  for (int pass=0; pass<3; ++pass)
    for (int az=0; az<36; ++az)
      for (int el=0; el<36; ++el)
      {
        double a=(az*10.0+5.0)*M_PI/180.0, e=(el*5.0-87.5)*M_PI/180.0;
        double r=18.0+pass;
        add(sectors, r*std::cos(e)*std::cos(a), r*std::cos(e)*std::sin(a), r*std::sin(e));
      }
  std::vector<int> ids;
  for (int i=0; i<36*36*3; ++i) if (i/(36*36)!=1) ids.push_back(i);
  expect({true,15,0.5},sectors,ids);
  std::cout << "PASS: PCL metadata, near/boundary, 1296 directions, poles, ordering, repeatability, invalid settings, bypass\n";
}
