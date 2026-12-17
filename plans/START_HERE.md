# 新话题先读：FAST-LIVO2 当前状态与固定测试流程

更新：2026-12-16。先读根目录 `AGENTS.md`，再读本文。本文用于接续项目；当前文件与Git状态变化时，以核对后的实际状态为准。

## 当前项目与进度

- 2026-12-16 用户要求部署 004，标准定位程序已重编并启用 15 m 分级抽稀（每区保留约半），SHA256 前缀 cf7cb851fcd8。保留 001＋002＋003、8 线程、15 cm、30° TF、两路点云和原控制面板。[备份与回退](/home/nvidia/.local/state/fastlivo/backups/pre-004-20261216-165037-74dW/README.md)及[隔离启停核验](/home/nvidia/.local/state/fastlivo/backups/pre-004-20261216-165037-74dW/verification.log)。未接传感器或底盘。此前两组回放仍为 RETEST，103.944 s 约 9 cm 轨迹差待复核。下条为部署前记录。

- 2026-12-16 [004 分级抽稀实现与两组验证](../experiments/004_range_filter/README.md)已完成，判定 RETEST。源码和 YAML 新增开关，默认关闭。正式程序仍为 001＋002＋003、8 线程、15 cm、30° TF。高负载完整处理 P95 从 72.27/73.17 降到 66.94/67.59 ms。两组 IMU 初始化不一致，103.944 s 两版位置差峰值约 9 cm。未部署或操作实机。

