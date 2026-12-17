# 2026-12-14 导航启动后 TITA 本机 /joy 持续断流

**暂缓实机运动。** 操作者确认 17:43 和 18:42 两次 HeightObstacle 运行时狗端本机也收不到 /joy，关闭导航后仍无消息，需重启狗端程序或整机。优先定位狗端接收机输入、遥控进程与发布调用。尚无狗端进程退出、阻塞或接收机断流的直接记录，不能给出唯一根因。

## 两次现场记录

北京时间，时间来自导航板。见[系统与 ROS 日志摘录](evidence.txt)、[第一次面板记录](/home/nvidia/.local/state/mppi_nav_ctl/logs/20261214_174318_panel_start_height_obstacle.log)和[第二次面板记录](/home/nvidia/.local/state/mppi_nav_ctl/logs/20261214_184240_panel_start_height_obstacle.log)。

| 导航阶段 | 第一次 | 第二次 |
|---|---|---|
| 连入 TITA 热点 | 17:39:12 | 18:38:38 |
| 雷达进程启动 | 17:42:37 | 18:41:59 |
| Nav2 加载 11 个组件 | 17:42:55.25–17:42:56.16 | 18:42:17.51–18:42:18.19 |
| 面板记录 READY | 17:43:18 | 18:42:40 |
| 面板记录 STOPPED | 17:44:13 | 18:47:03 |
| 导航板 Tailscale | Running | 18:37:44–18:57:57 为 Stopped |
| 遥控断流首帧、狗端进程状态与线程栈 | 缺失 | 缺失 |

