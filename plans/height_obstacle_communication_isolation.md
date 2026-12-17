# HeightObstacle 跨机通信隔离方案

2026-12-15，导航与回放分域已在 Jetson 上的导航仓库 `feat/location` 工作树实现，基于 acb5331。**52 → 42 单向速度桥已实现，默认关闭，未接入实机。** Jetson 用户默认域为 52，回放用 43。TITA 端程序未改。

## 12 月 15 日第三步，面板独立开关

[MPPI 导航控制台](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/panel_ui.py)的导航模式卡片已加入“速度桥 52 → 42”。默认关闭。受管导航 READY 且状态检查正常时可开启，选择已核实的接收端并确认后等待零速，不自动选择节点。单独关闭桥接不停止导航和录包。全停和关闭窗口均撤销该窗口的出口。原终端入口保留，其他实例显示“外部占用”。详见[操作说明](/home/nvidia/MPPI_3dnavi/scripts/cmd_vel_bridge/README.md)。

[控制逻辑](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/panel_bridge.py)将当前运行编号传入监管进程。管道关闭时监管撤销许可。10 项桥接与面板测试（含 [Tk 测试](/home/nvidia/MPPI_3dnavi/tests/test_panel_bridge.py)）、4 项导航控制回归及 7 项[本机回环](/home/nvidia/MPPI_3dnavi/tests/loopback_cmd_vel_bridge.py)通过。虚拟桌面中以模拟导航状态和网络检查连接实际收发进程，52 → 回环 53 完成确认、转发、单独关桥和末尾补零。未加入 42，未启动实机，仍需现场确认订阅身份、遥控和失联保护。

## 12 月 15 日第二步，单向速度出口（面板开关接入前）