- 2026-12-16 核对[定位与发布分流](../ws_livox/src/FAST-LIVO2-master/src/LIVMapper.cpp#L582)和[高程图订阅](/home/nvidia/elevation_map/src/elevation_mapping_cupy/elevation_mapping_cupy/config/setups/raw/elevation.yaml#L11)。建议 004 首轮保留 /cloud_effected 及稠密 /cloud_registered，仅在 15 cm 降采样后对 ≥15 m 的定位候选点分方向抽稀。需核对轨迹、状态年龄、队列和高程图对齐。保留 001＋002＋003，本轮仅讨论。

- 2026-12-16 对[当天 15:28 室外包](/home/nvidia/Documents/MPPI-20261216-152816/run_manifest.json)做离线点数估算。按最近发布时戳一一配对 139 帧 /cloud_registered 与 /aft_mapped_to_init，按[发布变换](../ws_livox/src/FAST-LIVO2-master/src/LIVMapper.cpp#L941)逆变换并按三维网格重算重心。15/18/20 cm 时平均候选点 11169/10355/9857，5 m 内 1553/1242/1082，15 m 外 3305/3249/3206。按[004](latency_schemes.md#004-距离与方向分布复核2026-12-15只读)在 15 cm 后仅对 ≥15 m 各方向保留约半，估算降至 9563。该包在重编前录制，非耗时或精度验证。保留 001＋002＋003、8 线程、15 cm 与 30° TF，未改 YAML，未回放。

- 2026-12-16 按用户要求[备份正式程序](/home/nvidia/.local/state/fastlivo/backups/before-rebuild-20261216-155503-Tvnz/README.md)并重编 fast_livo。保留 feature/lio-next-change @ bcc31ec 当前源码 001＋002＋003、15 cm 与 30° TF。正式 Release 使用 8 线程，详细计时关闭，程序 SHA256 前缀从 700b0cfd8643 更新为 8818cfe9e058。[安装路径、依赖与面板校验](/home/nvidia/.local/state/fastlivo/backups/before-rebuild-20261216-155503-Tvnz/verification.log)通过，面板未改。新旧程序均加载 OpenCV 4.5 和 4.10。未回放或启动实机，室外积压改善待测。

- 2026-12-15 [004 距离与方向复核](latency_schemes.md#004-距离与方向分布复核2026-12-15只读)已按两份原始包和历史成功帧做只读估算。当前 nav_test 缺少本帧匹配最大距离参数。15 m 外分方向保留约半，估算候选点减少 11.10% 和 15.45%。面板 standard 关联普通安装的编译标志为 4 线程，独立 8 线程[历史实验](../experiments/lio_runs/003/REPORT.md)仍为 RETEST。保留 001＋002＋003 源码、15 cm 与 30° TF。未更改运行配置、编译或回放。

- 2026-12-15 只读核对 FAST-LIVO2 初始化。当前 nav_test 的 IMU 初始化按 IMU 样本计数，阈值 30，在同步批结束检查。初始位姿为单位旋转、零平移，重力由平均比力估计，未额外旋平 camera_init。见[初始状态](../ws_livox/src/FAST-LIVO2-master/include/common_lib.h#L130)、[IMU 初始化](../ws_livox/src/FAST-LIVO2-master/src/IMU_Processing.cpp#L107)及[初始体素地图](../ws_livox/src/FAST-LIVO2-master/src/LIVMapper.cpp#L498)。未运行 ROS 或实验，保留 001＋002＋003、15 cm 和 30° TF。

- 2026-12-15 [从雷达到 HeightObstacle 的交互示意](elevation_lab.html)与[预览](elevation_lab.png)。核对 FAST-LIVO2 注册点云、[重力与高度基准](/home/nvidia/MPPI_3dnavi/src/fishbot_navigation2/nodes/initial_pose_alignment.py#L61)、[高程中心与发布](/home/nvidia/elevation_map/src/elevation_mapping_cupy/elevation_mapping_cupy/elevation_mapping_cupy/elevation_mapping.py#L193)、[邻域高差](/home/nvidia/MPPI_3dnavi/src/height_obstacle_layer/include/height_obstacle_layer/height_difference.hpp#L17)及[历史数据](/home/nvidia/MPPI_3dnavi/docs/analysis/body_height_stability/report.md#L67)。Firefox 离线页面 99 次示例断言通过。5/25 cm、台阶和局部误差为教学示例，未核验运行容器或实机，未改运行代码、未跑 LIO 实验。保留 001＋002＋003、15 cm 和 30° TF。

- 2026-12-15 [站稳与启动顺序图](standing_navigation.png)及[交互示意](standing_navigation.html)。建议先站稳再启动 52 域导航，避免 IMU 初始化与起身重叠。若已低姿态静止启动，等 FAST-LIVO2 初始化完成再起身。站稳静止至少约 1 秒后首次设置 RViz 位姿，核对 Initial pose accepted。以[当前初始定位实现](/home/nvidia/MPPI_3dnavi/src/fishbot_navigation2/nodes/initial_pose_alignment.py#L61)为准，再次点击保留首次高度和重力基准。[历史高度数据](/home/nvidia/MPPI_3dnavi/docs/analysis/body_height_stability/report.md)无真实开机姿态标签。仅核对资料并绘图，未改运行配置、未启动实机或重跑实验。保留 001＋002＋003、15 cm 和 30° TF。

- 2026-12-15 [导航面板独立速度桥开关](height_obstacle_communication_isolation.md)已加入导航仓库 feat/location，基于 acb5331，未提交。重新打开桌面面板可见，默认关闭。导航 READY 后可开启 /cmd_vel 52 → 42，需选择并确认底盘节点。保留终端入口和本机回放 43。[面板测试](/home/nvidia/MPPI_3dnavi/tests/test_panel_bridge.py)及回环 53 通过，未接狗端或启动实机。FAST-LIVO2 保留 001＋002＋003、15 cm 和 30° TF。下条为接入开关前的状态。

- 2026-12-15 [单向速度桥](height_obstacle_communication_isolation.md)已在导航仓库 feat/location（基于 acb5331，未提交）实现。[使用说明](/home/nvidia/MPPI_3dnavi/scripts/cmd_vel_bridge/README.md)。导航 52 本机、回放 43 本机，受管导航 READY 后可独立手动开启 /cmd_vel 52 → 42。默认关闭。5 项监管单测、7 项本机 52 → 53 回环及 26 项导航离线回归通过。当前 IDLE，未接狗端或运行实机，/joy 连续性、真实订阅端及失联停车尚未核实。FAST-LIVO2 保留 001＋002＋003、15 cm 和 30° TF。下条为桥接前的状态。

- 2026-12-15 [Jetson 默认导航 52、回放 43](height_obstacle_communication_isolation.md)已落实。导航仓库 feat/location 基于 acb5331，修改未提交。Jetson 新开交互 Bash、面板、独立定位、HeightObstacle、HeightJump（含计时）、2D、手绘及录包均使用本机 52，普通和高程回放脚本及终端直接输入 ros2 bag play 使用本机 43。无速度桥，狗端 42 未动。45 项 Python 测试、2 项 Shell 测试及模拟命令核验通过，未启动实机、回放历史数据或连接狗端。FAST-LIVO2 保留 001＋002＋003、15 cm 及 30° TF，冻结基准测试域不变。下列 12 月 14 日条目为历史记录。

- 2026-12-14 复核 Jetson 日常默认 52 的兼容性，尚未修改终端默认 42 或任何启动配置。保留 HeightObstacle 本机 52 和原 LIO 版本。以 52 环境执行 `ros2 bag info` 可读 11 月 23 日 17:54:49 包，55,197 条中含 3,417 条 /cmd_vel。14 个导航包的 metadata.yaml 中有 13 个记录了速度。[高程回放](/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/scripts/replay_nav_elevation_rviz.sh#L21)固定 43，[普通回放](/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/scripts/replay_nav_rviz.sh#L72)继承当前域且播放全包。后续如统一默认域，应让回放独立于实机速度出口，核对[面板回退值](/home/nvidia/MPPI_3dnavi/scripts/nav_panel.sh#L15)和[计时脚本固定 42](/home/nvidia/MPPI_3dnavi/scripts/start_all_height_jump_timing.sh#L58)。未回放、启动实机或建立桥接。

- 2026-12-14 19:48 工作流复核，保留 [HeightObstacle 本机 52 域方案](height_obstacle_communication_isolation.md)及原 LIO 版本。面板与 [status](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/cli.py#L232) 随受管模式选域，新终端仍默认 42，[手动录包](/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/scripts/record_nav_elevation.sh#L23)随终端环境。[面板录包](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/bag_recorder.py#L155)仅 READY 后开放，不能覆盖启动阶段或狗端 /joy。保持 IDLE，未更改运行配置或启动节点。

- 2026-12-14 19:46 已按用户要求复现并恢复 Jetson 本机 42 域 CLI。旧 ros2-daemon 的本机 127.0.0.1:11553 有未处理请求，用户的 `ros2 topic list` 等待超过两分钟，复测 stop、list 各 5 秒超时，同一终端配置加 `--no-daemon` 即返回。旧进程仍有 10.42.0.2 的 UDP 套接字，Wi-Fi 已换至 172.26.50.174，换网触发尚属推测。[本机命令行发现与停止逻辑](/opt/ros/humble/lib/python3.10/site-packages/ros2cli/node/daemon.py)及[网络变化处理](/opt/ros/humble/lib/python3.10/site-packages/ros2cli/node/network_aware.py)可供复核。仅对核验过的旧 daemon 定向终止，TERM 无效后使用 KILL。复测 stop、list 两次及 node list 全部正常，最后已正常停止测试用 42 daemon。52 域回环下两个临时 CLI 可互相发现，未启动导航或接入狗端，不能据此认定 /joy 故障已解决。源码和保留版本不变。

- 2026-12-14 19:37 只读核对[导航状态](/home/nvidia/.local/state/mppi_nav_ctl/runtime_state.json)和[最近停机日志](/home/nvidia/.local/state/mppi_nav_ctl/logs/20261214_184703_panel_stop_all.log)。导航仍为 IDLE，18:47 停机后未见 52 域启动记录，面板、导航和高程容器都未运行。Wi-Fi 当时连接 SZU_WLAN。18:32 启动的 42 域 ros2-daemon 仍有 10.42.0.2 的 UDP 套接字，未停止该进程，未测狗端 /joy。保留下列版本。

- 2026-12-14 [HeightObstacle 通信隔离第一步](height_obstacle_communication_isolation.md)已在独立导航仓库 `/home/nvidia/MPPI_3dnavi` 的 `feat/location` 工作树实现，基于 acb5331，未提交。[网络配置](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/ros_network.py)将面板空闲探针、受管高程障碍层全栈、录包及停机探针限制到本机域 52。TITA 的域 42 保持原样，未建立速度桥。重新打开桌面面板，选择“高程障碍层”，只做静止通信对照。离线模拟和预览已核对，未实际启动节点、容器或连接狗端，现场 /joy 连续性及 DDS 回环仍待确认。FAST-LIVO2 保留 001＋002＋003、15 cm 和 30° TF。

- 2026-12-14 追加[狗端 /joy 断流诊断](../experiments/diagnostics/20261214_tita_joy/REPORT.md)、[日志摘录](../experiments/diagnostics/20261214_tita_joy/evidence.txt)及[狗端只读核查](../experiments/diagnostics/20261214_tita_joy/DOG_CHECK.md)。用户确认 17:43、18:42 两次 HeightObstacle READY 时狗端本机均收不到 /joy，停栈后需重启狗端程序或整机。第二次 Tailscale 已停。厂家公开驱动 SIGIO 唤醒存在死锁风险，实装版本、狗端退出记录和线程状态未核实。遥控接管未验证前暂缓运动测试。本轮仅查历史资料和本机状态，未连接狗端、启动 ROS、改运行配置或操作实机。保留版本仍为 001＋002＋003、15 cm 及 30° TF。

- 2026-12-14 补核 HeightObstacle 直接启动。导航仓库 `feat/location` 的 736f900、ba0ff52 已包含高程障碍层改动，安装库含 AntiPatrolProgressChecker，桌面面板「高程障碍层」与普通脚本均走 standard（4 线程构建，程序 700b0cfd，文件时间早于 11 月优化）。[上次面板回撤日志](/home/nvidia/.local/state/mppi_nav_ctl/logs/20261213_192542_rollback_panes.log#L39)显示 Livox bind failed。核对时 eno1 无载波、未分配[驱动要求的 192.168.1.5](../ws_livox/install/livox_ros_driver2/share/livox_ros_driver2/config/MID360_config.json)，两条自动连接配置均含该地址。需先恢复雷达链路。本轮仅静态检查和脚本 --dry-run，未启动设备。保留版本不变，HeightObstacle 搭配 8 线程 LIO 未验证。

- 2026-12-14 在 `feature/lio-next-change`（`bcc31ec`）只读复核了[室外稳定性和距离分布](../experiments/diagnostics/20261214_lio_range/REPORT.md)，附[图](../experiments/diagnostics/20261214_lio_range/range.png)和[四包统计](../experiments/diagnostics/20261214_lio_range/range_stats.json)。继续保留 001＋002＋003、15 cm 帧体素及 30° TF。面板默认 standard，普通构建 4 线程，HeightJump timing 指向独立 8 线程安装。隔离回放能跟上 10 Hz，实机全栈和轨迹精度仍 RETEST。方案 004 仅讨论远点筛选，未改运行代码、参数或安装，未构建、回放或操作实机。

- 工作区：`/home/nvidia/wsnew`。
- 主要源码：`ws_livox/src/FAST-LIVO2-master`；ROS 2 Humble，包 `fast_livo`，程序 `fastlivo_mapping`。当前图像关闭，优先处理LIO。
- 用户目标：降低室外每帧处理耗时到80ms，减少积压；不以改时间戳、丢帧或降低精度制造改善。
- **当前源码累计包含001＋002＋003**：001为PR #465残差去锁部分；002为关闭高频调试输出；003为8线程默认值。累计方案及实验归档提交为 `0b4da33843cd74593fc5df0dafc9fc848ece343a`；2026-12-05按用户上传要求，将原有 `launch/nav_test.py` TF 标定改动单独提交为 `062c3f5`（雷达倾角30°，同步调整逆变换平移，TF树连接不变）。本轮仅归档和同步Git，未构建、启动ROS或重跑实验。
- 2026-11-24按用户“全部应用”要求，构建了独立诊断安装 `/home/nvidia/.cache/fastlivo_timing_install/on_optimized_0b4da33`，启用诊断、8线程及 `filter_size_surf=0.15`，并带入当时未提交的 launch TF 改动。源码工作区 `/home/nvidia/fastlivo_timing/workspaces/optimized_0b4da33` 因 `ROOT_DIR` 输出路径而保留。
- `MPPI_3dnavi/scripts/start_all_height_jump_timing.sh` 已指向新安装，并按 `FASTLIVO_BUILD_ID` 核验源码提交、二进制、参数和 launch 哈希。**正常 `ws_livox/install` 未覆盖**。2026-12-05接续核对发现11月24日已有独立原始输入回放，见下条；不能继续将该安装记为“尚未回放”。
- 2026-12-05在新分支 `feature/lio-next-change`（基于 `bcc31ec`）按用户要求只读分析MPPI里的室外计时包，并与Antigravity协商。[本轮诊断](../experiments/diagnostics/20261205_outdoor_odom/REPORT.md) / [逐帧统计与输入哈希](../experiments/diagnostics/20261205_outdoor_odom/records.json)：11月23日 `17-54-49` 的1252个bag匹配成功帧平均125.01ms，其中StateEstimation 99.08ms，地图协方差及更新12.72ms；实际状态年龄11.79→57.76s。现有打点不能再分状态估计内部阶段。旧安装与当前累计源码不同，11月24日当前优化版同包隔离回放的成功帧平均60.82ms、P95 74.30ms、队列为0，但未跑高程/导航，不能据此证明实车全栈已解决。本轮未改运行代码/参数、未构建或新增回放；保留版本仍为001＋002＋003及30°TF，具体下游超时触发、内部根因和实车全栈验证仍缺证据。
- 方案003结果仍为 **RETEST**（重复性与绝对精度证据不足）；本次仅构建并切换计时启动入口，不把构建等同于性能验收或精度认可。编译链接提示 OpenCV 4.10 与 `cv_bridge` 4.5d 可能冲突；在真实 ROS overlay 下 `ldd` 无未解析库。
- 2026-12-05追加实机准备只读核对：优化安装binary/config/launch哈希均匹配，八线程/0.15m/30°TF与当前保留源码一致；建议进入受控定位与全栈负载验证，自主导航仍RETEST。[准备判断及证据](../experiments/diagnostics/20261205_outdoor_odom/REPORT.md)。**普通启动入口仍选正常overlay的不同二进制（构建flags为4线程），其YAML/launch却链接当前源码；不能把当前参数等同于当前优化二进制。** 计时入口才明确选择已核验的八线程优化安装。本轮未启动实机，未部署或改启动入口；后续物理操作仍需单独批准的计划。
- 默认单Agent，配置见 `.codex/config.toml`（当前 `agents.enabled=false`）。优先节省费用，上限 `gpt-6.1-sol/high`；不因接续项目而启动多Agent烟测。

当前累计源码身份：[cumulative_source_state.json](../experiments/002_quiet_logs/cumulative_source_state.json)；完整001＋002补丁：[cumulative_combined.patch](../experiments/002_quiet_logs/cumulative_combined.patch)。独立安装的身份文件为 `/home/nvidia/.cache/fastlivo_timing_install/on_optimized_0b4da33/share/fast_livo/FASTLIVO_BUILD_ID`。不要依赖可能被清理的 `/tmp` 目录保存唯一证据。

## 固定输入与比较方法

**以后仅使用这一份指定室外原始bag，不再默认测试室内：**

```text
/home/nvidia/fastlivo_timing/outdoor_bags/handheld_20261115_202612
```

时长约123.84秒，包含原始 `/livox/lidar`、`/livox/imu`。完整1倍速回放，前5秒暖机；主要比较源时间+40至+100秒的高负载同扫描窗口，同时报告全包暖机后的结果。

每个新方案默认一组A/B，共两次室外回放：**A=上一轮保留的累计源码；B=A＋本次修改**。例如003必须比较“001＋002”与“001＋002＋003”，不能退回原代码。默认不追加重复回放；一次配对是快速筛选，重复性不足如实注明。

## 用户已经确定的操作流程

1. 用户提供方案或链接；先分析最小改动，并在 `plans/latency_schemes.md` 追加编号、来源和假设。
2. 保留A，制作B的增量补丁及新配方，复用 `experiments/recipes/lio_default.json`。**运行脚本时当前主工作区应保留A**，由脚本只对候选应用增量补丁；不能先将新补丁写入A，导致重复应用或比较失效。
3. 使用现成工具隔离构建、跑已有诊断测试；节点先通过启动检查，再回放固定室外bag。
4. 对比同一扫描的mean/p50/p95/max、>80/>100ms次数及比例；同时核对状态年龄、队列、输入完整性和位姿/TF。
5. 写出真实结果和结论，更新方案记录、本文当前进度及保留源码的身份。保留实验源码与通过严格验收分开说明；正常安装不自动覆盖。

已获用户授权的新方案按上述步骤连续执行，不为机械步骤反复确认。仅交接或讨论方案时先只读；新修改/实验须处于用户给定范围与实际会话权限内。`.codex`默认只读，权限不足时如实说明，不能绕过；实机操作和部署不属于本流程。

## 统一工具入口

先生成并填好新配方，例如003的来源、假设、增量patch、allowed_files、baseline_ref及唯一输出编号。模板不是可直接执行的成品；旧002配方和已完成结果不能复用为003。

```bash
python3 -B scripts/lio_benchmark.py preflight --config experiments/recipes/003.json
python3 -B scripts/lio_benchmark.py run --config experiments/recipes/003.json
# 仅当该次运行中断/失败且冻结条件未变时继续：
python3 -B scripts/lio_benchmark.py resume experiments/lio_runs/003
```

流程细节：[lio_benchmark_playbook.md](lio_benchmark_playbook.md)。每次使用唯一编号并保留真实日志，沿用现有解析器及指标，不重新手拼评估流程或事后放宽阈值。

## 最近真实结果与限制

最新累计比较：`experiments/lio_runs/002-cumulative/`。室外40–100秒同扫描600帧：

| 指标 | 001 | 001＋002 |
|---|---:|---:|
| 平均处理耗时 | 67.15ms | 65.65ms |
| P95 | 87.13ms | 85.48ms |
| 最大耗时 | 147.83ms | 120.40ms |
| >100ms | 8/600 | 5/600 |

平均达到80ms预算，P95未达到。两侧初始化IMU接收不同，配对位置最大差约3.08cm，每场景仅一对、无真值；严格结论 **RETEST**，不能声称精度等价或日志的稳定增益已确认。10Hz输入正常约100ms输出一次，处理预算80ms不等于12.5Hz发布率。

上述累计实验当时包含室内、室外两包；此后用户改为仅室外。**室外单包自动调度与报告已通过单元测试（最近32项通过），尚未为这次范围调整额外回放bag**。固定测试流程已确定，不能把单测写成新的ROS实测。

详细证据：[累计补测报告](../experiments/002_quiet_logs/CUMULATIVE_REPORT.md)、[全部方案记录](latency_schemes.md)。原002曾错误地未叠加001，那份单独测试不能替代最新累计比较。

## 新话题第一次回复

先只读核对 `git status`、当前源码身份与 `.codex/config.toml`，简短确认“累计版本、固定bag、最近结果、本次任务”。没有新方案时，不自动重跑旧实验；用户给出下一项方案后，沿用本流程继续。
