# 2026-12-05 室外里程计超时：历史原始数据复核

结论：在11月23日 `17-54-49` 故障记录中，主要瓶颈已定位到 `VoxelMapManager::StateEstimation()` 整体，而非IMU积分或odom/TF发送。它平均99.08ms，占成功处理周期的79.25%；地图协方差及更新另占12.72ms。完整处理平均125.01ms超过10Hz输入的100ms周期，叠加回调消费及同步等待后输出周期平均136.77ms，队列持续增长。现有记录无法再把状态估计细分为匹配、雅可比、求解、日志或CPU调度占比。

本轮仅读取已有bag、CSV、脚本、源码与历史报告；新增分析和交接资料，没有修改运行源码/参数/TF，没有构建、启动ROS节点、回放或操作机器狗。这是历史故障诊断，不是新方案A/B验收。

## 证据与口径

- 工作分支 `feature/lio-next-change`，源码HEAD `bcc31ec`；累计001＋002＋003及30° TF标定保持原样。
- bag根目录：`/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/bags/nav_elevation/`。
- 正常对照：`nav_elevation_timing_2026-11-23_17-46-45`，92.241s；CSV `/home/nvidia/fastlivo_timing/session_20261123_174350.xF7B2a/run_1795427034681921634_39694/events.csv`。
- 故障样本：`nav_elevation_timing_2026-11-23_17-54-49`，171.315s；CSV `/home/nvidia/fastlivo_timing/session_20261123_175350.WB7q8F/run_1795427635216454120_45922/events.csv`。
- 两个SQLite文件均以 `mode=ro` 打开，`quick_check=ok`。bag/CSV SHA256、文件大小、mtime和统计保存在 [records.json](records.json)。统计复用导航项目已有 `analyze.py` 的CSV/CDR解析与本包 `summarize_timing.py` 的nearest-rank函数；新增脚本仅做历史数据关联，不是benchmark验收器，不更改既有评估逻辑。
- odom按实际header与CSV `odom_publish.raw_stamp_s` 匹配，误差阈值2µs，实测最大0.239µs。对应成功帧 `full_cycle.status=1`。两包分别匹配924/924、1252/1252条odom；不是简单截取CSV的ROS时间窗口。
- 原始LiDAR分别匹配923/923、1712/1712帧，并对每包前三帧用ROS反序列化交叉核验点数、header及扫描跨度。IMU匹配18454/18454和26013/34247条；故障包其余8234条未在该CSV中匹配，原因不能凭此判为DDS丢包。
- 状态年龄为 `1000*(odom_publish.ros_s-scan_end_s)` ms。原始IMU/LiDAR时间推进及到录包器年龄支持共享时间域；没有用今天的墙钟减历史stamp。
- 正常对照不在本轮重新认定室内外标签。明确的室内手持样本另见 `/home/nvidia/MPPI_3dnavi/docs/analysis/indoor_imu_2026-11-12_210002/README.md`：262帧状态估计平均39.71ms，但它是更早版本，不能当同版本严格室内/室外配对。

## 同一批实际录到的成功帧

| 指标 | 正常对照17-46-45 | 故障17-54-49 |
|---|---:|---:|
| 成功帧数 | 924 | 1252 |
| LiDAR输入 / odom输出（bag接收时间） | 10.004 / 10.008Hz | 10.000 / 7.312Hz |
| 完整周期mean / p50 / p95 / max | 68.05 / 67.42 / 85.75 / 100.04ms | 125.01 / 125.08 / 148.23 / 179.20ms |
| >80ms | 104/924（11.26%） | 1252/1252（100%） |
| >100ms | 1/924（0.11%） | 1201/1252（95.93%） |
| frame_period mean / p50 / p95 / max | 100.02 / 100.09 / 121.65 / 146.77ms | 136.77 / 136.55 / 162.14 / 200.08ms |
| 状态年龄p50 / p95 / max | 91.73 / 114.08 / 145.53ms | 34.90 / 55.62 / 57.76s |
| 首末状态年龄 | 106.16 → 92.41ms | 11.79 → 57.76s |
| 完整周期结束LiDAR队列max | 0 | 576帧 |
| 同步前LiDAR队列max（含将取走的一帧） | 1 | 577帧 |
| 降采样点数mean | 7389 | 12518 |
| 有效匹配点数mean | 6831 | 12156 |
| 实际迭代次数mean / max | 4.63 / 5 | 4.74 / 5 |

| 阶段 | 正常mean | 故障mean | 故障p95 | 故障max |
|---|---:|---:|---:|---:|
| 成功轮spin | 3.20 | 0.21 | 0.43 | 4.85 |
| 成功轮sync | 0.036 | 0.017 | 0.016 | 1.40 |
| IMU处理 | 2.81 | 2.81 | 4.76 | 16.28 |
| 降采样 | 1.52 | 2.06 | 3.67 | 12.23 |
| StateEstimation | 48.89 | 99.08 | 120.46 | 146.38 |
| 地图协方差及更新（包含下一行） | 4.52 | 12.72 | 18.46 | 34.04 |
| 单独体素地图更新 | 2.57 | 9.54 | 14.74 | 31.57 |
| odom/TF发布 | 0.73 | 0.85 | 2.62 | 11.06 |
| 地图后发布组（包含下一行） | 4.46 | 4.78 | 10.19 | 19.84 |
| Path调用（含快速返回） | 0.33 | 0.26 | 1.86 | 15.55 |