- 两次出现相同症状，其中一次 Tailscale 已停止。运行 Tailscale 不是触发此现象的必要条件。两段内 wpa_supplicant 未记录掉线，这不能排除无线丢包、拥塞或接收机无线链路异常。18:35:51 的断连位于两次运行之间。
- 17:40:48 还有一次[启动失败](/home/nvidia/.local/state/mppi_nav_ctl/logs/20261214_174207_rollback_panes.log#L39)，Livox 绑定失败，17:41:55 网线才接通。这次也曾启动 Nav2，缺少其间 /joy 状态，无法当成正常对照。两次 READY 运行里发现的 RViz 和 Livox 的 -11 均在各自停机 SIGINT 后，不能当作遥控进程崩溃证据。
- 面板 [HeightObstacle 检查项](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/models.py#L29)覆盖里程计、高程图、局部代价地图，另查生命周期和速度发布者。未核验狗端遥控接收或手动接管。第一次和第二次都没有证据证明 /joy 一定在 Nav2 加载的那一秒中断。

## 从现有数据能定位到哪一层

[现场话题快照](/home/nvidia/Desktop/net_quesion.md)标记为开启导航后，来自导航板，文件最后修改于 18:57:05，缺少查询时刻。/joy 是 sensor_msgs/msg/Joy 话题，唯一可见的发布者是 /tita4252955/teleop_command_node。四个订阅端中两个属于同一个 teleop_command_node，另两个是 joy_controller_node 和 ab_switcher。没有第二个可见发布者或导航端的 /joy 订阅者。发布端 RELIABLE，订阅端分别为 RELIABLE 或 BEST_EFFORT，均 VOLATILE，按 [ROS 2 Humble 兼容规则](https://raw.githubusercontent.com/ros2/ros2_documentation/humble/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst)这两项匹配。快照无法证明持续出帧或进程在故障时存活。

导航板 [keep_zero.py](/home/nvidia/MPPI_3dnavi/src/fishbot_navigation2/nodes/keep_zero.py#L108) 在平滑速度超过 0.3 秒未更新时按 20 Hz 发布零速到 /cmd_vel。底盘如何仲裁需要看狗端实现。单纯仲裁能影响运动，却解释不了狗端本机 /joy 消息消失。不要通过关闭补零来排查。FAST-LIVO2 的状态年龄同样不能解释狗端必须重启的现象。

### 具体代码风险，待核实狗端版本

[TITA 手册](https://tita-development-manual-uc.readthedocs.io/zh-cn/latest/pages/Robot-API/teleop.html)和[厂家参考实现](https://github.com/DDTRobot/tita_rl_command/blob/7be4e693aa9efeec69fa428bc6fc66fa7115fc00/teleop_command/src/teleop_command_node.cpp#L43-L67)中，遥控节点同时发布与订阅 /joy。参考实现的两个订阅分别用于按键映射和模式处理，和现场端点形态吻合。源码队列深度为 10，导航板所见为 1，不能由节点名和拓扑认定软件版本相同。

1. [串口接收线程](https://github.com/DDTRobot/tita_rl_command/blob/7be4e693aa9efeec69fa428bc6fc66fa7115fc00/teleop_command/src/elrs_emwave_device.cpp#L40-L73)等待条件变量，收到唤醒才读串口，等待超时会回到等待。校验通过后调用回调，在[回调内发布 /joy](https://github.com/DDTRobot/tita_rl_command/blob/7be4e693aa9efeec69fa428bc6fc66fa7115fc00/teleop_command/src/teleop_command_node.cpp#L332-L362)。因此原始接收停止、唤醒失效、发布调用不返回，均能影响本机新消息。
2. [SIGIO 回调](https://github.com/DDTRobot/tita_rl_command/blob/7be4e693aa9efeec69fa428bc6fc66fa7115fc00/teleop_command/src/elrs_emwave_device.cpp#L95-L106)直接调用 std::condition_variable::notify_all()。[另一份厂家实现](https://github.com/DDTRobot/ddt_ros2_control/blob/beb05df2d585bb100b4aeaca85bcba077d3a3ba0/interaction/teleop_command/src/elrs_emwave_device.cpp#L95-L106)也如此。[C++ 信号处理约束](https://eel.is/c++draft/support.signal)和 [Linux 条件变量说明](https://man7.org/linux/man-pages/man3/pthread_cond_wait.3.html)指出这种调用缺乏异步信号安全保证，存在死锁风险。若实装同源，线程时序不同能解释间歇性，接收线程停住可导致节点可发现而本机无帧。尚无现场栈证明发生了该死锁。

### 导航可能怎样参与

- 导航板 ROS_DOMAIN_ID=42，RMW 为 Cyclone DDS。狗端话题 GID 以 01.0f 开头，和[本机 Fast DDS 头文件](/opt/ros/humble/include/fastrtps/fastdds/rtps/common/VendorId_t.hpp#L33)的 eProsima 标识一致。狗端实际 RMW 和补丁版本待核实。跨实现本身不证明存在兼容性故障。
- [DDS 发现过程](https://fast-dds.docs.eprosima.com/en/2.6.x/fastdds/discovery/discovery.html)会交换参与者和端点信息。两次 Nav2 都在约一秒内完成 11 个组件的加载。组件共享容器，不能直接计成 11 个 DDS 参与者。[面板每 5 秒刷新](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/panel_ui.py#L1269)，[状态查询](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/stack_manager.py#L1363)通过[独立子进程](/home/nvidia/MPPI_3dnavi/scripts/nav_ctl/ros_probe.py#L129)创建及销毁 ROS 节点。18:47:15–18:55:00 还出现 92 个空 python3 ROS 日志，间距多为 5 秒，与刷新周期吻合。停栈后面板仍可能引入发现流量。上述都是可验证的触发条件，未测网络流量、狗端 CPU 和锁等待，不能断言点云占满 Wi-Fi 或发现流量导致了死锁。
- [本机配置](/home/nvidia/cyclonedds.xml)指定 Wi-Fi 和 spdp，当前 shell、ROS CLI daemon 及检查的启动脚本未见 CYCLONEDDS_URI，不能假定所有节点都加载了文件。[Cyclone DDS 0.10.5 配置说明](https://cyclonedds.io/docs/cyclonedds/0.10.5/config/cyclonedds_specifics.html)说明了加载和自动选网卡行为。18:32:24 启动的 CLI daemon（PID 44290）在 18:59 导航板切回其他网络后仍持有 10.42.0.2:54791 的 UDP 套接字。它能影响切网后对 ROS 图的判断，无法独立解释狗端持续断流。

## 狗端需要的最小证据

不要求重现故障。先查[狗端已有记录和进程](DOG_CHECK.md)，尤其关注遥控服务退出码、PID 何时变化、接收机断链和不同线程的等待位置。确认实装版本后，再决定是否需要厂家协助分析。若确认为信号唤醒问题，建议由驱动维护方把串口等待移到普通线程的 poll/epoll，避免在信号回调中操作条件变量。若停在发布调用，则应核对实际匹配的订阅端、DDS 版本及发布阻塞，不能沿用同一个修复结论。

后续若另行批准隔离验证，先在无运动能力的台架隔离执行，保持狗端原有控制链与域号不变。用完全隔离的导航回放环境和同域、无速度输出的最小发现测试分别对照，面板和探针单独记录。保留时间对齐的首个断流点、进程及输入记录。禁止直接将整套实机导航换域后继续运动，换域会改变命令与停控路径。

本轮仅复核已有日志、网络状态、脚本和参考源码。未连接狗端、启动 ROS、执行回放、改网络、改运行代码或操作实机。
