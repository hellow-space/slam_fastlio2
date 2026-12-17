# TITA 狗端只读检查

可以先取已有历史记录，无需复现、重新启动导航或发送任何话题。以下命令仅供狗端系统终端，执行前核对狗端时间与导航板时间的差值。已经重启时，先看第一节。这里没有在狗端执行，命令块只做了 Bash 语法检查。

## 1. 查两次故障期间的系统和 ROS 记录

```bash
# 在狗端的终端执行。只查系统记录，不启动 ROS，不碰串口。按狗端本地时间选择窗口。
date -Is
journalctl --list-boots --no-pager | tail -5
journalctl --since '2026-12-14 17:38:00' --until '2026-12-14 18:59:00' --no-pager -o short-iso |
  grep -Ei 'teleop_command|joy_controller|ab_switcher|elrs|crsf|ttyTHS|link disconnect|segfault|core dumped|out of memory|oom-kill|killed process|RTPS.*[Ee]rror' | tail -100
if command -v coredumpctl >/dev/null; then
  coredumpctl --no-pager list --since '2026-12-14 17:38:00' --until '2026-12-14 18:59:00' |
    grep -Ei 'teleop|joy|switcher|tita|component_container'
fi
if [ -d "$HOME/.ros/log" ]; then
  find "$HOME/.ros/log" -maxdepth 2 -type f -name '*.log' -newermt '2026-12-14 17:38:00' \
    -exec grep -HiE -m 6 'teleop_command.*(has died|exit code|exception|fatal)|elrs|link disconnect|CRSF|ttyTHS' {} + | tail -35
fi
```

如果狗端使用独立服务账号或容器，日志可能在对应账号、容器日志或指定 ROS_LOG_DIR 下。journal 可能未跨重启保存，部分系统使用 apport，coredumpctl 也可能未安装。没有匹配输出不能证明进程没崩。若已能确定负责遥控的 systemd 服务名，另查对应单元的 journal 和 MainPID、NRestarts、ExecMainCode、ExecMainStatus。重启整机后这些属性一般只反映当前启动。

## 2. 查实际进程及线程

在已有正常或异常状态下读取。若故障已发生且设备已经独立确保静止，优先在重启程序前保留现场。不附加调试器，不打开串口，不创建新的 ROS 订阅者。

```bash
# 只读取狗端本机进程。若运行在组件容器中，需确认承载遥控节点的实际进程。
date -Is
ps -eo pid,lstart,stat,comm | grep -Ei 'teleop|joy_controller|ab_switcher|component_conta'
for p in $(pgrep -f '(^|/)teleop_command_node([[:space:]]|$)'); do
  echo "== PID $p =="
  readlink "/proc/$p/exe"
  sha256sum "/proc/$p/exe"
  tr '\0' '\n' < "/proc/$p/environ" | grep -E '^(RMW_IMPLEMENTATION|ROS_DOMAIN_ID|ROS_LOCALHOST_ONLY)='
  awk '/librmw_(cyclonedds|fastrtps)|libfast(rtps|dds)|libddsc|libteleop/ {print $NF}' "/proc/$p/maps" | sort -u
  ls -l "/proc/$p/fd" | grep -E '/dev/tty|/dev/serial'
  for i in 1 2 3; do
    date -Is
    ps -L -p "$p" -o pid,tid,stat,time,wchan:30,comm
    sleep 1
  done
done
```

命令按独立可执行程序名定位，合并组件、改名、权限不足均可能无法显示进程或地址。可执行文件哈希用于对照厂家版本，代码可能在另一个共享库中。记录只需返回相关行，去掉无关设备信息。

## 3. 结果如何解释

| 狗端证据 | 判断或下一步 |
|---|---|
| 退出码、core 或 OOM 记录与故障时间一致 | 优先查进程为何退出，保存版本和对应错误。自动重启时需对照 PID 与启动时间 |
| PID 未变，接收机有断链、串口报错或输入计数停止 | 优先核对接收机输入和串口驱动。不要用第二个程序抢读遥控串口 |
| PID 未变，接收字节仍增加，遥控数据回调停止 | 查帧校验、唤醒和接收线程。需厂家日志或已授权的台架线程栈进一步区分 |
| 回调进入后没有从 publish 返回 | 查 ROS 发布路径和 DDS 等待状态 |
| 狗端已有持续订阅者仍收帧，只有导航板看不到 | 转查跨机发现、网卡与订阅端 |
| 两边都有新帧，遥控动作不生效 | 转查手动模式和底盘输入仲裁 |

单次 wchan 中出现 futex 等待很常见，不能据此判定死锁。当前 PID 也不能证明故障发生时该 PID 仍在。重点是故障期间相对于正常状态的变化。