阶段表单位ms，均为steady墙钟耗时，含被调度出去的时间，不等于CPU净计算。父子计时不可重复相加。两场计时会话各只创建一次TF广播器，未复现每帧创建广播器的旧问题；当前Path也已有上限与降频，不是新的优化方向。

最慢成功帧1439：179.20ms，其中状态估计133.28ms、地图协方差及更新21.47ms、地图后发布16.10ms、IMU3.25ms、odom/TF0.41ms。它直接支持状态估计主导，而非odom发送卡住。

## 为什么会从单帧超预算变成几十秒落后

`LIVMapper.cpp:721` 的 `spin_some()` 与后续 `sync_packages()`、`processImu()`、`stateEstimationAndMapping()` 在同一主循环串行执行（779、786行）。计算阶段不能同时由这个循环持续执行输入回调。

原始输入正常推进：故障包IMU约200.01Hz，到录包器年龄p50/p95/max为0.48/3.41/20.96ms；LiDAR约10Hz，到录包器距扫描末尾平均27.10ms。定位中却出现数十秒IMU回调年龄和明确的LiDAR历史队列。这支持定位消费链路落后，不能把IMU内部队列短误判为接收路径无积压。

故障包所匹配成功帧之前记录的同步失败均为 `wait_reason=5`，累计23788次：`LIVMapper.cpp:1255` 等待已进入回调的IMU时间覆盖当前队首扫描末尾。对应 `sync_wait` 平均11.96ms（含失败期间的spin及睡眠）；`wait_spin` 窗口累计平均9.82ms，`wait_sleep` 窗口累计平均1.86ms。这些不是每次sync调用耗时，也不是IMU积分耗时。成功轮spin仅0.21ms不能代表消费输入的全部成本。

因此：高点数/地图负载相关的状态估计超预算 → 处理及回调消费速度不足 → LiDAR排队、IMU进入回调滞后 → 旧扫描等待旧IMU覆盖 → 平均约136.77ms才完成下一帧。10Hz输入但7.31Hz消费，每秒约积压2.69帧；171s内状态年龄约增加46s，与实测同数量级。bag开始时已经落后11.79s，不能把全部57.76s算作录包窗口内新形成的延迟。

`handleLIO()` 在549行先发布odom，566行后才更新地图：地图更新计入整帧吞吐并延迟后续帧，不能把发布后的耗时全归进本帧odom发布前年龄。

降采样点数及有效匹配数显著增加，而迭代次数并未暴涨。这是工作量相关证据，不足以单独证明室外几何退化、矩阵病态或某一种残差搜索是根因。CPU频率、温度及其他进程占用的历史配套记录仍缺失。

## “超时”和版本的边界

odom/TF仍以发布时 `now()` 打戳（`LIVMapper.cpp:1646`），故障包odom到录包器header年龄p50仅1.16ms，但对应扫描已旧数十秒。header新鲜和平均Hz无法证明位姿新鲜。

故障包接收端odom间隔最大199.53ms，而CSV `frame_period` 最大200.08ms：两者端点不同，不得混用。现有证据证明持续处理超预算和观测积压；未拿到用户所说具体超时告警的节点、原文、时间及阈值，不能将其等同于某个Nav2 TF阈值，或声称已证明>200ms断流。转圈原因也不由这一次诊断唯一解释。

当前源码并非故障录制时安装。导航项目提交 `a73210e` 前的计时脚本指向 `/home/nvidia/.cache/fastlivo_timing_install/on`；该二进制现存mtime为11月15日，安装配置 `filter_size_surf=0.1`。当前独立安装为 `on_optimized_0b4da33`，已登记001残差去锁、002关闭高频日志、003八线程、`filter_size_surf=0.15`。旧运行没有完整二进制SHA/依赖/动态参数冻结，因此旧安装现状与脚本支持历史来源，仍不能替代完整运行身份合同。

11月24日已经对同一 `17-54-49` 原始输入做过隔离回放，本轮仅复算已有CSV：1709成功帧，完整周期mean/p50/p95/max为60.82/65.64/74.30/147.38ms，>80为21/1709，>100为8/1709；StateEstimation平均42.16ms，最大103.83ms；LiDAR周期结束队列始终0，状态年龄p50/p95/max为82.09/102.75/195.86ms（尾部/clock冻结仍不能代替下游延迟）。原报告的60.72ms使用不同总体，本报告明确只取status=1成功帧。