- [操作说明](/home/nvidia/MPPI_3dnavi/scripts/cmd_vel_bridge/README.md)及[启动脚本](/home/nvidia/MPPI_3dnavi/scripts/cmd_vel_bridge.sh)。在面板启动受管导航、达到 READY 后，`~/MPPI_3dnavi/scripts/cmd_vel_bridge.sh --check` 仅检查本机，`--start` 才加入 42。前台显示候选，输入现场核实的底盘订阅节点全名后才允许转发。Ctrl+C 停止。面板不会自动打开出口，出口状态以桥接终端为准，底盘执行情况由狗端核实。
- [监管进程](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/cmd_vel_bridge.py)绑定本次运行、tmux 会话和 keep_zero.py PID，校验 TITA4252955 的已保存连接、具体 AP、wlP1p1s0 和 10.42.0.2。[收发进程](/home/nvidia/MPPI_3dnavi/scripts/cmd_vel_bridge/main.cpp)在回环 52 只订阅 /cmd_vel，经 42 的 Wi-Fi 接口只发布同名 Twist。基于[本机对应版本实现](https://github.com/ros2/rmw_cyclonedds/blob/1.3.4/rmw_cyclonedds_cpp/src/rmw_node.cpp)分别锁定图端点 GUID 与每条消息的发布句柄。0.5 秒零速后开启。输入、消息年龄和监管超时暂取 300 ms，退出时尽力补零 6 次。停栈、掉线或异常退出后不自动重连。未改原有停机和录包合同，面板不核验 42 域退出或停车。
- 在用户缓存独立构建成功。[监管单测](/home/nvidia/MPPI_3dnavi/tests/test_cmd_vel_bridge.py) 5 项、[本机 52 → 53 合成回环](/home/nvidia/MPPI_3dnavi/tests/loopback_cmd_vel_bridge.py) 7 项通过，覆盖断流、重复源、替换源、目标冲突、监管断开、监管阻塞、非零启动。前六项收到原样指令和退出零速，最后一项无输出。[导航单测](/home/nvidia/MPPI_3dnavi/tests/test_nav_ctl.py) 26 项通过，含载入 Humble 后重跑 3 项合成录包测试，排除三个真实栈集成用例。
- 本次核对为 IDLE 和 SZU_WLAN，离线检查拒绝放行。未进入 42 域、未启动实机或回放历史包。实际 Wi-Fi 接口隔离、真实底盘订阅者及 QoS、狗端 /joy、遥控优先级、断流停车仍未验证。实际运行时先做静止对照。下文的 domain_bridge YAML 及完整面板联动设想为设计记录，当前使用独立前台进程。

## 12 月 15 日默认域与回放

- [交互式 Bash](/home/nvidia/.bashrc#L141) 使用本机 52 域，直接输入 `ros2 bag play` 时仅播放器切到本机 43。独立启动的 RViz 要看回放时可用 `ROS_DOMAIN_ID=43 rviz2`。新登录会话没有预设域时，[登录配置](/home/nvidia/.profile#L11)提供本机 52 默认值。
- [普通回放](/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/scripts/replay_nav_rviz.sh)和[高程回放](/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/scripts/replay_nav_elevation_rviz.sh)显式使用[本机 43](/home/nvidia/MPPI_3dnavi/scripts/lib/ros_network.bash)，覆盖播放器、RViz 和模型发布器。自编脚本、绝对路径以及 timeout 等外部程序不会自动应用 Bash 别名，使用项目回放脚本或按[录包工具文档](/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/README.md)显式指定 43。冻结基准实验沿用独立测试域。
- 备份见 [20261214_200417](/home/nvidia/.local/state/mppi_nav_ctl/ros_defaults_20261214_200417.fa9CjG/)。含 .bashrc、.profile、桌面启动和录包说明。未修改历史包或原运行状态文件。

## 第一步的使用和证据

- 重新打开桌面“MPPI 导航控制面板”，选择“高程障碍层”。面板显示“ROS 域 52（仅本机）”。READY 仅表示本机导航通过原有就绪检查。启动脚本和面板直接加载工作树，无需重新编译。需要录包时使用面板托管录包。HeightJump、计时版、2D、手绘路径及独立录包也已使用 52。旧终端需重开或加载 ~/.bashrc，已运行的进程不会自动切换域。
- [网络配置](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/ros_network.py)、[启动与停止](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/stack_manager.py)、[导航会话](/home/nvidia/MPPI_3dnavi/scripts/lib/navigation_session.bash)、[探针](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/ros_probe.py)和[托管录包](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/bag_recorder.py)统一使用 ROS_DOMAIN_ID=52、ROS_LOCALHOST_ONLY=1 和 rmw_cyclonedds_cpp，并在各自的 setup 之后清除继承的 CYCLONEDDS_URI。未改 Livox 原始 UDP、TF、时间戳或底盘程序。面板空闲时也只探测本机 52，旧状态文件在新启动前仍可能保留上次域 42 的历史记录。
- [离线回归](/home/nvidia/MPPI_3dnavi/tests/test_nav_ctl.py)在临时目录运行，排除三个真实 ROS 域集成测试，26 项通过。另核对 [HeightObstacle 会话](/home/nvidia/MPPI_3dnavi/tests/test_navigation_height_obstacle_scripts.sh)、[HeightJump 会话](/home/nvidia/MPPI_3dnavi/tests/test_navigation_height_jump_scripts.sh)、[预览](/home/nvidia/MPPI_3dnavi/tests/test_height_stack_scripts.py)及[容器终端退出](/home/nvidia/MPPI_3dnavi/tests/test_elevation_terminal_exit.py)。另有 19 项 Python 测试和 2 项 Shell 测试通过，含模拟录包及回放。验证了新的交互式 Bash 默认值、播放前后恢复，以及旧定位脚本的 8 条模拟命令。真实 ros2 bag info 可读 11 月 23 日 17:54:49 的 55,197 条消息。
- 环境核验截取生成的命令，用打印变量代替最终的 ROS 调用。Livox、FAST-LIVO2、PCL、高程、Nav2、keep_zero、initial_pose_tf 和录包共 8 项均为 52、本机限制 1、Cyclone DDS、无 CYCLONEDDS_URI。宿主加载实际 setup，容器内的登录环境用模拟替代。只读核对 elevation_env 为 host 网络、已停止。未启动 ROS 节点、雷达或容器，未连接机器人、发运动命令、编译或回放。
- 现场做静止对照，分别记录开面板前、空闲、启动、READY 和停止后狗端本机 /joy 是否持续，以及 Jetson 里程计和高程是否更新。不要并行运行旧面板或其他 42 域工具。若 /joy 再次中断，停止试验并保留时间点和日志。未验证真实 DDS 接口、跨容器发现、狗端遥控恢复或底盘接管能力。

## 架构选择

| 域 | 参与者 | 允许的通信 |
|---|---|---|
| 52，已配置 | Jetson 上的 Livox 驱动、FAST-LIVO2、TF、点云转换、高程容器、Nav2、RViz、面板探针、keep_zero、录包器 | ROS 2 仅本机，保留内部话题名、TF 和时间戳 |
| 42，保留 | 狗端现有节点 | 独立速度桥可单向转发最终 /cmd_vel，类型 geometry_msgs/msg/Twist。狗端的 /joy、模式切换、仲裁和执行均留在本域 |
| 43，现有 | 导航包回放 | 禁止连接速度转发进程。[回放脚本](/home/nvidia/MPPI_3dnavi/nav_experiment_toolkit/scripts/replay_nav_elevation_rviz.sh#L78)会循环播放历史 /cmd_vel |
| 53，测试 | 本机模拟接收端 | 只用于无实机的隔离测试，与 42 无连接 |

只有手动开启速度桥时才存在下图的跨域输出。

```text
Jetson · 域 52 · 127.0.0.1
  Livox → FAST-LIVO2 → 点云、里程计、TF → 高程图、Nav2、RViz
  Nav2 → /command/cmd_twist → velocity_smoother
       → /command/cmd_twist_smoothed → /keep_alive_zero → /cmd_vel
                                                          │
                             速度转发进程，本机订阅 52，单向发布 42
                                                          │
TITA 局域网 · 域 42 · 仅经指定 Wi-Fi                        ↓
  TITA 遥控接收 → /joy → 原有模式与控制仲裁 ← 狗端实际速度入口
```

只有速度跨域。DDS 发现、匹配和确认等协议流量仍然存在，网络并非物理单向。域号不提供身份认证。无须桥接 /joy、/tf、/tf_static、/clock、/scan、点云、地图、目标、动作、服务、参数以及中间速度话题。保留狗端本地优先接管机制，导航板不靠跨机订阅 /joy 判断模式。

- [ROS 2 Humble 域说明](https://github.com/ros2/ros2_documentation/blob/humble/source/Concepts/Intermediate/About-Domain-ID.rst)与[本机通信设置](https://github.com/ros2/ros2_documentation/blob/humble/source/Tutorials/Beginner-CLI-Tools/Configuring-ROS2-Environment.rst#L208-L223)分别解决逻辑发现隔离和网络范围问题。只换域号仍可把发现包发到 Wi-Fi，只选 Wi-Fi 仍会让整套导航和狗相互发现。
- 原来的 42 域由[上次运行状态](/home/nvidia/.local/state/mppi_nav_ctl/runtime_state.json)及[现场 TITA 话题快照](/home/nvidia/Desktop/net_quesion.md)支持，没直接查询狗端进程。52 已用于本机导航，53 留作拟议模拟域。两个编号均避开 43 和本仓库已查到的测试域，现场仍需核查其他参与者。
- [HeightObstacle 参数](/home/nvidia/MPPI_3dnavi/src/fishbot_navigation2/config/nav2_params_height_obstacle.yaml#L43)用 /aft_mapped_to_init。[初始位姿节点](/home/nvidia/MPPI_3dnavi/src/fishbot_navigation2/nodes/initial_pose_tf.py#L66)用 /livox/imu 和本地 TF。[高程节点](/home/nvidia/elevation_map/src/elevation_mapping_cupy/elevation_mapping_cupy/launch/raw_elevation.launch.py#L18)用 /cloud_registered、map、base_link 和 livox_frame。elevation_env 已核对为 [Docker host 网络](https://docs.docker.com/engine/network/drivers/host/)，可与宿主共享回环接口，仍需验证实际发现和收帧。
- 直接只读检查 11/10 20:51:19 与 11/23 17:54:49 两个历史包的 SQLite 记录，两包均有 map → camera_init → aft_mapped → base_link → line_frame → livox_frame 主链，且 /tf_static 混入四个 tita4252955 电池坐标变换。/cmd_vel 分别有 5,121 和 3,417 条 Twist。这证明有外部坐标系进入过录包，不代表狗端需要导航 TF，也不能据此判断狗端收到过哪条速度。隔离后对照本机主链与 /scan 所需 scan_level_frame，后者在[历史检查](/home/nvidia/MPPI_3dnavi/docs/analysis/system_topic_efficiency_2026-11-08/report.md)已有缺失记录，单列基线。
- [11 月的排查](/home/nvidia/MPPI_3dnavi/docs/analysis/zero_velocity_2026-11-01/jump_fix_2026-11-02.md#L14)曾只发现诊断工具订阅 /cmd_vel。部署前必须在狗端确认真实订阅者、解析后的话题名、类型、QoS、遥控优先级、断流超时及恢复方式。若订阅端实际用别名，仅在转发进程出口做映射。

## Jetson 的配置边界

1. 所有受管导航模式，使用 ROS_DOMAIN_ID=52、ROS_LOCALHOST_ONLY=1、RMW_IMPLEMENTATION=rmw_cyclonedds_cpp。对这组进程清除继承的网卡定向 CYCLONEDDS_URI。用户新开终端也使用同一配置。ROS 本机限制不改变 Livox SDK 在 eno1 上与雷达的原始 UDP 通信。
2. 面板从打开时起就在 52，包括空闲时每五秒的探针。避免过往的 42 域 CLI daemon、旧面板、旧启动入口及旧 tmux 会话参与验证。记录实际进程环境、网卡与端点，而不只检查当前终端。
3. 独立速度转发进程使用两个 ROS 上下文分别接入 52 和 42。该进程不能整体设置 ROS_LOCALHOST_ONLY=1，也不能继承现有 [Id=any 的 Wi-Fi 配置](/home/nvidia/cyclonedds.xml)。[rmw_cyclonedds 1.3.4](https://github.com/ros2/rmw_cyclonedds/blob/1.3.4/rmw_cyclonedds_cpp/src/rmw_node.cpp#L1052-L1077)会合并本机设置与 CYCLONEDDS_URI。为转发进程单独指定两份按域匹配的配置，52 只绑定回环，42 只绑定 TITA 连接对应的网卡和本机 IP。按 [Cyclone DDS 0.10.5 配置读取逻辑](https://github.com/eclipse-cyclonedds/cyclonedds/blob/0.10.5/src/core/ddsi/src/ddsi_config.c#L2236-L2255)可将两份文件用逗号分隔。实际生效必须检查两个域的接口和网络流量。切换 SSID、地址变化、接口丢失时禁止自动选其他网卡或恢复非零输出。

下面两段仅为独立转发进程的 XML 设计示例，分别位于两个文件。10.42.0.2 为此前 TITA 热点上的 Jetson 地址，需核实 SSID 和实际地址。

```xml
<CycloneDDS xmlns="https://cdds.io/config">
  <Domain Id="52"><General><Interfaces>
    <NetworkInterface address="127.0.0.1" presence_required="true"/>
  </Interfaces></General></Domain>
</CycloneDDS>
```

```xml
<CycloneDDS xmlns="https://cdds.io/config">
  <Domain Id="42"><General><Interfaces>
    <NetworkInterface name="wlP1p1s0" address="10.42.0.2" presence_required="true"/>
  </Interfaces></General></Domain>
</CycloneDDS>
```

## 早期设计与后续现场验证记录

本机未装 ros-humble-domain-bridge，APT 可见 0.5.0 候选。官方 [domain_bridge 配置示例](https://github.com/ros2/domain_bridge/blob/0.5.0/examples/example_bridge_config.yaml)提供单向转发和 QoS 设置。[默认回调](https://github.com/ros2/domain_bridge/blob/0.5.0/src/domain_bridge/domain_bridge.cpp#L279-L282)直接再发布序列化消息，不能独立承担本项目的运行实例检查、超时和停控职责。下面的 YAML 仅供两端都绑定回环的本机测试，目标为 53，断开所有真实速度出口。

```yaml
name: local_velocity_test
from_domain: 52
to_domain: 53
topics:
  /cmd_vel:
    type: geometry_msgs/msg/Twist
    bidirectional: false
    qos:
      history: keep_last
      depth: 1
      durability: volatile
      reliability: reliable
```

正式方案中由一个受管进程负责转发和出口检查。保留[现有 0.3 秒超时和 20 Hz 补零](/home/nvidia/MPPI_3dnavi/src/fishbot_navigation2/nodes/keep_zero.py#L108)。52 域唯一源为本次 /keep_alive_zero，42 域预期发布者为本次转发进程。不能把同名其他发布者、录包器或诊断订阅者当作有效控制链路。

- 启动时默认禁止非零转发。核实本次进程身份、源 GID、目标域无冲突、目标订阅者和 QoS 匹配，结合狗端本机的遥控优先与失联保护验证后才允许进入控制测试。面板分别显示本机导航、出口可用、狗端执行是否已证实。只有单向输出时不能推断底盘动作或物理停稳。
- 只转发当前运行的最新有效输入，不重复发送旧非零值。Twist [消息定义](https://github.com/ros2/common_interfaces/blob/humble/geometry_msgs/msg/Twist.msg)没有时间戳，深度 1 和接收时间不足以证明源端新鲜。验证本机发布时刻或为本机链路增加带序号、运行标识和单调时间的校验信息，保持狗端 Twist 接口不变。检查源失联、积压、节点暂停与重连后的旧消息。具体超时由狗端实际失联策略和实测抖动确定。
- 停机先禁止非零、取消导航并让 52 域原有连续零速检查完成，出口保持可用直到核验出口零速，随后撤销转发并分别核验两个域没有残留速度发布者。掉线时不能保证零速送达，必须保留狗端独立超时停车和人工接管。网关崩溃、Wi-Fi 中断、异常回滚同样覆盖，恢复后不自动续发旧目标。不要通过取消补零或放宽唯一发布者检查来通过验收。

## 具体改动位置与验证

| 位置 | 后续工作 |
|---|---|
| [nav_panel.sh](/home/nvidia/MPPI_3dnavi/scripts/nav_panel.sh#L15)、[nav_ctl.sh](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl.sh#L15)、[stack_manager.py](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/stack_manager.py#L127) | 启动前确定隔离配置，保存 run_id、两域、网卡与出口进程身份。启动、状态、停止和故障恢复使用同一份记录。禁止旧模式和新模式并行 |
| [雷达和定位](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/stack_manager.py#L1533)、[Docker 高程](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/stack_manager.py#L445)、[Nav2 会话](/home/nvidia/MPPI_3dnavi/scripts/lib/navigation_session.bash#L83) | 已在各自 setup 后显式传入域、RMW 和本机限制。现场需核验 tmux、容器内进程和 DDS 实际接口。HeightJump timing 同样使用 52 |
| [models.py](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/models.py#L94)、[ros_probe.py](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/ros_probe.py#L800)、[停机](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/stack_manager.py#L775) | 52 保留原有唯一发布者、连续零速与退出检查。42 的端点监控由常驻转发进程汇报给本机管理器，避免面板轮询时反复入狗域。停机和回滚纳入转发进程 |
| [bag_recorder.py](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/bag_recorder.py#L325)、[bag_verifier.py](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/bag_verifier.py#L900) | 录包器留在 52，清单区分本机速度、出口发送记录、底盘接收证据。桌面手工录包说明已切到 52 |

两段 XML 已按 [Cyclone DDS 0.10.5 XSD](https://github.com/eclipse-cyclonedds/cyclonedds/blob/0.10.5/etc/cyclonedds.xsd) 做结构校验。测试 YAML 已用 PyYAML 检查域号、方向、话题、类型和深度，未载入实际桥接程序。这些检查无法证明实际接口绑定、跨容器发现、控制转发或停车行为。

实际运行验证仍待执行，建议按以下顺序开展。

1. 无机器人、无 42 出口。测试面板空闲、完整本机导航、录包、停止及异常退出。确认 52 只在回环上通信，Wi-Fi 和 eno1 无该域 DDS 流量。检查雷达原始 UDP 和本机主 TF 各自正常。无桥时本机 READY 只表示本地导航可用。
2. 本机模拟 52 → 53。确认只有 /cmd_vel 业务流通过。覆盖反向注入、重复发布者、历史包回放、超时、网关中断、恢复、停止和回滚。核对延迟分布、帧间隔、首次零速和旧命令残留。
3. 另行批准后在无运动能力台架，依次对照仅 TITA、同网络运行本机导航且无出口、只加入受管出口但禁止发速度、最后接入经确认的零速测试。狗端本机持续观察 /joy 帧间隔、进程和接管状态。出现断流立即终止，保留狗端日志。此方案减少发现和负载耦合，不能视为已修复[原始 /joy 故障](../experiments/diagnostics/20261214_tita_joy/REPORT.md)。
