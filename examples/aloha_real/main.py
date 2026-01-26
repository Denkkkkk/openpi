import dataclasses  # 数据类支持
import logging  # 日志模块

from openpi_client import action_chunk_broker  # 动作分块代理
from openpi_client import websocket_client_policy as _websocket_client_policy  # WebSocket 客户端策略
from openpi_client.runtime import runtime as _runtime  # 运行时框架
from openpi_client.runtime.agents import policy_agent as _policy_agent  # 策略代理
import tyro  # 命令行解析

from examples.aloha_real import env as _env  # ALOHA 真实环境封装





@dataclasses.dataclass  # 声明数据类
class Args:  # 命令行参数结构
    host: str = "0.0.0.0"  # 策略服务器主机地址
    port: int = 8000  # 策略服务器端口

    action_horizon: int = 25  # 一次推理返回的动作序列长度

    num_episodes: int = 1  # 运行的回合数
    max_episode_steps: int = 1000  # 每回合最大步数

def main(args: Args) -> None:  # 主入口函数
    ws_client_policy = _websocket_client_policy.WebsocketClientPolicy(  # 创建 WebSocket 策略客户端
        host=args.host,  # 服务器地址
        port=args.port,  # 服务器端口
    )
    logging.info(f"Server metadata: {ws_client_policy.get_server_metadata()}")  # 打印服务器元数据

    metadata = ws_client_policy.get_server_metadata()  # 获取服务器元数据
    runtime = _runtime.Runtime(  # 构建运行时
        # 实际上metadata里只用到了初始位姿的定义
        environment=_env.AlohaRealEnvironment(reset_position=metadata.get("reset_pose")),  # 传入environment参数
        agent=_policy_agent.PolicyAgent(  # 创建代理
            policy=action_chunk_broker.ActionChunkBroker(  # 动作分块包装器
                policy=ws_client_policy,  # 内部策略为 WebSocket 客户端
                action_horizon=args.action_horizon,  # 动作序列长度
            )
        ),
        subscribers=[],  # 订阅者列表（这里为空）
        max_hz=50,  # 控制循环最大频率
        num_episodes=args.num_episodes,  # 回合数
        max_episode_steps=args.max_episode_steps,  # 每回合最大步数
    )

    runtime.run()  # 启动运行时循环


if __name__ == "__main__":  # 脚本直接运行时
    logging.basicConfig(level=logging.INFO, force=True)  # 初始化日志配置
    tyro.cli(main)  # 解析命令行并调用 main