历史回放报告：`/home/nvidia/fastlivo_timing/replays/replay_optimized_latestbag_20261124_01/REPORT.md`；实际二进制SHA256 `3f814b123da7460e23efcfa61b52782ebaebc8de5870ee4a79f52c46ae2f8701` 本轮核对与BUILD_ID一致。回放仅运行定位和observer，没有高程图/导航，且旧运行与回放存在参数及代码多项差异。不能把7.31→10Hz全部归因于某一个补丁，也不能宣布当前实车全栈问题已修复或精度不退化。

## 与Antigravity协商及下一步

通过 [orca-cli 技能](/home/nvidia/.agents/skills/orca-cli/SKILL.md) 向导航项目既有Antigravity会话 `202b14ed-3ee0-4e7a-ac98-455dec10a6f8` 发送只读复核，问题消息 `msg_de4adc7c3b41`，实际返回 `msg_cbaa35d7f0cf`；主控边界修正回复 `msg_06b58044b537`。

双方一致：状态估计整体主导，串行回调与IMU覆盖等待放大积压；内部子阶段计时不足；隔离回放不能替代实车全栈证据。Antigravity按CSV ROS时间窗口得到1253/923帧，主控按bag实际odom消息匹配得到1252/924帧，最终采用后者。主控同时纠正“迭代恒为5”为“p50/p95/max为5，但均值约4.74”，并保留版本身份及因果归因的限制。

最小可证伪假设：当前版本的残余长帧仍主要来自StateEstimation内部随点数扩大的工作，而非IMU积分或发送路径。下一步若获具体修改/实验授权，优先细分 `voxel_map.cpp` 的循环前点协方差预计算（381行）、每轮点变换/协方差（410行）、`BuildResidualListOMP`（430行）、雅可比/权重（440行）及求解/状态更新（499行），关联实际点数、迭代和CPU负载；若其他阶段解释主要长尾则否证。不得先改滤波精度、丢帧、队列或时间戳掩盖积压。

判定：历史故障的阶段级瓶颈已确认；StateEstimation内部根因、具体下游超时触发及当前优化版实车全栈实时性均为missing/RETEST。本轮无新增A/B实验、无APE/RPE真值、无下游接收延迟和DDS丢包率测量。

复算准确命令（仅离线读文件，不启动ROS）：

```bash
cd /home/nvidia/wsnew
source /opt/ros/humble/setup.bash
source /home/nvidia/wsnew/ws_livox/install/setup.bash
PYTHONDONTWRITEBYTECODE=1 python3 -B experiments/diagnostics/20261205_outdoor_odom/inspect_records.py > experiments/diagnostics/20261205_outdoor_odom/records.json
```

## 当前配置是否适合上实机（2026-12-05追加只读核对）

判断：已有证据支持进入受控的定位/全栈负载实机验证；室外自主导航验收仍为RETEST。本判断不是执行授权，本轮未启动节点或机器人。

- 优化安装的binary/config/launch三项SHA256均与BUILD_ID匹配；配置和launch与当前源码逐字节相同。保留构建源码中的 `LIVMapper.cpp`、`voxel_map.cpp`、`LIVMapper.h`、`CMakeLists.txt` 与当前源码相同。实际编译flags为 `MP_PROC_NUM=8`、诊断ON，`filter_size_surf=0.15`、`use_sim_time=false`。ROS overlay环境下ldd没有未解析依赖；仍同时加载OpenCV4.10/4.5，既有隔离回放成功不能扩大为全栈兼容性保证。
- **普通入口与计时入口实际程序不同。** `start_all_height_jump.sh` → `lib/start_height_stack.bash` → `start&close_script/start_livo.sh` 只选择正常overlay。ament查询正常prefix为 `/home/nvidia/wsnew/ws_livox/install/fast_livo`，二进制为build目录的链接，哈希不等于优化安装；该build的flags仍为 `MP_PROC_NUM=4`、无诊断宏。正常安装的YAML和launch则链接当前源码，已经是0.15与30°，不能因参数更新就认定二进制也更新。
- `start_all_height_jump_timing.sh` 明确选择并校验 `on_optimized_0b4da33`，ament路径查询与此一致。后续如验证八线程累计优化，应使用这个已核验入口对应的安装；本轮没有执行该启动脚本，也没有修改普通入口。
- 30°静态TF的逆变换数值与声明的0.535/0.310m平移一致，平移闭合误差约1.85e-13m；TF连接未改。数学闭合不证明实际安装尺寸、姿态或机器人base_link标定正确。
- 尚未验证的实际条件：高程/导航并发负载下源扫描年龄与队列是否持续稳定、0.15m降采样后的实际定位质量、室外持续左绕及主odom速度反馈为零的影响。自主导航还须确认本次现场地图/初始化/有效参数；本轮未选择或冻结导航地图，不给导航运动放行结论。
- 建议后续验证顺序为静止/低速遥控定位 → 启用全栈负载但不下发自主目标 → 核对同一扫描口径的mean/p95、>80/>100、状态年龄趋势与队列 → 再评估短距离自主导航。全程保留原始LiDAR/IMU、odom/TF、CSV和CPU负载，保持人工接管。停止条件是状态年龄/队列持续增长、位姿明显跳变或出现既有超时/非预期转向；这些是后续计划建议，尚未执行。
