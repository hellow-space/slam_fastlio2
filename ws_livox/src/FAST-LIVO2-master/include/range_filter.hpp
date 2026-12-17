#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace fast_livo
{
struct RangeFilter
{
  bool enabled = false;
  double start_m = 15.0;
  double keep_ratio = 0.5;

  // Release uses -ffast-math, which can optimize away std::isfinite.
  static bool finite(double value)
  {
    std::uint64_t bits;
    static_assert(sizeof(bits) == sizeof(value), "Expected binary64");
    std::memcpy(&bits, &value, sizeof(bits));
    return ((bits >> 52) & 0x7ffU) != 0x7ffU;
  }

  bool valid() const
  {
    return finite(start_m) && start_m > 0.0 && finite(keep_ratio) && keep_ratio > 0.0 && keep_ratio <= 1.0;
  }

  // Only for the unorganized output of the scan voxel filter, in the LiDAR frame.
  // Preserve input order, all near points, and ceil(n * keep_ratio) per occupied
  // far direction. No history or RNG, so even singleton directions survive.
  template <class Cloud>
  void apply(Cloud &cloud) const
  {
    if (!enabled || !valid() || keep_ratio == 1.0 || cloud.empty()) return;

    struct Bucket { std::size_t seen = 0, kept = 0; };
    std::array<Bucket, 36 * 36> sectors{};
    constexpr double rad_to_deg = 57.29577951308232;
    const double limit2 = start_m * start_m;
    std::size_t write = 0;
    for (std::size_t read = 0; read < cloud.size(); ++read)
    {
      const auto &p = cloud.points[read];
      const double x = p.x, y = p.y, z = p.z;
      const double xy2 = x*x + y*y;
      const double d2 = xy2 + z*z;
      if (d2 >= limit2 && finite(d2))
      {
        // 10 degree azimuth x 5 degree elevation. Wrap +pi and clamp the poles.
        const int az = static_cast<int>(std::floor(std::atan2(y, x) * (rad_to_deg / 10.0))) + 18;
        const int el = static_cast<int>(std::floor(std::atan2(z, std::sqrt(xy2)) * (rad_to_deg / 5.0))) + 18;
        auto &b = sectors[std::clamp(el, 0, 35) * 36 + (az + 36) % 36];
        ++b.seen;
        if (b.kept >= b.seen * keep_ratio) continue;
        ++b.kept;
      }
      if (write != read) cloud.points[write] = p;
      ++write;
    }
    cloud.resize(write);
  }
};
} // namespace fast_livo
